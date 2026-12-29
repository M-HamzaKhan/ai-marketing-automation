from tests.test_api import client  # noqa: F401  (fixture)
from tests.test_drafts import GOOD, reply


def make_draft(client):  # noqa: F811
    identifier = client.post("/campaigns/import").json()["campaign_id"]
    client.post(f"/campaigns/{identifier}/process")
    client.post(f"/campaigns/{identifier}/drafts",
                json={"segment": "review_first", "response": reply(GOOD)})
    return identifier, client.get(f"/campaigns/{identifier}/drafts").json()[0]["id"]


def test_approval_is_recorded_once(client):  # noqa: F811
    identifier, draft = make_draft(client)
    url = f"/drafts/{draft}/approval"
    assert client.get("/campaigns/latest/review-status").json()["pending"] == 1
    assert client.patch(url, json={"decision": "maybe"}).status_code == 422
    first = client.patch(url, json={"decision": "approved"}).json()
    assert first["approval_status"] == "approved" and first["reviewed_at"]
    assert client.patch(url, json={"decision": "approved"}).json() == first
    assert client.patch(url, json={"decision": "rejected"}).status_code == 409
    assert client.patch("/drafts/999/approval", json={"decision": "approved"}).status_code == 404


def test_report_counts_drafts_and_failures(client):  # noqa: F811
    identifier, _ = make_draft(client)
    client.post("/workflow-runs", json={"execution_id": "9", "workflow": "02",
                                        "status": "failed", "detail": "busy | 503"})
    result = client.post(f"/campaigns/{identifier}/report").json()
    assert result["failed_runs"] == 1 and result["pending"] == 1
    assert "| review_first | 2 |" in result["report"] and "busy / 503" in result["report"]


def test_review_page_and_foreign_host(client):  # noqa: F811
    assert "Campaign Desk" in client.get("/review").text
    for name in ("app.js", "app.css", "favicon.svg"):
        assert client.get(f"/static/{name}").status_code == 200
    assert client.get("/health", headers={"host": "evil.example"}).status_code == 400


def test_processed_campaigns_are_listed_newest_first(client):  # noqa: F811
    ids = [make_draft(client)[0] for _ in range(2)]
    client.post("/campaigns/import")  # imported but not processed: not listed
    assert client.get("/campaigns").json() == ids[::-1]


def test_runs_are_listed_for_the_campaign(client):  # noqa: F811
    identifier, _ = make_draft(client)
    client.post("/workflow-runs", json={"execution_id": "3", "workflow": "02_ai_content/x",
                                        "status": "success"})
    assert [r["execution_id"] for r in client.get(f"/campaigns/{identifier}/runs").json()] == ["3"]
