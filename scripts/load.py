"""Read the Brévane dataset in data/ (Paris and Lyon files use different formats).

Copied from the organisers' data-room/examples/load_data.py, standard library only.
"""
import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Lyon exports come from EBP: ";" separator, UTF-8 with BOM, French numbers.
LYON_SEMICOLON_FILES = {
    "crm/clients_lyon_ebp.csv",
    "finance/factures_lyon_ebp.csv",
    "interventions/interventions_lyon.csv",
}


def parse_french_number(raw):
    """'1 140,00' -> 1140.0; empty or unreadable -> None."""
    if raw is None:
        return None
    cleaned = str(raw).replace("\u00a0", "").replace(" ", "").replace(",", ".").strip()
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def load_csv(rel_path):
    """Rows of a CSV in data/ as dicts, with the right separator for Paris or Lyon."""
    delimiter = ";" if rel_path in LYON_SEMICOLON_FILES else ","
    with open(DATA_DIR / rel_path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def iter_jsonl(rel_path):
    """Records of a JSONL file in data/, one at a time."""
    with open(DATA_DIR / rel_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)
