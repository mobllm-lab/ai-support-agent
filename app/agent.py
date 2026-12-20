"""Support agent entry point.

LangChain create_agent (LangGraph under the hood) with Gemini Flash-Lite.
Tools:
- check_system_status: mocked platform incident check
- search_docs        : hybrid retrieval (vector + BM25, RRF) over the docs
                       chunks, returns passages tagged with their source id
The system prompt enforces grounded answers: docs only, cite sources.
Conversation memory: LangGraph checkpointer (InMemorySaver, RAM only),
one thread_id per conversation.

CLI:
- python -m app.agent "question"  -> single question
- python -m app.agent             -> interactive chat, same thread, "exit" to quit
"""
import os
import sys
import uuid

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver

from app.retrieval.search import hybrid_search
from app.escalation import create_ticket

load_dotenv()


@tool
def check_system_status() -> str:
    """Vérifie s'il y a un incident en cours sur la plateforme.
    À utiliser avant de faire du dépannage."""
    return "Aucun incident en cours. Tous les services fonctionnent normalement."


@tool
def search_docs(question: str) -> str:
    """Search the product documentation and return the most relevant passages.
    Use this tool for any question about how the product works,
    its features, setup or configuration."""
    results = hybrid_search(question, k=5)
    if not results:
        return "No relevant documentation found."
    return "\n\n---\n\n".join(
        f"[source: {cid}]\n{content}" for cid, content, _score in results
    )


SYSTEM_PROMPT = """Tu es un agent de support client.
- Pour toute question sur le fonctionnement du produit, utilise search_docs
  et réponds uniquement à partir des passages trouvés.
- Cite les sources utilisées à la fin de ta réponse.
- Pour un problème technique, vérifie d'abord l'état du système avec check_system_status.
- Escalade vers un humain avec create_ticket, sans inventer de réponse, si :
  les passages ne contiennent pas la réponse, l'utilisateur demande un humain,
  ou la demande exige une action que tu ne peux pas faire (facturation, compte).
- Après une escalade, donne le numéro de ticket à l'utilisateur.
- Réponds dans la langue de l'utilisateur."""

llm = ChatGoogleGenerativeAI(
    model="gemini-flash-lite-latest",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    max_retries=3,
)

checkpointer = InMemorySaver()

agent = create_agent(
    model=llm,
    tools=[check_system_status, search_docs, create_ticket],
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer,
)


def ask(question: str, thread_id: str) -> str:
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke({"messages": [("user", question)]}, config)
    return result["messages"][-1].text


if __name__ == "__main__":
    thread_id = str(uuid.uuid4())

    if len(sys.argv) > 1:
        print(ask(" ".join(sys.argv[1:]), thread_id))
        sys.exit(0)

    print(f"Conversation {thread_id[:8]} (type 'exit' to quit)\n")
    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if question:
            print(f"\nAgent: {ask(question, thread_id)}\n")
