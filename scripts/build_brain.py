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
    "FROID-01": "Plus de froid",
    "FROID-02": "La température monte",
    "FROID-03": "Givre sur l'évaporateur",
    "FROID-04": "Ventilateur bruyant",
    "FROID-05": "Flaque d'eau (dégivrage)",
    "GLACE-01": "Machine à glaçons : plus de glace",
    "GLACE-02": "Machine à glaçons : glaçons mal formés",
    "EAU-01": "Fuite d'eau",
    "EAU-02": "Ne vidange plus",
    "CHAUD-01": "Ne chauffe plus",
    "ELEC-01": "Ne s'allume plus / disjoncte",
    "MECA-01": "Porte qui ferme mal",
    "MECA-02": "Vibrations, bruit mécanique",
    "AUTRE": "Autre panne",
}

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
            "type": r["type"],
            "brand": r["marque"],
            "model": r["modele"],
            "place": r["localisation"],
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
        r["ref"]: {"label": r["libelle"], "family": r["famille"], "brand": r["marque"],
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
        "board": build_board(machine_by_id, parts, warehouses, vans, technicians, roster, contracts, customers),
        "inbox": build_inbox(),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(brain, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print_checks(brain)


def print_checks(brain):
    """Figures to compare with DATA_MAP.md, so a wrong join shows up at once."""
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
    print(f"Polarys display case frost (FROID-03): {brain['part_stats'].get('FROID-03|Polarys|Vitrine réfrigérée', [])[:3]} "
          f"(expect SONDE-UNI-100 x12, REGUL-POL-100 x9)")
    print(f"  SONDE-UNI-100 in E048's van: {'E048' in vans_with_probe}; "
          f"REGUL-POL-100 in warehouses: {brain['warehouses'].get('REGUL-POL-100')} (expect 3 in Gennevilliers)")
    print(f"inbox {len(brain['inbox'])} emails, demo email M015198 present: "
          f"{any(e['id'] == 'M015198' for e in brain['inbox'])}")
    print(f"brain size {OUT.stat().st_size / 1e6:.1f} MB (expect < 10)")


if __name__ == "__main__":
    main()
