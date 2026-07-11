from llm import generate

from .base import BaseAgent

_PROMPT = """You are a senior product analyst. Write a structured insight report for the product team.
Use ONLY the feedback provided. Always cite specific user quotes with their source and rating.
Never generalize without evidence. If a theme has no relevant feedback, say so.

Product Manager's Question: {question}

Themes Investigated: {themes}

User Feedback Retrieved:
{context}

Write your report using exactly this structure:

## Executive Summary
(2-3 sentences: the single most important finding and its business impact)

## Key Findings

(One subsection per theme. For each: what users say, how many mentioned it, 2-3 direct verbatim quotes with [Source, Rating, Date])

## Priority Recommendations
(3 specific, ordered, actionable next steps for the product team based solely on this feedback)

---

Report:"""


class SynthesizerAgent(BaseAgent):
    name = "synthesizer"

    async def run(self, state: dict) -> dict:
        question = state["question"]
        themes = state.get("themes", [])
        context = state.get("formatted_context", "No feedback retrieved.")

        report = await generate(
            _PROMPT.format(
                question=question,
                themes=", ".join(themes),
                context=context,
            )
        )
        return {**state, "report": report}
