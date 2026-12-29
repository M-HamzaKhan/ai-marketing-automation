"""Map a priority score to a review segment."""
from src.processing.scoring import score_record

# (minimum score, segment), highest first
SEGMENTS = [(70, "review_first"), (55, "review_next"), (40, "standard"), (0, "low_priority")]


def segment_for(score: int) -> str:
    return next(name for minimum, name in SEGMENTS if score >= minimum)


def process_record(record: dict) -> dict:
    score, reasons = score_record(record)
    return {
        "record_id": record["record_id"],
        "priority_score": score,
        "segment": segment_for(score),
        "reason_codes": reasons,
    }
