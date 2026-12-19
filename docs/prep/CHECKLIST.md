# Kaoly Hackathon — Checklist

Saturday 19 December 2026 · Albert School, 18 Rue de Paradis, 75010 Paris · 09:00 → 21:00
Teams of 2 · one real company case + raw dataset revealed at kickoff · 7-hour build (10:00 → 17:00)

---

## 1. Before 09:00 — access and accounts

Do these at home, not on the venue Wi-Fi.

- [ ] **Luma**: registration *approved* (it is approval-only). Check your email / the Luma app, keep the ticket QR handy.
- [ ] **BuilderBase**: account created (sign in with GitHub). **Submissions at 17:00 happen here.** Open https://builderbase.com/event/kaoly-hackathon while signed in and check whether you or your team must register there as well.
- [ ] **WhatsApp Community** joined: all live comms run there. The link is not public: look in the Luma / Kaoly emails.
- [ ] **Teammate**: you both registered and named each other on Luma. Agree on an arrival time (aim for 09:00, the brief is at 09:30).
- [ ] **GitHub**: signed in (`gh auth status`). Your teammate's GitHub username is known, so you can add them as a collaborator at 10:00.
- [ ] **Hosting** (localhost-only = disqualified), logins done on **both** laptops:
  - [ ] Vercel (JS / Next.js / static): `npm i -g vercel` then `vercel login`. Smoke test: in the `deploy-smoke-test/` folder, run `vercel deploy --yes`, open the URL it prints, and check that "Deploy works ✅" shows. Delete that test project afterwards from the Vercel dashboard if you like.
  - [ ] One Python-friendly backup, in case the best idea is a Python app: Railway (`npm i -g @railway/cli`, `railway login`) or Render (connect GitHub on render.com).
- [ ] **LLM access**: an API key with credit for each provider you might use. **Set a spend limit** in the provider console. Keys never go in the repo: they go in the host's environment variables. Sponsors may hand out credits at kickoff.
- [ ] Run `check-setup.ps1` (in this folder) on both laptops and fix every `MISSING` line.

## 2. Before 09:00 — the laptop

- [ ] **Pause Windows Update** (Settings → Windows Update → Pause), so nothing reboots mid-build.
- [ ] Screen recorder tested: `Win + Alt + R` (Xbox Game Bar), Snipping Tool video, OBS or Loom. You will need a demo video for the README.
- [ ] Diagram: GitHub renders the Mermaid block in the README by itself. To export an image anyway, paste it into https://mermaid.live (PNG/SVG export). The global `@mermaid-js/mermaid-cli` install on this laptop is broken (an empty folder): don't count on `mmdc`.
- [ ] Browser: signed in to GitHub, Vercel, BuilderBase, the LLM console. Bookmarks for all of them.
- [ ] Battery charged.

## 3. In the bag

Laptop + charger · power strip (sockets run out) · phone with data (hotspot = Wi-Fi backup) · headphones · ID · water and something to eat.

---

## 4. The day — official timetable and our own milestones

| Time | Official | Our milestone |
|---|---|---|
| 09:00 | Doors, coffee, badges, Wi-Fi | Get seats near a socket. Connect both laptops to the Wi-Fi. |
| 09:30 | Kickoff: Kaoly intro, **secret company brief**, judging walkthrough | Take notes with `KICKOFF.md` §1. |
| 10:00 | **Data unlocks**, the 7 hours start | Data reconnaissance (`KICKOFF.md` §2). Create the public repo with the contents of `repo-files/` (`KICKOFF.md` §5). |
| 10:45 | | **Problem chosen** (`KICKOFF.md` §3). No changing your mind after this. |
| 11:30 | | **Something deployed at the real URL**, even if empty. The deploy pipeline is proven. |
| 13:45 | | Core flow works end to end **on the event dataset** (moved from 13:00). |
| 14:45 | | **Feature freeze.** Only fixes and polish from now on. |
| 15:20 | | README complete, workflow diagram in it. Demo video recorded, link in the README. |
| **15:50** | | **Submit on BuilderBase.** We must be finished before 16:00. |
| 17:00 | **Submissions freeze** | |
| 17:10 | Round 1: judges review demos, verify code | Rehearse the pitch (`PITCH.md`). Be ready to explain any line of code. |
| 19:00 | Stage finals: top 8–10 teams, 3 min demo + 2 min Q&A | |
| 21:00 | Winners, drinks | |

## 5. Submission checklist (before 15:50)

- [ ] Live URL opens in a **private window**, on another network (phone hotspot), and on a phone.
- [ ] The live app runs on the **event dataset**, not on mock data.
- [ ] Repo is **public**, and `README.md` has the **demo URL in the first lines**.
- [ ] Demo video / walkthrough link in the README.
- [ ] **AI workflow diagram** in the README (Mermaid renders on GitHub; otherwise commit an SVG/PNG).
- [ ] No secret in the repo: `git log -p | Select-String "sk-"` finds nothing, and `.env` is in `.gitignore`.
- [ ] Environment variables are set on the host, not only on your laptop.
- [ ] Submitted on BuilderBase: live URL, public repo, demo link, diagram.

## Scoring (100 pts) — keep it in mind for every decision

| Pts | Criterion | What it means for us |
|---|---|---|
| 35 | Demo, clarity, live proof | Hosted URL that works, a clear problem → product story, live runs on the dataset. |
| 30 | Real business value | Measurable impact (hours, €, errors avoided). Something an SMB could deploy on Monday. |
| 25 | Creativity and ambition | Rewires how the business works, not just a chatbot on top of it. |
| 10 | Diagram and code | Clear workflow diagram, plus a code check that it works as claimed and that **we understand it**. |

Code wildcard: strong engineering with a weak demo can still be pulled into Round 1.
