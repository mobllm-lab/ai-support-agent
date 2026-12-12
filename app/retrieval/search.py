"""Hybrid retrieval module.

Queries the `chunks` table in Postgres three ways:
- vector_search : semantic search, query embedded with multilingual-e5-small,
                  ranked by cosine distance (pgvector, <=> operator)
- keyword_search: lexical search, BM25 scoring (ParadeDB pg_search, @@@ operator)
- hybrid_search : Reciprocal Rank Fusion (RRF) of both rankings,
                  score = sum of 1 / (rrf_k + rank), rank-based so raw scores
                  on different scales never need to be compared

CLI: python -m app.retrieval.search [vector|keyword|hybrid] "question"
"""
import os
import sys

import psycopg
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL_NAME = "intfloat/multilingual-e5-small"
_model = SentenceTransformer(MODEL_NAME)


def get_conn():
    return psycopg.connect(os.getenv("DATABASE_URL"))


def embed_query(question: str) -> str:
    vec = _model.encode(f"query: {question}", normalize_embeddings=True)
    return "[" + ",".join(str(x) for x in vec) + "]"


def vector_search(question: str, k: int = 5):
    qvec = embed_query(question)
    sql = """
        SELECT id, content, 1 - (embedding <=> %s::vector) AS score
        FROM chunks
        ORDER BY embedding <=> %s::vector
        LIMIT %s
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (qvec, qvec, k))
        return cur.fetchall()


def keyword_search(question: str, k: int = 5):
    sql = """
        SELECT id, content, paradedb.score(id) AS score
        FROM chunks
        WHERE content @@@ %s
        ORDER BY score DESC
        LIMIT %s
    """
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, (question, k))
        return cur.fetchall()


def hybrid_search(question: str, k: int = 5, rrf_k: int = 60, candidates: int = 20):
    vector_hits = vector_search(question, k=candidates)
    keyword_hits = keyword_search(question, k=candidates)

    scores, contents = {}, {}
    for hits in (vector_hits, keyword_hits):
        for rank, (cid, content, _raw_score) in enumerate(hits, start=1):
            scores[cid] = scores.get(cid, 0) + 1 / (rrf_k + rank)
            contents[cid] = content

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]
    return [(cid, contents[cid], score) for cid, score in ranked]


if __name__ == "__main__":
    modes = {"vector": vector_search, "keyword": keyword_search, "hybrid": hybrid_search}
    args = sys.argv[1:]
    mode = args.pop(0) if args and args[0] in modes else "hybrid"
    q = " ".join(args) or "How do I create an agent?"

    print(f"Mode: {mode} | Question: {q}\n")
    for cid, content, score in modes[mode](q):
        print(f"{score:.4f} | {cid} | {content[:100]!r}")
