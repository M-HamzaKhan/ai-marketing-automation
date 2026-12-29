import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def client(sample_csv, tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_PATH", str(sample_csv))
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("REPORT_DIR", str(tmp_path / "reports"))
    monkeypatch.delenv("API_KEY", raising=False)
    return TestClient(app)


def test_import_process_summary(client):
    imported = client.post("/campaigns/import").json()
    assert imported["records_valid"] == 2 and imported["records_rejected"] == 2
    identifier = imported["campaign_id"]
    for _ in range(2):  # retrying must not duplicate anything
        processed = client.post(f"/campaigns/{identifier}/process").json()
        assert processed["records_processed"] == 2
    summary = client.get(f"/campaigns/{identifier}/summary").json()
    assert summary["segment_counts"] == {"review_first": 2}
    assert len(client.get(f"/campaigns/{identifier}/records").json()) == 2


def test_unknown_campaign(client):
    assert client.post("/campaigns/nope/process").status_code == 404


def test_api_key(client, monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    assert client.post("/campaigns/import").status_code == 401
    assert client.post("/campaigns/import",
                       headers={"X-API-Key": "secret"}).status_code == 200


def test_missing_dataset(client, monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_PATH", str(tmp_path / "none.csv"))
    assert client.post("/campaigns/import").status_code == 503


def test_repeated_run_key_does_not_duplicate(client):
    first, second = (client.post("/campaigns/import", json={"run_key": "n8n-1"}).json()
                     for _ in range(2))
    assert first == second


def test_workflow_run_is_recorded(client):
    body = {"execution_id": "7", "workflow": "01", "status": "failed", "detail": "boom"}
    assert client.post("/workflow-runs", json=body).status_code == 201
