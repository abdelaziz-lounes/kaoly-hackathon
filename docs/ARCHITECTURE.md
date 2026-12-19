# Architecture: one Python app on Vercel

Decided on 19 Dec 2026 at 12:15. It builds the scope set in `CLAUDE.md` ("Decided at 10:45"): the AI desk, the Monday board and the sales box.

## The choice

We compared three options. All three use the same Python "brain" file and the same 2 Claude calls.

| | A. Next.js + Vercel | **B. FastAPI + HTML on Vercel (chosen)** | C. Streamlit Cloud |
|---|---|---|---|
| Languages | Python + TypeScript | Python only | Python only |
| Look | most polished | clean (Pico.css) | looks like a dashboard |
| Host | Vercel (tested) | Vercel (official FastAPI support, 500 MB Python bundle) | new account; idle apps go to sleep |
| Risk | Next.js traps | HTML written by hand | weaker "creativity" score; judges may land on a wake-up screen |

We chose **B**:
- It uses one language, and our data analysis is already in Python.
- Vercel already works for us (prep smoke test).
- Judges get small Python files they can read.

## How it fits together

```mermaid
flowchart LR
    subgraph Laptop["On our laptop (once)"]
        D["data/<br/>48 MB, Paris + Lyon<br/>(organisers' dataset)"] --> BB["scripts/build_brain.py"]
        BB --> J["brain/brain.json<br/>~5 MB, committed"]
    end

    subgraph Vercel["On Vercel (live)"]
        APP["app.py<br/>FastAPI + HTML pages"]
        BR["brain.py<br/>plain lookups, no AI"]
        AI["ai.py<br/>2 Claude calls"]
        APP --> BR
        APP --> AI
    end

    J --> BR
    U["Desk agent /<br/>dispatcher"] -->|"email"| APP
    APP -->|"customer, machine, contract,<br/>top-3 parts, technician,<br/>draft reply"| U
    U -->|"Approve<br/>(recorded, nothing sent)"| APP
```

Only two steps of an email use AI (five Claude calls in the whole app: see [`AGENTS.md`](../AGENTS.md)). Everything else is a lookup a judge can check by hand. There is no database: approvals and hand-offs stay in the browser (localStorage), labelled "recorded (demo)". Nothing is really sent.

## Files

| File | What it does | Owner |
|---|---|---|
| `scripts/load.py` | The organisers' helpers `load_csv`, `iter_jsonl` and `parse_french_number`, copied from `data-room/examples/load_data.py` (credited) | A |
| `scripts/build_brain.py` | Builds `brain/brain.json` and prints the check figures (see "Checks") | A |
| `brain/brain.json` | Derived data only. Committed so Vercel has it; `data/` stays ignored | A |
| `brain.py` | Loads the JSON once when the server starts, then answers lookups | A |
| `ai.py` | The Claude calls: `read_email()`, `draft_reply()`, and `call_agent()` (the voice agent on `/agent`, added 19 Dec 15:45) | A |
| `triage.py` | One email, step by step: the 7 steps below, calling `brain.py` and `ai.py` | A |
| `app.py` | FastAPI routes: `GET /` and `GET /board` (B); `POST /api/triage` and `POST /api/approve` (A) | A + B |
| `templates/` | `base.html`, `desk.html`, `board.html`: Jinja pages, Pico.css from a CDN | B |
| `requirements.txt` | `fastapi`, `jinja2`, `anthropic`, plus `uvicorn` to run it locally. No pandas when the app runs, so it starts faster | B |
| `vercel.json` | Lets a request run up to 60 s (`maxDuration`) | B |

## What the brain holds (`brain/brain.json`)

- **Customers.** Paris `CLI-…` and Lyon `411LY…`, with SIRET spaces removed, plus an index from each customer's email address to its id.
- **Machines per customer.** Type, brand, model, refrigerant, charge, contract, last leak check. `parc` is the source of truth for the contract.
- **Contracts.** Tier (Essentiel / Confort / Premium) and how it renews.
- **Part stats.** For each fault + brand + machine type: the 5 parts most used in past repairs, with counts. If there is no match, it falls back to fault + type, then to the fault alone. Built from the visit histories and `pieces_utilisees`.
- **Fault codes.** Each code with typical customer wording, taken from past `symptome_client`. Claude gets this list.
- **Parts, stock and people.**
  - parts catalogue;
  - warehouse stock (Gennevilliers, Vénissieux);
  - van stock per technician;
  - technicians (id, name, agency);
  - roster for 1–5 Dec.
