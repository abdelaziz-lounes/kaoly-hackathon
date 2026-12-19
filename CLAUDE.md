# CLAUDE.md — Kaoly Hackathon repo

Working notes for the team and for Claude: the rules, the scoring, the deadlines and what we decided.

## Context

- One-day hackathon (Paris, 19 Dec 2026). Team of 2. Build window **10:00 → 17:30** (official close); our own freeze is **17:00**.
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
| 10:45 | Problem chosen (see `docs/prep/KICKOFF.md`) |
| 11:30 | Something live at the deployed URL |
| 13:45 | The 26 Nov email works live, end to end, on the event dataset |
| 16:00 | Feature freeze: fixes and polish only. Record the demo video (moved from 14:45 at 14:55: the video can wait until 16:00) |
| 17:00 | Video link in the README, submitted on BuilderBase (official close is 17:30) |

Order, owners and dependencies: pinned issue [#17](https://github.com/abdelaziz-lounes/kaoly-hackathon/issues/17).

## Decided at 10:45

- **Company and service we rebuild:** Brévane Froid & Cuisine (150 people, repairs fridges and kitchens for restaurants, Paris + Lyon). We rebuild the **after-sales front door**: from a customer's breakdown email to a technician arriving with the right spare part.
- **Problem, in one sentence, with a number:** The court refused Brévane the after-sales desk and sales-admin hires. Meanwhile:
  - on Monday 8–10h it loses 1 call in 3 (32.1%);
  - 1 repair visit in 5 is a second trip (20.5% Paris, 20.9% Lyon), 72% of the time because the spare part was not in the van;
  - those second trips cost about 6 of its 62 technicians' time.
- **User of the product:** the after-sales desk agent and the dispatcher (Paris and Lyon). A salesperson approves the sales-box offers.
- **Scope, in build order:**
  1. **AI desk.** A real `sav@` / `sav-lyon@` email (or one pasted live) is matched to:
     - the customer;
     - the right machine among theirs;
     - the contract on that machine (`parc` is authoritative).

     It then suggests the top-3 spare parts, picks the technician whose van holds them (or "order now"), and drafts the French reply. A human approves.
  2. **Monday board.** The 43 jobs blocked on a part on 1–5 Dec; 21 can be unblocked today from their own warehouse (15) or the van of a colleague from the same agency who works that day (6). One click per hand-off.
  3. **Sales box** (stretch, only once 1 and 2 work, around 14:00): leak check due, no contract, R404A replacement, renewal due. A salesperson approves.
- **Figures and demo script:** `DATA_MAP.md` §5 (worked example: email of 26 Nov from Thomas Nicolas, `CLI-12470`, Polarys display case `EQ-133265`; the dataset's own job for that email used our first suggested part). Part suggestions are right in the top 3 55% of the time on held-out data, so the UI shows them as suggestions and a human decides.
- **Stack:** *decided at 12:15*. Full design in `docs/ARCHITECTURE.md`. In short:
  - `scripts/build_brain.py` turns `data/` into a committed `brain/brain.json`: customers matched across Paris and Lyon by SIRET, machine → brand → contract, parts history, stock in warehouses and vans;
  - one Python FastAPI app on Vercel, with Jinja HTML pages and Pico.css (no TypeScript, no database);
  - Claude (`claude-opus-5-5`) for the two language steps: reading the email and picking the machine; drafting the French reply;
  - everything else is plain, deterministic lookups.
- **Where the dataset lives in the repo:** `data/`, copied unchanged from the organisers' data room (commit `c157182`) and committed with the final repo layout, so anyone can rebuild `brain/brain.json` from it. The live app ships only the pre-built brain, not the 48 MB of raw files (`.vercelignore`).
- **Run locally and deploy:** see `docs/ARCHITECTURE.md` ("Run locally", "Deploy"). Vercel imports the GitHub repo; every push to `main` goes live.
- **Deadline:** the official submission closes at **17:30** (`data-room/docs/04`). At 14:55 we moved the feature freeze and the video to **16:00**; we submit before the 17:30 close.
- **Out of scope today:** collections and cash; Lyon voice capture; quote drafting; van-kit redesign; really sending emails or WhatsApp messages (we draft, a human approves).
