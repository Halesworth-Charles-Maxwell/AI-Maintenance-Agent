# AI Maintenance Intake Agent (sample project)

An AI agent that reads tenant maintenance requests, sorts them by trade and urgency,
flags possible emergencies, and drafts a tenant reply and a contractor note for staff
to approve. Built for a fictional Toronto property manager, Lakeview Rentals.

*Portfolio project. Every tenant, unit and message is invented. No real business data is used.*

## What's in this repository

| Path | What it is |
| --- | --- |
| `data/generate_requests.py` | Generates 300 fictional requests with an answer key (fixed seed, so the same file every time) |
| `data/requests.csv` | The 300 test requests: 40 scenarios across 5 trades and 3 urgency levels, varied by channel, room and wording |
| `agent/agent.py` | The agent: one call to Claude Haiku 5.5 per request, returning structured results |
| `run_eval.py` | Runs the agent on every request and measures accuracy, speed and cost |
| `results/` | Measured results: `REPORT.md`, `metrics.json`, `predictions.csv` |
| `review/index.html` | A timed review page: a person approves 30 drafts and the page measures review time |
| `.github/workflows/run-demo.yml` | Runs everything on GitHub Actions |

## How it stays safe

- **Staff stay in charge.** The agent drafts; nothing is sent to a tenant or contractor without approval.
- **Emergencies are over-flagged on purpose.** When unsure between emergency and urgent, the agent picks emergency.
- **Unclear requests are flagged** for a person instead of guessed.
- **If the AI call fails**, the request is flagged for review rather than dropped.

## Run it yourself

1. Add an Anthropic API key as a repository secret named `ANTHROPIC_API_KEY`
   (Settings → Secrets and variables → Actions → New repository secret).
2. Go to Actions → "Run AI intake agent on test requests" → Run workflow.
3. Results are committed to `results/` when the run finishes.

Locally: `pip install -r requirements.txt`, set `ANTHROPIC_API_KEY`, then `python run_eval.py`.
`python run_eval.py --mock` tests the pipeline offline with a keyword stand-in (not real results).

## Limitations

- The test set is fictional and built from 40 scenarios, so it is cleaner than a real inbox.
- Accuracy is measured against an answer key written by the author; some requests could reasonably sit in two categories.
- Emergency alerts are measured as the time to flag a request, not the time to deliver an SMS.

## Contact

Charles Maxwell, AI Agent Automation, Toronto, Ontario ·
[charlesmaxwell87@gmail.com](mailto:charlesmaxwell87@gmail.com) · [charlesmaxwell.ca](https://charlesmaxwell.ca)
