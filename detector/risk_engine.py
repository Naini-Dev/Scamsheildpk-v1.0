HIGH_RISK_THRESHOLD = 60
MEDIUM_RISK_THRESHOLD = 25
MAXIMUM_RISK_SCORE = 100


def calculate_risk(findings: list[dict]) -> dict:
    raw_score = sum(item["weight"] for item in findings)
    score = min(raw_score, MAXIMUM_RISK_SCORE)

    if score >= HIGH_RISK_THRESHOLD:
        risk = "High"
    elif score >= MEDIUM_RISK_THRESHOLD:
        risk = "Medium"
    else:
        risk = "Low"

    category_breakdown = {
        item["category"]: item["weight"]
        for item in findings
    }

    return {
        "score": score,
        "raw_score": raw_score,
        "risk": risk,
        "category_breakdown": category_breakdown,
    }