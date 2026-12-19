"""Brévane after-sales desk: FastAPI app served by Vercel (see docs/ARCHITECTURE.md)."""
import json
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from pydantic import AliasChoices, BaseModel, Field

import ai
import brain
import triage

app = FastAPI(title="Brévane – bureau SAV")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def euros(amount, cents=False):
    """1234.5 -> '1 234 €', or '1 234,50 €' with cents (French format)."""
    return (f"{amount:,.2f}" if cents else f"{amount:,.0f}").replace(",", "\u00a0").replace(".", ",") + "\u00a0€"


templates.env.filters["euros"] = euros
templates.env.filters["num"] = lambda n: f"{n:,}".replace(",", "\u00a0")


@app.get("/")
def desk(request: Request):
    return templates.TemplateResponse(
        request, "desk.html", {"inbox": brain.inbox()}
    )


DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


@app.get("/board")
def board(request: Request):
    """Monday board: the jobs waiting for a part, and where that part already is today."""
    waiting = [dict(j) for j in brain.BRAIN["board"] if j["status"] == "en_attente_piece"]  # copies: we add "day"
    # Fixable today first (warehouse, colleague's van, transfer, then order); within each, P1 first, then by day.
    way = {"warehouse": 0, "van": 1, "transfer": 2, "order": 3}
    waiting.sort(key=lambda j: (way[j["fix_today"]["kind"]], j["priority"], j["date"], j["slot"]))
    for j in waiting:  # "mardi 2/12": the page speaks in days, not ISO dates
        d = date.fromisoformat(j["date"])
        j["day"] = f'{DAYS[d.weekday()]} {d.day}/{d.month}'
    kinds = [j["fix_today"]["kind"] for j in waiting]
    counts = {k: kinds.count(k) for k in ("warehouse", "van", "transfer", "order")}
    offers = sales_offers()
    return templates.TemplateResponse(
        request, "board.html",
        {"fixable_jobs": [j for j in waiting if j["fix_today"]["kind"] in ("warehouse", "van")],
         "other_jobs": [j for j in waiting if j["fix_today"]["kind"] in ("transfer", "order")],
         "jobs": waiting, "counts": counts, "fixable": counts["warehouse"] + counts["van"],
         "offers": offers, "offer_counts": {k: len(v) for k, v in offers.items()},
         "offer_jobs": sum(1 for j in brain.BRAIN["board"] if j["sales_flags"]),
         "total_jobs": len(brain.BRAIN["board"])},
    )


@app.get("/rappels")
def callbacks(request: Request):
    """Callers of 16–30 Nov who never reached anyone, to call back on Monday 1 Dec (built in build_brain.py)."""
    calls = brain.BRAIN["callbacks"]
    return templates.TemplateResponse(
        request, "rappels.html",
        {"calls": calls, "unanswered": sum(c["tries"] for c in calls),
         "known": sum(1 for c in calls if c["customer"]),
         "new_breakdowns": sum(1 for c in calls if c["motif"] == "nouvelle_panne")},
    )


@app.get("/agent")
def voice_agent(request: Request, phone: str = ""):
    """Voice agent: Claude calls back a missed caller, out loud in the browser, from the caller's file."""
    calls = brain.BRAIN["callbacks"]
    chosen = brain.callback(phone) or calls[0]
    return templates.TemplateResponse(request, "agent.html", {"calls": calls, "chosen": chosen})


# The four reminder steps compta@ already uses (build_brain.py REMINDER_STEPS), as email subjects.
REMINDER_STEPS = ["Relance", "2e relance", "Dernière relance avant mise en demeure", "Mise en demeure"]
UNPAID_DAY = date(2026, 12, 1)  # the dataset's Monday, as BOARD_DAY in build_brain.py


@app.get("/impayes")
def unpaid(request: Request):
    """Customers owing overdue invoices on Monday 1 Dec, biggest debt first (built in build_brain.py, build_unpaid)."""
    return templates.TemplateResponse(request, "impayes.html", {**brain.BRAIN["unpaid"], "steps": REMINDER_STEPS})


# Leak-check price per visit (issue #12): Paris = Gennevilliers, Lyon = Vénissieux.
LEAK_CHECK_PRICE = {"Gennevilliers": 145, "Vénissieux": 135}


def sales_offers():
    """'While you're there' offers on this week's planned jobs, grouped by kind, from board[].sales_flags.
    A salesperson approves each one; nothing is sent."""
    offers = {"leak_check": [], "contract": [], "r404a": []}
    for job in sorted(brain.BRAIN["board"], key=lambda j: (j["date"], j["slot"])):
        for flag in job["sales_flags"]:
            offers[flag].append({
                "id": f'{job["id"]}-{flag}', "job": job,
                "price": LEAK_CHECK_PRICE[job["agency"]] if flag == "leak_check" else None,
                "breakdowns": brain.BRAIN["customers"][job["customer"]]["breakdowns_24m"],
            })
    return offers


# ---------- API (owner A): the page calls these with fetch() ----------

class TriageIn(BaseModel):
    """An inbox email id, or a pasted email. The desk page's paste form names the sender field "from"."""
    email_id: str | None = None
    sender: str = Field("", validation_alias=AliasChoices("sender", "from"))
    subject: str = ""
    body: str = ""


