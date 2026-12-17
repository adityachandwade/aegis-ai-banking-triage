from functools import lru_cache

from sklearn.metrics.pairwise import cosine_similarity

from app.agent.gemini_client import client
from .utils import BASE_DIR

POLICY_FILE = BASE_DIR / "database" / "policies.md"


def embed(texts):
    response = client.models.embed_content(
        model="gemini-embedding-001", contents=texts
    )
    return [item.values for item in response.embeddings]


@lru_cache(maxsize=1)
def load_policies():
    text = POLICY_FILE.read_text(encoding="utf-8")
    chunks = [c.strip() for c in text.split("## ") if c.strip()]
    return chunks, embed(chunks)


def search_policies(query, top_k=2):
    chunks, vectors = load_policies()
    scores = cosine_similarity(embed([query]), vectors)[0]
    best = scores.argsort()[::-1][:top_k]
    return [
        {"title": chunks[i].splitlines()[0], "text": chunks[i],
         "score": round(float(scores[i]), 3)}
        for i in best
    ]