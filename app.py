"""Brévane after-sales desk: FastAPI app served by Vercel (see docs/ARCHITECTURE.md)."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

import ai
import brain
import triage

app = FastAPI(title="Brévane – bureau SAV")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/")
def desk(request: Request):
    return templates.TemplateResponse(
        request, "desk.html", {"summary": brain.summary(), "inbox": brain.inbox()}
    )


# ---------- API (owner A): the page calls these with fetch() ----------

class TriageIn(BaseModel):
    """An inbox email id, or a pasted email."""
    email_id: str | None = None
    sender: str = ""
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
    email_id: str | None = None
    customer_id: str | None = None
    machine_id: str | None = None
    technician_id: str | None = None
    parts: list[str] = []
    reply: str = ""


@app.post("/api/approve")
def api_approve(payload: ApproveIn):
    """Human in the loop: the person approved the request. Demo: we log it; nothing is sent."""
    print(json.dumps({"approved": payload.model_dump()}, ensure_ascii=False), flush=True)
    return {"status": "enregistré (démo)", "sent": False}
