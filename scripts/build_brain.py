"""Build brain/brain.json from the raw dataset in data/.

Run on a laptop that has data/ (it is git-ignored):  python scripts/build_brain.py
The app only reads the JSON this writes, so it needs no pandas and no raw files.
"""
import json
from collections import defaultdict
from pathlib import Path

from load import iter_jsonl, load_csv, parse_french_number

OUT = Path(__file__).resolve().parent.parent / "brain" / "brain.json"
SAV_BOXES = {"sav@brevane-fc.fr", "sav-lyon@brevane-fc.fr"}
INBOX_FROM, INBOX_TO = "2026-11-16", "2026-11-30"


def clean_siret(raw):
    return (raw or "").replace(" ", "").replace("\u00a0", "")


def build_customers():
    """Paris (Sellsy, CLI-…) and Lyon (EBP, 411LY…) customers in one shape."""
    customers, email_index = {}, defaultdict(list)
    for r in load_csv("crm/clients_idf_sellsy.csv"):
        customers[r["id_client"]] = {
            "name": r["raison_sociale"],
            "group": r["enseigne_groupe"],
            "city": r["ville"],
            "siret": clean_siret(r["siret"]),
            "contact": r["contact_principal"],
            "phone": r["telephone"],
            "email": r["email"].strip().lower(),
            "agency": "Gennevilliers",
        }
        if r["email"].strip():
            email_index[r["email"].strip().lower()].append(r["id_client"])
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
        }
    return customers, dict(email_index)


def build_machines():
    """Machines per customer. parc is the source of truth for each machine's contract."""
    machines = defaultdict(list)
    for r in load_csv("parc/parc_equipements.csv"):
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


def build_board():
    """The 190 jobs planned for 1–5 Dec 2026, as the dispatcher sees them."""
    return [
        {
            "id": r["planif_id"],
            "date": r["date_prevue"],
            "slot": r["creneau_prevu"],
            "agency": r["agence"],
            "customer": r["client_ref"],
            "customer_name": r["client_nom"],
            "machine": r["equipement_id"],
            "type": r["type"],
            "priority": r["priorite"],
            "tech": r["technicien"],
            "status": r["statut"],
            "part": r["piece_attendue"],
            "notes": r["notes_dispatch"],
        }
        for r in load_csv("interventions/interventions_planifiees.csv")
    ]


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


def main():
    customers, email_index = build_customers()
    brain = {
        "customers": customers,
        "email_index": email_index,
        "machines": build_machines(),
        "contracts": build_contracts(),
        "technicians": build_technicians(),
        "board": build_board(),
        "inbox": build_inbox(),
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(brain, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print_checks(brain)


def print_checks(brain):
    """Figures that must match DATA_MAP.md, so a wrong join shows up at once."""
    board = brain["board"]
    waiting = [j for j in board if j["status"] == "en_attente_piece"]
    demo_customer = brain["machines"].get("CLI-15670", [])
    demo_email = next((e for e in brain["inbox"] if e["id"] == "M015198"), None)
    print(f"customers {len(brain['customers'])}, machines {sum(map(len, brain['machines'].values()))}")
    print(f"planned jobs {len(board)} (expect 190), waiting for a part {len(waiting)} (expect 43)")
    print(f"CLI-15670 machines {len(demo_customer)} (expect 7), "
          f"contracts {[m['contract'] for m in demo_customer if m['contract']]} (expect none)")
    print(f"inbox {len(brain['inbox'])} emails, demo email M015198 present: {demo_email is not None}")
    print(f"technicians {len(brain['technicians'])}, brain size {OUT.stat().st_size / 1e6:.1f} MB (expect < 10)")


if __name__ == "__main__":
    main()
