import time

import numpy as np

from config import settings
from rag.embedder import embed
from rag.store import VectorStore

from .planner import PlannerAgent
from .retriever_agent import RetrieverAgent
from .synthesizer import SynthesizerAgent

# Describes the semantic domain of the corpus. Queries must be close to this,
# not just close to whatever reviews happen to say.
_TOPIC_ANCHOR = (
    "product user review feedback analysis app complaints bugs feature requests "
    "customer experience ratings performance improvement mobile software"
)

_OFF_TOPIC_REPORT = (
    "This question is outside the scope of the indexed product feedback "
    "(topic similarity: {score:.2f}, threshold: {threshold}).\n\n"
    "The {total} indexed items cover real user reviews for Telegram, Wikipedia, "
    "and WordPress. Try asking something related to those apps."
)

_TOO_SHORT_REPORT = (
    "This query is too short or vague to analyze. Please ask a specific product question "
    "with at least 4 words, for example: \"What do Telegram users complain about most?\""
)


class InsightOrchestrator:
    def __init__(self, store: VectorStore) -> None:
        self._store = store
        self._anchor_vec: np.ndarray | None = None
        self._pipeline = [
            PlannerAgent(),
            RetrieverAgent(store),
            SynthesizerAgent(),
        ]

    async def _relevance_check(self, question: str) -> tuple[bool, float]:
        """Check cosine similarity of query against a fixed topic anchor vector.

        This is immune to whatever casual language happens to appear in reviews
        because it measures distance from the domain description, not from the corpus.
        """
        if self._anchor_vec is None:
            self._anchor_vec = await embed(_TOPIC_ANCHOR)

        q_vec = await embed(question)
        score = float(np.dot(q_vec, self._anchor_vec))
        print(f"[relevance] anchor_score={score:.3f}  threshold={settings.min_relevance_score}  q={question!r}", flush=True)
        return score >= settings.min_relevance_score, round(score, 3)

    async def run(self, question: str) -> dict:
        state: dict = {"question": question}
        t0 = time.perf_counter()

        if len(question.split()) < 4:
            state.update({
                "themes": [], "retrieved_items": [], "formatted_context": "",
                "cited_ids": [], "low_relevance": True, "max_score": 0.0,
                "report": _TOO_SHORT_REPORT,
            })
            state["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
            return state

        relevant, max_score = await self._relevance_check(question)

        if not relevant:
            state.update({
                "themes": [],
                "retrieved_items": [],
                "formatted_context": "",
                "cited_ids": [],
                "low_relevance": True,
                "max_score": max_score,
                "report": _OFF_TOPIC_REPORT.format(
                    score=max_score,
                    threshold=settings.min_relevance_score,
                    total=self._store.total,
                ),
            })
        else:
            state["max_score"] = max_score
            state = await self._pipeline[0].run(state)  # Planner
            state = await self._pipeline[1].run(state)  # Retriever
            state = await self._pipeline[2].run(state)  # Synthesizer

        state["latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return state
