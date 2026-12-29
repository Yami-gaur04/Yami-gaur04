#!/usr/bin/env python3
"""Sync the profile README with GitHub.

  GH_TOKEN=... python3 scripts/generate.py            live sync (what the workflow runs)
  python3 scripts/generate.py --offline data.json     redraw from a saved snapshot, no network

Nothing is written until every panel has rendered, so a failed run leaves the old profile intact.
"""
import argparse
import hashlib
import json
import re
from html import escape
from pathlib import Path

import fetch
from render import Art

ROOT = Path(__file__).resolve().parent.parent
DESKTOP, MOBILE = 900, 420
SECTIONS = ["hero", "about", "now", "stats", "arsenal", "projects", "universe", "beyond", "connect"]


def build(cfg, data, photo, lc):
    """Returns ({filename: svg}, {section: markdown})."""
    art = Art(cfg["themes"][cfg["theme"]], cfg["animation"]["enabled"])
    files, md = {}, {}

    def ver(name):
        return f"assets/generated/{name}?v={hashlib.sha1(files[name].encode()).hexdigest()[:8]}"

    def picture(key, draw, alt, link=None):
        files[f"{key}.svg"], files[f"{key}-mobile.svg"] = draw(DESKTOP), draw(MOBILE)
        html = (f'<picture>\n  <source media="(max-width: 600px)" srcset="{ver(key + "-mobile.svg")}">\n'
                f'  <img src="{ver(key + ".svg")}" width="100%" alt="{escape(alt)}">\n</picture>')
        return f'<a href="{escape(link)}">\n{html}\n</a>' if link else html

    anim, links = cfg["animation"], cfg["links"]
    md["hero"] = picture("hero", lambda w: art.hero(w, cfg, photo, data.get("current_streak"), anim["ticker_seconds"]),
                         f"Hi, I'm {cfg['name']}! {cfg['headline']}. {cfg['tagline']}", links.get("Portfolio"))
    md["about"] = picture("about", lambda w: art.about(w, cfg), f"About me: {cfg['introduction']}")
    md["now"] = picture("now", lambda w: art.now(w, cfg),
                        "Currently building and exploring: " + ", ".join(i["title"] for i in cfg["interests"]))
    md["stats"] = picture("stats", lambda w: art.stats(w, data), "Developer stats from GitHub")
        # Arsenal: one image per logo, so hovering a logo shows its name
    from render import ICONS, width
    names = [s for group in cfg["skills"].values() for s in group]
    tw = width("My Tech Arsenal", 36, "anton") + 48
    head = art.rect(0, 8, tw, 56, "#a9c6dc") + art.t(24, 49, "My Tech Arsenal", 36, "#161616", "anton")
    head += "".join(f'<path d="M{tw + 18 + i * 17} 56L{tw + 31 + i * 17} 18" stroke="#a9c6dc" stroke-width="6"/>' for i in range(3))
    files["arsenal-title.svg"] = art.doc(int(tw) + 75, 72, head, "My Tech Arsenal")
    logos, words = [], []
    for s in names:
        if s in ICONS:
            body = art.icon(s, 4, 4, 36)
            if s in ("GitHub", "Flask"):  # black logos need a light backing
                body = '<circle cx="22" cy="22" r="21" fill="#fff"/>' + art.icon(s, 6, 6, 32)
        elif s == "SQL":
            body = ('<path d="M8 11V33A14 6 0 0 0 36 33V11Z" fill="#1b7fc4"/><ellipse cx="22" cy="11" rx="14" ry="6" fill="#6fc0f0"/>'
                    + art.t(22, 32, "SQL", 12, "#fff", "anton", "middle"))
        else:
            words.append(s)
            continue
        name = f"icon-{ICONS.get(s, 'sql')}.svg"
        files[name] = art.doc(44, 44, body, s)
        logos.append(f'<img src="{ver(name)}" width="40" height="40" alt="{escape(s)}" title="{escape(s)}">')
    md["arsenal"] = (f'<img src="{ver("arsenal-title.svg")}" height="56" alt="My Tech Arsenal">\n'
                     '<p align="center">\n' + "\n".join(logos) + "\n</p>\n"
                     '<p align="center">' + escape(" · ".join(words)) + "</p>")

    kicker = {"pinned": "pinned on GitHub", "recent": "latest repositories", "snapshot": "featured chapters"}
    block = picture("projects-title", lambda w: art.head(w, "Things I've built", kicker[data["projects_source"]]),
                    "Things I've built: featured projects")
    cards = []
    for i, p in enumerate(data["projects"]):
        name = f"project-{i+1}.svg"
        files[name] = art.project(400, i, p)
        cards.append(f'<a href="{escape(p["url"])}"><img src="{ver(name)}" width="400" '
                     f'alt="{escape(p["name"] + ": " + (p["description"] or "repository"))}"></a>')
    md["projects"] = block + '\n<p align="center">\n' + "\n".join(cards) + "\n</p>"

    md["universe"] = picture("universe", lambda w: art.universe(w, data, anim["rocket_seconds"]),
                             "My coding universe: contribution heatmap with a travelling rocket",
                             f"https://github.com/{cfg['username']}")
    md["beyond"] = picture("beyond", lambda w: art.beyond(w, cfg, lc),
                           "Coding beyond GitHub: LeetCode profile and 50 Days of Coding Badge", links.get("LeetCode"))

    block = picture("connect-title", lambda w: art.head(w, "Connect", "say hello!"), "Connect with me")
    buttons = []
    for i, (label, url) in enumerate(links.items()):
        name = f"btn-{label.lower()}.svg"
        files[name] = art.button(label, i)
        buttons.append(f'<a href="{escape(url)}"><img src="{ver(name)}" width="156" alt="{escape(label)}"></a>')
    avatar = (f'<img src="https://github.com/{cfg["username"]}.png?size=120" width="60" height="60" '
              f'alt="{escape(cfg["name"])}\'s GitHub avatar">')
    md["connect"] = block + f'\n<p align="center">\n{avatar}<br>\n' + "\n".join(buttons) + "\n</p>"

    # A plain-text copy so screen readers, search and recruiters' Ctrl+F can read the profile
    text = [f"**{cfg['name']}**: {cfg['introduction']}", ""]
    text += [f"- **{g}:** {', '.join(v)}" for g, v in cfg["skills"].items()]
    text += [f"- **Project:** [{p['name']}]({p['url']}) {p['description']}" for p in data["projects"]]
    text += ["", " · ".join(f"[{k}]({v})" for k, v in links.items())]
    md["connect"] += ("\n\n<details>\n<summary>📄 Text version of this profile</summary>\n\n"
                      + "\n".join(text) + "\n\n</details>")
    return files, md


