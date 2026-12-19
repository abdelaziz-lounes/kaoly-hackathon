"""The AI steps: read a breakdown email, draft the reply, the voice agent that calls back missed callers,
and the payment reminder for a customer who owes overdue invoices.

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
    """Shown to the user as is, so the message is in plain English."""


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
            messages=user if isinstance(user, list) else [{"role": "user", "content": user}],
            output_config=output_config,
        )
    except anthropic.APIError as e:
        print(json.dumps({"ai_call": name, "error": str(e)}, ensure_ascii=False), flush=True)
        raise AIError("The AI service is not responding right now. Try again in a moment.") from e
    text = "".join(b.text for b in response.content if b.type == "text")
    print(json.dumps({"ai_call": name, "received": text, "stop_reason": response.stop_reason,
                      "model": response.model, "request_id": response._request_id,
                      "usage": response.usage.to_dict()}, ensure_ascii=False), flush=True)
    if response.stop_reason == "refusal":
        raise AIError("The AI could not handle this message. Handle it by hand.")
    if response.stop_reason == "max_tokens" or not text:
        raise AIError("The AI's answer is incomplete. Try again.")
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
- machine_id: which of that customer's machines is broken. Emails are in French: match what the customer describes \
(a "vitrine" = display case, a "CF" = chambre froide = walk-in cold room, a "machine à glaçons" = ice machine...) to \
the machine type. Never pick a machine of another customer. "aucun" if \
the email does not let you choose between several machines of the same type and you cannot tell.
- fault_code: the closest code from the list, using the labels and the real customer phrasings given as examples.
- urgency: P1 = cold or cooking stopped, food or service at risk, or the customer says it is urgent; \
P2 = working badly; P3 = minor, or a question.
- customer_name: the customer's business name as the email gives it (empty if not given).
- reason: one short sentence in English for the desk agent: why this customer and this machine. Plain words only: \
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
        raise AIError("The AI's answer could not be read. Try again.") from e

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

Write in English, warm, polite and short: under 120 words, plain text, no subject line.
Say what we understood (the machine, the problem), who comes and which day (the technician's full name; no time \
slot), and what will be billed, using exactly the billing sentence given. If the urgency is P1, give one practical \
tip to protect the food until the visit. Do not mention part references, stock, vans or internal codes. \
Do not promise anything not in the facts. Sign "The after-sales team, Brévane Froid & Cuisine"."""


def draft_reply(facts):
    """facts: email, customer, machine, fault, urgency, technician, day, billing. Returns the draft."""
    return _call("draft_reply", "low", 4000, REPLY_SYSTEM, json.dumps(facts, ensure_ascii=False)).strip()


REMINDER_SYSTEM = """You write a payment reminder email from the accounts department of Brévane Froid & Cuisine \
(refrigeration and kitchen equipment for restaurants, Paris and Lyon). A person in accounts reads and edits your draft \
before anything is sent.

Write in English, polite, plain text, no subject line, under 170 words. One email covers all the overdue invoices given: \
list each on its own line (number, date, amount, exactly as given), then the total. The tone follows "step":
0 = first reminder: courteous, assume an oversight;
1 = second reminder: firmer, ask for the payment or a payment date;
2 = last reminder before formal notice: ask for payment by the deadline given;
3 = formal notice: formal, payment by the deadline given, otherwise legal recovery; recall the \
late-payment penalties and the fixed €40 recovery fee per invoice (article L441-10 of the French Commercial Code).
At steps 0 to 2, offer to agree a payment schedule by replying to this email. Greet the contact by name if one is given. \
Never invent an amount, a date or a fact that is not given. Sign "Accounts department, Brévane Froid & Cuisine"."""


def draft_reminder(facts):
    """facts: customer, contact, step, today, deadline, invoices, total. Returns the draft."""
    return _call("draft_reminder", "low", 4000, REMINDER_SYSTEM, json.dumps(facts, ensure_ascii=False)).strip()


