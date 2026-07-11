from config import settings
from rag.pipeline import retrieve
from rag.store import VectorStore

from .base import BaseAgent


def _format_item(item: dict) -> str:
    """Format a feedback item as a cited line for the synthesizer prompt."""
    rating_str = f"{item['rating']}★" if item.get("rating") else "unrated"
    date_str = item["source_date"][:10] if item.get("source_date") else "unknown date"
    source = item.get("source", "unknown").replace("_", " ").title()
    return f'[{source}, {rating_str}, {date_str}] "{item["content"]}"'


class RetrieverAgent(BaseAgent):
    name = "retriever"

    def __init__(self, store: VectorStore) -> None:
        self.store = store

    async def run(self, state: dict) -> dict:
        themes: list[str] = state.get("themes", [state["question"]])
        seen_ids: set[str] = set()
        all_items: list[dict] = []
        formatted_context: list[str] = []
        max_score: float = 0.0

        for theme in themes:
            hits = await retrieve(theme, self.store, k=settings.top_k)
            theme_items = []
            for hit in hits:
                max_score = max(max_score, hit.get("score", 0.0))
                if hit["id"] not in seen_ids:
                    seen_ids.add(hit["id"])
                    all_items.append(hit)
                    theme_items.append(_format_item(hit))

            if theme_items:
                formatted_context.append(f"### Theme: {theme}\n" + "\n".join(theme_items))

        if max_score < settings.min_relevance_score:
            return {
                **state,
                "retrieved_items": [],
                "formatted_context": "",
                "cited_ids": [],
                "low_relevance": True,
                "max_score": round(max_score, 3),
            }

        return {
            **state,
            "retrieved_items": all_items,
            "formatted_context": "\n\n".join(formatted_context),
            "cited_ids": list(seen_ids),
            "low_relevance": False,
            "max_score": round(max_score, 3),
        }
