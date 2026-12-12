#!/usr/bin/env python3
"""Build the profile: every picture in assets/light and assets/dark, and README.md.

Live numbers (repos, stars, forks, languages, the latest proxmox-mcp-server release, blog posts)
come from the GitHub API and the ry-ops.dev feed, and are kept in data/profile.json so that
`python scripts/build.py --offline` can rebuild everything without the network.

Needs fonttools and brotli (see scripts/requirements.txt). Set GITHUB_TOKEN for a higher rate limit.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art  # noqa: E402
from brand import document, picture  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "profile.json"
USER = "ry-ops"
ORGS = ["m5stack-lab", "fabric-forge"]
SKIP = {"ry-ops/ry-ops"}
FLAGSHIP = "ry-ops/proxmox-mcp-server"
FEED = "https://ry-ops.dev/rss.xml"
UA = "Mozilla/5.0 (compatible; ry-ops-profile-refresh; +https://github.com/ry-ops/ry-ops)"

DESCRIPTIONS = {  # for public repos with no description on GitHub
    "doomagotchi": "Self-playing DOOM on an M5Stack Tab5 that turns live 2.4 GHz RF into demons",
}
MCP_REPOS = {"proxmox-mcp-server", "unifi-mcp-server", "k3s-mcp-server", "fortigate-mcp-server",
             "starlink-enterprise-mcp-server", "cloudflare-mcp-server", "eagle-scout", "aiana", "secops-mcp"}
SECTIONS = [
    ("MCP servers", lambda r: r["owner"] == USER and r["name"] in MCP_REPOS),
    ("Apps, tools and experiments", lambda r: r["owner"] == USER),
    ("Hardware · m5stack-lab", lambda r: r["owner"] == "m5stack-lab"),
    ("Cloud · fabric-forge", lambda r: r["owner"] == "fabric-forge"),
]


# --- data ------------------------------------------------------------------------------------

def api(path: str):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Accept": "application/vnd.github+json", "User-Agent": UA})
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def repos_of(owner: str, is_org: bool) -> list[dict]:
    out, page = [], 1
    base = f"/orgs/{owner}/repos?type=public" if is_org else f"/users/{owner}/repos?type=owner"
    while True:
        batch = api(f"{base}&per_page=100&page={page}")
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return [{
        "owner": owner, "name": r["name"], "full": r["full_name"], "url": r["html_url"],
        "desc": r["description"] or DESCRIPTIONS.get(r["name"], ""), "stars": r["stargazers_count"],
        "forks": r["forks_count"], "lang": r["language"], "fork": r["fork"],
    } for r in out if not r["private"] and r["full_name"] not in SKIP and r["name"] != ".github"]


def blog_posts(n: int = 5) -> list[list[str]] | None:
    try:
        req = urllib.request.Request(FEED, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            root = ET.fromstring(resp.read())
    except Exception as exc:  # feed unreachable: keep the last list
        print(f"blog feed skipped: {exc}", file=sys.stderr)
        return None
    posts = []
    for item in root.iter("item"):
        title, link, date = (item.findtext(k, "").strip() for k in ("title", "link", "pubDate"))
        try:
            day = parsedate_to_datetime(date).strftime("%b %-d, %Y")
        except (TypeError, ValueError):
            day = ""
        posts.append([title, link, day])
    return posts[:n]


def fetch(old: dict) -> dict:
    user = api(f"/users/{USER}")
    repos = repos_of(USER, False)
    for org in ORGS:
        repos += repos_of(org, True)
    try:
        version = api(f"/repos/{FLAGSHIP}/releases/latest")["tag_name"]
    except Exception as exc:
        print(f"release skipped: {exc}", file=sys.stderr)
        version = old.get("version", "")
    data = {"since": int(user["created_at"][:4]), "version": version, "repos": repos,
            "posts": blog_posts() or old.get("posts", [])}
    same = {k: old.get(k) for k in data} == data
    # the date only moves when something else did, so quiet days make no commit
    data["updated"] = old["updated"] if same and old.get("updated") else datetime.now(timezone.utc).strftime("%b %-d, %Y")
    return data


# --- what the README shows -------------------------------------------------------------------

SECTION_HEADS = [("001", "The flagship"), ("002", "Why people pick these tools"), ("003", "Projects with their own site"),
                 ("004", "The MCP fleet"), ("005", "At a glance"), ("006", "The hardware lab"),
                 ("007", "Latest writing"), ("008", "Everything else")]
BUTTONS = [  # name, words, icon, filled, link
    ("b-site", "ry-ops.dev", "arrow", True, "https://ry-ops.dev"),
    ("b-writing", "Writing", "", False, "https://ry-ops.dev/posts/"),
    ("b-projects", "Projects", "", False, "https://ry-ops.dev/projects/"),
    ("b-lab", "m5stack-lab", "", False, "https://github.com/m5stack-lab"),
    ("b-support", "Support my work", "", False, "https://patreon.com/ry_ops"),
]
FLAG_BUTTONS = [
    ("b-star", "Star it", "star", True, "https://github.com/ry-ops/proxmox-mcp-server"),
    ("b-fork", "Fork it", "fork", False, "https://github.com/ry-ops/proxmox-mcp-server/fork"),
    ("b-visit", "Visit the site", "arrow", False, "https://ry-ops.github.io/proxmox-mcp-server/"),
    ("b-start", "Quick start", "arrow", False, "https://github.com/ry-ops/proxmox-mcp-server#-quick-start"),
]
LAB = [("cardputer-adv-mirror", "mirror a Cardputer ADV screen in any browser over WiFi"),
       ("tab5-mirror", "the same for the Tab5, with remote control"),
       ("Liner", "now-playing liner notes for Volumio on six-color e-paper ([its site](https://m5stack-lab.github.io/Liner/))"),
       ("doomagotchi", "self-playing DOOM where live 2.4 GHz RF becomes demons"),
       ("sferic-sticks3", "a lightning-detection network of StickS3 radio stations")]


# --- pictures --------------------------------------------------------------------------------

def find(data: dict, full: str) -> dict | None:
    return next((r for r in data["repos"] if r["full"].lower() == full.lower()), None)


def pieces(data: dict) -> list[art.Piece]:
    flag = find(data, FLAGSHIP) or {"stars": 0, "forks": 0}
    repos = data["repos"]
    langs = Counter(r["lang"] for r in repos if r["lang"]) or Counter(data.get("langs_seed", {}))
    year = datetime.now(timezone.utc).year
    out = [art.hero(data["updated"]), art.hero_narrow(),
           art.flagship(flag["stars"], flag["forks"], data["version"]),
           art.flagship_narrow(flag["stars"], flag["forks"], data["version"]),
           art.why(), art.why(2), art.fleet(), art.lab(), art.footer(data["updated"]),
           art.glance(len(repos), sum(r["stars"] for r in repos), len(art.FLEET), len(art.SITES),
                      data["since"], year, dict(langs))]
    for i, s in enumerate(art.SITES, 1):
        r = find(data, s.repo)
        out.append(art.cover(s, i, r["stars"] if r else None))
    out += [art.section(num, title) for num, title in SECTION_HEADS]
    out += [art.button(n, w, i, f) for n, w, i, f, _ in BUTTONS + FLAG_BUTTONS]
    return out


def render(ps: list[art.Piece]) -> None:
    for theme in ("light", "dark"):
        folder = ROOT / "assets" / theme
        folder.mkdir(parents=True, exist_ok=True)
        keep = set()
        for p in ps:
            path = folder / f"{p.name}.svg"
            path.write_text(document(p.w, p.h, p.title, p.desc, p.body, p.css, theme, p.defs))
            keep.add(path.name)
        for stale in folder.glob("*.svg"):
            if stale.name not in keep:
                stale.unlink()


# --- readme ----------------------------------------------------------------------------------

def row(r: dict) -> str:
    name = r["name"] if r["owner"] == USER else r["full"]
    desc = (r["desc"] or "").replace("|", "\\|") + (" <sub>(fork)</sub>" if r["fork"] else "")
    return f'| [{name}]({r["url"]}) | {desc} | {r["stars"]} |'


def inventory_md(repos: list[dict]) -> str:
    left = sorted(repos, key=lambda r: (-r["stars"], r["name"].lower()))
    parts = []
    for title, pred in SECTIONS:
        group = [r for r in left if pred(r)]
        left = [r for r in left if r not in group]
        if group:
            rows = "\n".join(row(r) for r in group)
            parts.append(f"**{title}**\n\n| Repo | What it is | ★ |\n|---|---|--:|\n{rows}")
    return "\n\n".join(parts)


def readme(data: dict, plist: list[art.Piece]) -> str:
    ps = {p.name: p for p in plist}
    flag = find(data, FLAGSHIP) or {"stars": 0, "forks": 0}

    def pic(name: str, link: str | None = None, narrow: bool = False, width: str = "100%") -> str:
        return picture(name, ps[name].title, width, narrow=narrow, link=link)

    def buttons(rows) -> str:
        return "\n".join(pic(n, link, width=f"{ps[n].w * .9:.0f}") for n, _, _, _, link in rows)

    covers = [pic(f"site-{s.key}", s.url, width="32%") for s in art.SITES]
    cover_rows = "\n".join(" ".join(covers[i:i + 3]) for i in range(0, len(covers), 3))
    shield = "https://img.shields.io/github/{}/ry-ops/proxmox-mcp-server?style=flat-square&color=d9442a&labelColor=161514"
    lab_md = "\n".join(f"- **[{n}](https://github.com/m5stack-lab/{n})**: {w}" for n, w in LAB)
    blog_md = "\n".join(f"- [{t}]({l}) <sub>· {d}</sub>" for t, l, d in data["posts"])
    return f"""<!-- Built by scripts/build.py. Change the script, not this file: the daily refresh rewrites it. -->