@app.post("/api/triage")
def api_triage(payload: TriageIn):
    if not payload.email_id and not payload.body.strip():
        raise HTTPException(422, "Choisissez un message ou collez-en un.")
    try:
        return triage.run(payload.email_id, payload.sender, payload.subject, payload.body)
    except triage.NotFound as e:
        raise HTTPException(404, str(e))
    except ai.AIError as e:
        raise HTTPException(502, str(e))


class ApproveIn(BaseModel):
    """The card /api/triage returned, with the machine and the reply the person chose.
    The other card fields (contract, billing, ...) are ignored."""
    email: dict | None = None
    customer: dict | None = None
    technician: dict | None = None
    machine_id: str | None = None
    parts: list[dict] = []
    reply: str = ""


@app.post("/api/approve")
def api_approve(card: ApproveIn):
    """Human in the loop: the person approved the request. Demo: we log it; nothing is sent."""
    approved = {
        "email_id": (card.email or {}).get("id"),
        "customer_id": (card.customer or {}).get("id"),
        "machine_id": card.machine_id,
        "technician_id": (card.technician or {}).get("id"),
        "parts": [p.get("ref") for p in card.parts],
        "reply": card.reply,
    }
    print(json.dumps({"approved": approved}, ensure_ascii=False), flush=True)
    return {"status": "enregistré (démo)", "sent": False}


class CallIn(BaseModel):
    """The call so far: [{role: user|assistant, text}], starting with the customer's "Allô ?"."""
    phone: str
    turns: list[dict] = []


@app.post("/api/call")
def api_call(payload: CallIn):
    file = brain.caller_file(payload.phone)
    if file is None:
        raise HTTPException(404, "Numéro inconnu dans la liste des appels à rappeler.")
    turns = payload.turns[-20:] or [{"role": "user", "text": "Allô ?"}]
    if turns[0].get("role") != "user":
        turns = [{"role": "user", "text": "Allô ?"}] + turns
    try:
        return {"say": ai.call_agent(file, turns)}
    except ai.AIError as e:
        raise HTTPException(502, str(e))


# A call is successful when it leaves something to do: a visit agreed, or a colleague to call back.
SUCCESS = {"visite_acceptee", "rappel_collegue"}


@app.post("/api/call/end")
def api_call_end(payload: CallIn):
    """Hang-up: Claude reads the call; a successful call is stored as a request.
    Like /api/approve, no database: the request goes to the logs, and the page keeps it in localStorage."""
    c = brain.callback(payload.phone)
    if c is None:
        raise HTTPException(404, "Numéro inconnu dans la liste des appels à rappeler.")
    if not any(t.get("role") == "user" and t.get("text", "").strip() not in ("", "Allô ?") for t in payload.turns):
        return {"stored": False, "outcome": "sans_suite", "request": None}
    labels = [brain.machine_label(m) for m in brain.machines(c["customer"])] if c["customer"] else []
    try:
        summary = ai.summarize_call(payload.turns[-40:], labels)
    except ai.AIError as e:
        raise HTTPException(502, str(e))
    if summary["outcome"] not in SUCCESS:
        return {"stored": False, "outcome": summary["outcome"], "request": None, "summary": summary["summary"]}
    request = brain.call_request(payload.phone, summary)
    print(json.dumps({"call_request": request, "turns": payload.turns}, ensure_ascii=False), flush=True)
    return {"stored": True, "outcome": summary["outcome"], "request": request}


class ReminderIn(BaseModel):
    customer: str
    to: str = ""
    subject: str = ""
    body: str = ""


@app.post("/api/relance")
def api_reminder(payload: ReminderIn):
    """Claude drafts one reminder for all of a customer's overdue invoices, at the step reached. Invoices billed with
    no contract while the machine is under one are left out: they must be corrected, not chased."""
    d = brain.debtor(payload.customer)
    if d is None:
        raise HTTPException(404, "Client inconnu dans la liste des impayés.")
    invoices = [i for i in d["invoices"] if not i["contract_doubt"]]
    if not invoices:
        raise HTTPException(422, "Toutes les factures de ce client sont à corriger avant de relancer.")
    facts = {
        "customer": d["name"], "contact": d["contact"], "step": d["step"],
        "today": UNPAID_DAY.strftime("%d/%m/%Y"), "deadline": (UNPAID_DAY + timedelta(days=8)).strftime("%d/%m/%Y"),
        "invoices": [{"number": i["no"], "date": date.fromisoformat(i["date"]).strftime("%d/%m/%Y"),
                      "amount": euros(i["ttc"], cents=True) + " TTC", "days_late": i["days_late"]} for i in invoices],
        "total": euros(sum(i["ttc"] for i in invoices), cents=True) + " TTC",
    }
    try:
        body = ai.draft_reminder(facts)
    except ai.AIError as e:
        raise HTTPException(502, str(e))
    n = len(invoices)
    return {"to": d["to"], "body": body,
            "subject": f"{REMINDER_STEPS[d['step']]} : {n} facture{'s' if n > 1 else ''} en attente de règlement"}


@app.post("/api/relance/approve")
def api_reminder_approve(payload: ReminderIn):
    """Human in the loop: accounts approved the reminder. Like /api/approve, we log it; nothing is sent."""
    print(json.dumps({"reminder_approved": payload.model_dump()}, ensure_ascii=False), flush=True)
    return {"status": "enregistré (démo)", "sent": False}
