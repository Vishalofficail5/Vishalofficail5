#!/usr/bin/env python3
"""Generates dark_mode.svg / light_mode.svg: a neofetch-style GitHub profile card.

Env:  ACCESS_TOKEN  GitHub PAT (read:user; add `repo` to count private repos). Without it the
                    card renders with "--" for the live stats, so you can preview layout offline.
Optional: put your own ASCII art in ascii.txt (jp2a / ascii-image-converter output works).
"""
import datetime as dt
import os
import time

USER = "Vishalofficail5"
HANDLE = "vishal@pro"
BIRTHDAY = dt.date(2004, 1, 1)  # EDIT ME: feeds the "Uptime" line
TOKEN = os.environ.get("ACCESS_TOKEN", "")

W = 58          # info column width in characters
RX = 430        # info column x
FS, LH = 15, 20 # info font size / line height

THEMES = {
    "dark":  dict(bg="#161b22", fg="#c9d1d9", key="#ffa657", val="#a5d6ff", cc="#616e7f", add="#3fb950", dele="#f85149"),
    "light": dict(bg="#f6f8fa", fg="#24292f", key="#953800", val="#0a3069", cc="#c2cfde", add="#1a7f37", dele="#cf222e"),
}

# ---------------------------------------------------------------- stats
def fetch_stats():
    empty = dict(repos="--", stars="--", commits="--", followers="--", contrib="--", net="--", add="--", dele="--")
    if not TOKEN:
        return empty
    import requests
    h = {"Authorization": f"bearer {TOKEN}"}

    def gql(q, v):
        r = requests.post("https://api.github.com/graphql", json={"query": q, "variables": v}, headers=h, timeout=30)
        r.raise_for_status()
        d = r.json()
        if "errors" in d:
            raise RuntimeError(d["errors"])
        return d["data"]

    q_repos = """query($l:String!,$a:String){user(login:$l){createdAt followers{totalCount}
      repositoriesContributedTo(first:1,contributionTypes:[COMMIT,PULL_REQUEST,ISSUE,REPOSITORY]){totalCount}
      repositories(first:100,after:$a,ownerAffiliations:OWNER,isFork:false){totalCount
        pageInfo{hasNextPage endCursor} nodes{nameWithOwner stargazerCount}}}}"""
    names, stars, after = [], 0, None
    while True:
        u = gql(q_repos, {"l": USER, "a": after})["user"]
        for n in u["repositories"]["nodes"]:
            names.append(n["nameWithOwner"])
            stars += n["stargazerCount"]
        pi = u["repositories"]["pageInfo"]
        if not pi["hasNextPage"]:
            break
        after = pi["endCursor"]

    # commits: contributionsCollection is capped at one year per query
    q_c = """query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){contributionsCollection(from:$f,to:$t){
      totalCommitContributions restrictedContributionsCount}}}"""
    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    commits = 0
    for y in range(created.year, now.year + 1):
        f = max(created, dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc))
        t = min(now, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        c = gql(q_c, {"l": USER, "f": f.isoformat(), "t": t.isoformat()})["user"]["contributionsCollection"]
        commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]

    # lines of code: REST stats endpoint, returns 202 while GitHub computes it
    add = dele = 0
    for name in names:
        for _ in range(5):
            r = requests.get(f"https://api.github.com/repos/{name}/stats/contributors", headers=h, timeout=30)
            if r.status_code == 202:
                time.sleep(3)
                continue
            r.raise_for_status()
            if r.status_code == 200:
                for entry in r.json() or []:
                    if (entry.get("author") or {}).get("login", "").lower() == USER.lower():
                        for w in entry["weeks"]:
                            add += w["a"]
                            dele += w["d"]
            break
        else:
            raise RuntimeError("Contributor statistics still pending")

    f = lambda n: f"{n:,}"
    return dict(repos=f(u["repositories"]["totalCount"]), stars=f(stars), commits=f(commits),
                followers=f(u["followers"]["totalCount"]), contrib=f(u["repositoriesContributedTo"]["totalCount"]),
                net=f(add - dele), add=f(add), dele=f(dele))


def uptime(b):
    t = dt.date.today()
    y, m, d = t.year - b.year, t.month - b.month, t.day - b.day
    if d < 0:
        m, d = m - 1, d + 30
    if m < 0:
        y, m = y - 1, m + 12
    return f"{y} years, {m} months, {d} days"

