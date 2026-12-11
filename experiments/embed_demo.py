from sentence_transformers import SentenceTransformer

model = SentenceTransformer("intfloat/multilingual-e5-small")
print("Max tokens per text:", model.max_seq_length)

passages = [
    "passage: Agents > Create an agent\n\nClick 'New agent' in the sidebar, then give it a name.",
    "passage: Admins > Audit logs\n\nAudit logs record every action taken by workspace members.",
    "passage: Data sources > Slack\n\nConnect Slack so your agents can search your channels.",
]
query = "query: Comment je crée un nouvel agent ?"

passage_vectors = model.encode(passages, normalize_embeddings=True)
query_vector = model.encode(query, normalize_embeddings=True)

print("Vector size:", len(query_vector))
print("First 5 values:", query_vector[:5].round(3))

scores = passage_vectors @ query_vector

print(query)
for score, passage in sorted(zip(scores, passages), reverse=True):
    print(f"{score:.3f}  {passage.splitlines()[0]}")
