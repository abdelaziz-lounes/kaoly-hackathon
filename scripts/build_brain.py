"""Build brain/brain.json from the raw dataset in data/.

Run on a laptop that has data/ (it is git-ignored):  python scripts/build_brain.py
The app only reads the JSON this writes, so it needs no pandas and no raw files.
"""
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from load import iter_jsonl, load_csv, parse_french_number

OUT = Path(__file__).resolve().parent.parent / "brain" / "brain.json"
SAV_BOXES = {"sav@brevane-fc.fr", "sav-lyon@brevane-fc.fr"}
INBOX_FROM, INBOX_TO = "2026-11-16", "2026-11-30"
ROSTER_FROM = INBOX_FROM  # roster days the desk may need: the inbox weeks and the 1–5 Dec board
BOARD_DAY = date(2026, 12, 1)  # "today" for leak-check due dates

# Our own short labels, written from the typical customer wording of each code (the data has no labels).
FAULT_LABELS = {
    "FROID-01": "No cooling",
    "FROID-02": "Temperature rising",
    "FROID-03": "Frost on the evaporator",
    "FROID-04": "Noisy fan",
    "FROID-05": "Puddle of water (defrost)",
    "GLACE-01": "Ice machine: no ice",
    "GLACE-02": "Ice machine: badly formed ice",
    "EAU-01": "Water leak",
    "EAU-02": "Not draining",
    "CHAUD-01": "Not heating",
    "ELEC-01": "Won't switch on / trips the breaker",
    "MECA-01": "Door not closing properly",
    "MECA-02": "Vibration, mechanical noise",
    "AUTRE": "Other fault",
}

# The app's screens are in English: machine types, rooms and part names are translated once, here.
MACHINE_TYPES = {
    "Armoire réfrigérée": "Refrigerated cabinet",
    "Vitrine réfrigérée": "Refrigerated display case",
    "Chambre froide positive": "Walk-in cold room",
    "Chambre froide négative": "Walk-in freezer",
    "Saladette / table réfrigérée": "Refrigerated prep table",
    "Lave-vaisselle à capot": "Hood dishwasher",
    "Machine à glaçons": "Ice machine",
    "Four mixte": "Combi oven",
    "Groupe de condensation": "Condensing unit",
    "Hotte d'extraction": "Extractor hood",
    "Fourneau / plaque": "Range / hob",
    "Cellule de refroidissement": "Blast chiller",
}
PLACES = {
    "cour": "courtyard", "comptoir": "counter", "cave": "cellar", "laboratoire": "prep room", "salle": "dining room",
    "sous-sol": "basement", "réserve": "storeroom", "toit (groupe)": "roof (unit)", "arrière-boutique": "back room",
    "cuisine": "kitchen",
}
# A part's name is one of these, then its brand and a number: "Compresseur hermétique Polarys 100".
PART_NAMES = {
    "Surchauffeur / chaudière": "Superheater / boiler",
    "Pompe de vidange": "Drain pump",
    "Électrovanne d'arrivée d'eau": "Water inlet solenoid valve",
    "Moteur d'extraction": "Extraction motor",
    "Résistance de dégivrage": "Defrost heater",
    "Compresseur hermétique": "Hermetic compressor",
    "Bras de lavage / rinçage": "Wash / rinse arm",
    "Détendeur thermostatique": "Thermostatic expansion valve",
    "Ventilateur condenseur": "Condenser fan",
    "Générateur de vapeur / résistance four": "Steam generator / oven element",
    "Ventilateur évaporateur EC": "EC evaporator fan",
    "Régulateur électronique / carte de commande": "Electronic controller / control board",
    "Filtre déshydrateur": "Filter drier",
    "Recharge fluide frigorigène (kg)": "Refrigerant recharge (kg)",
    "Joint de porte magnétique": "Magnetic door gasket",
    "Contacteur / relais": "Contactor / relay",
    "Thermostat mécanique universel": "Universal mechanical thermostat",
    "Condensateur de démarrage": "Start capacitor",
    "Charnière / ferme-porte": "Hinge / door closer",
    "Sonde de température NTC": "NTC temperature probe",
}


