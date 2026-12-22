"""Dependency-free deterministic text embeddings for local policy retrieval.
For production, replace with a hosted embedding model and persist vectors in a vector DB.
"""
import hashlib
import math
import re

DIMENSIONS = 256

def embed_text(text: str) -> list[float]:
    vector = [0.0] * DIMENSIONS
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode()).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSIONS
        vector[index] += 1.0 if digest[4] % 2 else -1.0
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]

def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
