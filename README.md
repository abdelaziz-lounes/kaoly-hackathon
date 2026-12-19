# Bureau SAV — a breakdown email in, the right technician with the right spare part out

**▶ Live demo: [https://kaoly-hackathon-tan.vercel.app](https://kaoly-hackathon-tan.vercel.app)**
**🎥 Demo video (1:54, technical walkthrough recorded on the live URL):** [kaoly-hackathon-tan.vercel.app/demo.mp4](https://kaoly-hackathon-tan.vercel.app/demo.mp4) · Kaoly Hackathon, Paris, 19 Dec 2026 · Team: Abdelaziz Lounes, Anass Amzil
**🤖 How the AI agents work:** [AGENTS.md](AGENTS.md): the 5 Claude agents, the data each one sees, the guardrails, the measured results · [agent orchestration chart](docs/agents-orchestration.png)

> At Brévane Froid & Cuisine, a breakdown email waits for someone to find the customer, the machine and the contract. Then the technician often arrives without the spare part: 1 repair visit in 5 is a second trip. With Bureau SAV, Claude reads the email in seconds, Brévane's own data says which spare part and which technician already carries it, and a person only approves.

---

## The problem

Brévane (150 people, Paris + Lyon) is under court safeguard. It may not hire, and the court refused the two hires it asked for: one after-sales desk agent, one sales assistant (`documents/cr_codir_2026-11-19.md`). Its CEO: *"If AI can do the work of the two people I'm not allowed to recruit for the call center, I'll sign tomorrow."* (`entretiens/01_presidente.md`)

What happens today when a restaurant's fridge breaks down (`documents/procedure_depannage_2019.md`, interviews `04`, `05`, `06`, `08`):

1. **The customer calls or emails `sav@`.** On Monday morning, 1 call in 3 is lost.
2. **A desk agent searches for the customer** in the CRM (duplicates), checks up to three files to see if the machine is under contract, and types the request by hand.
3. **The dispatcher picks a technician "by eye"** (who is closest, who knows the brand); *"there is no written rule"*.
4. **The technician arrives.** If the spare part is not in the van, it has to be ordered and the technician comes back days later.

The evidence:

- **32.1% of calls lost on Monday 8–10h** (14.8% overall). **4,739 missed calls** were never followed by an answered call from the same number within 24 hours (`telephonie/appels_aircall.csv`).
- **15,201 answered calls** were customers asking when the technician is coming (`telephonie/appels_aircall.csv`).
- **1 repair visit in 5 is a second trip** (20.5% Paris, 20.9% Lyon). **72%** of the Paris second trips we can trace back happened because a spare part had to be ordered (`interventions/interventions_idf.csv`, `interventions/interventions_lyon.csv`).
- **About 9,600 technician-hours a year go into second trips**, the time of about **6 of the 62 technicians**. Meanwhile 10 technical staff left in 24 months and can no longer be replaced (`interventions/*.csv`, `rh/salaries.csv`).
- **The van kit dates from 2019:** it holds only 9 of the 40 most-used parts, and 27% of its slots are empty (`stock/stock_vehicules.csv`, `interventions/pieces_utilisees.csv`).
- **This week (1–5 Dec): 43 jobs are stuck "waiting for a part"**, yet for **21** of them the part is already in their own warehouse or in the van of a colleague from the same agency who works that day (`interventions/interventions_planifiees.csv`, `stock/stock_magasins.csv`, `stock/stock_vehicules.csv`).
- **Sales nobody makes:** 3,321 out-of-contract machines are due a legally required leak check. That is about €476k never offered; *"We never offer it to them"*, says the QHSE manager (`parc/parc_equipements.csv`, `documents/memo_fluides_frigorigenes_2026.md`, `entretiens/14_responsable_qhse.md`).

## What we built

Two screens that do the searching the refused hires would have done. Claude does the two language steps; everything else is a lookup in Brévane's own data that you can check by hand.

1. **The AI desk** (`Demandes clients`, `/`). Click one of the 158 real emails sent to `sav@` (Paris) and `sav-lyon@` (Lyon) in the last two weeks of November, or paste your own. In 5–10 seconds you get one card:
   - the customer, even when 9 customers share the sender's address;
   - the machine, and what its contract pays for;
   - the urgency;
   - the 3 spare parts most often fitted for that fault on that brand, and where each one is today: a technician's van, the warehouse, a transfer, or "to order";
   - the technician and the day;
   - a reply, ready to edit.
2. **The Monday board** (`Waiting for parts`, `/board`). The 43 jobs of 1–5 Dec stuck "waiting for a part". For **21** of them the part is already in Brévane's hands today: 15 in the job's own warehouse, 6 in the van of a colleague from the same agency who works that day. 7 more can come from the other site's warehouse; 15 must be ordered. One button per hand-off.
3. **The sales box, "While you're there"** (on the board). **151 offers** on this week's 190 planned visits: 19 legally required leak checks due on machines with no contract, 75 contract offers to customers with 6 or more breakdowns and no contract, 57 replacements of R404A machines (a refrigerant being phased out).
4. **Missed calls to call back** (`Missed calls`, `/rappels`). From 16 to 30 Nov, **36 numbers** called the after-sales lines and never reached anyone: every call since their last answered one went unanswered, and no job was opened for them another way. 18 are known customers, found by the phone system or by their number in the CRM; each comes with their last job, so the agent knows what it is about before calling. One button per call made.
5. **Unpaid invoices** (`Unpaid invoices`, `/impayes`). On Monday 1 Dec, **€1.94M** of invoices are past due across 1,008 customers, €715k of it for more than 6 months. Today `compta@` writes one reminder per invoice, by hand (16,864 in two years). The page lists the 40 biggest debtors. For each, Claude drafts **one** email covering all their overdue invoices, at the next step of the ladder Brévane already uses (reminder, second reminder, final reminder, formal notice), to the address that already receives the reminders. It leaves out the **112 invoices (€33,920)** billed as "no contract" while the installed-base file puts the machine under one: those must be corrected, not chased.
6. **A person decides, every time.** Nothing is sent by itself. The desk agent checks the card, picks the machine when the email doesn't say which, edits the reply and clicks **Approve**. The dispatcher validates each hand-off and a salesperson each offer. Why: on past repairs the right part is in our top 3 suggestions 55% of the time, and some emails can't tell two machines apart. The tool removes the searching; the person keeps the decision.

## Try it on the event dataset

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

## Business impact

| | Before (measured in the dataset) | After |
|---|---|---|
| One service request at the desk | About 4 min to create, plus 1–2 min to check the contract, 40 times a day per agent (interview `05`) | Claude fills the card in 5–10 s (measured live on 11 emails). The agent checks it and clicks **Approuver**. |
| Jobs blocked on a spare part this week | 43 waiting for a delivery | 21 unblocked today from stock Brévane already owns |
| Second trips caused by a missing part | About 4,000 a year (72% of about 5,600) | Estimate: a third fewer frees about 1,340 visits a year, **about €290k/yr of billable capacity** at the €219 average breakdown invoice, with no hiring |
| Overdue invoices | €1.94M past due on 1 Dec (1,008 customers, €715k over 6 months). 16,864 reminders written by hand, one invoice at a time: 3 h a day for the one collections officer (interview `11`) | One reminder per customer for all their invoices, at the right step, drafted by Claude in about 30 s. 112 invoices (€33,920) flagged to correct before anyone chases them |
| Leak checks offered to out-of-contract machines | 0 of 3,321 (about €476k) | Offered while the technician is on site (19 of this week's 190 jobs) |

**Deployable on Monday:** it reads only exports Brévane already has (customers from Sellsy and EBP, the installed-base file, warehouse and van stock, visit history) plus the shared inbox. No new hardware, nothing above the €10k approval line, nobody to hire. It only drafts: a person approves every reply and every hand-off.

## AI workflow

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
        B1["build_brain.py<br/>prints check figures:<br/>43 · 21 · 19 / 75 / 57"] --> B2["ai.py + triage.py<br/>3 Claude calls + lookups"]
        B3["Pages<br/>desk, board, sales box, calls to call back,<br/>voice agent"]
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

## Architecture

- **Frontend:** Jinja HTML pages with Pico.css and one small script per page, in English (the customers' emails stay in French, as in the data). Approvals and hand-offs are kept in the browser (localStorage); there is no database.
- **Backend:** one Python FastAPI app. `app.py` has the routes; `triage.py` runs one email step by step; `brain.py` does the lookups.
- **AI:** Claude Opus 5.5 (`claude-opus-5-5`) through the Anthropic Python SDK, in `ai.py`:
  - `read_email` returns structured JSON (customer, machine, fault, urgency, reason). Medium effort, because picking the right machine among a customer's machines (11 for the demo customer) is where keyword matching fails.
  - `draft_reply` writes the reply. Low effort.
  - `call_agent` talks with a missed caller, one spoken turn at a time, from the caller's file only; `summarize_call` turns the finished call into a request (structured JSON). Low effort.
  - `draft_reminder` writes one payment reminder for all of a customer's overdue invoices. Low effort.
  - Every call is logged, so a wrong answer can be traced in the Vercel logs. How each call is grounded and checked: [`AGENTS.md`](AGENTS.md).
- **Data:** `scripts/build_brain.py` turns the event dataset (48 MB, Paris + Lyon) into `brain/brain.json` (8 MB, committed) and prints the check figures. The raw dataset stays out of git.
- **Hosting:** Vercel (Python runtime). `ANTHROPIC_API_KEY` is a Vercel environment variable, never in the repo.

The full design, with the reasons for each choice: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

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
uvicorn app:app --reload           # brain/brain.json is committed, no dataset needed
```

To rebuild the brain, put the event dataset in `data/` and run `python scripts/build_brain.py`.

## Team

- **Abdelaziz Lounes**: data research, the company brain, the two Claude calls and the API, deploy · [GitHub](https://github.com/abdelaziz-lounes)
- **Anass Amzil**: the desk page, the Monday board, the sales box, the demo video · [GitHub](https://github.com/AnassamzilUE)
