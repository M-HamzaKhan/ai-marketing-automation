# Demo script (about 2.5 minutes)

**Before recording:** run `start.cmd`. Run workflows 01 and 02 once so there are pending
drafts, then clear the green ticks by reloading the page. Close other tabs and hide the taskbar.

| Time | Show | Say |
|---|---|---|
| 0:00 | README diagram | "This automates a marketing campaign process on a public bank dataset. No one is contacted." |
| 0:20 | Workflow 01, click Execute | "n8n calls my Python service. It validates 500 records, scores them and puts them into four segments." |
| 0:45 | Get Summary output | "Rules are simple and documented. I left out call duration because it is only known after the call." |
| 1:05 | Workflow 02, click Execute | "Gemini writes one draft per segment. It only receives group totals. Unsafe replies are refused." |
| 1:30 | Campaign Desk | "Nothing is ready until a person approves it." Approve one, reject one. |
| 1:55 | Workflow 04, then the report | "The report counts records, drafts, decisions and errors." |
| 2:15 | Workflow 01 with sample_size 0 | "Bad input takes the error branch and is logged." Then set it back to 500. |
| 2:30 | README limitations | "It is a demonstration on historical data, not a banking system." |
