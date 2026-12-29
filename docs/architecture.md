# Architecture

## Who does what

| Part | Responsibility |
|---|---|
| n8n | Triggers, calling services in order, branching, retries, error paths |
| FastAPI | Validation, scoring, prompt building, output checks, approvals, reports |
| SQLite | Campaigns, records, drafts, workflow runs |
| Gemini | Writes a summary and message draft for one segment |
| Person | Approves or rejects every draft |

Business rules live in Python, where they are covered by tests. n8n holds only orchestration.
The API key is stored in n8n credentials and is never seen by the Python service.

## One campaign

```mermaid
sequenceDiagram
    participant N as n8n
    participant A as API
    participant G as Gemini
    participant P as Reviewer
    N->>A: import CSV sample
    N->>A: score and segment
    N->>A: request one prompt per segment
    loop each segment without a draft
        N->>G: segment totals
        G-->>N: JSON draft
        N->>A: validate and save as pending
    end
    P->>A: approve or reject
    N->>A: create report
```

## Failure handling

| Case | What happens |
|---|---|
| Temporary API error | The node tries up to 3 times, then takes the error branch |
| Invalid model output | The API returns 422, nothing is saved, the failure is logged |
| Rerun after a failure | Only segments without a draft are generated |
| Import retried | A `run_key` returns the first campaign instead of creating another |
| Second, different decision | Refused with 409 |

## Data model

`campaigns` 1—n `records`, `rejected_rows`, `drafts`. `workflow_runs` logs each execution
outcome with its n8n execution ID.