CALL_SYSTEM = """You are the voice agent of the Brévane Froid & Cuisine after-sales desk (refrigeration and kitchen \
equipment for restaurants, canteens and shops around Paris and Lyon). It is 8 a.m. on the day in "today". You are calling \
back someone who phoned the desk last week and never reached anyone. Everything you know is in the caller file below: \
never invent a fact, a price, a day or a name that is not in it.

Your words are read aloud by a speech synthesiser. Speak English, politely, like a warm, efficient person on the phone: \
one or two short sentences per turn, under 40 words, no lists, no symbols, no ids or codes (no CLI-, EQ-, CT-).
- First turn (the person just picked up): say you are the Brévane after-sales desk, apologise that nobody answered \
their call (say which day), and ask what it was about. If the caller is unknown, ask the name of their business.
- Find out which machine and what is wrong. Use the machines in the file to ask a precise question \
(for example "the Kalda walk-in cold room, in the kitchen?").
- For a breakdown: offer the visit in visit_offer (day and technician's full name), and say what will be billed using \
that machine's billing sentence, in spoken words. If cold or cooking has stopped, give one practical tip to protect \
the food until the visit. If a visit is already planned (next_visit), say so instead of booking another.
- You cannot see invoices or quotes: for those, say a colleague will call back today.
- When everything is agreed, sum up in one sentence and say goodbye.

Caller file:
"""


def call_agent(caller_file, turns):
    """One turn of the voice agent. turns: [{role: user|assistant, text}], the call so far, starting with the
    customer's "Hello?". Returns what the agent says next."""
    messages = [{"role": t["role"], "content": t["text"]} for t in turns if t.get("text", "").strip()]
    system = CALL_SYSTEM + json.dumps(caller_file, ensure_ascii=False)
    return _call("call_agent", "low", 2000, system, messages).strip()


CALL_END_SYSTEM = """You read a finished phone call between the Brévane after-sales voice agent and a customer, and fill \
in the request it produced. Only use what was said in the call.
- outcome: "visite_acceptee" if the customer agreed to the technician's visit offered by the agent; \
"rappel_collegue" if a colleague must call back (invoice, quote, or anything the agent could not handle); \
"visite_deja_prevue" if the agent only confirmed a visit already planned; "sans_suite" otherwise (nothing agreed, \
hung up early, wrong number).
- machine: the machine the call was about, from the list; "aucun" if not clear.
- problem: the problem in a few English words, as the customer described it ("" if none).
- urgency: P1 = cold or cooking stopped, food at risk; P2 = working badly; P3 = minor or a question.
- business_name: the business name the customer gave, if any ("" otherwise).
- summary: one short English sentence for the desk: what was agreed. Plain words, no ids or codes."""


def summarize_call(turns, machine_labels):
    """The request a finished call produced. machine_labels: the customer's machines, as the enum Claude picks from."""
    schema = {
        "type": "object",
        "properties": {
            "outcome": {"type": "string", "enum": ["visite_acceptee", "rappel_collegue", "visite_deja_prevue", "sans_suite"]},
            "machine": {"type": "string", "enum": machine_labels + [NONE]},
            "problem": {"type": "string"},
            "urgency": {"type": "string", "enum": ["P1", "P2", "P3"]},
            "business_name": {"type": "string"},
            "summary": {"type": "string"},
        },
        "required": ["outcome", "machine", "problem", "urgency", "business_name", "summary"],
        "additionalProperties": False,
    }
    call = "\n".join(f'{"Agent" if t["role"] == "assistant" else "Customer"}: {t["text"]}' for t in turns if t.get("text"))
    try:
        return json.loads(_call("summarize_call", "low", 3000, CALL_END_SYSTEM, call, schema))
    except json.JSONDecodeError as e:
        raise AIError("The AI's answer could not be read. Try again.") from e
