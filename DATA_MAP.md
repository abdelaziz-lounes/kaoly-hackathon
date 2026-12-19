# DATA_MAP — Brévane Froid & Cuisine data room

Source: the event data room, `github.com/abhinxx/kaoly-hackathon-2026`, copied into `data/` (git-ignored until the organisers confirm it may be published; their own repo is public with `data/` inside, so it is very likely fine).
Export date 2026-12-01. History 2024-12-01 → 2026-11-30, plus a live week 1–5 Dec 2026.
All figures below were computed from the raw files, and re-checked on 19 Dec with a second independent script. "IDF" means Paris (Gennevilliers); "Lyon" means Vénissieux.

## 1. Inventory

| File | Rows | What it is | Key / quirks |
|---|---:|---|---|
| `interventions/interventions_idf.csv` | 41,277 | Every Paris field visit | `INT-IDF-…`. 326 duplicate IDs, 430 negative on-site durations. `rapport` = app/papier |
| `interventions/interventions_lyon.csv` | 12,942 | Lyon visits, paper slips re-keyed into Excel | `;`, `LYyy-…`. Tech initials (23 initials shared by 2+ staff). 5,978 visits give the machine as free text, not an `EQ-` ID |
| `interventions/interventions_planifiees.csv` | 190 | **Live board 1–5 Dec**: 16 in progress, 131 planned, 43 waiting on a part | 95 of the 190 are return visits |
| `interventions/pieces_utilisees.csv` | 9,128 | Parts fitted per visit | origin: warehouse 3,706, supplier order 2,970, van 2,452 |
| `finance/factures_idf_sage.csv` | 31,663 | Paris invoices (Sage 100) | `FA…`, has `nb_relances` and payment date |
| `finance/factures_lyon_ebp.csv` | 9,661 | Lyon invoices (EBP) | `;`, `1 140,00`, mixed `dd/mm/yy`. 1,721 visit invoices have no job-sheet ref |
| `commerce/devis.csv` | 4,864 | Quotes | €55M quoted in total |
| `contrats/contrats_maintenance.csv` | 1,675 | Maintenance contracts | Essentiel / Confort / Premium; renewal `tacite` (automatic) or `expresse` (explicit) |
| `crm/clients_idf_sellsy.csv` | 4,152 | Paris customers | 53 SIRETs shared by 2+ accounts |
| `crm/clients_lyon_ebp.csv` | 1,229 | Lyon customers | `;`. 37 SIRETs also appear in the Paris CRM |
| `parc/parc_equipements.csv` | 28,580 | Installed machines at clients | 7,679 with no refrigerant recorded; 3,083 charges written `0,15`; leak-check date filled for only 14% |
| `telephonie/appels_aircall.csv` | 93,113 | Inbound calls | 13,795 missed |
| `messagerie/courriels.jsonl` | 37,462 | 7 shared mailboxes | `compta@` 17,488 (mostly payment reminders), `sav@` 11,367, `sav-lyon@` 4,671, `devis@` 3,339 |
| `messagerie/teams.jsonl` | 10,830 | Internal chat | `#magasin` 5,110 ("pas en stock, je commande", "rupture fournisseur, 8 j") |
| `rh/salaries.csv`, `rh/planning_techniciens.csv` | 160 / 30,817 | Staff and daily tech roster | 72 techs on the roster |
| `stock/*` | 571 / 2,480 / 84 | Catalogue, warehouses, vans vs 2019 kit, warranty claims | Lyon warehouse: 552 of 571 refs at zero |

Join keys: customer `CLI-xxxxx` (Paris) ≠ `411LYxxxx` (Lyon), so match on SIRET with spaces stripped. Machines `EQ-xxxxxx`. Visits `INT-IDF-…` / `LYyy-…`. Contracts `CT-IDF-…` / `CT-LY-…`.

## 2. Where the business breaks: figures you can quote

