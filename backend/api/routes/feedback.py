from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select

from api.deps import DB, Store
from models.feedback_item import SOURCES, FeedbackItem
from pipelines.ingestion import run_ingestion_pipeline

router = APIRouter(prefix="/feedback", tags=["feedback"])


class FeedbackCreate(BaseModel):
    source: str
    content: str
    rating: int | None = None
    category: str | None = None
    author: str | None = None
    source_date: datetime | None = None


class BulkIngest(BaseModel):
    items: list[FeedbackCreate]


@router.post("/", status_code=201)
async def add_feedback(req: FeedbackCreate, db: DB):
    if req.source not in SOURCES:
        raise HTTPException(status_code=400, detail=f"source must be one of {sorted(SOURCES)}")
    item = FeedbackItem(**req.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return {"id": item.id, "embedded": item.embedded}


@router.post("/bulk", status_code=201)
async def bulk_ingest(req: BulkIngest, db: DB):
    invalid = [i.source for i in req.items if i.source not in SOURCES]
    if invalid:
        raise HTTPException(status_code=400, detail=f"Invalid sources: {set(invalid)}")
    items = [FeedbackItem(**i.model_dump()) for i in req.items]
    db.add_all(items)
    await db.commit()
    return {"ingested": len(items)}


@router.post("/pipeline/run")
async def trigger_pipeline(store: Store):
    """Embed all unindexed feedback items and load them into FAISS."""
    result = await run_ingestion_pipeline(store)
    store.save()
    return {**result, "total_indexed": store.total}


@router.get("/")
async def list_feedback(
    db: DB,
    source: str | None = None,
    category: str | None = None,
    min_rating: int | None = None,
    limit: int = 50,
):
    q = select(FeedbackItem).order_by(FeedbackItem.created_at.desc()).limit(limit)
    if source:
        q = q.where(FeedbackItem.source == source)
    if category:
        q = q.where(FeedbackItem.category == category)
    if min_rating is not None:
        q = q.where(FeedbackItem.rating >= min_rating)
    result = await db.execute(q)
    return [
        {
            "id": f.id,
            "source": f.source,
            "content": f.content[:200],
            "rating": f.rating,
            "category": f.category,
            "embedded": f.embedded,
            "source_date": f.source_date,
        }
        for f in result.scalars().all()
    ]


@router.get("/stats")
async def feedback_stats(db: DB):
    total = await db.scalar(select(func.count(FeedbackItem.id)))
    indexed = await db.scalar(select(func.count(FeedbackItem.id)).where(FeedbackItem.embedded == True))  # noqa: E712
    avg_rating = await db.scalar(select(func.avg(FeedbackItem.rating)))

    by_source = await db.execute(
        select(FeedbackItem.source, func.count(FeedbackItem.id))
        .group_by(FeedbackItem.source)
        .order_by(func.count(FeedbackItem.id).desc())
    )

    return {
        "total_feedback": total,
        "indexed_in_faiss": indexed,
        "pending_indexing": (total or 0) - (indexed or 0),
        "avg_rating": round(float(avg_rating), 2) if avg_rating else None,
        "by_source": [{"source": row[0], "count": row[1]} for row in by_source],
    }
