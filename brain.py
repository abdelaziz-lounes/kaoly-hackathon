"""Plain lookups on brain/brain.json (built by scripts/build_brain.py). No AI here."""
import json
from pathlib import Path

BRAIN = json.loads((Path(__file__).parent / "brain" / "brain.json").read_text(encoding="utf-8"))


def summary():
    """Headline counts for the home page, straight from the dataset."""
    board = BRAIN["board"]
    return {
        "customers": len(BRAIN["customers"]),
        "machines": sum(len(m) for m in BRAIN["machines"].values()),
        "jobs": len(board),
        "waiting": sum(1 for j in board if j["status"] == "en_attente_piece"),
        "inbox": len(BRAIN["inbox"]),
    }


def inbox():
    return BRAIN["inbox"]
