# [Product name] — [one line: what it does, for whom]

**▶ Live demo: [https://kaoly-hackathon-tan.vercel.app](https://kaoly-hackathon-tan.vercel.app)**
**🎥 Demo video: [link](https://...)** · Kaoly Hackathon, Paris, 19 Dec 2026 · Team: [Name 1], [Name 2]

> At Brévane Froid & Cuisine, a breakdown email waits for someone to find the customer, the machine and the contract. Then the technician often arrives without the spare part: 1 repair visit in 5 is a second trip. With [Product name], the email is read and answered in seconds, the technician who already carries the part is sent, and a person only approves.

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

[What the product does, in 3 to 5 bullets. Describe the work it takes off people's hands, not the tech.]

1. [Step one]
2. [Step two]
3. [Human checkpoint: where a person validates, and why]

## Try it on the event dataset

| Try this | What you should see |
|---|---|
| [Action 1 on the live URL] | [Expected result] |
| [Action 2] | [Expected result] |

## Business impact

| | Before (measured in the dataset) | After |
|---|---|---|
| One service request at the desk | About 4 min to create, plus 1–2 min to check the contract, 40 times a day per agent (interview `05`) | The agent reviews a pre-filled request and approves it. [Time it in the demo] |
| Jobs blocked on a spare part this week | 43 waiting for a delivery | 21 unblocked today from stock Brévane already owns |
| Second trips caused by a missing part | About 4,000 a year (72% of about 5,600) | Estimate: a third fewer frees about 1,340 visits a year, **about €290k/yr of billable capacity** at the €219 average breakdown invoice, with no hiring |
| Leak checks offered to out-of-contract machines | 0 of 3,321 (about €476k) | Offered while the technician is on site (18 of this week's 190 jobs) |

**Deployable on Monday:** it reads only exports Brévane already has (customers from Sellsy and EBP, the installed-base file, warehouse and van stock, visit history) plus the shared inbox. No new hardware, nothing above the €10k approval line, nobody to hire. It only drafts: a person approves every reply and every hand-off.

## AI workflow

<!-- Keep it readable: research → data → models/agents → human validation → output. No raw prompt dumps. -->

```mermaid
%% Placeholders are written TODO. Keep labels in "double quotes":
%% square brackets inside a label break the diagram.
flowchart LR
    subgraph Research["1 · Understand"]
        A["Event dataset<br/>raw files"] --> B["Data reconnaissance<br/>file map, processes, volumes"]
    end
    subgraph Build["2 · AI workflow"]
        C["Ingest and normalize<br/>parse, clean, link records"] --> D{"Router<br/>which task?"}
        D -->|"TODO case A"| E["Model / agent A<br/>TODO what it does"]
        D -->|"TODO case B"| F["Model / agent B<br/>TODO what it does"]
    end
    subgraph Ops["3 · In the business"]
        G{"Human validation<br/>above a threshold"} --> H["Output in the tool<br/>people already use"]
    end
    B --> C
    E --> G
    F --> G
    H -.->|"feedback"| C
```

## Architecture

- **Frontend:** [ ]
- **Backend:** [ ]
- **AI:** [model(s), and why that model for that step]
- **Data:** [how the dataset is loaded and stored]
- **Hosting:** [Vercel / Railway / Render / Cloudflare]

## Run it locally (optional, the live URL is the reference)

```bash
git clone https://github.com/abdelaziz-lounes/kaoly-hackathon
cd kaoly-hackathon
cp .env.example .env   # then add your keys
[install command]
[run command]
```

## Team

- **[Name 1]**: [role] · [GitHub / LinkedIn]
- **[Name 2]**: [role] · [GitHub / LinkedIn]