def merge(readme, blocks):
    """Replace only what sits between the SYNC markers; everything else is yours."""
    for key in SECTIONS:
        start, end = f"<!--SYNC:{key}:START-->", f"<!--SYNC:{key}:END-->"
        chunk = f"{start}\n{blocks[key]}\n{end}"
        pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
        if pattern.search(readme):
            readme = pattern.sub(lambda _: chunk, readme, count=1)
        elif start in readme or end in readme:
            raise SystemExit(f"README.md has only one of the two '{key}' markers. Fix it and run again.")
        else:
            readme = readme.rstrip() + "\n\n" + chunk + "\n"
    return readme.lstrip()


def write(root, files, blocks, fresh=False):
    out = root / "assets" / "generated"
    out.mkdir(parents=True, exist_ok=True)
    path = root / "README.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if fresh or "<!--SYNC:" not in old:  # first install replaces the previous design
        old = ""
    readme = merge(old, blocks)
    for name, svg in files.items():
        (out / name).write_text(svg, encoding="utf-8")
    for stale in out.glob("*.svg"):  # e.g. a project that was unpinned
        if stale.name not in files:
            stale.unlink()
    path.write_text(readme, encoding="utf-8")


def main(argv=None, root=ROOT):
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", help="redraw from a snapshot JSON instead of calling GitHub")
    args = ap.parse_args(argv)
    cfg = json.loads((root / "profile-config.json").read_text(encoding="utf-8"))
    cache = root / "assets" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    avatar_cache, lc_cache = cache / "avatar.txt", cache / "leetcode.json"

    if args.offline:
        data = json.loads(Path(args.offline).read_text(encoding="utf-8"))
        photo = avatar_cache.read_text() if avatar_cache.exists() else None
        lc = json.loads(lc_cache.read_text()) if lc_cache.exists() else None
    else:
        data = fetch.github(cfg, fetch.token())  # raises on failure: nothing gets overwritten
        photo = fetch.avatar(cfg, avatar_cache)
        lc = fetch.leetcode(cfg, lc_cache)

    files, blocks = build(cfg, data, photo, lc)
    write(root, files, blocks)
    if not args.offline:
        if photo:
            avatar_cache.write_text(photo)
        if lc:
            lc_cache.write_text(json.dumps(lc, indent=1))
    print(f"ok: {len(files)} images, {len(data['projects'])} projects ({data['projects_source']})")


if __name__ == "__main__":
    main()
