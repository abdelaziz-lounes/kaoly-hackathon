"""Plain lookups on brain/brain.json (built by scripts/build_brain.py). No AI here."""
import json
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

BRAIN = json.loads((Path(__file__).parent / "brain" / "brain.json").read_text(encoding="utf-8"))

AGENCY_BY_BOX = {"sav@brevane-fc.fr": "Gennevilliers", "sav-lyon@brevane-fc.fr": "Vénissieux"}
OTHER_SITE = {"Gennevilliers": "Vénissieux", "Vénissieux": "Gennevilliers"}
# Rate card 2026 (data/context-en/documents): travel, labour per hour. Paris = Gennevilliers, Lyon = Vénissieux.
RATES = {"Gennevilliers": (79, 92), "Vénissieux": (69, 86)}
# The dataset's "now": a pasted email is dated like the newest email in the inbox.
DATASET_NOW = max(m["date"] for m in BRAIN["inbox"])


def _slug(text):
    """'Le Pain Carré Nord 15' -> 'lepaincarrenord15', to compare names with email domains."""
    ascii_text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_text)


NAME_SLUGS = {cid: _slug(c["name"]) for cid, c in BRAIN["customers"].items()}
EMAIL_INDEX = {k.strip().lower(): v for k, v in BRAIN["email_index"].items()}
SENDER_HISTORY = BRAIN["sender_history"]  # address -> {customer id: earlier requests from it}
INBOX_BY_ID = {m["id"]: m for m in BRAIN["inbox"]}


def inbox():
    return BRAIN["inbox"]


def get_email(email_id):
    return INBOX_BY_ID.get(email_id)


# ---------- Step 1: who wrote? ----------

def find_customers(sender, subject="", body="", agency=None, limit=12):
    """Candidate customer ids for an email, most certain rule first.

    1. We know the address: it is in the Paris CRM (one address can belong to up to 9 customers),
       or earlier emails from it opened jobs for these customers.
    2. The sender's domain spells the customer name (the Lyon CRM has no email column).
    3. The customer name is written in the subject or the body.
    The same address can belong to customers in both cities, so an email to the Lyon box looks at Lyon
    customers first (and Paris for Paris); the other city only when nothing else matches.
    """
    sender = sender.strip().lower()
    history = SENDER_HISTORY.get(sender, {})
    known = [cid for cid in dict.fromkeys(EMAIL_INDEX.get(sender, []) + list(history)) if cid in BRAIN["customers"]]
    in_box = [cid for cid in known if agency is None or BRAIN["customers"][cid]["agency"] == agency]
    if in_box:
        return in_box[:limit]
    pool = [cid for cid, c in BRAIN["customers"].items() if agency is None or c["agency"] == agency]
    domain = _slug(sender.split("@")[-1].rsplit(".", 1)[0]) if "@" in sender else ""
    if len(domain) >= 6:
        exact = [cid for cid in pool if NAME_SLUGS[cid] == domain]
        if exact:
            return exact[:limit]
        prefix = [cid for cid in pool if NAME_SLUGS[cid].startswith(domain)]
        if prefix:
            return prefix[:limit]
    text = _slug(f"{subject} {body}")
    named = [cid for cid in pool if len(NAME_SLUGS[cid]) >= 8 and NAME_SLUGS[cid] in text]
    return (named or known)[:limit]


def past_requests(sender, cid):
    """How many earlier requests from this address were about this customer (0 if none)."""
    return SENDER_HISTORY.get(sender.strip().lower(), {}).get(cid, 0)


def customer(cid):
    c = BRAIN["customers"][cid]
    return {"id": cid, "name": c["name"], "city": c["city"], "agency": c["agency"], "contact": c["contact"]}


def machines(cid):
    return BRAIN["machines"].get(cid, [])


def machine_card(m):
    return {k: m[k] for k in ("id", "type", "brand", "model", "place")}


def fault_codes():
    return BRAIN["fault_codes"]


# ---------- Step 3: which parts? ----------

