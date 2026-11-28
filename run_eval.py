"""Run the intake agent on all 300 fictional requests and measure the results.

Usage:
    python run_eval.py            # real run with Claude (needs ANTHROPIC_API_KEY)
    python run_eval.py --mock     # offline pipeline test with a keyword stand-in

Writes:
    results/predictions.csv   one row per request: answer key, agent output, timing, tokens
    results/metrics.json      every measured number
    results/REPORT.md         plain-English summary
    review/index.html         timed review page with 30 drafts for staff approval
"""

import argparse
import csv
import html
import json
import random
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "agent"))
import agent  # noqa: E402

# Claude Haiku 5.5 list prices, USD per million tokens, prompts up to 100K tokens.
# Source: https://platform.claude.com/docs/en/about-claude/pricing
PRICE_IN_PER_MTOK = 0.10
PRICE_OUT_PER_MTOK = 0.50
REQUESTS_PER_MONTH = 300
REVIEW_SAMPLE = 30
WORKERS = 5


def load_requests():
    with (ROOT / "data" / "requests.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def percentile(values, pct):
    values = sorted(values)
    if not values:
        return 0.0
    k = (len(values) - 1) * pct / 100
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def run(requests, mock):
    if mock:
        triage = lambda req: agent.mock_triage(req)  # noqa: E731
    else:
        import anthropic
        client = anthropic.Anthropic()
        triage = lambda req: agent.triage(client, req)  # noqa: E731

    def work(req):
        result, stats = triage(req)
        return {**req, **{f"agent_{k}": v for k, v in result.items()}, **stats}

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        rows = list(pool.map(work, requests))
    return rows, time.perf_counter() - started


def compute_metrics(rows, wall_seconds, mock):
    n = len(rows)
    trade_ok = sum(r["agent_trade"] == r["true_trade"] for r in rows)
    urg_ok = sum(r["agent_urgency"] == r["true_urgency"] for r in rows)
    both_ok = sum(r["agent_trade"] == r["true_trade"] and r["agent_urgency"] == r["true_urgency"] for r in rows)
    true_em = [r for r in rows if r["true_urgency"] == "emergency"]
    pred_em = [r for r in rows if r["agent_urgency"] == "emergency"]
    caught = [r for r in true_em if r["agent_urgency"] == "emergency"]
    false_alarms = [r for r in pred_em if r["true_urgency"] != "emergency"]
    flagged = [r for r in rows if str(r["agent_needs_review"]).lower() == "true"]
    errors = [r for r in rows if r["error"]]

    timed = [r["seconds"] for r in rows if r["seconds"] > 0]
    tok_in = sum(r["input_tokens"] for r in rows)
    tok_out = sum(r["output_tokens"] for r in rows)
    cost = tok_in / 1e6 * PRICE_IN_PER_MTOK + tok_out / 1e6 * PRICE_OUT_PER_MTOK

    urgency_matrix = {t: {p: 0 for p in agent.URGENCIES} for t in agent.URGENCIES}
    for r in rows:
        urgency_matrix[r["true_urgency"]][r["agent_urgency"]] += 1

    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0  # noqa: E731
    return {
        "mode": "mock (pipeline test only, NOT real results)" if mock else "real",
        "model": "keyword mock" if mock else agent.MODEL,
        "run_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "requests": n,
        "trade_accuracy_pct": pct(trade_ok, n),
        "urgency_accuracy_pct": pct(urg_ok, n),
        "both_correct_pct": pct(both_ok, n),
        "emergencies_in_test_set": len(true_em),
        "emergencies_caught": len(caught),
        "emergency_recall_pct": pct(len(caught), len(true_em)),
        "emergencies_missed": len(true_em) - len(caught),
        "missed_emergency_ids": [r["request_id"] for r in true_em if r not in caught],
        "false_emergency_alarms": len(false_alarms),
        "flagged_for_review": len(flagged),
        "flagged_for_review_pct": pct(len(flagged), n),
        "processing_errors": len(errors),
        "seconds_per_request_median": round(statistics.median(timed), 2) if timed else 0,
        "seconds_per_request_p95": round(percentile(timed, 95), 2),
        "seconds_until_emergency_flag_max": round(max((r["seconds"] for r in caught), default=0), 2),
        "total_run_seconds": round(wall_seconds, 1),
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "cost_usd_total": round(cost, 4),
        "cost_usd_per_request": round(cost / n, 5) if n else 0,
        "cost_usd_per_month_at_300": round(cost / n * REQUESTS_PER_MONTH, 2) if n else 0,
        "urgency_matrix_true_by_predicted": urgency_matrix,
    }


def write_predictions(rows):
    out = ROOT / "results" / "predictions.csv"
    out.parent.mkdir(exist_ok=True)
    fields = ["request_id", "channel", "received_at", "unit", "message", "true_trade", "true_urgency",
              "agent_trade", "agent_urgency", "agent_needs_review", "agent_summary", "agent_tenant_reply",
              "agent_contractor_note", "seconds", "input_tokens", "output_tokens", "attempts", "error"]
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "seconds": round(r["seconds"], 3)})


