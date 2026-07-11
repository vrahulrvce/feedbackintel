from fastapi import APIRouter
from sqlalchemy import select, func

from api.deps import DB
from models.eval_result import EvalResult

router = APIRouter(prefix="/eval", tags=["evaluation"])


@router.get("/stats")
async def eval_stats(db: DB):
    result = await db.execute(select(EvalResult))
    rows = result.scalars().all()
    if not rows:
        return {"message": "no eval results yet"}

    return {
        "total_reports_evaluated": len(rows),
        "avg_faithfulness": round(sum(r.faithfulness or 0 for r in rows) / len(rows), 4),
        "avg_relevance": round(sum(r.relevance or 0 for r in rows) / len(rows), 4),
        "avg_specificity": round(sum(r.specificity or 0 for r in rows) / len(rows), 4),
        "avg_overall": round(sum(r.overall or 0 for r in rows) / len(rows), 4),
    }
