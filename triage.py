"""One email, step by step (docs/ARCHITECTURE.md): lookups in brain.py, two Claude calls in ai.py."""
from datetime import date

import ai
import brain


class NotFound(Exception):
    """Shown to the user as is, so the message is in French."""


def run(email_id=None, sender="", subject="", body=""):
    # The email: one from the inbox, or one pasted on the page.
    if email_id:
        m = brain.get_email(email_id)
        if not m:
            raise NotFound(f"Le message {email_id} n'est pas dans la boîte de réception.")
        email = {"id": m["id"], "date": m["date"], "from": m["de"], "subject": m["objet"], "body": m["corps"],
                 "box": m["boite"]}
    else:
        email = {"id": None, "date": brain.DATASET_NOW, "from": sender.strip(), "subject": subject.strip(),
                 "body": body.strip(), "box": None}
    box_agency = brain.AGENCY_BY_BOX.get(email["box"])

    # 1. Who may have written: lookups only.
    ids = brain.find_customers(email["from"], email["subject"], email["body"], box_agency)
    if not ids:
        raise NotFound("Aucun client ne correspond à cet expéditeur ni au nom dans le message. "
                       "Ajoutez le nom du restaurant dans le message.")
    candidates = [{**brain.customer(cid), "past_requests": brain.past_requests(email["from"], cid),
                   "machines": [brain.machine_card(x) for x in brain.machines(cid)][:40]}
                  for cid in ids]

    # 2. Claude reads the email and picks the customer, the machine, the fault and the urgency.
    read = ai.read_email({k: email[k] for k in ("from", "subject", "body")}, candidates, brain.fault_codes())
    if not read["customer_id"]:
        raise NotFound("L'IA n'a pas pu choisir le client parmi les candidats. Traitez ce message à la main.")
    cust = brain.customer(read["customer_id"])
    machines = brain.machines(cust["id"])
    machine = next((x for x in machines if x["id"] == read["machine_id"]), None)
    agency = cust["agency"]
    fault = {"code": read["fault_code"], "label": brain.fault_codes()[read["fault_code"]]["label"]}

    # 3. The likely parts, from past repairs of the same fault on the same kind of machine.
    parts = brain.suggest_parts(fault["code"], machine and machine["brand"], machine and machine["type"])

    # 4. Who goes, which day, and where each part is.
    day = brain.visit_day(email["date"], agency)
    tech = brain.pick_technician(agency, day, [p["ref"] for p in parts])
    for p in parts:
        p["where"] = brain.where_is(p["ref"], agency, day, tech and tech["id"])

    # 5. What the contract covers.
    contract, billing = brain.contract_terms(machine, agency)

    # 6. Claude drafts the reply; 7. a person edits and approves it on the page.
    reply = ai.draft_reply({
        "email": {k: email[k] for k in ("from", "subject", "body")},
        "customer": cust["name"],
        "machine": machine and f"{machine['type']} {machine['brand']} ({machine['place']})",
        "fault": fault["label"],
        "urgency": read["urgency"],
        "technician": tech and tech["name"],
        "day": _french_day(day),
        "billing": billing,
    })

    return {
        "email": {k: email[k] for k in ("id", "date", "from", "subject", "body")},
        "customer": {k: cust[k] for k in ("id", "name", "city", "agency")},
        "candidates": len(ids),
        "machines": [brain.machine_card(x) for x in machines],
        "machine_id": machine and machine["id"],
        "contract": contract,
        "billing": billing,
        "fault": fault,
        "urgency": read["urgency"],
        "reason": read["reason"],
        "parts": parts,
        "technician": tech,
        "reply": reply,
    }


DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
          "novembre", "décembre"]


def _french_day(d: date):
    return f"{DAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]}"
