"""FastAPI service called by n8n. Run it on 127.0.0.1 only."""
import json
import logging
import os
import secrets
from collections import Counter
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from src.ai.output_validation import InvalidOutput, parse_gemini_response
from src.ai.prompts import DRAFT_SEGMENTS, gemini_request, segment_context
from src.api.schemas import (ApprovalRequest, DraftSubmission, ImportRequest, ImportResponse, ProcessResponse,
                             ScoredRecord, WorkflowRun)
from src.ingestion.load_dataset import load_dataset
from src.processing.features import select_features
from src.processing.segmentation import process_record
from src.reporting.campaign_report import (campaign_runs, campaign_summary,
                                           render_report)
from src.storage.database import (campaign_id, connect, find_campaign,
                                  find_processed_campaign, list_drafts, save_import)

ROOT = Path(__file__).resolve().parents[2]
STATIC = Path(__file__).parent / "static"
logger = logging.getLogger("campaigns")


def data_path() -> Path:
    return Path(os.getenv("DATA_PATH", ROOT / "data" / "raw" / "bank-full.csv"))


def db_path() -> Path:
    return Path(os.getenv("DB_PATH", ROOT / "data" / "campaigns.db"))


def check_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = os.getenv("API_KEY")
    if expected and not secrets.compare_digest(
            (x_api_key or "").encode(), expected.encode()):
        raise HTTPException(401, "Invalid or missing X-API-Key")


app = FastAPI(title="Campaign Automation API")
# Refuse other Host names, so a web page cannot reach this local service by DNS rebinding.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
app.mount("/static", StaticFiles(directory=STATIC), name="static")
protected = [Depends(check_key)]


def require_campaign(db, identifier: str):
    campaign = find_campaign(db, identifier)
    if campaign is None:
        raise HTTPException(404, f"Unknown campaign {identifier}")
    return campaign


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "dataset_present": data_path().is_file()}


@app.post("/campaigns/import", response_model=ImportResponse, dependencies=protected)
def import_campaign(request: ImportRequest | None = None):
    request = request or ImportRequest()
    if request.run_key:
        with connect(db_path()) as db:
            row = db.execute("SELECT * FROM campaigns WHERE run_key = ?",
                             (request.run_key,)).fetchone()
        if row:
            return ImportResponse(
                status="accepted", campaign_id=campaign_id(row["number"]),
                records_received=row["received"], records_valid=row["valid"],
                records_rejected=row["rejected"])
    try:
        result = load_dataset(data_path(), request.sample_size, request.seed)
    except FileNotFoundError:
        raise HTTPException(503, "Dataset not found, see data/README.md")
    except ValueError as error:
        logger.error("Import failed: %s", error)
        raise HTTPException(422, str(error))
    for row in result.rejected:
        logger.warning("Rejected %s: %s", row["record_id"], row["reason"])
    with connect(db_path()) as db:
        identifier = save_import(db, result, select_features, request.run_key)
    return ImportResponse(
        status="accepted", campaign_id=identifier, records_received=result.received,
        records_valid=len(result.valid), records_rejected=len(result.rejected))


@app.post("/campaigns/{identifier}/process", response_model=ProcessResponse,
          dependencies=protected)
def process_campaign(identifier: str):
    """Score every record. Safe to retry: it overwrites the same rows."""
    with connect(db_path()) as db:
        campaign = require_campaign(db, identifier)
        number = campaign["number"]
        rows = db.execute("SELECT record_id, features FROM records WHERE campaign = ?",
                          (number,)).fetchall()
        results = [process_record({"record_id": r["record_id"], **json.loads(r["features"])})
                   for r in rows]
        db.executemany(
            "UPDATE records SET priority_score = ?, segment = ?, reason_codes = ? "
            "WHERE campaign = ? AND record_id = ?",
            [(r["priority_score"], r["segment"], json.dumps(r["reason_codes"]),
              number, r["record_id"]) for r in results])
        db.execute("UPDATE campaigns SET status = 'processed' WHERE number = ?", (number,))
    return ProcessResponse(
        status="processed", campaign_id=identifier, records_processed=len(results),
        segment_counts=Counter(r["segment"] for r in results))


@app.get("/campaigns/{identifier}/summary", dependencies=protected)
def summary(identifier: str) -> dict:
    with connect(db_path()) as db:
        return campaign_summary(db, require_campaign(db, identifier))


@app.get("/campaigns/{identifier}/records", response_model=list[ScoredRecord],
         dependencies=protected)
def records(identifier: str, segment: str | None = None,
            limit: int = Query(20, ge=1, le=500)):
    with connect(db_path()) as db:
        number = require_campaign(db, identifier)["number"]
        rows = db.execute(
            "SELECT record_id, priority_score, segment, reason_codes FROM records "
            "WHERE campaign = ? AND priority_score IS NOT NULL "
            "AND (? IS NULL OR segment = ?) "
            "ORDER BY priority_score DESC, record_id LIMIT ?",
            (number, segment, segment, limit)).fetchall()
    return [{**dict(r), "reason_codes": json.loads(r["reason_codes"])} for r in rows]


@app.post("/workflow-runs", status_code=201, dependencies=protected)
def record_run(run: WorkflowRun) -> dict:
    """Log the outcome of an n8n execution, success or failure."""
    if run.status == "failed":
        logger.error("Workflow %s execution %s failed: %s",
                     run.workflow, run.execution_id, run.detail)
    with connect(db_path()) as db:
        db.execute(
            "INSERT OR REPLACE INTO workflow_runs "
            "(execution_id, workflow, campaign_id, status, detail) VALUES (?, ?, ?, ?, ?)",
            (run.execution_id, run.workflow, run.campaign_id, run.status, run.detail))
    return {"status": "recorded"}