- **Board.** The 190 jobs planned for 1–5 Dec. Each of the 43 jobs waiting for a part gets one way to fix it today: its own warehouse, a colleague's van (with the technician's name), or "order now".
- **Sales flags** on this week's jobs: leak check due without a contract, 6 or more breakdowns without a contract, R404A, renewal due.
- **Inbox.** Customer emails to `sav@` and `sav-lyon@` from the last 2 weeks of November. This includes the demo email of 26 Nov at 20:45.

## One email, step by step (`POST /api/triage`)

1. **Find the customer** (`brain.find_customers`). The candidates come from, in order:
   - a sender address we know: either it is in the Paris CRM, or earlier emails from it (before 16 Nov) opened jobs for these customers. One address can serve several sites, and even both cities;
   - the sender's domain spelling the restaurant name, which matters in Lyon because the Lyon CRM has no email column;
   - the restaurant name in the subject or body (for example "panne Le Petit Le Royal Sud 23").

   An email to `sav-lyon@` looks at Lyon customers first, and an email to `sav@` at Paris customers first. Each candidate carries `past_requests`, the number of earlier requests from this address about it. Claude weighs that as a hint in step 2, weaker than a signature or a name.
2. **Read the email** (`ai.read_email`). Claude returns structured JSON: `machine_id`, `fault_code`, `urgency` (P1–P3), `customer_name` and `reason`. If the machine is not one of this customer's machines, we drop it and the person picks the machine.
3. **Suggest parts** (`brain.suggest_parts`). The top 3, each with how many past repairs used it.
4. **Find the part and the technician** (`brain.where_is`, `brain.pick_technician`). We try these in order:
   1. a technician from that agency, working that day, whose van holds the part;
   2. otherwise, pick it up at the warehouse;
   3. otherwise, "order now".
5. **Contract terms** (`brain.contract_terms`). What the customer pays under the tier rules in `conditions_contrats_2026.md`:
   - Essentiel: labour and parts are billed;
   - Confort: parts are billed;
   - Premium: nothing is billed;
   - travel and leak checks are always included under a contract.
6. **Draft the reply** (`ai.draft_reply`). Claude writes the reply.
7. **A person approves.** The page shows a pre-filled request card and an editable reply. **Approve** calls `/api/approve`, which logs it and marks it approved. Nothing is sent.

## The Claude calls (`ai.py`)

Two calls per email, described here. Three more came later: `call_agent` and `summarize_call` (voice agent) and `draft_reminder` (unpaid invoices). All five, with the data each one sees: [`AGENTS.md`](../AGENTS.md).

- **Model and SDK.** The `anthropic` Python SDK with model `claude-opus-5-5`. `read_email` uses structured output: a JSON schema in `output_config`, whose enums only allow the candidates' customer and machine ids.
- **Effort.** `medium` for `read_email`, because picking the right machine is where keyword matching fails. `low` for `draft_reply`.
- **Checks on every reply.** We check `stop_reason` before reading the content. The server-side refusal fallback is on (`fallbacks: "default"`).
- **Logging.** Every request and response is logged to stdout, so demo failures show up in the Vercel logs.
- **API key.** `ANTHROPIC_API_KEY` lives in `.env` on our laptops and in the Vercel project settings. It is never committed.

## Screen rules (from the organisers' skills)

- **English on screen.** Switched from French on 19 Dec at 16:15; the customers' emails and names stay in French, as in the data.
- **No raw codes on their own.**
  - Show "Sonde de régulation, dans le camion de Maxime Dupuis", not `SONDE-UNI-100`.
  - Show "à commander", not `piece_a_commander`.
  - A code can appear small, next to the plain words.
