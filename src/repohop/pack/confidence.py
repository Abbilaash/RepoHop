def confidence_for(top_score: float, gap: float, coverage: float) -> str:
    if top_score >= 4.0 and gap >= 1.0:
        return "high"
    if top_score >= 2.0 or coverage >= 1.0:
        return "medium"
    return "low"