def require_processed(db, identifier: str):
    campaign = find_processed_campaign(db, identifier)
    if campaign is None:
        raise HTTPException(404, f"No such campaign: {identifier}. Run workflow 01 first.")
    if campaign["status"] != "processed":
        raise HTTPException(409, "Campaign has not been processed yet")
    return campaign


def scored_rows(db, number: int, segment: str) -> list[tuple[int, list[str]]]:
    return [(r["priority_score"], json.loads(r["reason_codes"])) for r in db.execute(
        "SELECT priority_score, reason_codes FROM records WHERE campaign = ? AND segment = ?",
        (number, segment))]


@app.get("/campaigns/{identifier}/ai-requests", dependencies=protected)
def ai_requests(identifier: str) -> list[dict]:
    """One model request per segment that has no draft yet, so reruns cost nothing extra."""
    with connect(db_path()) as db:
        number = require_processed(db, identifier)["number"]
        done = {d["segment"] for d in list_drafts(db, number)}
        requests = []
        for segment in DRAFT_SEGMENTS:
            rows = scored_rows(db, number, segment)
            if rows and segment not in done:
                requests.append({
                    "campaign_id": campaign_id(number), "segment": segment,
                    "request": gemini_request(segment_context(segment, rows))})
    return requests


@app.post("/campaigns/{identifier}/drafts", status_code=201, dependencies=protected)
def save_draft(identifier: str, submission: DraftSubmission) -> dict:
    if submission.segment not in DRAFT_SEGMENTS:
        raise HTTPException(422, f"No drafts for segment {submission.segment!r}")
    try:
        draft = parse_gemini_response(submission.response)
    except InvalidOutput as error:
        logger.warning("Rejected model output for %s: %s", submission.segment, error)
        raise HTTPException(422, f"Invalid model output: {error}")
    with connect(db_path()) as db:
        number = require_processed(db, identifier)["number"]
        size = len(scored_rows(db, number, submission.segment))
        if not size:
            raise HTTPException(422, "The segment is empty")
        db.execute(
            "INSERT OR IGNORE INTO drafts (campaign, segment, segment_size, ai_summary, "
            "message_angle, draft_subject, draft_message, personalization_fields, cautions, model) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (number, submission.segment, size, draft.segment_summary,
             draft.recommended_message_angle, draft.draft_subject, draft.draft_message,
             json.dumps(draft.personalization_fields_used), json.dumps(draft.cautions),
             submission.response.get("modelVersion")))
    return {"status": "saved", "campaign_id": campaign_id(number),
            "segment": submission.segment, "approval_status": "pending"}


@app.get("/campaigns/{identifier}/drafts", dependencies=protected)
def drafts(identifier: str) -> list[dict]:
    with connect(db_path()) as db:
        return list_drafts(db, require_processed(db, identifier)["number"])


def report_dir() -> Path:
    return Path(os.getenv("REPORT_DIR", ROOT / "reports"))


@app.get("/review", response_class=HTMLResponse)
def review_page() -> str:
    """The page holds no data; it loads drafts through the protected endpoints."""
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/campaigns/{identifier}/review-status", dependencies=protected)
def review_status(identifier: str) -> dict:
    with connect(db_path()) as db:
        campaign = require_processed(db, identifier)
        summary = campaign_summary(db, campaign)
    return {"campaign_id": summary["campaign_id"], **summary["approval_counts"],
            "review_url": f"http://localhost:8000/review?campaign={summary['campaign_id']}"}


@app.patch("/drafts/{draft_id}/approval", dependencies=protected)
def review_draft(draft_id: int, request: ApprovalRequest) -> dict:
    """A decision is final. Repeating the same one is harmless; changing it is refused."""
    with connect(db_path()) as db:
        db.execute(
            "UPDATE drafts SET approval_status = ?, reviewed_at = CURRENT_TIMESTAMP "
            "WHERE id = ? AND approval_status = 'pending'", (request.decision, draft_id))
        row = db.execute("SELECT id, approval_status, reviewed_at FROM drafts WHERE id = ?",
                         (draft_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown draft")
    if row["approval_status"] != request.decision:
        raise HTTPException(409, f"Draft is already {row['approval_status']}")
    return dict(row)


@app.post("/campaigns/{identifier}/report", dependencies=protected)
def create_report(identifier: str) -> dict:
    with connect(db_path()) as db:
        campaign = require_processed(db, identifier)
        summary = campaign_summary(db, campaign)
        runs = campaign_runs(db, campaign)
    path = report_dir() / f"{summary['campaign_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    report = render_report(summary, runs)
    path.write_text(report, encoding="utf-8")
    return {"campaign_id": summary["campaign_id"], "saved_to": str(path),
            "failed_runs": sum(r["status"] == "failed" for r in runs),
            "drafts": summary["drafts_generated"], **summary["approval_counts"],
            "report": report}


@app.get("/campaigns", dependencies=protected)
def campaigns() -> list[str]:
    """Processed campaigns, newest first."""
    with connect(db_path()) as db:
        return [campaign_id(r["number"]) for r in db.execute(
            "SELECT number FROM campaigns WHERE status = 'processed' ORDER BY number DESC")]


@app.get("/campaigns/{identifier}/runs", dependencies=protected)
def runs(identifier: str) -> list[dict]:
    with connect(db_path()) as db:
        return campaign_runs(db, require_processed(db, identifier))
