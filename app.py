"""Brévane after-sales desk: FastAPI app served by Vercel (see docs/ARCHITECTURE.md)."""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

import brain

app = FastAPI(title="Brévane – bureau SAV")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/")
def desk(request: Request):
    return templates.TemplateResponse(
        request, "desk.html", {"summary": brain.summary(), "inbox": brain.inbox()}
    )
