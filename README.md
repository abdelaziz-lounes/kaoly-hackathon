<!--
  TEMPLATE — this file goes to the repo root at 10:00. Fill the [brackets] and the TODOs in the diagram.
  Judges read this first and will not run anything locally. Keep the links at the very top.
  Delete this comment before submitting.
-->

# [Product name] — [one line: what it does, for whom]

**▶ Live demo: [https://your-app.vercel.app](https://your-app.vercel.app)**
**🎥 Demo video: [link](https://...)** · Kaoly Hackathon, Paris, 19 Dec 2026 · Team: [Name 1], [Name 2]

> [Two sentences. What used to happen at [Company], and what happens now with [Product name].]

---

## The problem

[Who at the company does what today, step by step, and where it hurts. Use the event dataset as evidence.]

- **[N] [documents / requests / hours]** per [week / month] handled by hand: [source: file in the dataset]
- [Second pain point, with a number]
- [Third pain point, with a number]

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

| | Before | After |
|---|---|---|
| [Time per task] | [x min] | [y min] |
| [Errors / delays] | [ ] | [ ] |
| [Cost or revenue] | [ ] | [ ] |

**Deployable on Monday:** [what an SMB needs to plug it in: which existing tools, which data, how long].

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
git clone https://github.com/[user]/[repo]
cd [repo]
cp .env.example .env   # then add your keys
[install command]
[run command]
```

## Team

- **[Name 1]**: [role] · [GitHub / LinkedIn]
- **[Name 2]**: [role] · [GitHub / LinkedIn]
