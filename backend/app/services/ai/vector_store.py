"""Small in-process vector index. Policy rows remain the source of truth."""
from .embeddings import embed_text, cosine

class PolicyVectorStore:
    def __init__(self):
        self.items: list[dict] = []

    def add(self, text: str, metadata: dict):
        self.items.append({"text": text, "metadata": metadata, "vector": embed_text(text)})

    def search(self, query: str, limit: int = 5) -> list[dict]:
        vector = embed_text(query)
        ranked = sorted(self.items, key=lambda item: cosine(vector, item["vector"]), reverse=True)
        return [{"text": item["text"], **item["metadata"], "score": cosine(vector, item["vector"])} for item in ranked[:limit]]