def suggest_parts(fault_code, brand=None, mtype=None, n=3):
    """Top parts used in past repairs of this fault, on this brand and type of machine.

    Falls back to the same fault on the same type, then the same fault on any machine,
    so there are always up to n suggestions. Each comes with how many repairs used it.
    """
    stats = BRAIN["part_stats"]
    keys = [f"{fault_code}|{brand}|{mtype}", f"{fault_code}|{mtype}", fault_code]
    picked = {}
    for key in keys:
        for ref, uses in stats.get(key, []):
            if ref not in picked and len(picked) < n:
                picked[ref] = uses
        if len(picked) >= n:
            break
    # The catalogue gives several refs the same label (5 refs are all "Sonde de température NTC"),
    # so the price goes with each part: it is what tells them apart on the card.
    return [{"ref": ref, "label": BRAIN["parts"].get(ref, {}).get("label", ref).strip(), "uses": uses,
             "price": BRAIN["parts"].get(ref, {}).get("price")}
            for ref, uses in picked.items()]


# ---------- Step 4: who goes, when, with which part? ----------

def visit_day(received_iso, agency):
    """Same day if the email came in before noon, else the next day; skip days with nobody on the roster."""
    received = datetime.fromisoformat(received_iso)
    day = received.date() if received.hour < 12 else received.date() + timedelta(days=1)
    for _ in range(7):
        if working_technicians(agency, day):
            return day
        day += timedelta(days=1)
    return day


def working_technicians(agency, day):
    on_duty = set(BRAIN["roster"].get(day.isoformat(), []))
    return [tid for tid, t in BRAIN["technicians"].items() if t["agency"] == agency and tid in on_duty]


def pick_technician(agency, day, refs):
    """The technician of that agency, working that day, whose van holds the most likely parts.

    Part 1 counts 3 points, part 2 counts 2, part 3 counts 1. Ties go to the lowest id, so the answer is stable.
    """
    candidates = working_technicians(agency, day)
    if not candidates:
        return None

    def score(tid):
        van = BRAIN["vans"].get(tid, {})
        return sum((len(refs) - i) for i, ref in enumerate(refs) if van.get(ref, 0) > 0)

    best = max(sorted(candidates), key=score)
    t = BRAIN["technicians"][best]
    return {"id": best, "name": t["name"], "agency": t["agency"], "day": day.isoformat()}


def where_is(ref, agency, day, tech_id=None):
    """Where to get a part for a visit: the technician's own van, a working colleague's van,
    the agency's warehouse, the other agency's warehouse (transfer), or an order."""
    vans = BRAIN["vans"]
    if tech_id and vans.get(tech_id, {}).get(ref, 0) > 0:
        return _van(tech_id, vans[tech_id][ref])
    colleagues = [(vans.get(t, {}).get(ref, 0), t) for t in working_technicians(agency, day) if t != tech_id]
    qty, colleague = max(colleagues, default=(0, None))
    stock = BRAIN["warehouses"].get(ref, {})
    if stock.get(agency, 0) > 0:
        return {"kind": "warehouse", "site": agency, "qty": stock[agency]}
    if qty > 0:
        return _van(colleague, qty)
    other = OTHER_SITE.get(agency)
    if other and stock.get(other, 0) > 0:
        return {"kind": "transfer", "site": other, "qty": stock[other]}
    return {"kind": "order"}


def _van(tech_id, qty):
    return {"kind": "van", "tech_id": tech_id, "tech_name": BRAIN["technicians"][tech_id]["name"], "qty": qty}


# ---------- Step 5: what is billed? ----------

def contract_terms(machine, agency):
    """The machine's contract (from the installed base) and what the visit costs the customer.

    Rules (conditions_contrats_2026.md): travel is always included under an active contract;
    Essentiel bills labour and parts, Confort bills parts, Premium bills nothing.
    An expired contract counts as no contract.
    """
    travel, labour = RATES.get(agency, RATES["Gennevilliers"])
    ct_id = (machine or {}).get("contract") or ""
    ct = BRAIN["contracts"].get(ct_id)
    contract = {"id": ct_id, "tier": ct["tier"], "status": ct["status"]} if ct else None
    if ct and ct["status"] == "actif":
        billing = {
            "Premium": "Contrat Premium : rien n'est facturé (déplacement, main-d'œuvre et pièces inclus)",
            "Confort": "Contrat Confort : déplacement et main-d'œuvre inclus, pièces facturées",
            "Essentiel": "Contrat Essentiel : déplacement inclus, main-d'œuvre et pièces facturées",
        }.get(ct["tier"], f"Contrat {ct['tier']}")
    else:
        prefix = f"Contrat {ct['tier']} {ct['status']}, donc hors contrat" if ct else "Hors contrat"
        billing = f"{prefix} : déplacement {travel} €, main-d'œuvre {labour} € de l'heure et pièces facturés"
    return contract, billing


