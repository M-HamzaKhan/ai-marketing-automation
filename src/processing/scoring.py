"""Transparent rule-based priority score (0-100). It is a ranking aid, not a probability."""
from src.processing.features import select_features

BASE_SCORE = 40

# (reason_code, points, condition, why)
RULES = [
    ("previous_campaign_success", 35, lambda f: f["poutcome"] == "success",
     "Subscribed in an earlier campaign."),
    ("previously_contacted", 8, lambda f: f["previous"] > 0 and f["poutcome"] != "success",
     "Has earlier campaign history."),
    ("no_housing_loan", 10, lambda f: f["housing"] == "no",
     "Fewer existing credit commitments."),
    ("no_personal_loan", 5, lambda f: f["loan"] == "no",
     "Fewer existing credit commitments."),
    ("higher_balance", 10, lambda f: f["balance"] >= 1500,
     "More funds available for a term deposit."),
    ("negative_balance", -10, lambda f: f["balance"] < 0,
     "A term deposit is unlikely to suit an overdrawn account."),
    ("credit_in_default", -15, lambda f: f["default"] == "yes",
     "Should not be prioritised for a marketing offer."),
]


def score_record(record: dict) -> tuple[int, list[str]]:
    features = select_features(record)
    score, reasons = BASE_SCORE, []
    for code, points, applies, _why in RULES:
        if applies(features):
            score += points
            reasons.append(code)
    return max(0, min(100, score)), reasons
