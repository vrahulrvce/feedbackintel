import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from agents.orchestrator import InsightOrchestrator
from api.deps import DB, Store
from evaluation.evaluator import evaluate
from models.eval_result import EvalResult
from models.insight_query import InsightQuery

router = APIRouter(prefix="/insights", tags=["insights"])


class InsightRequest(BaseModel):
    question: str


class InsightResponse(BaseModel):
    insight_id: str
    question: str
    report: str
    themes: list[str]
    feedback_count: int
    latency_ms: float
    low_relevance: bool = False
    max_score: float = 0.0
    eval: dict | None = None
    contexts: str | None = None


@router.post("/", response_model=InsightResponse)
async def generate_insight(req: InsightRequest, db: DB, store: Store):
    if store.total == 0:
        raise HTTPException(
            status_code=422,
            detail="No feedback indexed yet. POST /feedback/pipeline/run first.",
        )

    orchestrator = InsightOrchestrator(store)
    state = await orchestrator.run(req.question)

    report: str = state.get("report", "")
    themes: list[str] = state.get("themes", [])
    cited_ids: list[str] = state.get("cited_ids", [])
    feedback_context: str = state.get("formatted_context", "")

    record = InsightQuery(
        question=req.question,
        report=report,
        themes_json=json.dumps(themes),
        cited_ids_json=json.dumps(cited_ids),
        contexts_json=feedback_context,
        latency_ms=state.get("latency_ms"),
    )
    db.add(record)
    await db.flush()

    scores = None
    if not state.get("low_relevance"):
        scores = await evaluate(req.question, report, feedback_context)
        er = EvalResult(
            insight_query_id=record.id,
            faithfulness=scores["faithfulness"],
            relevance=scores["relevance"],
            specificity=scores["specificity"],
            overall=scores["overall"],
            reasoning=scores["reasoning"],
        )
        db.add(er)

    await db.commit()
    await db.refresh(record)

    return InsightResponse(
        insight_id=record.id,
        question=req.question,
        report=report,
        themes=themes,
        feedback_count=len(cited_ids),
        latency_ms=state.get("latency_ms", 0),
        low_relevance=state.get("low_relevance", False),
        max_score=state.get("max_score", 0.0),
        eval=scores,
        contexts=feedback_context,
    )


@router.get("/")
async def list_insights(db: DB, limit: int = 20):
    result = await db.execute(
        select(InsightQuery).order_by(InsightQuery.created_at.desc()).limit(limit)
    )
    return [
        {
            "id": q.id,
            "question": q.question,
            "themes": json.loads(q.themes_json) if q.themes_json else [],
            "latency_ms": q.latency_ms,
            "created_at": q.created_at,
        }
        for q in result.scalars().all()
    ]


@router.get("/{insight_id}")
async def get_insight(insight_id: str, db: DB):
    result = await db.execute(select(InsightQuery).where(InsightQuery.id == insight_id))
    q = result.scalar_one_or_none()
    if q is None:
        raise HTTPException(status_code=404, detail="Insight not found")

    eval_result = await db.execute(
        select(EvalResult).where(EvalResult.insight_query_id == insight_id)
    )
    er = eval_result.scalar_one_or_none()

    return {
        "id": q.id,
        "question": q.question,
        "report": q.report,
        "themes": json.loads(q.themes_json) if q.themes_json else [],
        "cited_feedback_ids": json.loads(q.cited_ids_json) if q.cited_ids_json else [],
        "latency_ms": q.latency_ms,
        "created_at": q.created_at,
        "eval": {
            "faithfulness": er.faithfulness,
            "relevance": er.relevance,
            "specificity": er.specificity,
            "overall": er.overall,
            "reasoning": er.reasoning,
        } if er else None,
    }
