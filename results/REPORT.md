# Results: AI maintenance intake agent

Run: 2026-11-28 20:06 UTC · Model: claude-haiku-5-5 · Mode: real

All 300 requests are fictional. Accuracy is measured against the answer key in `data/requests.csv`.

| Measure | Result |
| --- | --- |
| Requests processed | 300 |
| Trade sorted correctly | 100.0% |
| Urgency sorted correctly | 89.0% |
| Both correct | 89.0% |
| Emergencies caught | 68 of 68 (100.0%) |
| False emergency alarms | 12 |
| Flagged for staff review | 20 (6.7%) |
| Processing errors | 0 |
| Seconds per request (median / 95th percentile) | 2.15 / 3.97 |
| Slowest emergency flag | 4.8 s |
| AI cost per request | US$0.00034 |
| AI cost for 300 requests a month | US$0.1 |

## Urgency: answer key (rows) vs agent (columns)

| | emergency | urgent | routine |
| --- | --- | --- | --- |
| **emergency** | 68 | 0 | 0 |
| **urgent** | 12 | 85 | 6 |
| **routine** | 0 | 15 | 114 |
