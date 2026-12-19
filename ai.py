"""The only two AI steps: read a breakdown email, and draft the French reply.

Everything else (customers, parts, stock, technicians, contracts) is a plain lookup in brain.py.
Both calls log what they send and receive to stdout, which shows up in the Vercel logs.
"""
import json
import os
from functools import lru_cache
from pathlib import Path

import anthropic

MODEL = "claude-opus-5-5"
# If the model declines a request for safety reasons, the API re-runs it on a fallback model it chooses.
BETAS = ["server-side-fallback-2026-07-01"]
NONE = "aucun"


class AIError(Exception):
    """Shown to the user as is, so the message is in French."""


def _load_dotenv():
    """Local runs read ANTHROPIC_API_KEY from .env (git-ignored). On Vercel it is a project variable."""
    env = Path(__file__).parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not line.lstrip().startswith("#") and value.strip():
                os.environ.setdefault(key.strip(), value.strip())


@lru_cache(maxsize=1)
def _client():
    _load_dotenv()
    # Vercel stops the function at 60 s: one retry, 45 s per attempt at most.
    return anthropic.Anthropic(timeout=45.0, max_retries=1)


def _call(name, effort, max_tokens, system, user, schema=None):
    output_config = {"effort": effort}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    print(json.dumps({"ai_call": name, "sent": {"system": system, "user": user}}, ensure_ascii=False), flush=True)
    try:
        response = _client().beta.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            betas=BETAS,
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config=output_config,
        )
    except anthropic.APIError as e:
        print(json.dumps({"ai_call": name, "error": str(e)}, ensure_ascii=False), flush=True)
        raise AIError("Le service d'IA ne répond pas pour le moment. Réessayez dans un instant.") from e
    text = "".join(b.text for b in response.content if b.type == "text")
    print(json.dumps({"ai_call": name, "received": text, "stop_reason": response.stop_reason,
                      "model": response.model, "request_id": response._request_id,
                      "usage": response.usage.to_dict()}, ensure_ascii=False), flush=True)
    if response.stop_reason == "refusal":
        raise AIError("L'IA n'a pas pu traiter ce message. Traitez-le à la main.")
    if response.stop_reason == "max_tokens" or not text:
        raise AIError("La réponse de l'IA est incomplète. Réessayez.")
    return text


READ_SYSTEM = """You work at the after-sales desk of Brévane Froid & Cuisine, a company that installs and repairs \
refrigeration and kitchen equipment for restaurants in Paris and Lyon.

A customer email arrives. You get the email and the customers it may come from, each with the machines we have \
installed there. Decide:
- customer_id: which candidate wrote. Use the business name in the subject or body, the signature (a candidate's \
contact), the place, the machine mentioned. past_requests says how many earlier requests from this same address were \
about that candidate: a hint, weaker than all of these, because one address can serve several sites. If several \
candidates still fit, choose the one with the most past_requests and say in reason that the desk must confirm it. \
"aucun" only if nothing points to any candidate.
- machine_id: which of that customer's machines is broken. Match what the customer describes (a "vitrine", a "CF" = \
chambre froide, a "machine à glaçons"...) to the machine type. Never pick a machine of another customer. "aucun" if \
the email does not let you choose between several machines of the same type and you cannot tell.
- fault_code: the closest code from the list, using the labels and the real customer phrasings given as examples.
- urgency: P1 = cold or cooking stopped, food or service at risk, or the customer says it is urgent; \
P2 = working badly; P3 = minor, or a question.
- customer_name: the customer's business name as the email gives it (empty if not given).
- reason: one short sentence in French for the desk agent: why this customer and this machine. Plain words only: \
no ids or codes (no CLI-…, EQ-…, fault codes).

Emails are short and messy (capitals, typos, "ventilo" = ventilateur, "CF" = chambre froide). Reminders \
("relance", "toujours personne") are about an earlier breakdown: read them the same way."""


def read_email(email, candidates, fault_codes):
    """email: {from, subject, body}. candidates: [{id, name, city, contact, past_requests, machines: [...]}].

    Returns {customer_id, machine_id, fault_code, urgency, customer_name, reason}; ids are None when Claude
    could not choose. The schema only allows ids from the candidates, so Claude cannot invent one.
    """
    customer_ids = [c["id"] for c in candidates]
    machine_ids = [m["id"] for c in candidates for m in c["machines"]]
    schema = {
        "type": "object",
        "properties": {
            "customer_id": {"type": "string", "enum": customer_ids + [NONE]},
            "machine_id": {"type": "string", "enum": machine_ids + [NONE]},
            "fault_code": {"type": "string", "enum": list(fault_codes)},
            "urgency": {"type": "string", "enum": ["P1", "P2", "P3"]},
            "customer_name": {"type": "string"},
            "reason": {"type": "string"},
        },
        "required": ["customer_id", "machine_id", "fault_code", "urgency", "customer_name", "reason"],
        "additionalProperties": False,
    }
    codes = {code: {"label": f["label"], "examples": f["examples"]} for code, f in fault_codes.items()}
    user = json.dumps({"email": email, "candidates": candidates, "fault_codes": codes}, ensure_ascii=False)
    try:
        data = json.loads(_call("read_email", "medium", 8000, READ_SYSTEM, user, schema))
    except json.JSONDecodeError as e:
        raise AIError("La réponse de l'IA est illisible. Réessayez.") from e

    # Keep the machine only if it belongs to the chosen customer.
    owner = {m["id"]: c["id"] for c in candidates for m in c["machines"]}
    cid = None if data["customer_id"] == NONE else data["customer_id"]
    mid = None if data["machine_id"] == NONE else data["machine_id"]
    if mid and cid is None:
        cid = owner[mid]
    if mid and owner[mid] != cid:
        mid = None
    return {**data, "customer_id": cid, "machine_id": mid}


REPLY_SYSTEM = """You write the reply of the Brévane Froid & Cuisine after-sales desk to a customer who reported a \
breakdown. A person at the desk will read and edit your draft before anything is sent.

Write in French, "vous", warm and short: under 120 words, plain text, no subject line.
Say what we understood (the machine, the problem), who comes and which day (the technician's full name; no time \
slot), and what will be billed, using exactly the billing sentence given. If the urgency is P1, give one practical \
tip to protect the food until the visit. Do not mention part references, stock, vans or internal codes. \
Do not promise anything not in the facts. Sign "Le service après-vente Brévane Froid & Cuisine"."""


def draft_reply(facts):
    """facts: email, customer, machine, fault, urgency, technician, day, billing. Returns the French draft."""
    return _call("draft_reply", "low", 4000, REPLY_SYSTEM, json.dumps(facts, ensure_ascii=False)).strip()
