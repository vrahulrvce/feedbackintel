import json

from config import settings
from llm import generate

from .base import BaseAgent

_PROMPT = """You are a product intelligence analyst. A product manager has a question about user feedback.
Break their question into {max_themes} or fewer specific themes or angles to investigate across the feedback corpus.
Each theme should be a distinct aspect that can be searched independently.

Question: {question}

Reply ONLY with a JSON array of short theme strings.
Example for "Why do users churn?": ["pricing too expensive", "missing key features", "poor onboarding experience", "performance and reliability issues"]

Themes:"""


class PlannerAgent(BaseAgent):
    name = "planner"

    async def run(self, state: dict) -> dict:
        question = state["question"]
        raw = await generate(_PROMPT.format(question=question, max_themes=settings.max_themes))

        try:
            start, end = raw.index("["), raw.rindex("]") + 1
            themes: list[str] = json.loads(raw[start:end])
        except (ValueError, json.JSONDecodeError):
            themes = [question]

        return {**state, "themes": themes[:settings.max_themes]}
