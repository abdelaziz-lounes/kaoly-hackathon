"""Rewrite each milestone's status and the status block at the top of the pinned plan (#17).

Runs by itself in GitHub Actions (.github/workflows/milestones.yml) when an issue or a PR changes,
and every 10 minutes on the afternoon of 19 Dec, so a ticket shows "late" without any other change.
Everything comes from GitHub: issue state, ticked boxes, open PRs, "blocked by" links, assignees.
Due times are in the titles: "02 · 13:25 · ai.py ..." for an issue, "13:45 · Desk ..." for a milestone.
The text before "**Status at" in a milestone description (its goal) is kept as people wrote it.
"""
import json
import os
import re
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

REPO = os.environ.get("GITHUB_REPOSITORY", "abdelaziz-lounes/kaoly-hackathon")
PLAN = 17
START, END = "<!-- status -->", "<!-- /status -->"
NAMES = {"abdelaziz-lounes": "Abdelaziz", "AnassamzilUE": "Anass"}  # plain names: no @, no notifications


def gh(*args, stdin=None):
    return subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def api(path):
    return json.loads(gh("api", path))


def paris_time():
    try:
        return datetime.now(ZoneInfo("Europe/Paris")).strftime("%H:%M")
    except ZoneInfoNotFoundError:  # Windows without tzdata: the team laptops are on Paris time
        return datetime.now().strftime("%H:%M")


def ticked(text):
    return (len(re.findall(r"^\s*- \[x\]", text, re.M | re.I)),
            len(re.findall(r"^\s*- \[[ x]\]", text, re.M | re.I)))


def load_issues(now):
    issues = json.loads(gh("issue", "list", "-R", REPO, "--state", "all", "--limit", "100",
                           "--json", "number,title,state,milestone,body,assignees"))
    prs = json.loads(gh("pr", "list", "-R", REPO, "--state", "open", "--json", "number,title,body"))
    for i in issues:
        m = re.match(r"\d+ · (\S+) · (.*)", i["title"])
        due, name = (m.group(1), m.group(2)) if m else ("", i["title"])
        tasks, _, accept = (i["body"] or "").partition("### Acceptance criteria")
        n = i["number"]
        i.update(
            open=i["state"] == "OPEN",
            due=due if re.fullmatch(r"\d\d:\d\d", due) else "",
            name=name.split(":")[0].strip(),
            owners=" + ".join(NAMES.get(a["login"], a["login"]) for a in i["assignees"]),
            tasks=ticked(tasks),
            accept=ticked(accept),
            # A PR counts for an issue if its title names it or its body closes it; a mere mention doesn't.
            prs=[p["number"] for p in prs if re.search(rf"#{n}\b", p["title"])
                 or re.search(rf"\b(close[sd]?|fix(e[sd])?|resolve[sd]?) #{n}\b", p["body"] or "", re.I)],
        )
        i["late"] = i["open"] and i["due"] and i["due"] < now
        i["waits_for"] = ([b["number"] for b in api(f"repos/{REPO}/issues/{n}/dependencies/blocked_by")
                           if b["state"] == "open"] if i["open"] else [])
    return issues


def issue_line(i):
    if not i["open"]:
        return f"- ✅ #{i['number']} {i['name']} · done"
    icon = "⚠️" if i["late"] else "🟡" if i["tasks"][0] or i["prs"] else "⬜"
    parts = [f"{icon} #{i['number']} {i['name']}",
             f"due {i['due']}, **late**" if i["late"] else f"due {i['due']}", i["owners"]]
    if i["tasks"][1]:
        parts.append(f"tasks {i['tasks'][0]}/{i['tasks'][1]}")
    if i["accept"][1]:
        parts.append(f"acceptance {i['accept'][0]}/{i['accept'][1]}")
    parts += [f"PR #{p} open" for p in i["prs"]]
    if i["waits_for"]:
        parts.append("waits for " + ", ".join(f"#{b}" for b in i["waits_for"]))
    return "- " + " · ".join(p for p in parts if p)


def headline(mine, late, ms_due, now):
    still_open = [i for i in mine if i["open"]]
    if not still_open:
        return "✅ Done."
    if ms_due and ms_due < now:
        return f"⚠️ **Missed:** {len(still_open)} still open."
    risks = [f"#{i['number']} is late" for i in still_open if i["late"]]
    waiting = sorted(i["number"] for i in still_open if set(i["waits_for"]) & late)
    if waiting:
        blockers = sorted(late & set().union(*(set(i["waits_for"]) for i in still_open)))
        risks.append(", ".join(f"#{n}" for n in waiting) + (" waits" if len(waiting) == 1 else " wait")
                     + " for " + ", ".join(f"#{b}" for b in blockers)
                     + (", which is late" if len(blockers) == 1 else ", which are late"))
    return "⚠️ **At risk:** " + "; ".join(risks) + "." if risks else "On track."


def next_steps(issues):
    """For each person, their first two open issues, by due time, that are in progress or that nothing blocks."""
    ready = sorted((i for i in issues if i["open"] and i["due"]
                    and (not i["waits_for"] or i["prs"] or i["tasks"][0])), key=lambda i: i["due"])
    steps = {}
    for i in ready:
        for owner in i["owners"].split(" + "):
            todo = f"#{i['number']} {i['name']}" + (" (late)" if i["late"] else "")
            steps.setdefault(owner, [])
            if len(steps[owner]) < 2:
                steps[owner].append(todo)
    return " · ".join(f"**{o}:** " + ", then ".join(t) for o, t in steps.items())


def main():
    now = paris_time()
    issues = load_issues(now)
    late = {i["number"] for i in issues if i["late"]}
    summary = []
    for ms in sorted(api(f"repos/{REPO}/milestones?state=all"), key=lambda m: m["number"]):
        mine = sorted((i for i in issues if (i["milestone"] or {}).get("number") == ms["number"]),
                      key=lambda i: i["title"])
        m = re.match(r"(\d\d:\d\d) · ", ms["title"])
        head = headline(mine, late, m.group(1) if m else "", now)
        done = sum(not i["open"] for i in mine)
        goal = (ms["description"] or "").split("**Status at")[0].strip()
        desc = "\n".join(([goal, ""] if goal else [])
                         + [f"**Status at {now}** · {done} of {len(mine)} done · {head}", ""]
                         + [issue_line(i) for i in mine])
        gh("api", "-X", "PATCH", f"repos/{REPO}/milestones/{ms['number']}", "-f", f"description={desc}")
        summary.append(f"> - **{ms['title']}** · {done} of {len(mine)} done · {head}")
        print(f"{ms['title']}: {head}")

    block = "\n".join([f"{START}\n> **Status at {now}** (updated by itself) · details in the "
                       f"[milestones](https://github.com/{REPO}/milestones)", *summary,
                       f"> \n> **Next:** {next_steps(issues)}\n{END}"])
    body = json.loads(gh("issue", "view", str(PLAN), "-R", REPO, "--json", "body"))["body"]
    body = re.sub(rf"{START}.*?{END}\s*", "", body, flags=re.S)
    gh("issue", "edit", str(PLAN), "-R", REPO, "--body-file", "-", stdin=f"{block}\n\n{body}")
    print(block)


if __name__ == "__main__":
    main()
