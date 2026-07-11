import numpy as np
from sqlalchemy import select, update

from database import AsyncSessionLocal
from models.feedback_item import FeedbackItem
from rag.embedder import embed_batch
from rag.store import VectorStore

BATCH_SIZE = 50


async def run_ingestion_pipeline(store: VectorStore) -> dict:
    """
    Two passes:
    1. Rebuild FAISS from stored vector_bytes if store is empty (instant, no re-embedding).
    2. Embed any embedded=False items, store vectors in DB, mark embedded=True.
    """
    processed = 0
    async with AsyncSessionLocal() as db:

        # Pass 1: reload vectors from DB (no re-embedding needed)
        if store.total == 0:
            offset = 0
            while True:
                result = await db.execute(
                    select(FeedbackItem)
                    .where(FeedbackItem.embedded == True)   # noqa: E712
                    .where(FeedbackItem.vector_bytes != None)  # noqa: E711
                    .limit(BATCH_SIZE)
                    .offset(offset)
                )
                batch = result.scalars().all()
                if not batch:
                    break
                items = [
                    {
                        "id": f.id,
                        "content": f.content,
                        "source": f.source,
                        "rating": f.rating,
                        "category": f.category,
                        "source_date": f.source_date.isoformat() if f.source_date else None,
                    }
                    for f in batch
                ]
                vecs = [np.frombuffer(f.vector_bytes, dtype=np.float32) for f in batch]
                await store.add(items, vecs)
                offset += len(batch)
            if store.total > 0:
                print(f"[ingestion] reloaded {store.total} vectors from DB (no re-embedding)", flush=True)

        # Pass 2: embed new items and store their vectors
        while True:
            result = await db.execute(
                select(FeedbackItem)
                .where(FeedbackItem.embedded == False)  # noqa: E712
                .limit(BATCH_SIZE)
            )
            batch = result.scalars().all()
            if not batch:
                break

            texts = [f.content for f in batch]
            vecs = await embed_batch(texts)

            items = [
                {
                    "id": f.id,
                    "content": f.content,
                    "source": f.source,
                    "rating": f.rating,
                    "category": f.category,
                    "source_date": f.source_date.isoformat() if f.source_date else None,
                }
                for f in batch
            ]
            await store.add(items, vecs)

            # Store the vectors in DB so restarts never need to re-embed
            for f, vec in zip(batch, vecs):
                await db.execute(
                    update(FeedbackItem)
                    .where(FeedbackItem.id == f.id)
                    .values(embedded=True, vector_bytes=vec.tobytes())
                )
            await db.commit()
            processed += len(batch)

    return {"processed": processed}
