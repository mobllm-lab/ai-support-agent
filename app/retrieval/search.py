import os
import psycopg
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL_NAME = "intfloat/multilingual-e5-small"
_model = SentenceTransformer(MODEL_NAME)


def get_conn():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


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


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "How do I create an agent in Dust?"
    for cid, content, score in vector_search(q):
        print(f"{score:.3f} | {cid} | {content[:120]!r}")
