"""
Embedding step of the ingestion pipeline.
Reads data/chunks.jsonl, embeds each chunk with multilingual-e5-small
("passage:" prefix, normalized vectors) and upserts it into the chunks table.
Also prepares the database: pgvector and pg_search extensions, chunks table,
and the BM25 index used by keyword search.
Run from repo root: python -m app.ingestion.embed
"""
import json
import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL_NAME = "intfloat/multilingual-e5-small"
DIMENSIONS = 384
BATCH_SIZE = 64
CHUNKS_FILE = "data/chunks.jsonl"

CREATE_TABLE = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_search;
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    headings TEXT[],
    content TEXT NOT NULL,
    embedding vector({DIMENSIONS})
);
CREATE INDEX IF NOT EXISTS chunks_bm25_idx ON chunks
USING bm25 (id, content) WITH (key_field = 'id');
"""

UPSERT = """
INSERT INTO chunks (id, url, title, headings, content, embedding)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (id) DO UPDATE SET
    url = EXCLUDED.url,
    title = EXCLUDED.title,
    headings = EXCLUDED.headings,
    content = EXCLUDED.content,
    embedding = EXCLUDED.embedding
"""


def load_chunks(path: str) -> list[dict]:
    """Read the chunks produced by chunk.py, one JSON object per line."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


if __name__ == "__main__":
    chunks = load_chunks(CHUNKS_FILE)
    print(f"{len(chunks)} chunks to embed")

    model = SentenceTransformer(MODEL_NAME)

    with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
        conn.execute(CREATE_TABLE)
        conn.commit()
        register_vector(conn)

        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            texts = ["passage: " + c["text"] for c in batch]
            vectors = model.encode(texts, normalize_embeddings=True)
            rows = [
                (c["id"], c["url"], c["title"], c["headings"], c["text"], v)
                for c, v in zip(batch, vectors)
            ]
            with conn.cursor() as cur:
                cur.executemany(UPSERT, rows)
            conn.commit()
            print(f"{min(start + BATCH_SIZE, len(chunks))}/{len(chunks)} embedded")

        total = conn.execute("SELECT count(*) FROM chunks").fetchone()[0]
        print(f"Done: {total} chunks in the database")
