from .metrics import faithfulness, relevance, specificity


async def evaluate(question: str, report: str, feedback_context: str) -> dict:
    faith_score, faith_reason = await faithfulness(feedback_context, report)
    rel_score, rel_reason = await relevance(question, report)
    spec_score, spec_reason = await specificity(report)

    overall = round((faith_score + rel_score + spec_score) / 3, 4)

    return {
        "faithfulness": round(faith_score, 4),
        "relevance": round(rel_score, 4),
        "specificity": round(spec_score, 4),
        "overall": overall,
        "reasoning": (
            f"Faithfulness: {faith_reason} | "
            f"Relevance: {rel_reason} | "
            f"Specificity: {spec_reason}"
        ),
    }
