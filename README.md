# Support Agent

An AI support agent that answers customer questions from a product's help center, grounded in the documentation, with hybrid search (vector + BM25) and multi-turn conversation memory. Everything runs locally on free tools, and pointing it at another help center only requires re-running ingestion.

## What it does today

- **Ingestion**: reads a help center's `llms.txt` and downloads every page as Markdown. The help center URL is a parameter, so any site that publishes an `llms.txt` works
- **Chunking**: splits pages by headings to keep each chunk on one topic
- **Embeddings**: `multilingual-e5-small` (Hugging Face, runs locally), stored in PostgreSQL with pgvector
- **Hybrid retrieval**: vector search (cosine) + BM25 keyword search (ParadeDB `pg_search`), fused with Reciprocal Rank Fusion
- **Agent**: LangGraph agent powered by Gemini, which decides on its own which tool to call:
  - `search_docs`: hybrid search over the documentation; the agent answers only from the retrieved passages and cites its sources
  - `check_system_status`: checks for ongoing platform incidents before troubleshooting (mocked for now)
  - `create_ticket`: escalates to a human by opening a support ticket when the docs have no reliable answer, the user asks for a human, or the request needs an action the agent cannot perform (billing, account changes). The ticket is a stub for now: swap its body for a call to your helpdesk
- **Conversation memory**: LangGraph checkpointer, one conversation per `thread_id`
- **API**: FastAPI `POST /chat` endpoint (`question` + optional `thread_id` → `answer` + `thread_id`)
- **Web console**: Next.js app (TypeScript, Tailwind CSS, shadcn/ui) with a sidebar per feature. The **Playground** is a chat with the agent: Markdown answers with sources, memory per conversation, suggested questions and a "New chat" reset. Sources, Evals, Voice and About are placeholders for now
- **Streamlit UI**: the first chat interface, kept as a lightweight fallback

## Architecture

```mermaid
flowchart LR
    UI["Web console<br/><i>Next.js</i>"] --> API["API<br/><i>FastAPI</i>"]
    API --> AGENT["Agent<br/><i>LangGraph + Gemini</i><br/>memory per thread_id"]
    AGENT --> T1["search_docs<br/><i>hybrid search + RRF</i>"]
    AGENT --> T2["check_system_status<br/><i>incident check</i>"]
    AGENT --> T3["create_ticket<br/><i>human escalation</i>"]
    T1 --> PG[("PostgreSQL · ParadeDB<br/><i>pgvector + BM25</i>")]
    ING["Ingestion<br/><i>llms.txt → chunks → embeddings</i>"] --> PG
```

The target architecture (MCP server, more tools, reranking, evals, observability) and the improvement backlog are in [ARCHITECTURE.md](ARCHITECTURE.md).

## Tech stack

| Layer | Technology |
|---|---|
| LLM | Gemini API (free tier) |
| Agent orchestration | LangGraph, LangChain |
| Retrieval | PostgreSQL, pgvector, ParadeDB BM25, RRF fusion |
| Embeddings | Hugging Face sentence-transformers (`multilingual-e5-small`) |
| Backend | FastAPI, Pydantic |
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS, shadcn/ui; Streamlit as fallback |
| Infra | Podman + compose (Docker-compatible) |

## Run it locally

**Prerequisites**: Python 3.11+, Node.js 20+, Podman (or Docker), a Gemini API key.

```bash
# 1. Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment variables (DB credentials, DATABASE_URL, Gemini API key)
cp .env.example .env

# 3. Start PostgreSQL (ParadeDB image); data persists in the support-pgdata volume
podman compose up -d

# 4. Ingest a help center, chunk it, then embed it
#    (embed also creates the table, the extensions and the BM25 index)
python -m app.ingestion.ingest https://docs.example.com
python -m app.ingestion.chunk https://docs.example.com
python -m app.ingestion.embed

# 5. Start the API
uvicorn app.api:app --reload

# 6. In a second terminal, start the web console
cd web
npm install
npm run dev
```

The web console is at http://localhost:3000 and the API docs at http://localhost:8000/docs. The console calls the API at `http://localhost:8000` by default; set `NEXT_PUBLIC_API_URL` in `web/.env.local` to change it.

The Streamlit fallback still works: `streamlit run app/ui/chat_app.py`, then open http://localhost:8501.

You can also test retrieval and the agent from the command line:

```bash
python -m app.retrieval.search hybrid "How do I create an agent?"
python -m app.agent
```

## Project structure

```
app/
  ingestion/   ingest.py, chunk.py, embed.py
  retrieval/   search.py (vector, keyword, hybrid)
  ui/          chat_app.py (Streamlit fallback)
  agent.py     LangGraph agent, its tools and system prompt
  escalation.py  create_ticket tool (human escalation stub)
  api.py       FastAPI /chat endpoint
web/           Next.js web console
  src/app/         one folder per page (playground, sources, evals, voice, about)
  src/components/  app sidebar, chat, Markdown renderer, shadcn/ui components in ui/
  src/lib/         api.ts (typed client for /chat), utils.ts
experiments/   exploratory scripts
tests/
```

## Roadmap

- [ ] Evaluation: eval set, recall@k and MRR per search mode, RAGAS answer quality
- [ ] Security: guardrails against prompt injection, input/output filtering
- [ ] Persistent memory with a PostgreSQL checkpointer
- [x] Human escalation tool (`create_ticket`, stubbed ticket)
- [ ] Connect `create_ticket` to a real helpdesk
- [ ] MCP server exposing the agent's tools, plus customer context and triage tools
- [ ] Reranking with a cross-encoder
- [ ] Observability with Langfuse, CI with GitHub Actions
- [ ] Page URLs as citations in answers
- [x] Next.js web console with a Playground chat
- [ ] Console pages: Sources (pick an `llms.txt`, ingest with live progress), Evals (scores per search mode), Voice (talk to the agent), About
- [ ] Deploy the console and the API online
