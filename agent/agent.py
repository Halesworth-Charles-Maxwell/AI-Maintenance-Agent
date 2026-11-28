"""AI intake agent for maintenance requests.

For each request the agent returns:
    trade, urgency, needs_review, summary, tenant_reply, contractor_note

Nothing is sent anywhere: replies and contractor notes are drafts for staff
to approve. A possible emergency is marked so the on-call manager can be
alerted at once.
"""

import os
import time

MODEL = os.environ.get("AGENT_MODEL", "claude-haiku-5-5")

TRADES = ["plumbing", "electrical", "heating", "appliance", "general"]
URGENCIES = ["emergency", "urgent", "routine"]

SYSTEM_PROMPT = """You are the maintenance intake assistant for Lakeview Rentals, a fictional
property manager in Toronto. You read one tenant maintenance request at a time and
record it by calling the record_triage tool exactly once. Never reply in plain text.

Trades:
- plumbing: water supply, drains, toilets, taps, leaks from pipes or fixtures, hot water
- electrical: outlets, switches, breakers, wiring, light fixtures and bulbs
- heating: furnace, radiators, thermostat, gas smells near heating equipment, no heat
- appliance: fridge, stove, oven, dishwasher, washer, dryer, freezer
- general: doors, locks, windows, walls, floors, closets, blinds, pests, smoke alarms

Urgency:
- emergency: risk to safety or serious property damage now (active flooding, burning
  smell or sparks, gas smell, no heat in cold weather, unit cannot be secured,
  alarms sounding). When in doubt between emergency and urgent, choose emergency:
  a false alarm costs a text message, a missed emergency costs far more.
- urgent: needs attention within 24-48 hours (no hot water, only toilet blocked,
  fridge not cooling, breaker tripping, window will not close in winter, pests)
- routine: can wait for a scheduled visit (drips, flickers, cosmetic issues, minor repairs)

Set needs_review to true when the request is unclear, covers several unrelated
problems, or you are not confident about the trade or urgency.

tenant_reply: 2-3 short, friendly sentences confirming the request was received and
the next step. Do not promise a specific arrival time. For emergencies, tell the
tenant the on-call manager has been alerted and give one safety step if relevant.

contractor_note: 1-2 sentences for the contractor with unit number, the problem and
urgency. No tenant contact details."""

TRIAGE_TOOL = {
    "name": "record_triage",
    "description": "Record the triage result for one maintenance request.",
    "input_schema": {
        "type": "object",
        "properties": {
            "trade": {"type": "string", "enum": TRADES},
            "urgency": {"type": "string", "enum": URGENCIES},
            "needs_review": {"type": "boolean"},
            "summary": {"type": "string", "description": "One line, under 15 words."},
            "tenant_reply": {"type": "string"},
            "contractor_note": {"type": "string"},
        },
        "required": ["trade", "urgency", "needs_review", "summary", "tenant_reply", "contractor_note"],
    },
}


def format_request(req):
    return (
        f"Request ID: {req['request_id']}\n"
        f"Channel: {req['channel']}\n"
        f"Received: {req['received_at']}\n"
        f"Unit: {req['unit']}\n"
        f"Message:\n{req['message']}"
    )


def triage(client, req, max_retries=3):
    """Triage one request with Claude. Returns (result_dict, stats_dict)."""
    last_error = None
    for attempt in range(1, max_retries + 1):
        started = time.perf_counter()
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=[TRIAGE_TOOL],
                tool_choice={"type": "auto"},
                messages=[{"role": "user", "content": format_request(req)}],
            )
        except Exception as exc:  # network or rate-limit errors: back off and retry
            last_error = repr(exc)
            time.sleep(2 * attempt)
            continue
        seconds = time.perf_counter() - started
        stats = {
            "seconds": seconds,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "attempts": attempt,
            "error": "",
        }
        for block in response.content:
            if block.type == "tool_use" and block.name == "record_triage":
                return dict(block.input), stats
        last_error = "model did not call record_triage"
        stats["error"] = last_error
        # Treat a missing tool call as a request that needs a person.
        return _review_fallback(req), stats
    return _review_fallback(req), {
        "seconds": 0.0, "input_tokens": 0, "output_tokens": 0,
        "attempts": max_retries, "error": last_error or "unknown error",
    }


def _review_fallback(req):
    return {
        "trade": "general",
        "urgency": "urgent",
        "needs_review": True,
        "summary": "Agent could not process this request; staff to review.",
        "tenant_reply": "Thanks, we have received your request and a member of our team will follow up shortly.",
        "contractor_note": f"Unit {req['unit']}: request needs staff review before dispatch.",
    }


def mock_triage(req):
    """Keyword stand-in used only to test the pipeline offline. Never used for results."""
    text = req["message"].lower()
    trade = "general"
    for word, t in [("toilet", "plumbing"), ("tap", "plumbing"), ("pipe", "plumbing"), ("drain", "plumbing"),
                    ("hot water", "plumbing"), ("outlet", "electrical"), ("breaker", "electrical"),
                    ("switch", "electrical"), ("light", "electrical"), ("furnace", "heating"),
                    ("radiator", "heating"), ("heat", "heating"), ("thermostat", "heating"),
                    ("fridge", "appliance"), ("stove", "appliance"), ("washer", "appliance"),
                    ("dryer", "appliance"), ("freezer", "appliance")]:
        if word in text:
            trade = t
            break
    urgency = "routine"
    if any(w in text for w in ["pouring", "burst", "overflowing", "burning", "sparks", "gas", "freezing", "won't close. we can't"]):
        urgency = "emergency"
    elif any(w in text for w in ["no hot water", "won't flush", "blocked", "stopped", "trips", "cutting out", "leaking", "mice", "won't close", "barely"]):
        urgency = "urgent"
    return {
        "trade": trade, "urgency": urgency, "needs_review": False,
        "summary": "Mock result", "tenant_reply": "Mock reply.", "contractor_note": "Mock note.",
    }, {"seconds": 0.0, "input_tokens": 0, "output_tokens": 0, "attempts": 1, "error": ""}