def today():
    return date.fromisoformat(DATASET_NOW[:10])


# ---------- Voice agent: what it knows about a missed caller ----------

CALLBACK_DAY = "2026-12-01T08:00"  # Monday morning, when the desk calls back (build_callbacks)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
MOTIFS = {"nouvelle_panne": "nouvelle panne", "suivi_intervention": "suivi d'une intervention", "devis": "devis",
          "facture": "facture", "question": "question", "autre": "autre demande", "": "pas de choix dans le menu"}


def say_day(iso):
    d = date.fromisoformat(iso[:10])
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]}"


def debtor(cid):
    return next((d for d in BRAIN["unpaid"]["debtors"] if d["customer"] == cid), None)


def callback(phone):
    return next((c for c in BRAIN["callbacks"] if c["phone"] == phone), None)


def caller_file(phone):
    """Everything the voice agent may say to one missed caller, in plain French words (no ids)."""
    c = callback(phone)
    if c is None:
        return None
    agency = c["agency"] or "Gennevilliers"
    day = visit_day(CALLBACK_DAY, agency)
    tech = pick_technician(agency, day, [])
    file = {
        "today": say_day(CALLBACK_DAY),
        "missed_calls": {"count": c["tries"], "last": f'{say_day(c["last"])} à {c["last"][11:13]}h{c["last"][14:16]}',
                         "longest_wait_min": round(c["wait_max_s"] / 60), "menu_choice": MOTIFS.get(c["motif"], "")},
        "customer": None,
        "visit_offer": {"day": say_day(day.isoformat()), "technician": tech["name"] if tech else None},
    }
    if c["customer"]:
        cust = BRAIN["customers"][c["customer"]]
        file["customer"] = {"name": cust["name"], "city": cust["city"], "contact": cust.get("contact", "")}
        file["machines"] = [
            {"machine": f'{m["type"]} {m["brand"]}', "place": m["place"],
             "billing": contract_terms(m, agency)[1]}
            for m in machines(c["customer"])
        ]
        if c["last_job"]:
            j = c["last_job"]
            file["last_visit"] = {"day": say_day(j["date"]), "year": j["date"][:4], "what": j["what"],
                                  "machine": j["machine"], "result": j["result"]}
        if c["next_visit"]:
            v = c["next_visit"]
            file["next_visit"] = {"day": say_day(v["date"]), "technician": v["tech_name"]}
    return file


def machine_label(m):
    return f'{m["type"]} {m["brand"]} ({m["place"]})'


def call_request(phone, summary):
    """The request a successful call produced: Claude's reading of the call, with the machine, the visit day,
    the technician and the billing taken from the data (never from what Claude wrote)."""
    c = callback(phone)
    agency = c["agency"] or "Gennevilliers"
    day = visit_day(CALLBACK_DAY, agency)
    tech = pick_technician(agency, day, [])
    machine = next((m for m in machines(c["customer"]) if machine_label(m) == summary["machine"]), None)
    visit = summary["outcome"] == "visite_acceptee"
    return {
        "phone": phone,
        "customer_id": c["customer"] or None,
        "customer_name": c["customer_name"] or summary["business_name"] or "Appelant inconnu",
        "city": c["city"],
        "machine_id": machine["id"] if machine else None,
        "machine": machine_label(machine) if machine else None,
        "problem": summary["problem"],
        "urgency": summary["urgency"],
        "outcome": summary["outcome"],
        "visit_day": say_day(day.isoformat()) if visit else None,
        "technician": tech["name"] if visit and tech else None,
        "billing": contract_terms(machine, agency)[1] if visit else None,
        "summary": summary["summary"],
    }
