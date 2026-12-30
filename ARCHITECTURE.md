# Support Agent — Architecture

An AI support agent that decides on its own which tool to use: search the help center, look up the customer, check for incidents, triage, or hand off to a human with a summary. The whole stack is free and runs locally; pointing it at a new company's help center only requires re-running ingestion.

This document describes the **target architecture**. The project is built end to end first, then improved step by step, so each component is marked with its current status. For what runs today and how to launch it, see the [README](README.md).

```mermaid
flowchart LR
    subgraph APP["Application"]
        UI["Web console<br/><i>Next.js · Playground chat</i>"]
        API["API backend<br/><i>FastAPI</i>"]
    end

    subgraph AGENT["Agent · LangGraph + LangChain"]
        LLM["Gemini (LLM)<br/><i>chooses which tool to call</i>"]
        MEM["Memory<br/><i>checkpointer per thread_id</i>"]
    end

    subgraph MCP["Tools · in-process today, MCP server later"]
        T1["search_docs<br/><i>hybrid RAG</i>"]
        T2["get_customer_context<br/><i>plan, history</i>"]
        T3["check_system_status<br/><i>active incidents (mocked)</i>"]
        T4["triage_ticket<br/><i>category, urgency</i>"]
        T5["escalate_to_human<br/><i>ticket + summary</i>"]
        T6["suggest_kb_gap<br/><i>unanswered questions</i>"]
    end

    subgraph DATA["Data & RAG"]
        HF["Hugging Face<br/><i>e5 embeddings (local)</i>"]
        RR["Reranker<br/><i>cross-encoder (local)</i>"]
        PG[("PostgreSQL (ParadeDB image)<br/><i>pgvector + pg_search BM25<br/>mock customers & tickets</i>")]
        ING["Ingestion<br/><i>llms.txt → chunks → embeddings</i>"]
    end

    subgraph OPS["Quality & ops"]
        LF["Langfuse<br/><i>agent tracing</i>"]
        RG["RAGAS<br/><i>answer quality evals</i>"]
        GH["GitHub Actions<br/><i>tests + evals on every commit</i>"]
        DK["Podman + compose<br/><i>Docker-compatible containers</i>"]
    end

    UI --> API --> AGENT
    AGENT --> MCP
    T1 --> HF
    T1 --> PG
    T1 -.-> RR
    T2 --> PG
    ING --> PG
    AGENT -. traces .-> LF
    GH --> RG

    classDef done fill:#d4edda,stroke:#28a745,color:#155724
    classDef planned fill:#ffffff,stroke:#999999,color:#555555,stroke-dasharray: 4 3
    class UI,API,LLM,MEM,T1,T3,HF,PG,ING,DK done
    class T2,T4,T5,T6,RR,LF,RG,GH planned
```

**Legend**: green = done, dashed white = planned.

## How a request flows

1. ✅ The customer writes in the Playground of the Next.js console; FastAPI passes the message and its `thread_id` to the LangGraph agent.
2. ✅ Gemini reads the question and the conversation state (restored by the checkpointer from the `thread_id`), then picks one or more tools.
3. ✅ For documentation questions, `search_docs` runs a **hybrid search** in PostgreSQL: BM25 keyword search (ParadeDB) and vector search (pgvector) fused with Reciprocal Rank Fusion.
   🔜 A Hugging Face cross-encoder will then rerank the top results.
4. ✅ The agent answers from the retrieved passages and cites its sources.
   🔜 It will escalate to a human with a written summary when confidence is low or the customer is frustrated.
5. 🔜 Langfuse will record every step; RAGAS will score answer quality, and GitHub Actions will run the eval suite on every commit.

## Tech stack

| Layer | Technology | Status |
|---|---|---|
| LLM | Gemini API (free tier), swappable to Claude | ✅ Done |
| Agent orchestration | LangGraph, LangChain | ✅ Done |
| Conversation memory | LangGraph checkpointer (InMemorySaver, PostgreSQL later) | ✅ Done (RAM only) |
| Retrieval | PostgreSQL, pgvector, ParadeDB BM25, RRF fusion | ✅ Done |
| Embeddings | Hugging Face sentence-transformers (`multilingual-e5-small`) | ✅ Done |
| Reranking | bge-reranker (cross-encoder) | 🔜 Planned |
| Tools | MCP (Model Context Protocol) | 🔜 Planned (in-process tools today) |
| Backend | FastAPI, Pydantic | ✅ Done |
| Frontend | Next.js, TypeScript, Tailwind CSS, shadcn/ui (Streamlit kept as fallback) | ✅ Local console + chat done (other pages and deployment planned) |
| Evaluation & observability | RAGAS, LLM-as-judge, Langfuse | 🔜 Planned |
| Infra | Podman + compose (Docker-compatible) | ✅ Done |
| CI | GitHub Actions | 🔜 Planned |

## Improvement backlog

### Security
- [ ] Rotate the Postgres password (leaked in docker-compose.yml git history), update .env, then the DB or recreate the volume and re-embed
- [ ] Guardrails: prompt injection, input/output filtering

### Ingestion & chunking
- [ ] Exclude navigation sections ("Related" link lists) in chunk.py, then re-embed
- [ ] Better handling of oversized table chunks
- [ ] Re-evaluate excluding the changelog

### Retrieval
- [ ] Stopword handling: Python query cleaning now, evaluate a stopword-filtering tokenizer in the ParadeDB BM25 index
- [ ] Query rewriting / transformation (LLM rewrite, multi-query / RAG-Fusion, HyDE)
- [ ] RRF tuning (weights, rrf_k, number of candidates); evaluate SQL-side fusion
- [ ] Cross-encoder reranking of the fused results
- [ ] HNSW index on embeddings when the corpus grows (ANN speed vs recall)
- [ ] Compare multilingual-e5-small with EmbeddingGemma

### Evaluation
- [ ] Eval set: questions with expected chunks (exact-wording and paraphrased cases)
- [ ] Metrics: recall@k, MRR, per mode (vector / keyword / hybrid)

### Multilingual
- [ ] Detect the query language; translate the query for BM25 only, keep the original for the multilingual embeddings; answer in the user's language
- [ ] Product-term glossary to protect feature names during translation

### Agent
- [ ] Cite page URLs instead of internal chunk ids (return the url column from search)
- [ ] Print only the final answer text; keep the full message trace behind a debug flag
- [ ] Persistent memory: replace InMemorySaver with a PostgreSQL checkpointer
- [ ] Remaining tools: customer context, triage, human escalation, KB gap suggestions
- [ ] Expose the tools through an MCP server

### Application
- [x] Next.js console with sidebar navigation and a Playground chat
- [ ] Sources page: pick an `llms.txt`, run ingestion and follow its progress live
- [ ] Evals page: retrieval and answer quality scores per search mode
- [ ] Voice page: talk to the agent without typing
- [ ] About page: architecture, stack and technical choices
- [ ] Return CORS headers on API errors, so the UI shows the real error instead of "Failed to fetch"
- [ ] Deploy the console (Vercel) and the API
- [ ] Record a demo GIF for the README
