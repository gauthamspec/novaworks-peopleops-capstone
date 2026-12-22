from pathlib import Path
import re
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.hr_policy import HRPolicy
from .vector_store import PolicyVectorStore


def _chunks(text: str, size: int = 850, overlap: int = 120) -> list[str]:
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return []
    chunks, start = [], 0
    while start < len(clean):
        end = min(len(clean), start + size)
        chunks.append(clean[start:end])
        if end == len(clean): break
        start = end - overlap
    return chunks

async def retrieve_policy_context(db: AsyncSession, question: str) -> list[dict]:
    policies = (await db.execute(select(HRPolicy))).scalars().all()
    store = PolicyVectorStore()
    for policy in policies:
        content = policy.content or ""
        path = Path(policy.file_path) if policy.file_path else None
        if path and not path.is_absolute():
            path = Path(settings.policy_upload_dir) / path
        if path and path.exists():
            try:
                if path.suffix.lower() in {".txt", ".md"}:
                    content += "\n" + path.read_text(encoding="utf-8", errors="ignore")
                elif path.suffix.lower() == ".pdf":
                    content += "\n" + "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
            except Exception:
                # A corrupt or scanned PDF is skipped rather than guessed from.
                pass
        for index, chunk in enumerate(_chunks(content)):
            store.add(chunk, {"title": policy.title, "category": policy.category,
                              "filename": policy.original_filename, "policy_id": policy.id,
                              "chunk": index})
    return [x for x in store.search(question, 5) if x["score"] > 0.04]

async def answer_policy(db: AsyncSession, question: str) -> dict:
    matches = await retrieve_policy_context(db, question)
    if not matches:
        return {"answer": "I couldn't find enough information in the available HR policy documents to answer that reliably. Please contact HR.", "sources": []}
    # Grounded extractive response: no model is allowed to invent policy rules.
    best = matches[:3]
    answer = "Based on the available HR policy text:\n\n" + "\n\n".join(x["text"] for x in best)
    return {"answer": answer, "sources": [{"title": x["title"], "category": x["category"], "filename": x["filename"], "policy_id": x["policy_id"]} for x in best]}