def part_name(label):
    label = label.strip()
    for fr, en in PART_NAMES.items():
        if label.startswith(fr):
            return en + label[len(fr):]
    return label

# Global warming potential per refrigerant (data/context-en/documents/memo_fluides_frigorigenes_2026.md).
GWP = {"R404A": 3922, "R134a": 1430, "R452A": 2140, "R449A": 1397, "R290": 3, "R744": 1}


def clean_siret(raw):
    return (raw or "").replace(" ", "").replace("\u00a0", "")


def as_int(raw):
    return int(parse_french_number(raw) or 0)


def build_customers(breakdowns):
    """Paris (Sellsy, CLI-…) and Lyon (EBP, 411LY…) customers in one shape."""
    customers, email_index = {}, defaultdict(list)
    for r in load_csv("crm/clients_idf_sellsy.csv"):
        email = r["email"].strip().lower()
        customers[r["id_client"]] = {
            "name": r["raison_sociale"],
            "group": r["enseigne_groupe"],
            "city": r["ville"],
            "siret": clean_siret(r["siret"]),
            "contact": r["contact_principal"],
            "phone": r["telephone"],
            "email": email,
            "agency": "Gennevilliers",
            "breakdowns_24m": breakdowns[r["id_client"]],
        }
        if email:
            # One address can belong to several customers (9 for the demo email), so this is a list.
            email_index[email].append(r["id_client"])
    # Lyon's EBP export has no email column: Lyon customers are found by name.
    for r in load_csv("crm/clients_lyon_ebp.csv"):
        customers[r["Code"]] = {
            "name": r["Nom"],
            "group": "",
            "city": r["Ville"],
            "siret": clean_siret(r["Siret"]),
            "contact": "",
            "phone": r["Tél"],
            "email": "",
            "agency": "Vénissieux",
            "breakdowns_24m": breakdowns[r["Code"]],
        }
    return customers, dict(email_index)


def build_machines(parc_rows):
    """Machines per customer. parc is the source of truth for each machine's contract."""
    machines = defaultdict(list)
    for r in parc_rows:
        machines[r["client_ref"]].append({
            "id": r["equipement_id"],
            "type": MACHINE_TYPES.get(r["type"], r["type"]),
            "brand": r["marque"],
            "model": r["modele"],
            "place": PLACES.get(r["localisation"], r["localisation"]),
            "gas": r["fluide"],
            "charge_kg": parse_french_number(r["charge_kg"]),
            "contract": r["contrat_id"],
            "last_leak_check": r["dernier_controle_etancheite"],
            "installed": r["date_mise_en_service"],
        })
    return dict(machines)


def build_contracts():
    return {
        r["contrat_id"]: {
            "customer": r["client_ref"],
            "tier": r["formule"],
            "status": r["statut"],
            "renewal": r["reconduction"],
            "start": r["date_debut"],
            "end": r["date_fin"],
            "last_renewed": r["dernier_renouvellement"],
            "price": parse_french_number(r["prix_annuel_ht"]),
        }
        for r in load_csv("contrats/contrats_maintenance.csv")
    }


def build_technicians():
    """Field staff still employed, keyed by employee id (E048). Lyon initials are not unique."""
    techs = {}
    for r in load_csv("rh/salaries.csv"):
        if r["service"] in ("Technique", "Installation") and not r["date_sortie"]:
            techs[r["matricule"]] = {
                "name": f'{r["prenom"]} {r["nom"]}',
                "initials": r["initiales"],
                "agency": r["site"],
                "job": r["poste"],
            }
    return techs


def count_breakdowns(idf_rows, lyon_rows):
    """Breakdown visits per customer over the 24 months of history, Paris and Lyon."""
    counts = Counter(r["client_ref"] for r in idf_rows if r["type"] == "depannage")
    counts.update(r["Code client"] for r in lyon_rows if r["Type"] == "DEP")
    return counts


