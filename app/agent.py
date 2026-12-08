import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


@tool
def check_system_status() -> str:
    """Vérifie s'il y a un incident en cours sur la plateforme.
    À utiliser avant de faire du dépannage."""
    return "Aucun incident en cours. Tous les services fonctionnent normalement."


llm = ChatGoogleGenerativeAI(
    model="gemini-flash-lite-latest",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    max_retries=3,
)

agent = create_agent(
    model=llm,
    tools=[check_system_status],
    system_prompt="Tu es un agent de support client. Vérifie toujours l'état du système avant de proposer un dépannage.",
)

result = agent.invoke(
    {"messages": [("user", "Mon tableau de bord ne charge plus, il y a un problème chez vous ?")]}
)

for message in result["messages"]:
    message.pretty_print()