{pic("hero", "https://ry-ops.dev", narrow=True)}

<p align="center">
{buttons(BUTTONS)}
</p>

Hi, I'm Ryan, and ry-ops is the name I make things under. I build tools that let AI help run real infrastructure: **MCP servers** that give Claude careful hands on Proxmox, FortiGate, UniFi and Kubernetes, **Mac apps** that keep AI on your own machine, and **firmware** for the M5Stack gear on my desk. I test all of it in my homelab in Superior, Wisconsin, and most of it is free to use and fork.

{pic("h-001")}

{pic("flagship", "https://ry-ops.github.io/proxmox-mcp-server/", narrow=True)}

<p align="center">
{buttons(FLAG_BUTTONS)}
</p>
<p align="center">
<a href="https://github.com/ry-ops/proxmox-mcp-server/stargazers"><img src="{shield.format("stars")}" alt="GitHub stars"></a>
<a href="https://github.com/ry-ops/proxmox-mcp-server/forks"><img src="{shield.format("forks")}" alt="GitHub forks"></a>
<a href="https://github.com/ry-ops/proxmox-mcp-server/releases/latest"><img src="{shield.format("v/release")}" alt="Latest release"></a>
</p>

My biggest project, and it grows every week: {flag["stars"]:,} stars and {flag["forks"]:,} forks so far. It lets Claude manage a Proxmox VE cluster with read-only modes, dry runs and protected guests, so you decide what it may touch. If it saves you time, a star helps other people find it.

