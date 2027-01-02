"""Persistent, content-addressed policy index; policy rows are authoritative."""
import hashlib
import json
import os
from pathlib import Path
from threading import RLock
from .embeddings import embed_text

_lock = RLock()

class PolicyVectorStore:
    def __init__(self, path=None):
        import chromadb
        self.client = chromadb.PersistentClient(path=str(path or os.getenv('POLICY_VECTOR_DIR', 'storage/policy-vectors')))
        self.collection = self.client.get_or_create_collection('policy_hash_v1', metadata={'hnsw:space': 'cosine'}, embedding_function=None)

    def sync_search(self, chunks, query, limit=6):
        desired = {}
        for text, metadata in chunks:
            metadata = {k: v for k, v in metadata.items() if v is not None}
            metadata.setdefault('filename', '')
            key = hashlib.sha256(json.dumps([text, metadata], sort_keys=True).encode()).hexdigest()
            desired[key] = (text, metadata)
        with _lock:
            existing = set(self.collection.get(include=[])['ids'])
            stale = sorted(existing - desired.keys())
            if stale:
                self.collection.delete(ids=stale)
            missing = sorted(desired.keys() - existing)
            for start in range(0, len(missing), 100):
                ids = missing[start:start+100]
                self.collection.upsert(ids=ids, documents=[desired[i][0] for i in ids], metadatas=[desired[i][1] for i in ids], embeddings=[embed_text(desired[i][0]) for i in ids])
            if not desired:
                return []
            result = self.collection.query(query_embeddings=[embed_text(query)], n_results=min(limit,len(desired)), include=['documents','metadatas','distances'])
            return [{'text': t, **m, 'score': 1-d} for t,m,d in zip(result['documents'][0],result['metadatas'][0],result['distances'][0])]
