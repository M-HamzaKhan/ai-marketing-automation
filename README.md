# AI Marketing Campaign Automation & Lead Qualification

An end-to-end workflow that imports public campaign data, ranks records for follow-up, drafts
campaign messages with an LLM, holds them for human approval and reports the results. Built
with n8n, Python, FastAPI, SQLite and the Gemini API.

**This is a portfolio simulation on historical public data. No one is contacted.**

![Overview](docs/screenshots/overview.png)

![Review](docs/screenshots/review.png)

## What it does

1. Imports and validates the UCI Bank Marketing CSV, rejecting bad rows with a reason.
2. Scores each record with documented rules and assigns a segment with reason codes.
3. Sends only segment totals to Gemini and checks the structured reply before saving it.
4. Holds every draft as `pending` until a person approves or rejects it.
5. Writes a campaign report and logs each workflow run, including failures.

## Architecture

```mermaid
flowchart LR
    CSV[(UCI CSV)] --> API
    subgraph n8n
      W1[01 Import and process]
      W2[02 AI drafts]
      W3[03 Approval notice]
      W4[04 Report]
    end
    W1 --> API[FastAPI: validate, score, check]
    W2 --> API
    W2 --> LLM[Gemini API]
    W3 --> API
    W4 --> API
    API --> DB[(SQLite)]
    Reviewer((Reviewer)) --> Page[Campaign Desk] --> API
    API --> Report[reports/*.md]
```

More detail: [docs/architecture.md](docs/architecture.md).

## Workflows

**01 - Import and scoring**

![Workflow 01](docs/screenshots/01-import.png)

**02 - AI drafts**

![Workflow 02](docs/screenshots/02-ai-drafts.png)

**03 - Approval notice**

![Workflow 03](docs/screenshots/03-approval.png)

**04 - Report**

![Workflow 04](docs/screenshots/04-report.png)

**Error handling:** invalid input is logged and stops the run.

![Error handling](docs/screenshots/error-handling.png)

## Setup (Windows)

Needs Python 3.11+, Node 24 and a Gemini API key.

1. Download the dataset as described in [data/README.md](data/README.md).
2. Install:

       python -m venv .venv
       .venv\Scripts\python -m pip install -r requirements.txt
       npm install -g n8n@2.50.20

3. Import the workflows:

       n8n import:workflow --separate --input=workflows

4. Run `start.cmd`, open http://localhost:5678 and create the local owner account.
5. In workflow 02, open **Generate Draft** and create a **Header Auth** credential named
   `Gemini API key` (header name `x-goog-api-key`, value: your key).

On macOS or Linux, use `.venv/bin/python` and start the two services yourself:
`python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000` and `n8n start`.

## Use

| Step | Action |
|---|---|
| 1 | Run **01 - Import and process campaign data** (`sample_size` 500 by default) |
| 2 | Run **02 - AI content generation** |
| 3 | Run **03 - Human approval and notification** |
| 4 | Decide each draft in Campaign Desk: http://localhost:8000/review |
| 5 | Run **04 - Monitoring and reporting**; the report is saved in `reports/` |

API documentation: http://127.0.0.1:8000/docs

## Scoring

Every record starts at 40. The score is a ranking aid, **not a probability**.

| Condition | Points |
|---|---|
| Subscribed in an earlier campaign | +35 |
| Contacted before, without success | +8 |
| No housing loan | +10 |
| No personal loan | +5 |
| Balance of 1,500 or more | +10 |
| Negative balance | -10 |
| Credit in default | -15 |

Segments: `review_first` (70+), `review_next` (55-69), `standard` (40-54), `low_priority` (below 40).

On a stratified 25% test split the rules reach ROC-AUC 0.703, against 0.712 for logistic
regression on the same inputs. Full results: [docs/evaluation.md](docs/evaluation.md).

## Responsible use

- `duration` and `y` are never inputs. `campaign`, `day`, `month` and `contact` are also
  excluded because they describe the contact being predicted.
- Age, job, marital status and education are not used, to avoid sensitive targeting.
- No record IDs or individual rows are sent to the model, only segment totals.
- `low_priority` gets no draft: it holds the overdrawn and in-default records.
- Replies containing numbers, guarantees, links, claims of approval or financial details are
  refused. These are pattern checks and do not replace human review.

## Limitations

- Historical data from one Portuguese bank. It is not a decision system.
- The rule weights were set by hand after exploring the whole dataset, so their test results
  are somewhat optimistic.
- The data is ordered by date and the success rate rises sharply over time.
- One draft per segment, not per person.
- Notifications are log entries; no email is sent.
- n8n's own retries (up to 3 per call) are not counted in the report.
- Built for one user on one machine. The services listen on localhost only.
- n8n 2.x installed with npm is deprecated and receives security fixes only.

## Tests

    .venv\Scripts\python -m pytest

See [docs/sample_outputs.md](docs/sample_outputs.md) for results and example output.

## Dataset attribution

Moro, S., Rita, P., & Cortez, P. (2014). *Bank Marketing* [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C5K306. Licensed under Creative Commons Attribution 4.0
International (CC BY 4.0). Source: https://archive.ics.uci.edu/dataset/222/bankmarketing