- **One main action per screen.** No dead buttons and no fake loading spinners. Every number comes from the dataset.
- **Mobile.** Check every page at 390 px wide: no sideways scrolling.

## Data traps

- **Lyon file format.** The Lyon files use `;`, are encoded `utf-8-sig`, write numbers the French way (`1 140,00`) and mix `dd/mm/yy` with `dd/mm/yyyy`.
- **Lyon technician ids.** Lyon names technicians by initials, and two people can share the same initials. Vans and the roster use the employee id (`E048`).
- **SIRET.** Some SIRET numbers contain spaces. Remove them before matching.
- **Attachments.** Email attachments are file names only; we never have the file itself.

## Run locally

```bash
python scripts/build_brain.py        # needs data/; writes brain/brain.json
uv venv && uv pip install -r requirements.txt
cp .env.example .env                 # then fill in ANTHROPIC_API_KEY
uvicorn app:app --reload
```

## Deploy

1. On vercel.com: **Add New Project**, then import `abdelaziz-lounes/kaoly-hackathon`. Vercel detects FastAPI from `requirements.txt` and `app.py`.
2. Add the environment variable `ANTHROPIC_API_KEY`, then click **Deploy**. From then on, every push to `main` goes live.
3. Put the live URL at the top of `README.md`.

Fallback: `npx vercel --prod`.

## Timeline (finished before 16:00)

Tasks, owners and status: [GitHub Issues](https://github.com/abdelaziz-lounes/kaoly-hackathon/issues). A = `abdelaziz-lounes`, B = `AnassamzilUE`.

The order and the "blocked by" links live in the pinned issue [#17](https://github.com/abdelaziz-lounes/kaoly-hackathon/issues/17). Critical path: #6 → #7 → #10 → #14 → #15.

| Time | A | B |
|---|---|---|
| 12:45–13:05 | Import on Vercel, URL in the README (#4) | — |
| 13:05–13:40 | `ai.py` (#6), then `/api/triage` + `/api/approve` (#7) | Desk page result card on the agreed JSON shape (#10) |
| 13:40–13:45 | **The 26 Nov email works live** | Wire the card to `/api/triage` |
| 13:45–14:30 | Test 5 Paris + 5 Lyon emails, fix the misses (#9) | Board page (#11) |
| 14:30–14:45 | Fixes | Sales box on the board, only if the board is done (#12) |
| 14:45 | **Feature freeze** | |
| 14:45–15:20 | README + 2 Mermaid diagrams (#13) | Demo video under 2 minutes (#14) |
| 15:20–15:50 | Checks: private window, phone, `check_submission.py` (#15) | Submit on BuilderBase (#15) |
| 15:50–16:00 | Buffer | Buffer |

## Checks

`python scripts/build_brain.py` prints these figures. They must match `DATA_MAP.md`:
- 190 planned jobs, 43 waiting for a part, 21 fixable today (15 own warehouse + 6 same-agency colleague's van working that day);
- customer `CLI-12470` has 11 machines; its display case `EQ-133265` is under the active Confort contract `CT-IDF-0335`;
- for frost on a Polarys display case, past repairs used `SONDE-UNI-100` 12 times (in E048's van) and `REGUL-POL-100` 9 times (3 in the Gennevilliers warehouse);
- sales flags on this week's jobs: 19 on a machine due a leak check with no active contract, 75 for a customer with 6+ breakdowns (Paris + Lyon) and no active contract on that machine, 57 on R404A machines;
- the brain is under 10 MB.

On the live app, the 26 Nov email must give:
- customer `CLI-12470` (the signature is its contact; 8 other customers share the address) and its display case `EQ-133265`;
- `SONDE-UNI-100` in Maxime Dupuis's van (E048), visit on Friday 27 Nov;
- `REGUL-POL-100` at the Gennevilliers warehouse; billing "Contrat Confort : … pièces facturées";
- a draft reply;
- an Approve button that works.

Before submitting, run `scripts/check_submission.py --url <live URL>`. It checks that no `localhost` URL is left in the code, that the README has a diagram and that the URL answers.