### A. Return visits caused by missing parts (field capacity)
- **20.5% of Paris visits (8,479) and 20.9% of Lyon visits (2,710) are return visits.** The share has been flat for two years; the mobile app did not move it (completed Paris breakdowns resolved on the first visit: 68.9% overall, 68.6% with the app vs 70.0% on paper).
- Where the original visit is linked, **72% of returns (3,987 / 5,541) happened because a part had to be ordered**. 3,246 Paris reports literally say the part was "pas dans le véhicule" or not in the kit.
- Paris return visits alone took **14,489 technician-hours over 24 months** (103 min each, travel included). That is about 4.5 full-time technicians every year. Adding Lyon: **about 5,600 returns a year, about 9,600 technician-hours, so about 6 of the 62 technicians** (assuming a Lyon return takes as long as a Paris one, 1,600 h per full-time technician), while the company is not allowed to hire.
- **Capacity is shrinking:** 10 technical staff left in the 24 months (9 were hired). Under safeguard, leavers can no longer be replaced.
- **The van kit is from 2019 and no longer fits the work:** only 9 of the 40 most-used parts are in it, it covers 34% of the part lines fitted (37% by quantity), and 27% of kit slots are empty in the vans (65.5% below target).
- **Live week (1–5 Dec):** 43 jobs are blocked "waiting on a part" (37 Paris, 6 Lyon; 17 are P1). **For 15 of them the part is in their own site's warehouse (7 more only in the other site's). For 6 more it is in the van of a colleague from the same agency who works that day: 21 can be unblocked today without ordering anything.** (A looser count gave 26: it also counted vans in the other city and technicians who are off that day.)
- The parts are predictable: within a fault code, the most common part family covers 37–64% of repairs, and the machine's brand (from `parc`) gives the exact reference (e.g. `REGUL-KAL-100`).
- **Tested on held-out data** (learned from Dec 2024–May 2026, scored on Jun–Nov 2026): fault code + brand + machine type puts the part actually fitted in the **top 3 suggestions 55% of the time** (58% when the machine is in `parc`), top 5 61%, top 1 33%. The customer's free-text symptom points to the right fault code 86% of the time. Good enough to suggest a part, not to decide alone.