def build_part_stats(idf_rows, machine_by_id):
    """Fault + brand + machine type → parts fitted in past repairs, most used first.

    Paris history only: Lyon job sheets carry no fault code. Lyon machines are the same brands.
    Shorter keys ("fault|type", "fault") are fallbacks when the exact combination is rare.
    """
    refs_by_visit = defaultdict(set)
    for r in load_csv("interventions/pieces_utilisees.csv"):
        refs_by_visit[r["intervention_id"]].add(r["ref_piece"])
    counts = defaultdict(Counter)
    for r in idf_rows:
        machine, refs, code = machine_by_id.get(r["equipement_id"]), refs_by_visit.get(r["intervention_id"]), r["code_panne"]
        if not (machine and refs and code):
            continue
        for ref in refs:
            for key in (f'{code}|{machine["brand"]}|{machine["type"]}', f'{code}|{machine["type"]}', code):
                counts[key][ref] += 1
    return {key: c.most_common(5) for key, c in counts.items()}


def build_fault_codes(idf_rows):
    """Each fault code with our label and the customers' most common wording (given to Claude)."""
    wording = defaultdict(Counter)
    for r in idf_rows:
        if r["code_panne"]:
            wording[r["code_panne"]][r["symptome_client"].strip().lower()] += 1
    return {
        code: {"label": FAULT_LABELS.get(code, code), "examples": [text for text, _ in c.most_common(4)]}
        for code, c in sorted(wording.items())
    }


def build_stock():
    """Parts catalogue, warehouse stock and van stock (only what is actually there)."""
    parts = {
        r["ref"]: {"label": part_name(r["libelle"]), "family": r["famille"], "brand": r["marque"],
                   "price": parse_french_number(r["prix_vente_ht"])}
        for r in load_csv("stock/catalogue_pieces.csv")
    }
    warehouses = {}
    for r in load_csv("stock/stock_magasins.csv"):
        held = {"Gennevilliers": as_int(r["stock_gennevilliers"]), "Vénissieux": as_int(r["stock_venissieux"])}
        if any(held.values()):
            warehouses[r["ref"]] = held
    vans = defaultdict(dict)
    for r in load_csv("stock/stock_vehicules.csv"):
        if as_int(r["quantite"]) > 0:
            vans[r["technicien"]][r["ref"]] = as_int(r["quantite"])
    return parts, warehouses, dict(vans)


def build_roster():
    """Who works each day (employee ids), from the inbox weeks to the end of the 1–5 Dec board."""
    roster = defaultdict(list)
    for r in load_csv("rh/planning_techniciens.csv"):
        if r["date"] >= ROSTER_FROM and r["statut"] == "travail":
            roster[r["date"]].append(r["matricule"])
    return dict(roster)


def fix_today(job, warehouses, vans, technicians, roster):
    """How the awaited part can reach the job on its day without ordering, best option first.

    A colleague's van only counts if that colleague is in the same agency and works that day.
    """
    ref, site = job["part"], job["agency"]
    other_site = "Vénissieux" if site == "Gennevilliers" else "Gennevilliers"
    stock = warehouses.get(ref, {})
    if stock.get(site):
        return {"kind": "warehouse", "site": site, "qty": stock[site]}
    working = set(roster.get(job["date"], []))
    holders = [t for t, held in vans.items() if held.get(ref) and t != job["tech"]
               and t in working and technicians.get(t, {}).get("agency") == site]
    if holders:
        tech = max(holders, key=lambda t: vans[t][ref])
        return {"kind": "van", "tech": tech, "tech_name": technicians[tech]["name"], "qty": vans[tech][ref]}
    if stock.get(other_site):
        return {"kind": "transfer", "site": other_site, "qty": stock[other_site]}
    return {"kind": "order"}


def leak_check_due(machine):
    """Legal leak check: above 5 t CO2e every 12 months, above 50 t every 6 (refrigerant memo)."""
    if not machine["charge_kg"]:
        return False  # charge unknown (common in Lyon): we can't tell
    tonnes = machine["charge_kg"] * GWP.get(machine["gas"], 0) / 1000
    if tonnes <= 5:
        return False
    if not machine["last_leak_check"]:
        return True
    months = (BOARD_DAY - date.fromisoformat(machine["last_leak_check"][:10])).days / 30.44
    return months > (6 if tonnes > 50 else 12)


