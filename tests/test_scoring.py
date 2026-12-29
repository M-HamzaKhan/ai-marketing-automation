from src.processing.features import MODEL_FEATURES
from src.processing.scoring import score_record
from src.processing.segmentation import segment_for

RECORD = {"balance": 100, "pdays": -1, "previous": 0, "default": "no",
          "housing": "yes", "loan": "yes", "poutcome": "unknown"}


def test_base_score():
    assert score_record(RECORD) == (40, [])


def test_previous_success_is_reviewed_first():
    score, reasons = score_record({**RECORD, "poutcome": "success", "previous": 1})
    assert reasons == ["previous_campaign_success"]
    assert segment_for(score) == "review_first"


def test_default_and_overdraft_lower_priority():
    score, _ = score_record({**RECORD, "default": "yes", "balance": -5})
    assert segment_for(score) == "low_priority"


def test_leakage_fields_have_no_effect():
    assert not {"y", "duration", "campaign"} & set(MODEL_FEATURES)
    assert score_record({**RECORD, "y": "yes", "duration": 9999}) == score_record(RECORD)


def test_segment_boundaries():
    assert [segment_for(s) for s in (70, 69, 55, 54, 40, 39)] == [
        "review_first", "review_next", "review_next", "standard", "standard", "low_priority"]
