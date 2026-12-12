# Support Agent — Architecture

An AI support agent that decides on its own which tool to use: search the help center, look up the customer, check for incidents, triage, or hand off to a human with a summary. The whole stack is free and runs locally; pointing it at a new company's help center only requires re-running ingestion.

```mermaid
flowchart LR
    subgraph APP["Application"]
        UI["Chat UI<br/><i>Next.js · Vercel</i>"]
        API["API backend<br/><i>FastAPI</i>"]
    end

    subgraph AGENT["Agent · LangGraph + LangChain"]
        LLM["Gemini (LLM)<br/><i>chooses which tool to call</i>"]
        MEM["Memory<br/><i>conversation state</i>"]
    end

    subgraph MCP["MCP server · 6 tools"]
        T1["search_knowledge_base<br/><i>hybrid RAG</i>"]
        T2["get_customer_context<br/><i>plan, history</i>"]
        T3["check_system_status<br/><i>active incidents</i>"]
        T4["triage_ticket<br/><i>category, urgency</i>"]
        T5["escalate_to_human<br/><i>ticket + summary</i>"]
        T6["suggest_kb_gap<br/><i>unanswered questions</i>"]
    end

    subgraph DATA["Data & RAG"]
        HF["Hugging Face<br/><i>embeddings + reranker (local)</i>"]
        PG[("PostgreSQL (ParadeDB image)<br/><i>pgvector + pg_search BM25<br/>mock customers & tickets</i>")]
        ING["Ingestion<br/><i>public help center → chunks</i>"]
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
    T2 --> PG
    ING --> PG
    AGENT -. traces .-> LF
    GH --> RG
```

## How a request flows

1. The customer writes in the chat UI; FastAPI passes the message to the LangGraph agent.
2. Gemini reads the question and the conversation state, then picks one or more MCP tools.
3. For documentation questions, `search_knowledge_base` runs a **hybrid search** in PostgreSQL — BM25 keyword search (ParadeDB) and vector search (pgvector) fused with Reciprocal Rank Fusion — then a Hugging Face cross-encoder reranks the top results.
4. The agent answers with citations, or escalates to a human with a written summary when confidence is low or the customer is frustrated.
5. Langfuse records every step; RAGAS scores answer quality, and GitHub Actions runs the eval suite on every commit.

## Tech stack

| Layer | Technology |
|---|---|
| LLM | Gemini API (free tier) — swappable to Claude |
| Agent orchestration | LangGraph, LangChain |
| Tools | MCP (Model Context Protocol) |
| Retrieval | PostgreSQL, pgvector, ParadeDB BM25, RRF fusion |
| Embeddings & reranking | Hugging Face sentence-transformers, bge-reranker |
| Evaluation & observability | RAGAS, LLM-as-judge, Langfuse |
| Backend / frontend | FastAPI, Next.js (Vercel) |
| Infra | Podman + compose (Docker-compatible), GitHub Actions |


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
