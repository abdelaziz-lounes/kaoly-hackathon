# AGENTS.md: how the AI agents of Bureau SAV work

**▶ Live app: [kaoly-hackathon-tan.vercel.app](https://kaoly-hackathon-tan.vercel.app)** · Problem, demo video, business impact: [README](README.md) · Full design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

This page explains the AI engineering behind the app: which agents exist, what data each one is given, why some steps are AI and others are plain lookups, how the agents are kept from making things up, and how well it works. Every number below comes from `brain/brain.json` or from the live app.

- **5 Claude agents, one job each** (`claude-opus-5-5`, in [`ai.py`](ai.py)): read an email, draft the reply, talk on the phone, sum up a call, draft a payment reminder.
- **Plain Python decides the order of the steps, not an LLM.** Between two AI calls, every fact (customer candidates, spare parts, stock, technician, contract, invoices) is a lookup in Brévane's own data that anyone can check by hand.
- **The AI picks among real records; it cannot invent one.** The JSON schema of each call only allows the ids we gave it.
- **A person decides every time.** Nothing is sent by itself: every page ends with an approval that is logged and marked "demo".

---

## 1. The orchestration chart

Rectangles are lookups in the data (no AI). Double-edged boxes are Claude calls. Diamonds are a person.

```mermaid
flowchart LR
    BR[("brain.json<br/>built once from 17 of<br/>Brévane's data files")]

    subgraph Desk["Desk · a breakdown email · page /"]
        direction LR
        D1["find_customers<br/>who may have written"] --> D2[["Claude · read_email<br/>customer, machine,<br/>fault, urgency"]]
        D2 --> D3["suggest_parts · pick_technician<br/>where_is · contract_terms"]
        D3 --> D4[["Claude · draft_reply<br/>the reply"]]
        D4 --> D5{"Desk agent<br/>edits, Approve"}
    end

    subgraph Voice["Voice agent · a missed caller · page /agent"]
        direction LR
        V1["caller_file<br/>machines, billing,<br/>last visit, visit offer"] --> V2[["Claude · call_agent<br/>one spoken turn,<br/>repeated"]]
        V2 --> V3[["Claude · summarize_call<br/>the request, as JSON"]]
        V3 --> V4["call_request<br/>day, technician, billing<br/>from the data"]
        V4 --> V5{"Stored only if a visit<br/>or a call-back is agreed"}
    end

    subgraph Unpaid["Unpaid invoices · page /impayes"]
        direction LR
        U1["debtor<br/>overdue invoices, step reached,<br/>doubtful invoices removed"] --> U2[["Claude · draft_reminder<br/>one email for<br/>all the invoices"]]
        U2 --> U3{"Accounts<br/>edits, Approve sending"}
    end

    subgraph NoAI["No AI · Monday board, sales box, missed calls · pages /board, /rappels"]
        direction LR
        N1["Computed when the brain is built<br/>43 jobs waiting for a part · 151 offers<br/>36 numbers to call back"] --> N2{"Dispatcher, salesperson, desk<br/>one click per hand-off,<br/>offer or call"}
    end

    BR --> Desk
    BR --> Voice
    BR --> Unpaid
    BR --> NoAI

    subgraph Legend["Legend"]
        direction LR
        K1["Lookup in Brévane's data<br/>plain Python, no AI"]
        K2[["Claude call<br/>claude-opus-5-5"]]
        K3{"A person<br/>decides"}
        K1 ~~~ K2 ~~~ K3
    end
    BR ~~~ Legend

    classDef ai fill:#fde7d8,stroke:#d9480f,stroke-width:2px,color:#000
    classDef lookup fill:#e7f0fb,stroke:#1c64b0,color:#000
    classDef human fill:#e6f4ea,stroke:#2b8a3e,color:#000
    classDef data fill:#f1f3f5,stroke:#495057,color:#000
    class D2,D4,V2,V3,U2,K2 ai
    class D1,D3,V1,V4,U1,N1,K1 lookup
    class D5,V5,U3,N2,K3 human
    class BR data
```

The same chart as an image: [`docs/agents-orchestration.png`](docs/agents-orchestration.png).

![Agent orchestration chart](docs/agents-orchestration.png)

## 2. The agents at a glance

| Agent | Page · route | Its one job | What it is given (from the brain) | What it returns | Guardrail | Effort |
|---|---|---|---|---|---|---|
| [`read_email`](ai.py#L95) | Desk `/` · `POST /api/triage` | Find who wrote, which machine is broken, the fault, the urgency | The email; up to 12 candidate customers, each with its contact, `past_requests` and up to 40 machines; the 14 fault codes, each with the 4 most common real customer phrasings | JSON: `customer_id`, `machine_id`, `fault_code`, `urgency`, `customer_name`, `reason` | Schema enums built from the candidates: only real ids, or `aucun`. Machine dropped if it is not the chosen customer's | medium |
| [`draft_reply`](ai.py#L144) | Desk `/` · `POST /api/triage` | Write the reply to the customer | Facts only: customer, machine, fault, urgency, technician, day, the exact billing sentence | Plain text under 120 words | Must copy the billing sentence; no part refs, stock or codes; promise nothing not in the facts | low |
| [`call_agent`](ai.py#L190) | Voice `/agent` · `POST /api/call` | Call back a missed caller, one spoken turn at a time | The caller file: missed calls, customer, machines with the billing sentence of each, last visit, next visit, visit offer (day, technician); the last 20 turns | One or two sentences under 40 words, read aloud by the browser | "Never invent a fact, a price, a day or a name that is not in the file"; no codes; invoices and quotes go to a colleague | low |
| [`summarize_call`](ai.py#L211) | Voice `/agent` · `POST /api/call/end` | Turn the finished call into a request | The transcript (last 40 turns); this customer's machines as the only allowed choices | JSON: `outcome`, `machine`, `problem`, `urgency`, `business_name`, `summary` | Enums for outcome and machine; the visit day, technician and billing are then taken from the data, never from Claude ([`call_request`](brain.py#L267)) | low |
| [`draft_reminder`](ai.py#L164) | Unpaid `/impayes` · `POST /api/relance` | One payment reminder for all of a customer's overdue invoices | Customer, contact, step reached (0 to 3), today, deadline, each invoice (number, date, amount, days late), total | Plain text under 170 words | Amounts and dates copied as given; invoices billed "no contract" on a machine under contract are removed before the call | low |

Shared by all five ([`_call`](ai.py#L41)): model `claude-opus-5-5`, 45 s timeout and 1 retry (Vercel stops at 60 s), server-side fallback if the model declines, `stop_reason` checked before the answer is used, and every request and answer logged to stdout with its `request_id`.

## 3. How the data reaches the agents

The agents never read Brévane's raw files. [`scripts/build_brain.py`](scripts/build_brain.py) reads them once, cleans and joins them, prints check figures, and writes `brain/brain.json` (8 MB, committed). [`brain.py`](brain.py) loads it when the server starts and answers lookups in microseconds.

```mermaid
flowchart LR
    subgraph Raw["Brévane's files · data/ · Paris + Lyon"]
        direction TB
        R1["crm/ · 2 CRMs<br/>Sellsy Paris, EBP Lyon"]
        R2["parc/ · installed base<br/>contrats/ · maintenance contracts"]
        R3["interventions/ · 24 months of jobs<br/>+ the parts fitted on each"]
        R4["stock/ · catalogue, warehouses, vans<br/>rh/ · staff and roster"]
        R5["messagerie/ · sav@ and compta@ emails<br/>telephonie/ · Aircall calls"]
        R6["finance/ · invoices Paris + Lyon<br/>interventions_planifiees · 1–5 Dec"]
    end

    BB["build_brain.py · reads 17 files<br/>Lyon: semicolon separator, BOM,<br/>1 140,00 numbers, mixed dates,<br/>initials → employee id<br/>SIRET without spaces"]

    subgraph Brain["brain.json · 8 MB"]
        direction TB
        B0["158 inbox emails<br/>sav@ and sav-lyon@, 16–30 Nov"]
        B1["5,381 customers<br/>3,855 known addresses<br/>3,170 sender histories"]
        B2["28,580 machines<br/>1,675 contracts"]
        B3["14 fault codes<br/>with real customer wording"]
        B4["486 part statistics"]
        B5["571 parts · warehouse stock<br/>62 vans · 16-day roster"]
        B6["36 numbers to call back"]
        B7["40 biggest debtors<br/>112 invoices to correct"]
        B8["190 jobs of 1–5 Dec<br/>fix today · sales flags"]
    end

    R1 & R2 & R3 & R4 & R5 & R6 --> BB --> Brain

    B0 --> FC["find_customers"]
    B1 --> FC --> A1[["read_email"]]
    B2 --> A1
    B3 --> A1
    B4 --> P["suggest_parts"]
    B5 --> T["pick_technician · where_is"]
    B2 --> C["contract_terms"]
    P & T & C --> A2[["draft_reply"]]
    B6 --> CF["caller_file"] --> A3[["call_agent · summarize_call"]]
    B7 --> DB["debtor"] --> A4[["draft_reminder"]]
    B8 --> NB["board and sales box<br/>no AI"]

    classDef ai fill:#fde7d8,stroke:#d9480f,stroke-width:2px,color:#000
    classDef lookup fill:#e7f0fb,stroke:#1c64b0,color:#000
    class A1,A2,A3,A4 ai
    class FC,P,T,C,CF,DB,NB lookup
```

| Brain section | Built from | Size | Used by |
|---|---|---:|---|
| `customers`, `email_index`, `sender_history` | `crm/clients_idf_sellsy.csv`, `crm/clients_lyon_ebp.csv`, earlier emails that opened a job | 5,381 customers (4,152 Paris, 1,229 Lyon) | [`find_customers`](brain.py#L40), [`past_requests`](brain.py#L70) → `read_email` |
| `machines`, `contracts` | `parc/parc_equipements.csv`, `contrats/contrats_maintenance.csv` | 28,580 machines, 1,675 contracts (1,323 active) | candidates for `read_email`, [`contract_terms`](brain.py#L177) → `draft_reply`, `call_agent` |
| `part_stats` | `interventions/interventions_idf.csv` + `pieces_utilisees.csv` | 486 keys: fault + brand + type (389), fault + type (83), fault (14) | [`suggest_parts`](brain.py#L94) |
| `fault_codes` | the customers' own words (`symptome_client`) on past Paris jobs | 14 codes, 4 real phrasings each | `read_email` |
| `parts`, `warehouses`, `vans`, `technicians`, `roster` | `stock/*.csv`, `rh/salaries.csv`, `rh/planning_techniciens.csv` | 571 parts, 62 vans (1,863 stock lines), 16 roster days | [`pick_technician`](brain.py#L134), [`where_is`](brain.py#L152) |
| `inbox` | `messagerie/courriels.jsonl`, first email of each thread to `sav@` / `sav-lyon@`, 16–30 Nov | 158 emails (122 Paris, 36 Lyon) | the desk |
| `callbacks` | `telephonie/appels_aircall.csv`, the CRM phone numbers, the job history | 36 numbers, 40 unanswered calls, 18 known customers | [`caller_file`](brain.py#L230) → `call_agent` |
| `unpaid` | `finance/factures_*.csv`, the reminders `compta@` already sent | €1,935,922 overdue, 1,008 customers, 40 listed, 112 invoices to correct | [`debtor`](brain.py#L222) → `draft_reminder` |
| `board` | `interventions/interventions_planifiees.csv` + stock + contracts | 190 jobs, 43 waiting for a part, 151 offers | the board (no AI) |

## 4. What an agent actually sees: the demo email

The email of 26 Nov, 20:45, to `sav@` (from the dataset's inbox, `M015198`):

> **From:** gerance@restaurantd-entreprise.fr · **Subject:** Demande d'intervention
> Bjr · GLACE SUR LE VENTILO DE LA VITRINE RÉFRIGÉRÉE · C'est urgent. · Thomas Nicolas

**Step 1, lookup.** `find_customers` finds **9 customers** behind that address, all company restaurants ("Restaurant d'entreprise …"). Three of them have *more* earlier requests from it than the right one, so "pick the most frequent" would be wrong:

| Candidate | City | Contact on file | `past_requests` | Machines |
|---|---|---|---:|---:|
| **Parc Tertiaire** (CLI-12470) | Paris 7e | **Thomas Nicolas** | 3 | 11 |
| Résidence Bleue Centre 57 (CLI-19442) | Versailles | Émilie Ferreira | 4 | 14 |
| EHPAD Les Tilleuls Bis 2 (CLI-19759) | Paris 8e | Inès Roussel | 4 | 16 |
| Les Glycines Gare 19 (CLI-21318) | Paris 20e | Florian Garnier | 4 | 12 |
| 5 more | | | 0 to 1 | 7 to 17 |

**Step 2, what `read_email` receives** (trimmed; the real message is 17,173 characters):

```json
{
  "email": {"from": "gerance@restaurantd-entreprise.fr", "subject": "Demande d'intervention",
            "body": "Bjr\n\nGLACE SUR LE VENTILO DE LA VITRINE RÉFRIGÉRÉE\nC'est urgent.\nThomas Nicolas"},
  "candidates": [
    "…",
    {"id": "CLI-12470", "name": "Restaurant d'entreprise Parc Tertiaire", "city": "Paris 7e",
     "agency": "Gennevilliers", "contact": "Thomas Nicolas", "past_requests": 3,
     "machines": [
       {"id": "EQ-133265", "type": "Refrigerated display case", "brand": "Polarys", "model": "POL-VR578", "place": "dining room"},
       {"id": "EQ-133295", "type": "Walk-in cold room", "brand": "Frigonord", "model": "FRI-CF852", "place": "storeroom"},
       "… 9 more machines"]},
    "… 7 more candidates"
  ],
  "fault_codes": {
    "FROID-03": {"label": "Frost on the evaporator",
                 "examples": ["glace sur le ventilo de l'armoire froide", "glace sur le ventilo de la vitrine", "…"]},
    "… 13 more codes"
  }
}
```

The schema sent with it is built for this email: `customer_id` must be one of the 9 ids (or `aucun`), `machine_id` one of their **107 machine ids** (or `aucun`), `fault_code` one of the 14 codes, `urgency` P1, P2 or P3. Claude chooses; it never types an id.

**What came back** (live app, 19 Dec, 4.8 s for the whole card):

```json
{"customer_id": "CLI-12470", "machine_id": "EQ-133265", "fault_code": "FROID-03", "urgency": "P1",
 "reason": "The email is signed by Thomas Nicolas, the contact at the Parc Tertiaire company restaurant, and their only refrigerated display case is the one in the dining room."}
```

The fault examples are not written by us: they are the most common phrasings customers really used on past jobs with that code. That is how the agent understands "ventilo", "CF" or "vitrine" in the customers' own French.

## 5. One email, end to end

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant T as triage.py · plain Python
    participant B as brain.py · lookups
    participant R as Claude · read_email
    participant D as Claude · draft_reply
    actor A as Desk agent
    C->>T: Email to sav@ · GLACE SUR LE VENTILO DE LA VITRINE · C'est urgent · Thomas Nicolas
    T->>B: find_customers(sender, subject, body, Paris box)
    B-->>T: 9 candidates, 107 machines, past_requests 0 to 4
    T->>R: email + 9 candidates + 14 fault codes with real customer wording
    R-->>T: CLI-12470 signed by its contact · EQ-133265 its only display case · FROID-03 · P1
    T->>B: suggest_parts(FROID-03, Polarys, display case)
    B-->>T: NTC probe used in 12 past repairs · Polarys controller 9 · other NTC probe 1
    T->>B: visit_day · pick_technician · where_is
    B-->>T: Friday 27 Nov · Maxime Dupuis, probe in his van · controller at Gennevilliers
    T->>B: contract_terms(EQ-133265)
    B-->>T: Confort contract, travel and labour included, parts billed
    T->>D: facts only · customer, machine, fault, P1, technician, day, billing sentence
    D-->>T: reply in plain words, no codes, one tip to protect the food
    T-->>A: one card in 4.8 s
    A->>A: checks, picks the machine if needed, edits, Approve · logged, nothing sent
```

The reply Claude wrote in that run:

> Dear Thomas Nicolas,
> Thank you for your message. We understand that frost has built up on the evaporator of your Polarys refrigerated display case in the dining room, and that this is urgent.
> Our technician Maxime Dupuis will come on Friday 27 November.
> Billing: Confort contract: travel and labour included, parts billed.
> Until the visit, please move the most sensitive food to another cold unit, such as a cold room or another fridge, and keep the display case closed as much as possible to hold the cold inside.
> Kind regards, The after-sales team, Brévane Froid & Cuisine

**Checked against the dataset:** the job Brévane opened from this email (INT-IDF-2026-18227) changed the probe `SONDE-UNI-100` on 30 Nov, our first suggestion, which was already in Maxime Dupuis's van 3 days earlier.

How the lookups choose, in [`brain.py`](brain.py):
- **Parts** ([`suggest_parts`](brain.py#L94)): the most fitted parts for the same fault on the same brand and machine type, falling back to fault + type, then fault alone.
- **Day** ([`visit_day`](brain.py#L118)): the same day if the email came before noon, else the next day with someone on the roster.
- **Technician** ([`pick_technician`](brain.py#L134)): among those of the agency working that day (42 on Friday 27 Nov in Paris), the one whose van holds the likely parts: part 1 counts 3 points, part 2 counts 2, part 3 counts 1.
- **Where each part is** ([`where_is`](brain.py#L152)): their van, a working colleague's van, the agency's warehouse, the other city's warehouse, or "to order".
- **Billing** ([`contract_terms`](brain.py#L177)): the tier rules of `conditions_contrats_2026.md` and the 2026 rate card. An expired contract counts as none.

## 6. The voice agent: a loop, not one call

The missed-calls list (36 numbers nobody called back between 16 and 30 Nov) feeds a voice agent. The browser listens and speaks (Web Speech API); Claude decides what to say, one turn at a time, from the caller's file only.

```mermaid
sequenceDiagram
    actor P as Person on the phone
    participant W as Browser · agent.html
    participant API as app.py
    participant B as brain.py
    participant V as Claude · call_agent
    participant S as Claude · summarize_call
    W->>API: POST /api/call · phone + the call so far
    API->>B: caller_file(phone)
    B-->>API: missed calls, customer, machines with billing, last visit, visit offer
    API->>V: caller file + the last 20 turns
    V-->>API: next sentence, under 40 words, no codes
    API-->>W: say
    W->>P: the browser reads it aloud
    P->>W: answers, the browser turns speech into text
    Note over W,V: repeated at every turn
    W->>API: hang up · POST /api/call/end
    API->>S: transcript + this customer's machines as the only choices
    S-->>API: outcome, machine, problem, urgency, summary as JSON
    API->>B: call_request · day, technician, billing from the data
    API-->>W: request stored if a visit or a call-back was agreed
```

Example of a caller file (real, number 06 39 98 88 49): *Cantine Résidence Bleue II 34, Issy-les-Moulineaux, contact Florian Dumont; 1 missed call, Friday 27 November at 19:18, waited 7 min, menu choice "new breakdown"; visit offer Tuesday 1 December with Maxime Dupuis; each machine with "Out of contract: travel €79, labour €92 an hour, and parts billed".* The agent can say these facts and nothing else.

## 7. Payment reminders

```mermaid
flowchart LR
    I["Invoices Paris + Lyon<br/>+ the reminders compta@ already sent"] --> U["build_unpaid<br/>€1.94M overdue on 1 Dec<br/>1,008 customers, 2,339 invoices"]
    U --> X["112 invoices, €33,920<br/>billed out of contract while the<br/>installed base says under contract:<br/>to correct, never chased"]
    U --> D["40 biggest debtors<br/>next step on the ladder Brévane uses:<br/>reminder, second, final, formal notice"]
    D --> F["POST /api/relance · facts only<br/>numbers, dates, amounts, total,<br/>deadline 8 days later"]
    F --> C[["Claude · draft_reminder<br/>one email for all the invoices,<br/>tone set by the step"]]
    C --> H{"Accounts edits<br/>Approve sending"}
    H --> L["Logged · nothing sent"]
    classDef ai fill:#fde7d8,stroke:#d9480f,stroke-width:2px,color:#000
    classDef human fill:#e6f4ea,stroke:#2b8a3e,color:#000
    class C ai
    class H human
```

The step is one past the furthest reminder already sent on the customer's invoices, at most the formal notice ([`build_brain.py`](scripts/build_brain.py), `build_unpaid`). Example: Maison Doré Nord 29 owes €67,519.84 on 7 invoices and the earlier reminders already went out, so the draft is a formal notice listing the 7 invoices and the total.

## 8. Why AI here, and lookups there

| Step | Done by | Why |
|---|---|---|
| Who may have written (candidates) | Lookup: address, earlier emails, domain, name in the text | Exact and cheap. It keeps the AI's choice small and real: 9 customers, not 5,381 |
| Which candidate wrote, which machine, which fault, how urgent | **Claude** (`read_email`) | Messy French, capitals, slang, signatures. Keyword or frequency rules fail: on the demo email they would pick a customer with more past requests |
| Which spare parts | Lookup: counts over 24 months of repairs | A statistic anyone can check. An LLM would guess |
| Which technician, which day, where the part is | Lookup: roster + van and warehouse stock | Must be exact: a wrong van means a second trip |
| What is billed | Lookup: contract rules + rate card | A commercial commitment: never generated, always copied |
| The reply, the phone conversation, the reminder | **Claude** (`draft_reply`, `call_agent`, `draft_reminder`) | Writing and talking are language tasks. The facts are given; the words are Claude's |
| What a call agreed | **Claude** (`summarize_call`), then the data | Claude reads the call; the visit day, technician and billing are filled from the data |
| Board, sales box, missed-calls list | Lookup only, computed in `build_brain.py` | Counting and rules. No language, so no AI |

Design choices and their trade-offs:

- **Single-job agents chained by code, not one autonomous agent with tools.** Each call has one prompt, one schema and one place in the code, so a wrong answer is traced to one call in the logs. It cannot loop or wander, and one email takes 5 to 10 s. The trade-off: new behaviour means new code, not a new prompt.
- **No vector search or RAG.** The brain is pre-joined data with exact keys (address, customer id, fault code, part ref). Retrieval is a dictionary lookup, so the context is small and exact instead of "the most similar chunks".
- **Few-shot examples drawn from the data.** Each fault code comes with the 4 most common phrasings real customers used for it.
- **Constrained output.** `read_email` and `summarize_call` return JSON that must match a schema whose enums are built for each request from the real candidates.
- **Effort matched to the task.** `medium` only for `read_email`, where the hard choice is (1 machine among 11 for the demo customer); `low` for the four writing and talking tasks, to keep the page fast.
- **Facts in, words out.** The writers get facts and must copy the billing sentence; they are told not to mention codes, stock or anything not given.
- **A person approves.** The right part is in our top 3 suggestions 55% of the time on past repairs, and some emails cannot tell two machines apart. The AI removes the searching; the person keeps the decision.

## 9. Guardrails: how the agents are kept from making things up

| Risk | What stops it | Code |
|---|---|---|
| An invented customer or machine id | The schema enums only allow the candidates' ids, or `aucun` | [`ai.py#L101-L115`](ai.py#L101-L115) |
| A machine of another customer | Dropped if it does not belong to the chosen customer; the person picks | [`ai.py#L123-L131`](ai.py#L123-L131) |
| An invented outcome or machine after a call | Enums for outcome and machine; day, technician and billing come from the data | [`ai.py#L213-L225`](ai.py#L213-L225), [`brain.py#L267-L290`](brain.py#L267-L290) |
| A wrong price or contract in a reply | The billing sentence is computed from the contract file and must be copied | [`brain.py#L177-L198`](brain.py#L177-L198), [`ai.py#L134-L141`](ai.py#L134-L141) |
| An invented fact on the phone | The prompt holds only the caller file and forbids anything not in it | [`ai.py#L169-L187`](ai.py#L169-L187) |
| Chasing a debt that is our own billing error | Invoices with a contract doubt are removed before the call | [`app.py#L222-L224`](app.py#L222-L224) |
| A refusal, a cut answer, an outage | Server-side fallback; `stop_reason` checked; 45 s timeout, 1 retry; a plain message on screen | [`ai.py#L37-L67`](ai.py#L37-L67) |
| A silent mistake | Every request and answer logged with model, `request_id` and token usage | [`ai.py#L45`](ai.py#L45), [`ai.py#L60-L62`](ai.py#L60-L62) |
| Something sent without a person | No route sends anything: approvals are logged and kept in the browser | [`app.py#L148-L160`](app.py#L148-L160), [`app.py#L241-L245`](app.py#L241-L245) |

## 10. How well it works (measured)

| What | Result | Source |
|---|---|---|
| Right customer, on 10 real inbox emails (5 Paris, 5 Lyon) + the demo email | **11 of 11** (9 of 11 before PR #26 made the candidate search look in the inbox's own city first and use earlier emails from the same address) | [issue #9](https://github.com/abdelaziz-lounes/kaoly-hackathon/issues/9) |
| Right machine on those 10 | 6 exactly the real job's machine, 1 defensible, 3 where the customer has 2 to 6 machines of that type, so the card asks the person | issue #9 |
| Time per email, live | 5 to 10 s (4.8 s for the demo email on 19 Dec) | live app |
| Right spare part in the top 3 | 55% on held-out repairs (learned on Dec 2024–May 2026, scored on Jun–Nov 2026) | [`DATA_MAP.md`](DATA_MAP.md) |
| Figures the brain must reproduce | 190 jobs, 43 waiting for a part, 21 fixable today (15 + 6), offers 19 + 75 + 57 | printed by `build_brain.py` |

## 11. When something fails, what happens

| Case | What the app does | Code |
|---|---|---|
| No customer matches the sender or a name in the email | Message: add the restaurant's name, and a Try again button | [`triage.py#L25-L27`](triage.py#L25-L27) |
| Claude cannot choose the customer | Message: handle this email by hand | [`triage.py#L34-L35`](triage.py#L34-L35) |
| The email does not say which machine | `machine_id` stays empty; the card asks the person; parts fall back to fault + type | [`ai.py#L80-L83`](ai.py#L80-L83), [`brain.py#L101`](brain.py#L101) |
| Several sites share one address and nothing else tells them apart | The site with the most past requests, and the reason says the desk must confirm | [`ai.py#L75-L79`](ai.py#L75-L79) |
| The AI service is down, refuses or cuts its answer | A plain message and a retry; nothing is half-filled | [`ai.py#L56-L66`](ai.py#L56-L66) |
| A call ends with nothing said, or nothing agreed | No request stored | [`app.py#L194-L202`](app.py#L194-L202) |
| All of a debtor's invoices are doubtful | No reminder: they must be corrected first | [`app.py#L222-L224`](app.py#L222-L224) |

## 12. Check it yourself

| Claim | How to check |
|---|---|
| The AI really runs | Open the live app and click the 26/11 20:45 email: each click is a new Claude call, and the card takes 5 to 10 s. Paste your own email to test something the data has never seen. Each call is in the Vercel logs (`ai_call`, `request_id`) |
| Ids cannot be invented | Read the schema in [`ai.py#L101-L115`](ai.py#L101-L115) |
| The figures come from the data | `brain/brain.json` is committed; `python scripts/build_brain.py` rebuilds it from `data/` and prints the check figures |
| The board and sales box use no AI | [`app.py#L42-L63`](app.py#L42-L63) and [`app.py#L101-L112`](app.py#L101-L112) only read the brain |
| Nothing is sent | [`app.py#L148-L160`](app.py#L148-L160), [`app.py#L241-L245`](app.py#L241-L245): log and return `"sent": false` |

Repository map:

| File | Role |
|---|---|
| [`ai.py`](ai.py) | The 5 Claude calls, their prompts, schemas and checks |
| [`triage.py`](triage.py) | One email, step by step: lookups, then `read_email`, then lookups, then `draft_reply` |
| [`brain.py`](brain.py) | Lookups on `brain/brain.json`; no AI |
| [`app.py`](app.py) | Pages and API routes |
| [`scripts/build_brain.py`](scripts/build_brain.py) | Builds the brain from Brévane's files and prints the check figures |
| [`templates/`](templates) | The pages; approvals kept in `localStorage`; the voice page uses the browser's speech recognition and synthesis |
