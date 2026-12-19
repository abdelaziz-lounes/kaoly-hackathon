# CLAUDE.md — Kaoly Hackathon repo

Copy this file to the repo root at 10:00. Fill in the "Decided at 10:45" section once the problem is chosen.

## Context

- One-day hackathon (Paris, 19 Dec 2026). Team of 2. Build window **10:00 → 17:00**, then a hard freeze.
- Brief: a real traditional SMB (dataset is synthetic / anonymized). Goal: make the company **AI-native**, i.e. rebuild how one of its services actually runs, not bolt a chatbot onto it.
- Judges include CEOs and the company's own CEO. They value working software on the real data and measurable business impact.

## Hard rules (a breach means disqualification or lost points)

1. **The app must be deployed live online.** Judges will not clone the repo or start a local server. A localhost-only app is disqualified. Every change must keep the deployed version working.
2. **Public repo, with the live demo URL in the first lines of `README.md`.**
3. **An AI workflow diagram in the README** (Mermaid block, or an SVG/PNG): research → data → models/agents → human validation → output. No raw prompt dumps.
4. The demo runs on the **event dataset**, never on invented data.
5. **No secrets in the repo.** API keys live in `.env` (gitignored) locally and in the host's environment variables in production. Commit a `.env.example` with empty values.

## Scoring (what to optimise)

| Pts | Criterion |
|---|---|
| 35 | Demo, clarity, live proof on the event dataset |
| 30 | Real business value: measurable, deployable by an SMB on Monday |
| 25 | Creativity and ambition |
| 10 | Workflow diagram, plus a code check that the build works as claimed and the team understands it |

## How to work

- **Deploy first.** Get the skeleton live at the real URL in the first hour, then iterate. Redeploy after each working step, not at the end.
- **One end-to-end flow beats five half-features.** Build the thinnest path from raw data to a visible result, then deepen it.
- **Boring, known tech.** Prefer what the team already masters. No new framework today.
- **Readable code.** Judges inspect the code and ask questions: small files, clear names, no dead code, no clever abstractions. Explain non-obvious choices in a short comment.
- **Small commits** with clear messages, pushed often.
- **Human in the loop** for any action with business consequences (sending, paying, deleting): show a validation step instead of acting silently. Judges like it, and so do SMBs.
- When a model is called, log what was sent and received during development, so demo failures can be diagnosed fast.
- **Timebox.** If something blocks for more than 20 minutes, stop and pick a simpler path.

## Deadlines

| Time | Milestone |
|---|---|
| 10:45 | Problem chosen (see `KICKOFF.md` in the prep kit) |
| 11:30 | Something live at the deployed URL |
| 13:00 | End-to-end flow works on the event dataset |
| 15:00 | Feature freeze: fixes and polish only |
| 16:00 | README + diagram + demo video done |
| 16:30 | Submitted on BuilderBase (official freeze is 17:00) |

## Decided at 10:45 (fill in)

- **Company and service we rebuild:** TODO
- **Problem, in one sentence, with a number:** TODO
- **User of the product:** TODO
- **Stack:** TODO (frontend / backend / AI / hosting)
- **Where the dataset lives in the repo:** TODO (`data/` — check with the organisers whether committing it is allowed)
- **Run locally:** TODO
- **Deploy:** TODO
- **Out of scope today:** TODO
