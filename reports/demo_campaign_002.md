# Campaign report: demo_campaign_002

Portfolio simulation on historical public data. No one was contacted.

## Records

| Measure | Count |
|---|---|
| Loaded | 500 |
| Valid | 500 |
| Rejected | 0 |

## Segments

| Segment | Records |
|---|---|
| review_first | 24 |
| review_next | 204 |
| standard | 243 |
| low_priority | 29 |

## Score distribution

| Priority score | Records |
|---|---|
| 20 | 3 |
| 25 | 3 |
| 30 | 6 |
| 35 | 16 |
| 38 | 1 |
| 40 | 30 |
| 43 | 3 |
| 45 | 134 |
| 48 | 6 |
| 50 | 36 |
| 53 | 34 |
| 55 | 142 |
| 58 | 3 |
| 60 | 10 |
| 63 | 16 |
| 65 | 32 |
| 68 | 1 |
| 73 | 5 |
| 80 | 4 |
| 90 | 8 |
| 100 | 7 |

## Model metrics

This run used the rule-based score, not a trained model. An offline comparison with logistic regression is in docs/evaluation.md.

## Drafts

| Status | Drafts |
|---|---|
| Generated | 3 |
| pending | 0 |
| approved | 2 |
| rejected | 1 |

## Errors and retries

Failed runs logged: 1. n8n also retries each API call up to 3 times inside a run; those attempts are not counted here.

| Time (UTC) | Workflow | Execution | Error |
|---|---|---|---|
| 2026-12-29 09:02:46 | 01_import_process | 5 | {"message":"422 - \"{\\\"detail\\\":[{\\\"type\\\":\\\"greater_than_equal\\\",\\\"loc\\\":[\\\"body\\\",\\\"sample_size\\\"],\\\"msg\\\":\\\"Input should be gre |