def sales_flags(job, machine, contracts, customers):
    """'While you're there' offers for a planned job. A salesperson approves each one."""
    covered = contracts.get(machine["contract"], {}).get("status") == "actif"
    flags = []
    if not covered and leak_check_due(machine):
        flags.append("leak_check")
    if not covered and customers.get(job["customer"], {}).get("breakdowns_24m", 0) >= 6:
        flags.append("contract")
    if machine["gas"] == "R404A":
        flags.append("r404a")
    return flags


def build_board(machine_by_id, parts, warehouses, vans, technicians, roster, contracts, customers):
    """The 190 jobs planned for 1–5 Dec 2026, with a fix for each job waiting for a part."""
    board = []
    for r in load_csv("interventions/interventions_planifiees.csv"):
        machine = machine_by_id[r["equipement_id"]]
        job = {
            "id": r["planif_id"],
            "date": r["date_prevue"],
            "slot": r["creneau_prevu"],
            "agency": r["agence"],
            "customer": r["client_ref"],
            "customer_name": r["client_nom"],
            "machine": r["equipement_id"],
            "machine_label": f'{machine["type"]} {machine["brand"]}',
            "type": r["type"],
            "priority": r["priorite"],
            "tech": r["technicien"],
            "tech_name": technicians.get(r["technicien"], {}).get("name", ""),
            "status": r["statut"],
            "part": r["piece_attendue"],
            "part_label": parts.get(r["piece_attendue"], {}).get("label", ""),
            "notes": r["notes_dispatch"],
        }
        if job["status"] == "en_attente_piece":
            job["fix_today"] = fix_today(job, warehouses, vans, technicians, roster)
        job["sales_flags"] = sales_flags(job, machine, contracts, customers)
        board.append(job)
    return board


def build_inbox():
    """Customer emails that opened a thread in sav@ / sav-lyon@ in the last 2 weeks of November."""
    first_of_thread = {}
    for e in sorted(iter_jsonl("messagerie/courriels.jsonl"), key=lambda e: e["date"]):
        first_of_thread.setdefault(e["thread"], e)
    inbox = [
        {k: e[k] for k in ("id", "boite", "date", "de", "objet", "corps")}
        for e in first_of_thread.values()
        if e["boite"] in SAV_BOXES
        and not e["de"].endswith("@brevane-fc.fr")
        and INBOX_FROM <= e["date"][:10] <= INBOX_TO
    ]
    return sorted(inbox, key=lambda e: e["date"], reverse=True)


def build_sender_history(idf_rows, lyon_rows):
    """Address -> {customer id: number of earlier emails from it that opened a job for that customer}.

    An email is linked to the job created at the same minute from an email (Paris "email", Lyon "MAIL").
    Only emails before the inbox weeks count, so the desk never learns from the emails it is tested on.
    """
    jobs = defaultdict(list)
    for r in idf_rows:
        if r["canal"] == "email":
            jobs[r["date_demande"]].append(r["client_ref"])
    for r in lyon_rows:
        if r["Canal"] == "MAIL":
            d, hm = r["Date demande"].split()
            day, month, year = d.split("/")
            jobs[f"{year}-{month}-{day} {hm}"].append(r["Code client"])
    history = defaultdict(Counter)
    for e in iter_jsonl("messagerie/courriels.jsonl"):
        linked = jobs.get(e["date"][:16].replace("T", " "), [])
        if e["date"][:10] < INBOX_FROM and not e["de"].endswith("@brevane-fc.fr") and len(linked) == 1:
            history[e["de"].strip().lower()][linked[0]] += 1
    return {sender: dict(c.most_common()) for sender, c in history.items()}


