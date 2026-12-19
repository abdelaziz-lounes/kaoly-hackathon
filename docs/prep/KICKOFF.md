# Kickoff playbook — 09:30 → 10:45

The goal of this first hour: **choose one problem, backed by numbers from the dataset, that can be demoed live in 3 minutes.** No code before 10:45, except creating the repo and testing a deploy.

---

## 0. Background: what Kaoly does

Kaoly works with traditional European SMBs. It interviews every employee in 48 hours, maps their processes, plugs into the software they already use, and installs AI agents assembled from proven building blocks. Every action is traced to its source, and a person validates anything above a threshold. Clients cited on kaoly.fr: multi-family offices, real-estate developers, wealth managers. Typical wins:

- thousands of private-market notices read automatically;
- an operational report produced automatically;
- monthly reporting cut from several days to one review;
- periodic reports filled straight into the firm's Word template.

→ An idea that **Kaoly could deploy at a client on Monday** scores on "real business value". Speak their language: processes, exceptions, hand-offs, human validation, traceability.

## 1. During the brief (09:30) — take notes

| Question | Notes |
|---|---|
| Company: sector, size, teams | |
| Software they already use | |
| Pains the CEO names explicitly | |
| What the jury says it values | |
| What the dataset contains (as announced) | |
| Constraints (allowed models, sponsor tools, data rules) | |

**Questions for the organisers** (ask early, on WhatsApp if needed):

- [ ] May we commit the dataset to our **public** repo, or must it stay out of git?
- [ ] Sponsor credits or VMs: what exists, and how do we claim them?
- [ ] Any restriction on AI providers or tools?
- [ ] Demo link: is a video expected, or is the live URL enough?
- [ ] Is a team registration on BuilderBase needed before submitting?

## 2. Data reconnaissance (10:00 → 10:30)

Download the dataset into `./data` in the new repo. Then, in Claude Code, paste:

```text
The event dataset is in ./data. Do not build anything and do not modify any file in ./data.
1. Inventory every file: path, format, size, rows or pages, date range.
2. For each file: which business object it represents (invoices, emails, timesheets, contracts...),
   its key fields, and how files link to each other (shared IDs, names, dates).
3. Reconstruct the company's processes visible in the data: who does what, which steps are manual,
   where delays, errors, rework or lost information show up. Quantify each one
   (volume per week or month, time spent when it can be inferred, error rate).
4. List 5 candidate problems ranked by measurable impact. For each: the evidence (file and figure),
   who suffers from it, and what an AI-native version of that process would look like.
Write everything to DATA_MAP.md, with figures I can quote in a pitch.
```

Meanwhile, the teammate skims the files by hand (open 3–4 of them) to sanity-check what Claude reports.

## 3. Choose the problem (10:30 → 10:45)

Score each candidate from 0 to 5. The weights follow the official scoring.

| Candidate | Live demo in 3 min (×35) | Measurable value (×30) | Ambition / originality (×25) | Buildable by 15:00 (×10) | Total |
|---|---|---|---|---|---|
| 1. | | | | | |
| 2. | | | | | |
| 3. | | | | | |

Tie-break: **which one would the company's CEO pay for?**

Then write one sentence and stick to it:

> For **[who]** at **[company]**, who today **[painful step, with a number]**, we built **[product]**, which **[result, with a number]**.

Copy it into `CLAUDE.md` ("Decided at 10:45") and into the README.

## 4. Split the work (10:45)

| | Person A | Person B |
|---|---|---|
| Builds | Data ingestion + AI pipeline | Product interface + deployment |
| Owns | Correct output on the dataset | Live URL always working |
| From 15:00 | Workflow diagram + code cleanup | README + demo video + pitch |

Both review each other's code: during Round 1, judges can ask either of you about any line.

## 5. First hour of building (10:45 → 11:45)

1. Create the public repo and copy the contents of `repo-files/` into it (`CLAUDE.md`, `README.md` template, `.gitignore`, `.env.example`). In PowerShell, from the folder that will hold the repo (replace `<kit>` with the path of this kit):

   ```powershell
   gh repo create kaoly-hackathon --public --clone
   Copy-Item -Path "<kit>\repo-files\*" -Destination .\kaoly-hackathon -Recurse -Force
   ```

   Then add your teammate as a collaborator: GitHub → repo Settings → Collaborators, or `gh api -X PUT repos/<you>/kaoly-hackathon/collaborators/<their-username>`.
2. Deploy an empty skeleton to the real host. **Live URL in the README right away.**
3. Load one real file from the dataset and display it in the deployed app.
4. Plug in the first model call on that file.

From then on, every working step gets redeployed.
