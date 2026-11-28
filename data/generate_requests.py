"""Generate 300 fictional maintenance requests with an answer key.

Every tenant, unit and message is invented. The random seed is fixed, so the
same file is produced on every run.

Output: data/requests.csv with columns
    request_id, channel, received_at, unit, tenant, message, true_trade, true_urgency
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261128
N_REQUESTS = 300

TRADES = ["plumbing", "electrical", "heating", "appliance", "general"]
URGENCIES = ["emergency", "urgent", "routine"]

# (trade, urgency, message template). {room} and {detail} are filled in below.
# Emergencies: risk to safety or major property damage.
# Urgent: needs attention within 24-48 hours.
# Routine: can wait for a scheduled visit.
TEMPLATES = [
    # Plumbing
    ("plumbing", "emergency", "Water is pouring through the ceiling in the {room}. It's getting worse fast and I can't find the shut-off."),
    ("plumbing", "emergency", "A pipe burst under the {room} sink and there's about an inch of water on the floor."),
    ("plumbing", "emergency", "The toilet is overflowing and won't stop, water is going under the door into the hallway."),
    ("plumbing", "urgent", "The only toilet in the unit won't flush at all. We've tried plunging it."),
    ("plumbing", "urgent", "No hot water since this morning. Cold water works fine."),
    ("plumbing", "urgent", "The {room} drain is completely blocked and the water won't go down."),
    ("plumbing", "routine", "The {room} tap drips constantly. Not urgent but it's been a few weeks."),
    ("plumbing", "routine", "Low water pressure in the shower, it's been like this for a while."),
    ("plumbing", "routine", "The caulking around the tub is peeling and going black."),
    # Electrical
    ("electrical", "emergency", "There's a burning smell coming from the outlet in the {room} and it's warm to the touch."),
    ("electrical", "emergency", "Sparks came out of the {room} light switch when I turned it on. I've left it off."),
    ("electrical", "urgent", "Half the outlets in the unit stopped working. I reset the breaker but it trips again."),
    ("electrical", "urgent", "The power keeps cutting out in the {room} whenever the microwave runs."),
    ("electrical", "routine", "The light fixture in the {room} flickers sometimes."),
    ("electrical", "routine", "One outlet in the {room} is loose in the wall. Still works."),
    ("electrical", "routine", "Can someone replace the bulb in the hallway ceiling light? It's too high for me to reach."),
    # Heating / cooling
    ("heating", "emergency", "We have no heat at all and it's freezing in here. There's a baby in the unit."),
    ("heating", "emergency", "I smell gas near the furnace. We've opened the windows."),
    ("heating", "urgent", "The heat is barely working, the unit is about 16 degrees inside."),
    ("heating", "urgent", "The radiator in the {room} is leaking water onto the floor."),
    ("heating", "routine", "The thermostat display is blank, the heat still seems to come on though."),
    ("heating", "routine", "The radiator in the {room} bangs loudly when the heat comes on."),
    ("heating", "routine", "Could the furnace filter be changed? It's been over a year."),
    # Appliances
    ("appliance", "urgent", "The fridge stopped cooling. Everything inside is getting warm."),
    ("appliance", "urgent", "The stove won't turn on at all, none of the burners or the oven."),
    ("appliance", "urgent", "The washer is leaking water every time we run it."),
    ("appliance", "routine", "The dishwasher leaves dishes dirty and there's a funny noise."),
    ("appliance", "routine", "One burner on the stove doesn't light. The others are fine."),
    ("appliance", "routine", "The dryer takes two cycles to dry anything."),
    ("appliance", "routine", "The freezer door seal is torn at the bottom corner."),
    # General
    ("general", "emergency", "The lock on our front door is broken and the door won't close. We can't secure the unit."),
    ("general", "emergency", "Our smoke alarm and the hallway alarm are going off and we can't find any smoke. It won't stop."),
    ("general", "urgent", "The window in the {room} won't close all the way and it's cold out."),
    ("general", "urgent", "Saw mice in the kitchen two nights in a row, there are droppings in the cupboard."),
    ("general", "urgent", "The apartment door lock is very stiff and I'm worried the key will break."),
    ("general", "routine", "The closet door in the {room} came off its track."),
    ("general", "routine", "There's a small crack in the {room} wall, it hasn't changed in months."),
    ("general", "routine", "The blinds in the {room} are broken. Can they be replaced?"),
    ("general", "routine", "Some floor tiles in the {room} are loose."),
    ("general", "routine", "The smoke alarm chirps every few minutes, I think it needs a new battery."),
]

ROOMS = ["kitchen", "bathroom", "bedroom", "living room", "hallway"]
FIRST_NAMES = [
    "Amira", "Ben", "Chloe", "Daniel", "Elena", "Farid", "Grace", "Hiro", "Isla", "Jamal",
    "Kira", "Liam", "Maya", "Nikhil", "Olivia", "Pedro", "Quinn", "Rosa", "Sam", "Tara",
    "Usman", "Vera", "Wei", "Ximena", "Yusuf", "Zoe",
]
CHANNELS = ["email", "web_form", "voicemail"]

OPENERS = {
    "email": ["Hi,", "Hello,", "Good morning,", "Hi there,"],
    "web_form": [""],
    "voicemail": ["Hi, this is a message for the office.", "Hello, calling about my unit."],
}
CLOSERS = {
    "email": ["Thanks,", "Thank you,", "Regards,"],
    "web_form": [""],
    "voicemail": ["Please call me back.", "Thanks, bye."],
}


def build_message(rng, channel, template, tenant, unit):
    body = template.format(room=rng.choice(ROOMS))
    opener = rng.choice(OPENERS[channel])
    closer = rng.choice(CLOSERS[channel])
    if channel == "email":
        return f"{opener} {body} {closer} {tenant}, unit {unit}"
    if channel == "voicemail":
        return f"[Voicemail transcript] {opener} It's {tenant} in {unit}. {body} {closer}"
    return f"Unit {unit}. {body}"


def main():
    rng = random.Random(SEED)
    start = datetime(2026, 11, 1, 7, 0)
    rows = []
    for i in range(1, N_REQUESTS + 1):
        trade, urgency, template = rng.choice(TEMPLATES)
        channel = rng.choices(CHANNELS, weights=[5, 4, 1])[0]
        tenant = rng.choice(FIRST_NAMES)
        unit = f"{rng.randint(1, 12)}{rng.randint(1, 20):02d}"
        received = start + timedelta(minutes=rng.randint(0, 29 * 24 * 60))
        rows.append({
            "request_id": f"REQ-{i:04d}",
            "channel": channel,
            "received_at": received.strftime("%Y-%m-%d %H:%M"),
            "unit": unit,
            "tenant": tenant,
            "message": build_message(rng, channel, template, tenant, unit),
            "true_trade": trade,
            "true_urgency": urgency,
        })
    rows.sort(key=lambda r: r["received_at"])
    out = Path(__file__).with_name("requests.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} requests to {out}")


if __name__ == "__main__":
    main()