CALL_QUEUES = {"SAV IDF", "SAV Lyon", "Standard"}  # the desk's lines; billing and sales call back their own
QUEUE_AGENCY = {"SAV IDF": "Gennevilliers", "SAV Lyon": "Vénissieux"}
# Most useful caller's choice first: a new breakdown beats a follow-up, which beats a plain question.
MOTIF_RANK = ["nouvelle_panne", "suivi_intervention", "devis", "facture", "question", "autre", ""]
JOB_TYPES = {
    "depannage": "Breakdown repair", "DEP": "Breakdown repair", "revisite": "Second visit", "RETOUR": "Second visit",
    "controle_etancheite": "Leak check", "CTRL FLUIDE": "Leak check",
    "preventive": "Maintenance", "PREV": "Maintenance", "installation": "Installation", "INSTAL": "Installation",
    "visite_devis": "Visit for a quote", "VISITE": "Visit for a quote",
}
JOB_RESULTS = {"resolu": "fixed", "piece_a_commander": "part to order", "non_resolu": "not fixed",
               "devis_a_faire": "quote to prepare", "client_absent": "customer not there", "annulee": "cancelled"}


def digits(phone):
    return "".join(ch for ch in phone if ch.isdigit())


def last_jobs(idf_rows, lyon_rows, machine_by_id):
    """Each customer's latest job: when, what, on which machine, how it ended (Paris and Lyon in one shape)."""
    def label(machine_id):
        machine = machine_by_id.get(machine_id, {})
        return f'{machine.get("type", "")} {machine.get("brand", "")}'.strip()

    last = {}
    for r in idf_rows:
        last[r["client_ref"]] = max(last.get(r["client_ref"], {"date": ""}), {
            "date": r["date_demande"],
            "what": JOB_TYPES.get(r["type"], r["type"]) + (f' · {FAULT_LABELS[r["code_panne"]]}' if r["code_panne"] in FAULT_LABELS else ""),
            "machine": label(r["equipement_id"]),
            "result": JOB_RESULTS.get(r["resultat"] or r["statut"], ""),
        }, key=lambda j: j["date"])
    for r in lyon_rows:
        d, hm = r["Date demande"].split()
        day, month, year = d.split("/")
        said = r["Panne signalée"].strip() if r["Type"] == "DEP" else ""
        state = (r["Résultat"] or r["Etat"]).lower().replace(" ", "_")
        last[r["Code client"]] = max(last.get(r["Code client"], {"date": ""}), {
            "date": f"{year}-{month}-{day} {hm}",
            "what": JOB_TYPES.get(r["Type"], r["Type"]) + (f" · {said[:1].upper()}{said[1:]}" if said else ""),
            # Lyon's free-text "Matériel" is sometimes a machine id: show its name instead.
            "machine": label(r["Matériel"]) if r["Matériel"].startswith("EQ-") else r["Matériel"],
            "result": JOB_RESULTS.get(state, ""),
        }, key=lambda j: j["date"])
    return last


