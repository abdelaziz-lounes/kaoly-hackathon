# Bureau SAV — Brévane 2.0

> **One-line pitch:** a breakdown email in, the right technician with the right spare part out. Claude reads the email in seconds, Brévane's own data says which spare part and which technician already carries it, and a person only approves.

| Field | Details |
|---|---|
| **Team Name** | `1visit` |
| **Builders (2)** | Abdelaziz Lounes · [GitHub](https://github.com/abdelaziz-lounes) — Anass Amzil · [GitHub](https://github.com/AnassamzilUE) |
| **Live Frontend / App URL (1-Click Testable)** | **[https://kaoly-hackathon-tan.vercel.app](https://kaoly-hackathon-tan.vercel.app)** |
| **Demo Link** | **[▶ Demo video, 1:57, with voiceover](https://kaoly-hackathon-tan.vercel.app/demo.mp4)**: a narrated technical walkthrough of every feature, the voice agent speaking out loud (desk, board, sales box, callbacks, voice agent, unpaid invoices), recorded on the live URL. Then try the [60-second test](#3-live-proof--how-to-test-in-60-seconds) on the live app yourself. |
| **AI Agent Orchestration Chart** | **Embedded in [section 5](#5-ai-workflow-visual-flowchart)** · as images: [how the 5 Claude agents work](docs/agents-orchestration.png) · [how we built it with AI](docs/ai-workflow.png) |

> **Judge 1-Click Access:** no login required. Open the live URL and every page works at once.

**Where to look:** [AGENTS.md](AGENTS.md) explains the 5 Claude agents: the data each one sees, the guardrails, the measured results. The [repository map](#repository-map) says what every file does. The raw dataset is in [`data/`](data/), unchanged from the organisers' data room, and `python scripts/build_brain.py` rebuilds the app's `brain/brain.json` from it in about 2 seconds, identical to the committed file.

---

## 1. The Problem & Who This Is Built For

**Target human user:** the after-sales desk agent who reads `sav@` (Paris) and `sav-lyon@` (Lyon), and the dispatcher who sends the technicians. A salesperson approves the sales offers, and the collections officer the payment reminders.

Brévane (150 people, Paris + Lyon) is under court safeguard. It may not hire, and the court refused the two hires it asked for: one after-sales desk agent, one sales assistant (`documents/cr_codir_2026-11-19.md`). Its CEO: *"If AI can do the work of the two people I'm not allowed to recruit for the call center, I'll sign tomorrow."* (`entretiens/01_presidente.md`)

What happens today when a restaurant's fridge breaks down (`documents/procedure_depannage_2019.md`, interviews `04`, `05`, `06`, `08`):

1. **The customer calls or emails `sav@`.** On Monday morning, 1 call in 3 is lost.
2. **A desk agent searches for the customer** in the CRM (duplicates), checks up to three files to see if the machine is under contract, and types the request by hand.
3. **The dispatcher picks a technician "by eye"** (who is closest, who knows the brand); *"there is no written rule"*.
4. **The technician arrives.** If the spare part is not in the van, it has to be ordered and the technician comes back days later.

### What we discovered in Brévane's data

Every file named here is in [`data/`](data/).

- **32.1% of calls lost on Monday 8–10h** (14.8% overall). **4,739 missed calls** were never followed by an answered call from the same number within 24 hours (`telephonie/appels_aircall.csv`).
- **15,201 answered calls** were customers asking when the technician is coming (`telephonie/appels_aircall.csv`).
- **1 repair visit in 5 is a second trip** (20.5% Paris, 20.9% Lyon). **72%** of the Paris second trips we can trace back happened because a spare part had to be ordered (`interventions/interventions_idf.csv`, `interventions/interventions_lyon.csv`).
- **About 9,600 technician-hours a year go into second trips**, the time of about **6 of the 62 technicians**. Meanwhile 10 technical staff left in 24 months and can no longer be replaced (`interventions/*.csv`, `rh/salaries.csv`).
- **The van kit dates from 2019:** it holds only 9 of the 40 most-used parts, and 27% of its slots are empty (`stock/stock_vehicules.csv`, `interventions/pieces_utilisees.csv`).
- **This week (1–5 Dec): 43 jobs are stuck "waiting for a part"**, yet for **21** of them the part is already in their own warehouse or in the van of a colleague from the same agency who works that day (`interventions/interventions_planifiees.csv`, `stock/stock_magasins.csv`, `stock/stock_vehicules.csv`).
- **Sales nobody makes:** 3,321 out-of-contract machines are due a legally required leak check. That is about €476k never offered; *"We never offer it to them"*, says the QHSE manager (`parc/parc_equipements.csv`, `documents/memo_fluides_frigorigenes_2026.md`, `entretiens/14_responsable_qhse.md`).

### Why current tools fail them

The information exists, but it is spread over the Paris CRM (Sellsy), the Lyon one (EBP), the installed-base file, the warehouse and van stock files and the visit history, and nobody may be hired to search it. A dashboard adds one more screen to read; a chatbot waits for questions nobody has time to ask. Bureau SAV does the searching on each incoming email and hands the person a decision to check and approve.

---

## 2. What We Built — Brévane 2.0 in Action

Five screens that do the searching the refused hires would have done. Claude does the language steps; everything else is a lookup in Brévane's own data that you can check by hand.

1. **The AI desk** (`Customer requests`, `/`). Click one of the 158 real emails sent to `sav@` (Paris) and `sav-lyon@` (Lyon) in the last two weeks of November, or paste your own. In 5–10 seconds you get one card:
   - the customer, even when 9 customers share the sender's address;
   - the machine, and what its contract pays for;
   - the urgency;
   - the 3 spare parts most often fitted for that fault on that brand, and where each one is today: a technician's van, the warehouse, a transfer, or "to order";
   - the technician and the day;
   - a reply, ready to edit.
2. **The Monday board** (`Waiting for parts`, `/board`). The 43 jobs of 1–5 Dec stuck "waiting for a part". For **21** of them the part is already in Brévane's hands today: 15 in the job's own warehouse, 6 in the van of a colleague from the same agency who works that day. 7 more can come from the other site's warehouse; 15 must be ordered. One button per hand-off.
3. **The sales box, "While you're there"** (on the board). **151 offers** on this week's 190 planned visits: 19 legally required leak checks due on machines with no contract, 75 contract offers to customers with 6 or more breakdowns and no contract, 57 replacements of R404A machines (a refrigerant being phased out).
4. **Missed calls to call back** (`Missed calls`, `/rappels`). From 16 to 30 Nov, **36 numbers** called the after-sales lines and never reached anyone: every call since their last answered one went unanswered, and no job was opened for them another way. 18 are known customers, found by the phone system or by their number in the CRM; each comes with their last job, so the agent knows what it is about before calling. One button per call made. The `Voice agent` page (`/agent`) can call a missed caller back, out loud in the browser.
5. **Unpaid invoices** (`Unpaid invoices`, `/impayes`). On Monday 1 Dec, **€1.94M** of invoices are past due across 1,008 customers, €715k of it for more than 6 months. Today `compta@` writes one reminder per invoice, by hand (16,864 in two years). The page lists the 40 biggest debtors. For each, Claude drafts **one** email covering all their overdue invoices, at the next step of the ladder Brévane already uses (reminder, second reminder, final reminder, formal notice), to the address that already receives the reminders. It leaves out the **112 invoices (€33,920)** billed as "no contract" while the installed-base file puts the machine under one: those must be corrected, not chased.
6. **A person decides, every time.** Nothing is sent by itself. The desk agent checks the card, picks the machine when the email doesn't say which, edits the reply and clicks **Approve**. The dispatcher validates each hand-off and a salesperson each offer. Why: on past repairs the right part is in our top 3 suggestions 55% of the time, and some emails can't tell two machines apart. The tool removes the searching; the person keeps the decision.

---

## 3. Live Proof & How to Test in 60 Seconds

Open **[the live app](https://kaoly-hackathon-tan.vercel.app)** and try this 3-step flow:

1. **Click** the email **26/11 20:45 · Paris** in the inbox: *"GLACE SUR LE VENTILO DE LA VITRINE RÉFRIGÉRÉE … Thomas Nicolas"*.
2. **Observe** (5–10 s, a live Claude call): the customer, found by the signature among the 9 customers who share the sender's address; their Polarys display case; what the contract pays for; the NTC temperature probe, in Maxime Dupuis's van; a reply, ready to edit.
3. **Verify** in the dataset: the job Brévane opened from that email, `INT-IDF-2026-18227` in [`data/interventions/interventions_idf.csv`](data/interventions/interventions_idf.csv), is for that customer and that display case, and the technician changed exactly that probe (`SONDE-UNI-100`) on 30 Nov, 3 days later.

More to try:

| Try this on the live URL | What you should see |
|---|---|
| **The demo email.** In the inbox, click **26/11 20:45 · Paris** *"GLACE SUR LE VENTILO DE LA VITRINE RÉFRIGÉRÉE … Thomas Nicolas"* | In 5–10 s: **Restaurant d'entreprise Parc Tertiaire**, found by the signature among the 9 customers who share the sender's address. Its Polarys display case. Confort contract: travel and labour included, parts billed. Urgency P1. First spare part: the NTC temperature probe, **in Maxime Dupuis's van**, visit on Friday 27 Nov; then the Polarys controller, at the Gennevilliers warehouse. A reply, ready to edit. *In the dataset, the real technician changed exactly that probe, on 30 Nov: 3 days later.* |
| Click **Approve** on that card, then reload the page | "Saved (demo) — nothing is sent". The mark stays after reloading. Nothing is sent. |
| **Same sender, other city.** Click **23/11 20:55 · Lyon** *"flaque devant la table froide"* | Same address as the demo email, but written to `sav-lyon@`: the desk finds the Lyon site (Restaurant d'entreprise Parc Tertiaire Bis 68, Lyon 2e) and the exact cold table of the real job. |
| **An email that doesn't say which machine.** Click **28/11 08:36 · Lyon** *"machine a glacon en panne"* | Primeur Express Gare 6 has two ice machines (dining room and kitchen). The card asks you to choose; **Approve** stays off until you do. |
| **Your own email.** Open **Paste an email you received** and paste a breakdown email that names a restaurant from the data | The customer is found by name. With no name and an unknown sender, a message says what to add, with a **Try again** button. |
| Open **Waiting for parts** | 21 of the 43 blocked jobs can go today without ordering, each with where to take the part. Below: the 151 "while you're there" offers. |
| Open **Unpaid invoices**, click **Draft the reminder** on the first customer | Maison Dorée Nord 29 owes €67,520 on 7 invoices, 4 reminders already sent: in about 30 s, one formal notice listing the 7 invoices and the total, ready to edit, then **Approve sending**. Nothing is sent. |
| Open **Missed calls** | 36 numbers that called between 16 and 30 Nov and were never called back. The one new breakdown comes first; a known caller shows the customer and their last job. |

**Tested on 10 more real emails** (5 Paris, 5 Lyon), each compared with the job the dataset opened from that email ([issue #9](https://github.com/abdelaziz-lounes/kaoly-hackathon/issues/9)):

| | Result on the live URL |
|---|---|
| Right customer | **10 of 10** (11 of 11 with the demo email) |
| Machine | 6 exactly the real job's machine · 1 defensible (the cold room whose unit is on the roof; the job says the unit) · 3 Lyon emails where the customer has 2 to 6 machines of that type, so the card asks the person |
| Time | 5 to 10 s per email |

---

## 4. Business Value & Bigger Vision

### Immediate impact for Brévane 2.0

| | Before (measured in the dataset) | After |
|---|---|---|
| One service request at the desk | About 4 min to create, plus 1–2 min to check the contract, 40 times a day per agent (interview `05`) | Claude fills the card in 5–10 s (measured live on 11 emails). The agent checks it and clicks **Approve**. |
| Jobs blocked on a spare part this week | 43 waiting for a delivery | 21 unblocked today from stock Brévane already owns |
| Second trips caused by a missing part | About 4,000 a year (72% of about 5,600) | Estimate: a third fewer frees about 1,340 visits a year, **about €290k/yr of billable capacity** at the €219 average breakdown invoice, with no hiring |
| Overdue invoices | €1.94M past due on 1 Dec (1,008 customers, €715k over 6 months). 16,864 reminders written by hand, one invoice at a time: 3 h a day for the one collections officer (interview `11`) | One reminder per customer for all their invoices, at the right step, drafted by Claude in about 30 s. 112 invoices (€33,920) flagged to correct before anyone chases them |
| Leak checks offered to out-of-contract machines | 0 of 3,321 (about €476k) | Offered while the technician is on site (19 of this week's 190 jobs) |

**Deployable on Monday:** it reads only exports Brévane already has (customers from Sellsy and EBP, the installed-base file, warehouse and van stock, visit history) plus the shared inbox. No new hardware, nothing above the €10k approval line, nobody to hire. It only drafts: a person approves every reply and every hand-off.

### Beyond Brévane

Bureau SAV follows Kaoly's own three-layer loop:

1. **Audit:** [`DATA_MAP.md`](DATA_MAP.md) measures the problems in the exports and the 15 interviews.
2. **Living company brain:** `scripts/build_brain.py` joins Paris and Lyon (customers, machines, contracts, stock, visits) into one `brain.json`.
3. **Agents:** 5 Claude calls do the language work, and a person approves each action.

Many service SMBs (refrigeration, heating, kitchens, lifts) run after-sales the same way: a shared inbox, a CRM, a list of installed machines, stock files. To bring the desk to another company, map its columns in `scripts/build_brain.py`; the pages, the Claude calls and the approval step stay the same.

---

## 5. AI Workflow Visual Flowchart

Two charts: how the product uses AI at run time, and how we built it with AI. Both are also images: [docs/agents-orchestration.png](docs/agents-orchestration.png) (the 5 Claude agents) and [docs/ai-workflow.png](docs/ai-workflow.png) (how we built it).

### 1 · How the product uses AI

Five Claude calls, each with one job: two per email (read it, draft the reply), two for the voice agent (each spoken turn, then the request the call produced) and one per payment reminder. Everything between them is a plain lookup in Brévane's data. The data each call sees, the guardrails and the measured results: [AGENTS.md](AGENTS.md).

```mermaid
flowchart TB
    subgraph Data["1 · Brévane's own exports, joined once"]
        direction LR
        D1["Paris CRM + Lyon EBP<br/>customers, machines, contracts"]
        D2["2 years of repairs<br/>and the parts fitted"]
        D3["Warehouse and van stock<br/>roster for 1–5 Dec"]
        D4["Inbox<br/>sav@ and sav-lyon@"]
        D1 & D2 & D3 & D4 --> BB["build_brain.py<br/>joins the files, checks the figures"]
        BB --> BR[("brain.json<br/>8 MB company brain")]
    end

    subgraph Live["2 · One email, live: Claude twice, lookups in between"]
        direction LR
        E["Breakdown email<br/>clicked or pasted"] --> F["Lookup<br/>customer candidates from the<br/>address, earlier emails, the name"]
        F --> C1["Claude Opus 5.5 · read_email<br/>customer, machine,<br/>fault, urgency, reason"]
        C1 --> L["Lookups<br/>contract terms · top 3 spare parts ·<br/>van, warehouse or order · technician"]
        L --> C2["Claude Opus 5.5 · draft_reply<br/>reply, ready to edit"]
    end

    subgraph Board["2b · Monday board, sales box, missed calls: lookups only"]
        direction LR
        M1["43 jobs waiting for a part"] --> M2["21 go today<br/>15 own warehouse + 6 colleague's van"]
        M3["190 planned visits"] --> M4["151 offers<br/>19 leak checks · 75 contracts · 57 R404A"]
        M5["Calls of 16–30 Nov"] --> M6["36 numbers never called back<br/>18 known customers, with their last job"]
    end

    subgraph Voice["2c · Voice agent calls back a missed caller: Claude at each turn"]
        direction LR
        V1["Caller's file, lookups<br/>machines · contract billing ·<br/>last visit · technician free today"] --> V2["Claude Opus 5.5 · call_agent<br/>speaks English in the browser,<br/>listens through the mic"]
        V2 --> V3["Claude Opus 5.5 · summarize_call<br/>the request the call produced,<br/>day, technician, billing from the data"]
    end

    subgraph Unpaid["2d · Unpaid invoices: one Claude call per reminder"]
        direction LR
        U1["40 biggest debtors<br/>overdue invoices, next step,<br/>112 doubtful invoices left out"] --> U2["Claude Opus 5.5 · draft_reminder<br/>one email for all the invoices"]
    end

    subgraph People["3 · A person decides, nothing is sent by itself"]
        direction LR
        H{"Desk agent<br/>checks the card, picks the machine,<br/>edits the reply"} -->|"Approve"| O["Request recorded"]
        H2{"Dispatcher / salesperson / desk agent / accounts<br/>one click per hand-off, offer, call or reminder"} --> O2["Hand-off, offer, call or reminder recorded"]
    end

    Data --> Live
    Data --> Board
    Data --> Voice
    Data --> Unpaid
    Live --> People
    Voice --> People
    Board --> People
    Unpaid --> People
```

### 2 · How we built it with AI

```mermaid
flowchart TB
    subgraph Understand["1 · Understand"]
        direction LR
        U1["Event dataset<br/>Paris + Lyon exports, 15 interviews"] --> U2["Claude Code · Opus 5.5<br/>reads the files and interviews,<br/>guided by the organisers' agent skills"]
        U2 --> U3["DATA_MAP.md<br/>5 problems measured in the data,<br/>scored on the judging rubric"]
    end

    subgraph Decide["2 · Decide: people"]
        direction LR
        P1{"Team picks the problem<br/>and the stack"} --> P2["10 GitHub issues with blocked-by links<br/>milestones kept up to date by a GitHub Action"]
    end

    subgraph Build["3 · Build: Claude Code + the team"]
        direction LR
        B1["build_brain.py<br/>prints check figures:<br/>43 · 21 · 19 / 75 / 57"] --> B2["ai.py + triage.py<br/>5 Claude calls + lookups"]
        B3["Pages<br/>desk, board, sales box, calls to call back,<br/>voice agent, unpaid invoices"]
    end

    subgraph Verify["4 · Verify on real data"]
        direction LR
        V1["11 inbox emails, real Claude,<br/>compared with the job the dataset<br/>opened from each email"] --> V2["Fix the misses<br/>right customer 9 of 11 → 11 of 11"]
    end

    subgraph Ship["5 · Ship"]
        direction LR
        S1["One pull request per step<br/>merged to main"] --> S2["Deploy on Vercel<br/>check on the live URL<br/>+ check_submission.py"]
    end

    Understand --> Decide --> Build --> Verify --> Ship
```

**Key AI workflow choices:**

- **Models and roles:** in the product, Claude Opus 5.5 (`claude-opus-5-5`) does only the 5 language steps: read an email, draft a reply, talk with a caller, sum up the call, draft a payment reminder. Medium effort for `read_email`, where picking the right machine among a customer's machines needs reasoning; low effort for the rest. Every figure on screen comes from a plain lookup in `brain.json`, so a person can check it by hand. To build it, Claude Code (Opus 5.5) read the exports and interviews with the organisers' 4 agent skills (in [`.agents/skills/`](.agents/skills/)), then wrote the code with us.
- **Orchestration:** the two of us split the work by file, so we never edited the same lines (data, brain, Claude calls and API on one side; pages, board and sales box on the other). 10 GitHub issues with "blocked by" links set the order, and a GitHub Action kept the milestones up to date. Several Claude Code sessions worked in parallel, each on its own branch and pull request.
- **Verification loop:** `scripts/build_brain.py` prints check figures (43 · 21 · 19 / 75 / 57) that must match [`DATA_MAP.md`](DATA_MAP.md). 11 real inbox emails went through the live app and were compared with the job the dataset opened from each one (right customer: 9 of 11, then 11 of 11 after fixes). Every pull request waited for the Vercel preview check before merging, and the organisers' `scripts/check_submission.py` passes on the live URL.

---

## 6. Architecture, External APIs & Credits

- **Frontend:** Jinja HTML pages with Pico.css and one small script per page, in English (the customers' emails stay in French, as in the data). Approvals and hand-offs are kept in the browser (localStorage); there is no database.
- **Backend:** one Python FastAPI app. `app.py` has the routes; `triage.py` runs one email step by step; `brain.py` does the lookups.
- **AI:** Claude Opus 5.5 (`claude-opus-5-5`) through the Anthropic Python SDK, in `ai.py`:
  - `read_email` returns structured JSON (customer, machine, fault, urgency, reason). Medium effort, because picking the right machine among a customer's machines (11 for the demo customer) is where keyword matching fails.
  - `draft_reply` writes the reply. Low effort.
  - `call_agent` talks with a missed caller, one spoken turn at a time, from the caller's file only; `summarize_call` turns the finished call into a request (structured JSON). Low effort.
  - `draft_reminder` writes one payment reminder for all of a customer's overdue invoices. Low effort.
  - Every call is logged, so a wrong answer can be traced in the Vercel logs. How each call is grounded and checked: [`AGENTS.md`](AGENTS.md).
- **Data:** `scripts/build_brain.py` turns the event dataset in `data/` (48 MB, Paris + Lyon, unchanged from the organisers' data room) into `brain/brain.json` (8 MB, committed) and prints the check figures. Only the app, its templates and the brain go live (`.vercelignore`).
- **Hosting:** Vercel (Python runtime). `ANTHROPIC_API_KEY` is a Vercel environment variable, never in the repo.
- **External APIs:** the Anthropic API (Claude). The voice agent uses the browser's own speech recognition and speech synthesis (Web Speech API); no other service.
- **Sponsor tools:** none.
- **Open-source credits:** [FastAPI](https://fastapi.tiangolo.com), [Jinja](https://jinja.palletsprojects.com), [Uvicorn](https://www.uvicorn.org), the [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python), [Pico.css](https://picocss.com) (served by jsDelivr).
- **From the organisers' data room** ([abhinxx/kaoly-hackathon-2026](https://github.com/abhinxx/kaoly-hackathon-2026), commit `c157182`), copied unchanged: the dataset `data/`, the 4 agent skills `.agents/skills/`, the loader `examples/load_data.py` (our `scripts/load.py` reuses its helpers) and the self-check `scripts/check_submission.py`.

The full design, with the reasons for each choice: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Repository map

| Path | What is inside |
|---|---|
| [`app.py`](app.py) | The FastAPI app: the pages and the `/api/` routes |
| [`triage.py`](triage.py) | One email, step by step: customer candidates → Claude reads it → lookups → Claude drafts the reply |
| [`ai.py`](ai.py) | The 5 Claude calls, with their output schemas |
| [`brain.py`](brain.py) | The lookups in `brain/brain.json`: customers, machines, contracts, spare parts, stock, roster |
| [`templates/`](templates/) | The pages: desk (`desk.html`), Monday board and sales box (`board.html`), missed calls (`rappels.html`), voice agent (`agent.html`), unpaid invoices (`impayes.html`) |
| [`brain/brain.json`](brain/brain.json) | The company brain (8 MB), built from `data/` |
| [`public/demo.mp4`](public/demo.mp4) | The demo video, served by Vercel's CDN at `/demo.mp4` |
| [`scripts/`](scripts/) | `build_brain.py` builds the brain and prints the check figures · `load.py` reads the CSV and JSONL files · `check_submission.py` is the organisers' self-check |
| [`data/`](data/README.md) | The event dataset, unchanged from the organisers: 20 raw French CSV and JSONL exports, [`SCHEMA.json`](data/SCHEMA.json), the memos and the 15 interviews (English copies in `data/context-en/`) |
| [`.agents/skills/`](.agents/skills/) | The organisers' 4 agent skills we built with |
| [`examples/load_data.py`](examples/load_data.py) | The organisers' data loader |
| [`AGENTS.md`](AGENTS.md) | How the 5 Claude agents work: the data each one sees, guardrails, measured results, failure cases |
| [`DATA_MAP.md`](DATA_MAP.md) | Our data research: the problems measured in the files, the figures, the demo script |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | The design and the reasons for each choice |
| [`docs/*.png`](docs/) | The two charts as images |
| [`docs/prep/`](docs/prep/) | Our planning notes from the morning: kickoff playbook, checklist, pitch plan |
| [`CLAUDE.md`](CLAUDE.md) | The team's working rules and the decisions taken during the day |
| [`.github/`](.github/) | The GitHub Action that kept the milestones up to date |
| `vercel.json`, `.vercelignore`, `requirements.txt`, `.env.example` | Deploy settings: what goes live and which key it needs |

## Known limits

- When a customer has several machines of the same type and the email doesn't say which, Claude leaves the machine empty and the person picks it on the card.
- When several sites share one address and nothing else tells them apart, Claude picks the one with the most past requests and says the desk must confirm.
- Lyon jobs have no fault code in the data, so the fault on a Lyon email is Claude's reading only.
- The right spare part is in our top 3 suggestions 55% of the time on past repairs (fault + brand + machine type). That is why they are shown as suggestions.
- A missed call leaves the list once the number gets an answered call or the customer gets a new job. Numbers that are not in the CRM stay unknown (18 of the 36).
- Unpaid invoices: the contract check needs the visit behind the invoice, which only Paris invoices carry; Lyon invoices are not checked. A customer's next step is taken from the reminders already sent on their invoices.
- Demo only: nothing is sent, and approvals live in your browser, so another person does not see them.

## Run it locally (optional, the live URL is the reference)

```bash
git clone https://github.com/abdelaziz-lounes/kaoly-hackathon
cd kaoly-hackathon
cp .env.example .env               # then add your ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn app:app --reload
```

To check the brain against the raw data: `python scripts/build_brain.py` rebuilds `brain/brain.json` from `data/` in about 2 seconds and prints the check figures (43 jobs waiting for a part, 21 fixable today, 151 offers…). The file comes out identical to the committed one.

## Team

Team **1visit**:

- **Abdelaziz Lounes**: data research, the company brain, the Claude calls and the API, deploy · [GitHub](https://github.com/abdelaziz-lounes)
- **Anass Amzil**: the desk page, the Monday board, the sales box, the demo video · [GitHub](https://github.com/AnassamzilUE)
