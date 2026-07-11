"""
Three metrics specific to product feedback insight reports:

  faithfulness  - every claim in the report is backed by actual user quotes
  relevance     - the report directly answers the product manager's question
  specificity   - the report cites verbatim quotes instead of vague generalizations

Specificity is the differentiator: "users complain about speed" is useless;
"7 App Store reviewers (all 1-2 star) mention checkout taking over 30 seconds" is actionable.
"""
import json

from llm import generate

_FAITHFULNESS = """You are evaluating a product insight report. Rate how faithful the report is to the user feedback provided (0.0 = makes up claims, 1.0 = every statement is traceable to a real quote).

User feedback:
{feedback}

Report:
{report}

Reply ONLY with JSON: {{"score": <float 0-1>, "reasoning": "<one sentence>"}}"""

_RELEVANCE = """Rate how directly this insight report answers the product manager's question (0.0 = ignores the question, 1.0 = fully and specifically answers it).

Question: {question}
Report: {report}

Reply ONLY with JSON: {{"score": <float 0-1>, "reasoning": "<one sentence>"}}"""

_SPECIFICITY = """Rate how specific and actionable this insight report is (0.0 = vague generalizations like "users are unhappy", 1.0 = cites specific verbatim quotes with source, rating, and frequency).

Report: {report}

Reply ONLY with JSON: {{"score": <float 0-1>, "reasoning": "<one sentence>"}}"""


async def _judge(prompt: str) -> tuple[float, str]:
    raw = await generate(prompt)
    try:
        start, end = raw.index("{"), raw.rindex("}") + 1
        data = json.loads(raw[start:end])
        return max(0.0, min(1.0, float(data["score"]))), data.get("reasoning", "")
    except (ValueError, json.JSONDecodeError, KeyError):
        return 0.5, "parse error"


async def faithfulness(feedback: str, report: str) -> tuple[float, str]:
    return await _judge(_FAITHFULNESS.format(feedback=feedback, report=report))


async def relevance(question: str, report: str) -> tuple[float, str]:
    return await _judge(_RELEVANCE.format(question=question, report=report))


async def specificity(report: str) -> tuple[float, str]:
    return await _judge(_SPECIFICITY.format(report=report))