def build_callbacks(customers, idf_rows, lyon_rows, machine_by_id, board):
    """Callers of 16–30 Nov who never reached anyone: every call from the number since its last answered call
    went unanswered. One line per number, for the desk to call back on Monday 1 Dec.

    The caller is a customer when the phone system matched them (client_ref) or when the number is one
    customer's phone in the CRM. The caller's menu choice (motif) is kept even when nobody answered.
    """
    calls = load_csv("telephonie/appels_aircall.csv")
    last_answered = {}
    for r in calls:
        if r["decroche"] == "oui":
            last_answered[r["numero_appelant"]] = max(last_answered.get(r["numero_appelant"], ""), r["date_heure"])
    missed = defaultdict(list)
    for r in calls:
        if (r["date_heure"] >= INBOX_FROM and r["file"] in CALL_QUEUES and r["decroche"] == "non"
                and r["date_heure"] > last_answered.get(r["numero_appelant"], "")):
            missed[r["numero_appelant"]].append(r)
    by_phone = defaultdict(list)
    for cid, c in customers.items():
        if c["phone"]:
            by_phone[digits(c["phone"])].append(cid)
    jobs = last_jobs(idf_rows, lyon_rows, machine_by_id)
    next_visit = {}
    for j in sorted(board, key=lambda j: (j["date"], j["slot"])):
        next_visit.setdefault(j["customer"], {"date": j["date"], "slot": j["slot"], "tech_name": j["tech_name"]})

    callbacks = []
    for number, rows in missed.items():
        rows.sort(key=lambda r: r["date_heure"])
        phone_match = by_phone.get(digits(number), [])
        cid = next((r["client_ref"] for r in rows if r["client_ref"] in customers), None) \
            or (phone_match[0] if len(phone_match) == 1 else None)
        c = customers.get(cid, {})
        if cid in jobs and jobs[cid]["date"] >= rows[0]["date_heure"][:16]:
            continue  # a job was opened since the first missed call: the request got through another way
        callbacks.append({
            "phone": number,
            "queue": rows[-1]["file"],
            "tries": len(rows),
            "last": rows[-1]["date_heure"],
            "wait_max_s": max(int(r["attente_s"] or 0) for r in rows),
            "motif": min((r["motif"] for r in rows), key=MOTIF_RANK.index),
            "customer": cid or "",
            "customer_name": c.get("name", ""),
            "city": c.get("city", ""),
            "agency": c.get("agency") or QUEUE_AGENCY.get(rows[-1]["file"], ""),
            "last_job": jobs.get(cid),
            "next_visit": next_visit.get(cid),
        })
    # New breakdowns first, then the callers who tried most, then the most recent.
    callbacks.sort(key=lambda c: c["last"], reverse=True)
    callbacks.sort(key=lambda c: (MOTIF_RANK.index(c["motif"]), -c["tries"]))
    return callbacks


COMPTA_BOX = "compta@brevane-fc.fr"
# The four reminder steps compta@ already uses, in order (their email subjects).
REMINDER_STEPS = ("Relance facture", "2e relance", "Dernière relance avant mise en demeure", "Mise en demeure")
DEBTORS_SHOWN = 40  # the page lists the biggest debtors; the banner counts them all


def iso_from_ebp(raw):
    """Lyon EBP dates: '15/01/25' or '15/01/2025' -> '2025-01-15'; empty stays empty."""
    raw = raw.strip()
    if not raw:
        return ""
    d, m, y = raw.split("/")
    return f"{'20' + y if len(y) == 2 else y}-{m}-{d}"


def load_invoices(customers):
    """Paris (Sage) and Lyon (EBP) invoices in one shape. 961 Paris invoices carry only the customer's name:
    matched to the CRM by that name, else kept under the name itself."""
    by_name = {c["name"]: cid for cid, c in customers.items()}
    invoices = [{
        "no": r["numero"], "customer": r["client_ref"] or by_name.get(r["client_libelle"], r["client_libelle"]), "nature": r["nature"], "date": r["date_facture"],
        "due": r["date_echeance"], "paid": r["date_reglement"], "ttc": float(r["montant_ttc"]),
        "reminders": as_int(r["nb_relances"]), "visit": r["intervention_id"],
    } for r in load_csv("finance/factures_idf_sage.csv")]
    invoices += [{
        "no": r["N° pièce"], "customer": r["Code client"], "nature": r["Nature"].lower(), "date": iso_from_ebp(r["Date"]),
        "due": iso_from_ebp(r["Echéance"]), "paid": iso_from_ebp(r["Réglée le"]),
        "ttc": parse_french_number(r["Total TTC"]), "reminders": as_int(r["Relances"]), "visit": "",
    } for r in load_csv("finance/factures_lyon_ebp.csv")]
    return invoices


def compta_history(invoice_owner):
    """What compta@ sent: the number of reminder emails, and per customer the address it last wrote to
    (at a chain, the right contact is the one that already gets the reminders, not always the CRM address)."""
    sent, last_address = 0, {}
    for m in iter_jsonl("messagerie/courriels.jsonl"):
        if m["de"] != COMPTA_BOX or not m["objet"].startswith(REMINDER_STEPS):
            continue
        sent += 1
        cid = invoice_owner.get(m["objet"].split()[-1])
        if cid and m["date"] > last_address.get(cid, ("", ""))[0]:
            last_address[cid] = (m["date"], m["a"])
    return sent, {cid: address for cid, (_, address) in last_address.items()}