def write_report(m):
    lines = [
        "# Results: AI maintenance intake agent",
        "",
        f"Run: {m['run_at_utc']} UTC · Model: {m['model']} · Mode: {m['mode']}",
        "",
        "All 300 requests are fictional. Accuracy is measured against the answer key in `data/requests.csv`.",
        "",
        "| Measure | Result |",
        "| --- | --- |",
        f"| Requests processed | {m['requests']} |",
        f"| Trade sorted correctly | {m['trade_accuracy_pct']}% |",
        f"| Urgency sorted correctly | {m['urgency_accuracy_pct']}% |",
        f"| Both correct | {m['both_correct_pct']}% |",
        f"| Emergencies caught | {m['emergencies_caught']} of {m['emergencies_in_test_set']} ({m['emergency_recall_pct']}%) |",
        f"| False emergency alarms | {m['false_emergency_alarms']} |",
        f"| Flagged for staff review | {m['flagged_for_review']} ({m['flagged_for_review_pct']}%) |",
        f"| Processing errors | {m['processing_errors']} |",
        f"| Seconds per request (median / 95th percentile) | {m['seconds_per_request_median']} / {m['seconds_per_request_p95']} |",
        f"| Slowest emergency flag | {m['seconds_until_emergency_flag_max']} s |",
        f"| AI cost per request | US${m['cost_usd_per_request']} |",
        f"| AI cost for 300 requests a month | US${m['cost_usd_per_month_at_300']} |",
        "",
        "## Urgency: answer key (rows) vs agent (columns)",
        "",
        "| | " + " | ".join(agent.URGENCIES) + " |",
        "| --- | " + " | ".join("---" for _ in agent.URGENCIES) + " |",
    ]
    for t, row in m["urgency_matrix_true_by_predicted"].items():
        lines.append(f"| **{t}** | " + " | ".join(str(row[p]) for p in agent.URGENCIES) + " |")
    if m["missed_emergency_ids"]:
        lines += ["", "Missed emergencies: " + ", ".join(m["missed_emergency_ids"])]
    (ROOT / "results" / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_review_page(rows):
    """Pick 30 drafts (fixed seed, at least 5 emergencies) and build a timed review page."""
    rng = random.Random(30)
    em = [r for r in rows if r["agent_urgency"] == "emergency"]
    rest = [r for r in rows if r["agent_urgency"] != "emergency"]
    pick = rng.sample(em, min(5, len(em)))
    pick += rng.sample(rest, REVIEW_SAMPLE - len(pick))
    rng.shuffle(pick)
    items = [{
        "id": r["request_id"], "message": r["message"], "trade": r["agent_trade"],
        "urgency": r["agent_urgency"], "review": str(r["agent_needs_review"]).lower() == "true",
        "reply": r["agent_tenant_reply"], "note": r["agent_contractor_note"],
    } for r in pick]
    data = json.dumps(items).replace("</", "<\\/")
    page = REVIEW_TEMPLATE.replace("__DATA__", data)
    out = ROOT / "review" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")


REVIEW_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Timed staff review: 30 AI drafts</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#F6F7F3;color:#15201B}
main{max-width:760px;margin:0 auto;padding:24px}
.card{background:#fff;border:1px solid #D9DED7;border-radius:12px;padding:20px;margin:16px 0}
.label{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#4F5B54;margin:14px 0 4px}
.tag{display:inline-block;padding:2px 10px;border-radius:999px;background:#E6EFEA;margin-right:6px;font-size:14px}
.tag.emergency{background:#FBE3E1;color:#8A1C12;font-weight:600}
button{font:600 16px system-ui;padding:12px 20px;border-radius:10px;border:0;cursor:pointer;margin:8px 8px 0 0}
.ok{background:#1F6F54;color:#fff}.edit{background:#fff;border:1px solid #1F6F54;color:#1F6F54}
.muted{color:#4F5B54;font-size:14px}textarea{width:100%;height:120px;font:13px monospace}
</style></head><body><main>
<h1>Timed staff review</h1>
<div id="intro" class="card"><p>Review 30 drafts the AI agent prepared, as a property manager would.
For each one, read the request and the drafts, then choose <b>Approve</b> or <b>Needs a change</b>.
The page times how long each decision takes. Nothing is sent anywhere.</p>
<button class="ok" onclick="start()">Start the timed review</button></div>
<div id="item" class="card" hidden></div>
<div id="done" class="card" hidden></div>
</main><script>
const items = __DATA__;
let i = 0, shownAt = 0; const log = [];
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function start(){document.getElementById('intro').hidden=true;show();}
function show(){
  const it = items[i], el = document.getElementById('item'); el.hidden = false;
  el.innerHTML = `<p class="muted">Draft ${i+1} of ${items.length} · ${esc(it.id)}</p>
  <div class="label">Tenant request</div><div>${esc(it.message)}</div>
  <div class="label">Agent sorted it as</div><div><span class="tag">${esc(it.trade)}</span><span class="tag ${it.urgency}">${esc(it.urgency)}</span>${it.review?'<span class="tag">flagged for review</span>':''}</div>
  <div class="label">Draft reply to tenant</div><div>${esc(it.reply)}</div>
  <div class="label">Draft note to contractor</div><div>${esc(it.note)}</div>
  <button class="ok" onclick="decide(true)">Approve</button><button class="edit" onclick="decide(false)">Needs a change</button>`;
  shownAt = performance.now();
}
function decide(ok){
  log.push({id: items[i].id, seconds: (performance.now()-shownAt)/1000, approved: ok});
  i++; if (i < items.length) show(); else finish();
}
function finish(){
  document.getElementById('item').hidden = true;
  const s = log.map(x=>x.seconds).sort((a,b)=>a-b), n = s.length;
  const med = n%2 ? s[(n-1)/2] : (s[n/2-1]+s[n/2])/2, mean = s.reduce((a,b)=>a+b,0)/n;
  const appr = log.filter(x=>x.approved).length;
  const summary = {drafts_reviewed:n, median_seconds:+med.toFixed(1), mean_seconds:+mean.toFixed(1), approved_as_is:appr, needed_change:n-appr, log};
  const el = document.getElementById('done'); el.hidden = false;
  el.innerHTML = `<h2>Done</h2><p><b>${med.toFixed(1)} seconds</b> median per draft (mean ${mean.toFixed(1)} s).
  <b>${appr} of ${n}</b> approved as is, ${n-appr} needed a change.</p>
  <p class="muted">Copy the text below and paste it back into the chat with Claude.</p>
  <textarea readonly>${esc(JSON.stringify(summary))}</textarea>`;
}
</script></body></html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mock", action="store_true", help="offline pipeline test, not real results")
    args = parser.parse_args()
    requests = load_requests()
    rows, wall = run(requests, args.mock)
    metrics = compute_metrics(rows, wall, args.mock)
    write_predictions(rows)
    (ROOT / "results" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    write_report(metrics)
    write_review_page(rows)
    print(json.dumps({k: v for k, v in metrics.items() if k != "urgency_matrix_true_by_predicted"}, indent=2))


if __name__ == "__main__":
    main()
