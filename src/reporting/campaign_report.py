"""Campaign metrics."""
import json
import sqlite3

from src.storage.database import campaign_id


def campaign_summary(db: sqlite3.Connection, campaign: sqlite3.Row) -> dict:
    number = campaign["number"]
    segments = dict(db.execute(
        "SELECT segment, COUNT(*) FROM records WHERE campaign = ? AND segment IS NOT NULL "
        "GROUP BY segment", (number,)).fetchall())
    distribution = {f"{score}": count for score, count in db.execute(
        "SELECT priority_score, COUNT(*) FROM records WHERE campaign = ? "
        "AND priority_score IS NOT NULL GROUP BY priority_score ORDER BY priority_score",
        (number,))}
    approvals = dict(db.execute(
        "SELECT approval_status, COUNT(*) FROM drafts WHERE campaign = ? "
        "GROUP BY approval_status", (number,)).fetchall())
    return {
        "drafts_generated": sum(approvals.values()),
        "approval_counts": {s: approvals.get(s, 0) for s in ("pending", "approved", "rejected")},
        "campaign_id": campaign_id(number),
        "status": campaign["status"],
        "records_received": campaign["received"],
        "records_valid": campaign["valid"],
        "records_rejected": campaign["rejected"],
        "unknown_values": json.loads(campaign["unknown_values"]),
        "segment_counts": segments,
        "score_distribution": distribution,
    }


def campaign_runs(db: sqlite3.Connection, campaign: sqlite3.Row) -> list[dict]:
    """Logged runs for this campaign. Runs without a campaign_id (workflow 02, or an import
    that failed) are assigned by time: from this campaign's creation to the next one's."""
    number = campaign["number"]
    following = db.execute("SELECT MIN(created_at) FROM campaigns WHERE number > ?",
                           (number,)).fetchone()[0]
    rows = db.execute(
        "SELECT * FROM workflow_runs WHERE campaign_id = ? OR (campaign_id IS NULL "
        "AND created_at >= ? AND (? IS NULL OR created_at < ?)) ORDER BY id",
        (campaign_id(number), campaign["created_at"], following, following))
    return [dict(r) for r in rows]


def _table(header: tuple[str, str], rows) -> list[str]:
    return [f"| {header[0]} | {header[1]} |", "|---|---|",
            *[f"| {name} | {value} |" for name, value in rows], ""]


def render_report(summary: dict, runs: list[dict]) -> str:
    failures = [r for r in runs if r["status"] == "failed"]
    order = ["review_first", "review_next", "standard", "low_priority"]
    lines = [f"# Campaign report: {summary['campaign_id']}", "",
             "Portfolio simulation on historical public data. No one was contacted.", "",
             "## Records", "",
             *_table(("Measure", "Count"), [
                 ("Loaded", summary["records_received"]), ("Valid", summary["records_valid"]),
                 ("Rejected", summary["records_rejected"])]),
             "## Segments", "",
             *_table(("Segment", "Records"),
                     [(s, summary["segment_counts"].get(s, 0)) for s in order]),
             "## Score distribution", "",
             *_table(("Priority score", "Records"), summary["score_distribution"].items()),
             "## Model metrics", "",
             "This run used the rule-based score, not a trained model. An offline comparison "
             "with logistic regression is in docs/evaluation.md.", "",
             "## Drafts", "",
             *_table(("Status", "Drafts"), [("Generated", summary["drafts_generated"]),
                                           *summary["approval_counts"].items()]),
             "## Errors and retries", "",
             f"Failed runs logged: {len(failures)}. n8n also retries each API call up to 3 "
             "times inside a run; those attempts are not counted here.", ""]
    if failures:
        lines += ["| Time (UTC) | Workflow | Execution | Error |", "|---|---|---|---|"]
        for run in failures:
            detail = " ".join((run["detail"] or "").split())[:160].replace("|", "/")
            lines.append(f"| {run['created_at']} | {run['workflow']} | {run['execution_id']} "
                         f"| {detail} |")
        lines.append("")
    return "\n".join(lines)