def contract_doubt(invoice, idf_jobs, machine_by_id, contracts):
    """The contract tier when a Paris visit was billed with no contract although parc (authoritative) puts the machine
    under one: the customer will answer "nous sommes sous contrat" (compta@ got 421 such replies). Fix the invoice
    before chasing it. Lyon invoices carry no visit id, so they are not checked."""
    job = idf_jobs.get(invoice["visit"])
    if not job or job["contrat_id"]:
        return ""
    contract = contracts.get((machine_by_id.get(job["equipement_id"]) or {}).get("contract"))
    return contract["tier"] if contract else ""


def build_unpaid(customers, idf_rows, machine_by_id, contracts):
    """Customers with invoices unpaid and past due on Monday 1 Dec, biggest debt first, one reminder per customer
    for all their invoices. Totals match DATA_MAP §2 B: €1.52M Paris + €0.42M Lyon overdue."""
    today = BOARD_DAY.isoformat()
    invoices = load_invoices(customers)
    reminders_sent, address = compta_history({i["no"]: i["customer"] for i in invoices})
    idf_jobs = {r["intervention_id"]: r for r in idf_rows}
    by_customer = defaultdict(list)
    for i in invoices:
        if not i["paid"] and i["due"] < today:
            days = (BOARD_DAY - date.fromisoformat(i["due"])).days
            by_customer[i["customer"]].append({
                "no": i["no"], "date": i["date"], "nature": i["nature"], "ttc": i["ttc"], "due": i["due"],
                "days_late": days, "reminders": i["reminders"],
                "contract_doubt": contract_doubt(i, idf_jobs, machine_by_id, contracts),
            })
    debtors = []
    for cid, items in by_customer.items():
        items.sort(key=lambda i: -i["days_late"])
        c = customers.get(cid, {})
        to_chase = [i for i in items if not i["contract_doubt"]]
        debtors.append({
            "customer": cid, "name": c.get("name", cid), "group": c.get("group", ""), "city": c.get("city", ""),
            "agency": c.get("agency", ""), "contact": c.get("contact", ""),
            "to": address.get(cid) or c.get("email", ""),
            "total": round(sum(i["ttc"] for i in items), 2),
            "to_chase": round(sum(i["ttc"] for i in to_chase), 2),
            "oldest_days": items[0]["days_late"],
            # Next step: one past the furthest step already sent, at most the formal notice.
            "step": min(max((i["reminders"] for i in to_chase), default=0), len(REMINDER_STEPS) - 1),
            "invoices": items,
        })
    debtors.sort(key=lambda d: -d["total"])
    overdue = [i for d in debtors for i in d["invoices"]]
    doubts = [i for i in overdue if i["contract_doubt"]]
    summary = {
        "total": round(sum(i["ttc"] for i in overdue)),
        "paris": round(sum(i["ttc"] for i in overdue if i["no"].startswith("FA"))),
        "lyon": round(sum(i["ttc"] for i in overdue if i["no"].startswith("LY"))),
        "over_180": round(sum(i["ttc"] for i in overdue if i["days_late"] > 180)),
        "debtors": len(debtors), "invoices": len(overdue),
        "doubts": len(doubts), "doubts_total": round(sum(i["ttc"] for i in doubts)),
        "reminders_sent": reminders_sent,
    }
    to_fix = sorted(({**i, "name": d["name"], "city": d["city"]} for d in debtors for i in d["invoices"]
                     if i["contract_doubt"]), key=lambda i: -i["ttc"])
    return {"summary": summary, "debtors": debtors[:DEBTORS_SHOWN], "to_fix": to_fix}