# ---------------------------------------------------------------- layout
def rows(s):
    return [
        ("head", HANDLE),
        ("kv", "OS", "Windows, Linux (dual-boot)"),
        ("kv", "Uptime", uptime(BIRTHDAY)),
        ("kv", "Host", "ADGIPS, GGSIPU, New Delhi"),
        ("kv", "Kernel", "B.Tech, AI & Data Science"),
        ("kv", "IDE", "VS Code"),
        ("blank",),
        ("kv", "Languages.Programming", "Python, JavaScript"),
        ("kv", "Languages.Computer", "HTML, CSS, JSON, LaTeX"),
        ("kv", "Languages.Real", "English, Hindi"),
        ("blank",),
        ("kv", "Hobbies.Software", "Hackathons, Three.js, Game Dev"),
        ("kv", "Hobbies.Hardware", "CAD, LiDAR, Dual-booting"),
        ("blank",),
        ("sec", "Contact"),
        ("kv", "Email.Personal", "vishal05.official@gmail.com"),
        ("kv", "GitHub", USER),
        ("blank",),
        ("sec", "GitHub Stats"),
        ("kv", "Repos", s["repos"]),
        ("kv", "Stars", s["stars"]),
        ("kv", "Commits", s["commits"]),
        ("kv", "Followers", s["followers"]),
        ("kv", "Contributed to", s["contrib"]),
        ("kv", "Lines of Code on GitHub", [("val", s["net"]), ("fg", " ( "), ("add", f'{s["add"]}++'), ("fg", ", "), ("dele", f'{s["dele"]}--'), ("fg", " )")]),
    ]


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tspans(parts):
    return "".join(f'<tspan class="{c}">{esc(t)}</tspan>' for c, t in parts)


def render(theme, s):
    c = THEMES[theme]
    art, afs, alh = None, 7, 7.4
    for fn in (f"ascii_{theme}.txt", "ascii.txt"):
        if os.path.exists(fn):
            art = open(fn, encoding="utf-8").read()
            break
    if art is None:
        raise SystemExit(f"ascii_{theme}.txt not found in {os.getcwd()} - upload it next to today.py")
    art_lines = art.strip("\n").split("\n")
    r = rows(s)
    height = 50 + LH * len(r)
    out = [f'<?xml version="1.0" encoding="UTF-8"?>',
           f'<svg xmlns="http://www.w3.org/2000/svg" width="985" height="{height}" viewBox="0 0 985 {height}" font-family="Consolas, \'Courier New\', monospace">',
           f'<style>.key{{fill:{c["key"]}}}.val{{fill:{c["val"]}}}.cc{{fill:{c["cc"]}}}.fg{{fill:{c["fg"]}}}.add{{fill:{c["add"]}}}.dele{{fill:{c["dele"]}}}text{{white-space:pre}}</style>',
           ]
    # left column: ASCII art
    ay = (height - alh * len(art_lines)) / 2 + alh
    ax = 12
    out.append(f'<text x="{ax}" y="{ay:.1f}" class="fg" font-size="{afs}" font-weight="bold" xml:space="preserve">')
    for i, l in enumerate(art_lines):
        out.append(f'<tspan x="{ax}" dy="{0 if i == 0 else alh}">{esc(l)}</tspan>')
    out.append("</text>")
    # info column
    y = 35
    for row in r:
        kind = row[0]
        if kind == "head":
            parts = [("key", row[1]), ("fg", " "), ("cc", "-" * max(W - len(row[1]) - 1, 1))]
        elif kind == "sec":
            parts = [("fg", f"- {row[1]} "), ("cc", "-" * max(W - len(row[1]) - 3, 1))]
        elif kind == "kv":
            val = row[2] if isinstance(row[2], list) else [("val", row[2])]
            vlen = sum(len(t) for _, t in val)
            n = max(W - len(row[1]) - 1 - 2 - vlen, 1)
            parts = [("key", row[1]), ("fg", ":"), ("cc", " " + "." * n + " ")] + val
        else:
            parts = None
        if parts:
            out.append(f'<text x="{RX}" y="{y}" font-size="{FS}" xml:space="preserve">{tspans(parts)}</text>')
        y += LH
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    stats = fetch_stats()
    for theme in THEMES:
        with open(f"{theme}_mode.svg", "w", encoding="utf-8") as fh:
            fh.write(render(theme, stats))
    print("done:", stats)