### B. Cash: overdue money, slow billing, possibly unbilled work
- **€1.94M overdue at export** (Paris €1.52M, Lyon €0.42M), of which **€715k is more than 180 days late**. 63% of invoices are paid after their due date. The top 20 Paris debtors owe €559k.
- Reminders are sent by hand: `compta@` sent **17,178 reminder emails** (9,066 first reminders, 4,685 second, 2,045 final, 1,068 formal notices). There were 203 "invoice error" replies.
- **Lyon invoices a visit 15 days after it happens (median) vs 3 days in Paris**, because paper slips are re-keyed 8 days late (median; max 105 days).
- Completed Paris visits with **no invoice**: 11,752 (30%). Most are legitimately covered by a contract. Applying the tier rules (Essentiel pays labour, Confort pays parts, Premium pays nothing), the real Paris leak is **about 830 billable breakdowns never invoiced** (768 with no contract, 62 Essentiel, with the tier taken from the machine's contract in `parc`), **of which 759 are already past the 6-week cut-off**, so lost for good. An earlier count gave 844 (786 no contract, 58 Essentiel), about €185k over 24 months. Lyon has 5,618 completed slips without a linked invoice: 1,721 invoices carry no slip ref, 135 slips were never keyed, and 602 were keyed more than 3 weeks late (the rule says a visit not invoiced within 6 weeks is never invoiced). ⚠ The Lyon figure needs matching by customer and date before it is quoted.
- **3,441 Paris visits carry a contract different from the one on the machine** (`parc`, which is the authoritative source). This is where the "I'm under contract" disputes come from.
- 2,236 Paris return visits were for contract customers, so they earned nothing: return travel is never billed again and labour is included.

### C. Quotes: slow, then never chased
- **1,979 quotes worth €24.6M (41%) got no answer at all.** 1,603 were accepted (€16.1M, €10k on average).
- Median 6 days from request to quote sent. **Acceptance falls with delay: 41% if sent within 2 days, 34% at 3–7 days, 29% at 8 days or more.**
- 1,207 of the unanswered quotes never appear in a follow-up email. No follow-up sequence exists in `devis@`.
- When a technician flags "quote needed", the quote does get linked (416/416 Paris, 134/134 Lyon), so that hand-off works. The weak points are speed and follow-up.
- Illustration (correlation, not proof): bringing everything to the ≤2-day rate means about +8 points on ~2,400 quotes/yr, roughly **+190 jobs, about €1.9M/yr of signed work**.

### D. Contracts lost by forgetting to renew
- **All 223 expired, not-renewed contracts were explicit-renewal (`expresse`) contracts: €306k/yr of recurring revenue** lost. No auto-renewal contract expired; the 129 terminations were all automatic-renewal contracts cancelled by the customer.
- 285 explicit-renewal contracts are active now (€395k/yr). **65 of them come up for renewal in the next 90 days (€85k/yr).** These active contracts have no `date_fin`, so the date is the last renewal (or start) + 1 year.
- 1,413 Paris clients had 6 or more breakdowns in 24 months and have no active contract (1,269 never had one): upsell targets.

### E. Refrigerant (F-gas) leak checks: legal exposure plus revenue
- Using the memo's rule (more than 5 t CO₂e means a check every 12 months, more than 50 t every 6), **3,858 machines have no recorded check (1,930) or are overdue (1,928)**.
- 537 of them are under a Brévane contract, where checks are included, so the gap is Brévane's own breach. **The other 3,321 are a sale never offered**, about €480k at €145 / €135 each. The QHSE manager confirms it: "We never offer it to them."
- 2,032 of these run on R404A, a high-GWP gas being phased out, so they are replacement-quote candidates.

### F. Intake: phones and inboxes
- 13,795 calls missed (14.8%). **9,059 of those callers called back the same day.** **4,739 missed calls were never followed by an answered call from the same number within 24 hours** (about 2,400 a year of customers who may have gone elsewhere). **On Monday 8–10h, 32.1% of calls are lost**, which confirms the customer-service manager's "one in three". The missed rate is about 47% after 18h, against 7% mid-morning.
- 15,201 answered calls (27.5% of those with a reason recorded) were customers chasing the status of a job. The reason is left blank on 30% of answered calls ("too many clicks").
- 12,138 customer-started email threads, 7,671 with no reply in the mailbox. Some may have been handled by phone, so treat this as a weak signal.

### G. Smaller leaks
- Warranty: 158 claimable part lines in Paris (brand warranty period, consumables excluded), only 49 claimed (31%). That is about **€36k over 2 years** (part cost + €65 labour each). The buyer's "we miss half" is about right, but the amount is small.

## 3. What the memos and interviews say (`data/context-en/`)

**The constraint (safeguard memo, Nov CODIR):** a court ruling on 14 Oct 2026 put the company under supervision. No hiring, no replacing leavers, no investment over €10k without the administrator's approval. A plan must reach the court **before 30 June 2027** and show **about €1M a year better net result plus cash in H1**, otherwise the company moves to judicial reorganisation. Two hiring requests (after-sales desk, sales admin) were denied on 19 Nov.

**The real P&L** (`comptes_simplifies`): revenue €12.2M (2024) → €13.1M (2025) → €14.15M (2026 forecast). Net result −€180k → −€410k → **−€660k**. Receivables went from €2.64M to **€3.47M in 11 months**. The €800k overdraft was cut to zero. Purchases rose from 35.0% to 36.7% of revenue, about €240k of margin lost.

**What the CEO (Marion) asks for:** "Tell me where we are losing money, with a number, and what I should do on Monday." Her three questions to the Nov CODIR: where we lose money (quantified), what can change in January without hiring, and **whether AI can absorb the Customer Service and Sales Admin workload**. "If AI can do the work of the two people I'm not allowed to recruit for the call center, I'll sign tomorrow." Constraints: "I don't want yet another tool that nobody opens. My technicians are 45 on average and have a phone."

**Beliefs the data contradicts (good pitch openers):**

| Who | Says | Data says |
|---|---|---|
| Ops Director / Paris scheduler | First-visit fix is 80% / "9 out of 10" | 68.9% of completed breakdowns resolved on the first visit; 20.5% of all visits are returns |
| Lyon director | "Half as many return visits as Paris" | Lyon 20.9% vs Paris 20.5%, the same |
| CEO | "I'm sure we bill everything we do" | About 830 billable Paris breakdowns never invoiced (759 past the 6-week cut-off); 5,618 Lyon slips with no linked invoice |
| CFO | DSO about 50 days | 63% of invoices paid late, €1.94M overdue; the balance sheet implies about 75 days |
| Sales rep | "Our quotes go out in 48 hours" | Median 6 days, flat for two years |
| Customer service manager | "Mondays 8–10 we lose one call in three" | **Confirmed: 32.1%** |

**Rules a product must encode:** see the rate card (`grille_tarifaire_2026`: travel €79/€69, labour €92/€86 an hour billed per half-hour with a 1-hour minimum, leak check €145/€135). Contract tiers (`conditions_contrats_2026`): Essentiel bills labour and parts, Confort bills parts, Premium bills nothing; travel and leak checks are always included. Return travel is never billed again. A visit not invoiced within 6 weeks is never invoiced. Contracts signed from 2023 end unless renewed explicitly, with the proposal due at least 1 month before expiry. Warranty claims must be filed within 60 days of the repair; the period is 12 or 24 months depending on brand, and consumables are excluded.

**Already tried or decided, so don't pitch these as-is:** the Paris field app has been live since June 2025 (invoicing went from about D+15 to D+2), but **the Lyon rollout has been postponed three times**. The app does not manage van stock. A van-kit review was proposed in Sept and never funded. Adoption failures to design around: blank call reasons, a warranty checkbox technicians forget, an ignored Premium portal, sales reps using personal Excel files, lost paper slips.

## 4. Candidate problems, ranked by evidence and demo strength

| # | Problem | Hard evidence | Who suffers | AI-native version | Live demo on the data |
|---|---|---|---|---|---|
| 1 | **Return visits caused by missing parts** | 20.5% of visits are returns; 72% of linked returns were a part to order; ~14.5k technician-hours in Paris over 2 years (≈4.5 FTE/yr); the 2019 kit covers 34% of usage | Technicians, schedulers, P1 customers; CEO (capacity without hiring) | Predict the part from the French symptom plus the machine's brand and model (54k past visits), check which van or warehouse holds it, and assign the technician who carries it. Rebuild each van's kit from actual usage within €10k by rebalancing existing stock | **The 1–5 Dec board: 43 blocked jobs, 26 can be unblocked today (part in their own warehouse for 15, in a colleague's van for 18).** "Monday morning, unblock these now" |
| 2 | **Desk and quote load with hiring frozen** | 32% of calls lost Mon 8–10; 9,059 same-day call-backs; 27.5% are status chasing; 12k inbound emails; quotes take a median 6 days, accepted 41% vs 29% when slower; €24.6M of quotes never answered, 1,207 never chased | Customer service (10 people), sales admin (3), CEO's question 3 | An inbox/WhatsApp agent: match the customer (dedupe by SIRET), check the machine's contract, set priority, create the ticket, send arrival-time updates; replacement quotes drafted from the technician's report, rate card and catalogue, sent within 48h with an automatic follow-up. A human approves sends | Paste a real `sav@` email → ticket + contract status + reply. A real "quote needed" visit → priced draft quote |
| 3 | **Cash: collections and billing integrity** | €1.94M overdue (€715k > 180 days); 17,178 reminder emails written by hand; one collector for both sites; about 830 unbilled Paris breakdowns; 3,441 visits with the wrong contract; Lyon bills 15 days late | CFO, collections, CEO; the court wants cash in H1 | A ranked collections worklist with drafted French reminders per chain, disputes auto-checked against the authoritative contract, and every visit matched to an invoice before the 6-week cut-off | Real overdue ledger → today's 20 calls to make + drafted emails. Every 10 days of DSO ≈ €465k cash |
| 4 | **Revenue from the installed base** | 3,321 out-of-contract machines due a leak check (~€480k never offered); 2,032 on R404A (replacements); €306k/yr of explicit-renewal contracts lost (all 223 lapses); 65 renewals (€85k/yr) due in the next 90 days; 1,413 repeat-breakdown customers with no active contract | Sales, QHSE, CEO | A nightly agent producing a prioritised sales and compliance list with drafted offers | The real list for this week, with drafted offers |
| 5 | **Lyon paper capture** | Slips keyed 8 days late (median); 5,978 slips with no machine ID; the app was postponed three times | Lyon schedulers, technicians, CFO | A French WhatsApp voice note or photo becomes a structured slip and a draft invoice | Use real `Observations` text as the input |

**Tie-break (which would Marion pay for?):** #2 answers her explicit question 3 ("I'll sign tomorrow"). #1 has the strongest "on Monday" demo and attacks the biggest physical waste. #3 is the most direct cash, but it is also the obvious choice, since the CEO memo says "invoice everything, collect what we're owed", so expect many teams to pick it. #1 and #2 can share one front door: the intake agent predicts the part at the moment the breakdown is reported.

## 5. Decision (19 Dec): AI desk + right spare part, plus a sales box

**Scored on the judging rubric** (our judgment, 1–5 per criterion × weight). Each option pairs two problems from §4 on the same joined data.

| Option | Demo ×35 | Value ×30 | Creativity ×25 | Build ×10 | /100 |
|---|---|---|---|---|---|
| **#2 desk + #1 parts (chosen), with a sales box from #4** | 5 | 5 | 4 | 4 | **93** |
| #1 parts + #4 installed-base revenue | 4 | 5 | 5 | 4 | 88 |
| #3 cash + #4 installed-base revenue | 4 | 5 | 2 | 5 | 78 |

**Why this one:** it answers the CEO's question 3 head-on. The two hires the court refused (after-sales desk, sales admin) are exactly the work the agent takes over. It also attacks the biggest physical waste (about 6 technicians' time on second trips), and a judge can paste any email and see the result in seconds.

**What it does:**
1. **AI desk.** A customer email (`sav@` / `sav-lyon@`, or pasted live) is matched to:
   - the customer;
   - the right machine among theirs;
   - the contract on that machine (`parc` is the authoritative source).

   It then suggests the likely spare parts, picks the technician whose van holds them (or says "order now"), and drafts the French reply. A human approves.
2. **Monday board.** The 43 jobs blocked on a part; 21 fixable today from their own warehouse or a same-agency colleague's van. One click per hand-off.
3. **Sales box** (stretch, once 1 and 2 work). "While you're there": legal leak check due, no contract, R404A replacement, renewal due. A salesperson approves each send. On this week's 190 planned jobs:
   - 19 are on a machine due a leak check with no active contract;
   - 75 are for a customer with 6+ breakdowns (Paris + Lyon) and no active contract on that machine;
   - 57 are on R404A machines.

**Worked example (demo script):**
- Email `M015198`: `sav@`, 26 Nov 2026 20:45, from `gerance@restaurantd-entreprise.fr`: *"GLACE SUR LE VENTILO DE LA VITRINE RÉFRIGÉRÉE — C'est urgent. Thomas Nicolas"*.
- Customer: that address belongs to **9 customers** in the CRM. The signature, Thomas Nicolas, is the contact of only one: Restaurant d'entreprise Parc Tertiaire (`CLI-12470`, Paris 7e, 11 machines, 9 breakdowns in 24 months). The dataset confirms it: job `INT-IDF-2026-18227` was opened from this email for `CLI-12470`. (This file first said `CLI-15670`, a keyword guess; the job record shows it was wrong.)
- Machine: its only display case, the Polarys `EQ-133265` (dining room), under the active Confort contract `CT-IDF-0335`: travel and labour included, parts billed.
- Past repairs of frost (`FROID-03`) on Polarys display cases used:
  - temperature probe `SONDE-UNI-100` 12 times: one is in Maxime Dupuis's van (E048), who works on Friday 27 Nov;
  - Polarys controller `REGUL-POL-100` 9 times: 3 in the Gennevilliers warehouse.
- What really happened: technician E081 came on **30 Nov** and changed `SONDE-UNI-100`, taken from his van. Our first suggestion is the part actually used, and the app sends a technician who holds it on 27 Nov, 3 days earlier.
- Sales box: its Frigonord condensing unit `EQ-133284` runs on R404A (14.76 kg = 58 t CO₂e): a replacement candidate.

**Impact estimate:** avoiding a third of part-caused second trips frees about 1,340 visits a year. At the €219 average Paris breakdown invoice, that is about **€290k/yr of billable capacity**, with no hiring. It is an estimate: the one-third assumption is ours.
