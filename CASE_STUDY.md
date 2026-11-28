# An AI agent that sorts every maintenance request

*A portfolio project built and tested on 300 fictional requests for a fictional property manager. No real business, tenant or result is shown. Two payback inputs are assumptions, marked below.*

**The problem.** Lakeview Rentals (fictional) manages 240 rental units across Toronto with a two-person office. About 300 maintenance requests arrive each month by email, web form and voicemail transcript. Each one is read, sorted by trade and urgency, logged, sent to a contractor and answered by hand. Tenants wait hours for a simple "we got your request", and a leak or no-heat call can sit in the inbox behind routine requests.

**What we built.** An AI intake agent that reads every request and, in about two seconds:

- **Sorts it** by trade (plumbing, electrical, heating, appliance, general) and urgency (emergency, urgent, routine).
- **Flags possible emergencies** so the on-call manager can be alerted at once.
- **Drafts a tenant reply** confirming the request and the next step.
- **Drafts a contractor note** with the unit, the problem and the urgency.
- **Flags unclear requests** for a person instead of guessing.

Nothing is sent until a member of staff approves it.

**The design choice we're proudest of.** Emergencies are over-flagged on purpose. When the agent is unsure between emergency and urgent, it picks emergency: a false alarm costs a text message, a missed leak costs far more. In testing it missed no emergencies, at the price of 12 false alarms.

**Results on the test data** (300 fictional requests, run 28 November 2026 on Claude Haiku 5.5).

| Measure | Result |
|---|---|
| Trade sorted correctly | 100% (300 of 300) |
| Urgency sorted correctly | 89% (267 of 300); every error was one level off |
| Emergencies caught | 68 of 68, none missed |
| False emergency alarms | 12, all urgent requests escalated to emergency |
| Flagged for staff review | 20 (6.7%) |
| Processing errors | 0 |
| Agent time per request | 2.2 seconds median, 4.0 seconds at the 95th percentile |
| Slowest emergency flag | 4.8 seconds |
| Staff review time per draft | 20 seconds allowed (a timed review of 30 drafts took 18.6 seconds each) |
| AI cost | US$0.10 for all 300 requests |

Full results: [results/REPORT.md](results/REPORT.md). Every prediction, with the answer key: [results/predictions.csv](results/predictions.csv).

**What it would cost a client.** Prices in Canadian dollars, before tax.

| Item | Price |
|---|---|
| Process audit | $500 |
| AI intake agent build | $2,800 fixed |
| Care plan | $250 / month |
| AI usage, paid by the client at cost | about US$0.10 / month at 300 requests |

**Payback.** Review time is set at 20 seconds, rounded up from 18.6. The 6-minute manual handling time and $35 / hour staff cost are assumptions until a client's audit measures them.

- Before: 300 requests × 6 minutes = 30 hours a month (assumption)
- After: 300 drafts × 20 seconds = 1.67 hours a month
- Time saved: 28.33 hours × $35 / hour = $991.67 a month
- Less care plan and AI usage: $991.67 − $250 − $0.14 = $741.53 a month net
- Up-front cost $3,300 ÷ $741.53 = about 4.5 months to pay back

**Limitations we documented.** The requests are fictional and built from 40 scenarios, so a real inbox will be messier. Accuracy is measured against an answer key we wrote; some requests could reasonably sit in two categories. The review time comes from one reviewer. Emergency speed is the time to flag a request, not to deliver a text message. US$0.10 is converted at about 1.40 Canadian dollars per US dollar.

**Tools.** Python, Claude Haiku 5.5 through the Anthropic API, and GitHub Actions to run the tests. A client build adds connections to their inbox, web form, work order tracker and SMS alerts.

**Links.** Code and test data: this repository. Timed review page: [review/](https://halesworth-charles-maxwell.github.io/AI-Maintenance-Agent/review/).

## Contact

Want this for your own business? Charles Maxwell, AI Agent Automation, Toronto, Ontario
[charlesmaxwell87@gmail.com](mailto:charlesmaxwell87@gmail.com) | [charlesmaxwell.ca](https://charlesmaxwell.ca) | [LinkedIn](https://www.linkedin.com/in/charles-maxwell-93a467232/)
