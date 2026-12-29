import json

import pytest

from src.ai.output_validation import InvalidOutput, parse_gemini_response
from tests.test_api import client  # noqa: F401  (fixture)

GOOD = {
    "segment_summary": "Customers who subscribed before.",
    "recommended_message_angle": "Welcome them back.",
    "draft_subject": "A term deposit, when you are ready",
    "draft_message": "Hello, we would be glad to tell you about our term deposit.",
    "personalization_fields_used": ["campaign_history"],
    "cautions": ["Confirm the product is still offered."],
}


def reply(draft, finish="STOP"):
    return {"modelVersion": "test-model", "candidates": [
        {"finishReason": finish, "content": {"parts": [{"text": json.dumps(draft)}]}}]}


def test_valid_output():
    assert parse_gemini_response(reply(GOOD)).draft_subject.startswith("A term")


@pytest.mark.parametrize("response", [
    {}, {"candidates": []}, reply(GOOD, "MAX_TOKENS"),
    reply({**GOOD, "cautions": []}),
    reply({**GOOD, "draft_subject": "x" * 200}),
    reply({**GOOD, "extra": 1}),
    reply({**GOOD, "draft_message": "Earn 5% today"}),
    reply({**GOOD, "draft_message": "Returns are guaranteed."}),
    reply({**GOOD, "draft_message": "You have been selected."}),
    reply({**GOOD, "personalization_fields_used": ["balance"]}),
    {"candidates": [{"content": {"parts": [{"text": "not json"}]}}]},
])
def test_unsafe_or_malformed_output_is_refused(response):
    with pytest.raises(InvalidOutput):
        parse_gemini_response(response)


def test_draft_flow(client):  # noqa: F811
    identifier = client.post("/campaigns/import").json()["campaign_id"]
    client.post(f"/campaigns/{identifier}/process")
    requests = client.get("/campaigns/latest/ai-requests").json()
    assert [r["segment"] for r in requests] == ["review_first"]
    assert "record_0" not in json.dumps(requests)

    url = f"/campaigns/{identifier}/drafts"
    bad = client.post(url, json={"segment": "review_first", "response": {}})
    assert bad.status_code == 422 and client.get(url).json() == []

    for _ in range(2):
        body = {"segment": "review_first", "response": reply(GOOD)}
        assert client.post(url, json=body).status_code == 201
    assert [d["approval_status"] for d in client.get(url).json()] == ["pending"]
    assert client.get("/campaigns/latest/ai-requests").json() == []
    assert client.get(f"/campaigns/{identifier}/summary").json()["drafts_generated"] == 1