{pic("h-002")}

{pic("why", narrow=True)}

{pic("h-003")}

Each one has a page that explains it in plain words, with real examples and a quick start. Pick a cover to open it.

<p align="center">
{cover_rows}
</p>

{pic("h-004")}

Each of these is an MCP server: plug it into Claude and the system behind it becomes something you can talk to.

{pic("fleet")}

{pic("h-005")}

{pic("glance")}

{pic("h-006")}

ESP32 firmware for M5Stack devices lives in its own org, **[m5stack-lab](https://github.com/m5stack-lab)**.

{pic("lab", "https://github.com/m5stack-lab")}

{lab_md}

{pic("h-007")}

<!-- BLOG:START -->
{blog_md}
<!-- BLOG:END -->

More at **[ry-ops.dev](https://ry-ops.dev)**.

{pic("h-008")}

<details>
<summary><b>Every public repo, grouped</b> (refreshed daily)</summary>

<!-- INVENTORY:START -->
{inventory_md(data["repos"])}
<!-- INVENTORY:END -->

</details>

{pic("footer", "https://ry-ops.dev")}
"""


def main() -> None:
    old = json.loads(DATA.read_text()) if DATA.exists() else {}
    if "--offline" in sys.argv:
        if not old:
            raise SystemExit("no data/profile.json yet: run once online")
        data = old
    else:
        data = fetch(old)
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    plist = pieces(data)
    render(plist)
    (ROOT / "README.md").write_text(readme(data, plist))
    print(f"{len(data['repos'])} public repos, {sum(r['stars'] for r in data['repos'])} stars, "
          f"{len(plist) * 2} pictures")


if __name__ == "__main__":
    main()