def main():
    idf_rows = load_csv("interventions/interventions_idf.csv")
    lyon_rows = load_csv("interventions/interventions_lyon.csv")
    parc_rows = load_csv("parc/parc_equipements.csv")

    customers, email_index = build_customers(count_breakdowns(idf_rows, lyon_rows))
    machines = build_machines(parc_rows)
    machine_by_id = {m["id"]: m for ms in machines.values() for m in ms}
    contracts = build_contracts()
    technicians = build_technicians()
    parts, warehouses, vans = build_stock()
    roster = build_roster()
    board = build_board(machine_by_id, parts, warehouses, vans, technicians, roster, contracts, customers)

    brain = {
        "customers": customers,
        "email_index": email_index,
        "sender_history": build_sender_history(idf_rows, lyon_rows),
        "machines": machines,
        "contracts": contracts,
        "technicians": technicians,
        "part_stats": build_part_stats(idf_rows, machine_by_id),
        "fault_codes": build_fault_codes(idf_rows),
        "parts": parts,
        "warehouses": warehouses,
        "vans": vans,
        "roster": roster,
        "board": board,
        "inbox": build_inbox(),
        "callbacks": build_callbacks(customers, idf_rows, lyon_rows, machine_by_id, board),
        "unpaid": build_unpaid(customers, idf_rows, machine_by_id, contracts),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(brain, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print_checks(brain)


def print_checks(brain):
    """Figures to compare with DATA_MAP.md, so a wrong join shows up at once."""
    unpaid = brain["unpaid"]["summary"]
    print(f"overdue on 1 Dec: {unpaid['total']:,} € (expect ~1.94M: {unpaid['paris']:,} Paris + {unpaid['lyon']:,} Lyon), "
          f"{unpaid['over_180']:,} € over 180 days (expect ~715k), {unpaid['debtors']} customers, "
          f"{unpaid['reminders_sent']} reminders sent (expect 16,864 = 9,066 + 4,685 + 2,045 + 1,068), {unpaid['doubts']} invoices to fix first")
    board = brain["board"]
    waiting = [j for j in board if j["status"] == "en_attente_piece"]
    fixes = Counter(j["fix_today"]["kind"] for j in waiting)
    flags = Counter(f for j in board for f in j["sales_flags"])
    demo_machines = brain["machines"].get("CLI-12470", [])
    vans_with_probe = sorted(t for t, held in brain["vans"].items() if "SONDE-UNI-100" in held)
    print(f"customers {len(brain['customers'])}, machines {sum(map(len, brain['machines'].values()))}, "
          f"technicians {len(brain['technicians'])}, vans {len(brain['vans'])}")
    print(f"planned jobs {len(board)} (expect 190), waiting for a part {len(waiting)} (expect 43)")
    print(f"  fix today: {fixes['warehouse']} own warehouse + {fixes['van']} colleague's van "
          f"= {fixes['warehouse'] + fixes['van']}; {fixes['transfer']} other site's warehouse; {fixes['order']} to order")
    print(f"  sales flags: leak check {flags['leak_check']}, contract offer {flags['contract']}, R404A {flags['r404a']}")
    display_case = next((m for m in demo_machines if m["id"] == "EQ-133265"), {})
    print(f"CLI-12470: {len(demo_machines)} machines (expect 11), "
          f"EQ-133265 contract {display_case.get('contract')} (expect CT-IDF-0335)")
    print(f"Polarys display case frost (FROID-03): {brain['part_stats'].get('FROID-03|Polarys|Refrigerated display case', [])[:3]} "
          f"(expect SONDE-UNI-100 x12, REGUL-POL-100 x9)")
    print(f"  SONDE-UNI-100 in E048's van: {'E048' in vans_with_probe}; "
          f"REGUL-POL-100 in warehouses: {brain['warehouses'].get('REGUL-POL-100')} (expect 3 in Gennevilliers)")
    print(f"inbox {len(brain['inbox'])} emails, demo email M015198 present: "
          f"{any(e['id'] == 'M015198' for e in brain['inbox'])}")
    calls = brain["callbacks"]
    print(f"callbacks {len(calls)} numbers, {sum(c['tries'] for c in calls)} unanswered calls, "
          f"{sum(1 for c in calls if c['customer'])} known customers, "
          f"{sum(1 for c in calls if c['motif'] == 'nouvelle_panne')} new breakdowns")
    print(f"brain size {OUT.stat().st_size / 1e6:.1f} MB (expect < 10)")


if __name__ == "__main__":
    main()
