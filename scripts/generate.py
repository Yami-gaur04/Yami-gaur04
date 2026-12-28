import base64, json, os, re, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
USER = CFG["username"]
TOKEN = os.environ.get("GH_TOKEN", "")
FONT = "Impact, 'Arial Narrow Bold', 'Arial Black', sans-serif"
SANS = "'Comic Sans MS', 'Trebuchet MS', sans-serif"
INK, YELLOW, PINK, CREAM, BLUE = "#161616", "#ffd93d", "#ef3d7b", "#fff8e7", "#27c4e8"


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


QUERY = """query($u:String!){user(login:$u){
 avatarUrl
 pullRequests{totalCount}
 repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){
  totalCount nodes{name url description stargazerCount primaryLanguage{name}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount contributionLevel weekday date}}}}
}}"""


def visible(name):
    return not any(h.lower() in name.lower() for h in CFG["hide_repos"])


def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    # An empty today does not break the current streak yet
    tail = days[:-1] if days and not days[-1]["contributionCount"] else days
    cur = 0
    for d in reversed(tail):
        if not d["contributionCount"]:
            break
        cur += 1
    return cur, best


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{body}</svg>'


def text(x, y, s, size, fill=INK, font=FONT, extra=""):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'


def rays(cx, cy, color):
    import math
    out = ""
    for i in range(0, 360, 20):
        a, b = math.radians(i), math.radians(i + 10)
        out += f'<path d="M{cx} {cy}L{cx+600*math.cos(a):.0f} {cy+600*math.sin(a):.0f}L{cx+600*math.cos(b):.0f} {cy+600*math.sin(b):.0f}Z" fill="{color}"/>'
    spin = f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="60s" repeatCount="indefinite"/>'
    return f"<g>{out}{spin}</g>"


def pulse(cx, cy, inner, dur="1.6s", amount=1.08):
    return (f'<g transform="translate({cx} {cy})"><g>{inner}<animateTransform attributeName="transform" type="scale" '
            f'values="1;{amount};1" dur="{dur}" repeatCount="indefinite"/></g></g>')


def cover(photo, streak):
    b = f'<rect width="900" height="460" fill="{CREAM}" stroke="{INK}" stroke-width="10"/>'
    b += f'<rect x="5" y="5" width="890" height="120" fill="{YELLOW}" stroke="{INK}" stroke-width="5"/>'
    b += text(30, 36, f"@{USER.upper()} PRESENTS", 18)
    b += text(28, 108, CFG["name"], 74, "#fff", extra=f'stroke="{INK}" stroke-width="5" paint-order="stroke" font-style="italic"')
    b += f'<clipPath id="c"><rect x="500" y="145" width="360" height="260"/></clipPath><g clip-path="url(#c)">'
    b += f'<rect x="500" y="145" width="360" height="260" fill="{BLUE}"/>' + rays(680, 275, CREAM)
    if photo:
        b += f'<image href="{photo}" x="560" y="165" width="240" height="240" preserveAspectRatio="xMidYMid slice"/>'
    else:
        b += text(680, 315, "YG", 120, PINK, extra='text-anchor="middle"')
    b += f'</g><rect x="500" y="145" width="360" height="260" fill="none" stroke="{INK}" stroke-width="6"/>'
    bubble = (f'<ellipse cx="250" cy="215" rx="200" ry="65" fill="#fff" stroke="{INK}" stroke-width="4"/>'
              f'<path d="M420 250L500 290L385 265" fill="#fff" stroke="{INK}" stroke-width="4"/>'
              + text(250, 208, f"I'M @{USER.upper()}.", 22, font=SANS, extra='text-anchor="middle" font-weight="bold"')
              + text(250, 240, "WELCOME TO MY GITHUB!", 22, font=SANS, extra='text-anchor="middle" font-weight="bold"'))
    b += f'<g>{bubble}<animateTransform attributeName="transform" type="translate" values="0 0;0 -7;0 0" dur="3s" repeatCount="indefinite"/></g>'
    import math
    pts = " ".join(f"{(75 if i%2==0 else 55)*math.cos(i*math.pi/14):.0f},{(75 if i%2==0 else 55)*math.sin(i*math.pi/14):.0f}" for i in range(28))
    burst = (f'<polygon points="{pts}" fill="{PINK}" stroke="{INK}" stroke-width="4"/>'
             + text(0, -2, f"{streak}-DAY", 30, "#fff", extra='text-anchor="middle"')
             + text(0, 30, "STREAK!", 26, YELLOW, extra='text-anchor="middle"'))
    b += pulse(150, 355, burst)
    b += f'<rect x="260" y="418" width="615" height="30" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/>'
    b += text(567, 440, CFG["role"].upper(), 17, extra='text-anchor="middle"')
    return svg(900, 460, b)


def stats(rows, tagline):
    b = f'<rect width="900" height="330" fill="{CREAM}" stroke="{INK}" stroke-width="8"/>'
    b += f'<rect x="20" y="20" width="500" height="50" fill="{YELLOW}" stroke="{INK}" stroke-width="4"/>' + text(35, 57, "POWER STATS", 32)
    for i, (label, val, cap) in enumerate(rows):
        y = 108 + i * 42
        b += text(35, y, label, 19) + text(280, y, val, 19, extra='text-anchor="end"')
        filled = min(10, round(10 * val / cap) if val else 0)
        if val and not filled:
            filled = 1
        for j in range(10):
            x = 295 + j * 22
            b += f'<rect x="{x}" y="{y-16}" width="17" height="18" fill="#fff" stroke="{INK}" stroke-width="2"/>'
            if j < filled:
                b += (f'<rect x="{x}" y="{y-16}" width="17" height="18" fill="{BLUE}" stroke="{INK}" stroke-width="2">'
                      f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{(j+1)/40};{(j+2)/40};1" dur="8s" repeatCount="indefinite"/></rect>')
    b += f'<clipPath id="p"><rect x="540" y="20" width="340" height="290"/></clipPath><g clip-path="url(#p)"><rect x="540" y="20" width="340" height="290" fill="#f4a58a"/>{rays(710, 165, CREAM)}</g>'
    b += f'<rect x="540" y="20" width="340" height="290" fill="none" stroke="{INK}" stroke-width="5"/>'
    wham = text(0, 0, "WHAM!", 70, PINK, extra=f'text-anchor="middle" stroke="{INK}" stroke-width="6" paint-order="stroke" transform="rotate(-10)"')
    b += pulse(710, 160, wham, "1.2s", 1.15)
    words, lines = tagline.split(), [""]
    for w in words:
        if len(lines[-1] + w) > 24:
            lines.append("")
        lines[-1] += w + " "
    for i, line in enumerate(lines[:3]):
        b += text(710, 235 + i * 26, line.strip().upper(), 21, extra=f'text-anchor="middle" stroke="{CREAM}" stroke-width="5" paint-order="stroke"')
    return svg(900, 330, b)


def shooter(weeks):
    levels = {"NONE": "#161b22", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
              "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
    pos = lambda c, r: (30 + c * 16, 20 + r * 16)
    targets = [(c, d["weekday"]) for c, w in enumerate(weeks)
               for d in sorted(w["contributionDays"], key=lambda d: -d["weekday"]) if d["contributionCount"]]
    n = len(targets)
    step = max(0.12, min(0.5, 20 / max(n, 1)))
    dur = n * step + 3
    hit = {t: (i + 1) * step for i, t in enumerate(targets)}
    b = '<rect width="900" height="200" rx="10" fill="#0d1117"/>'
    for i in range(45):
        b += (f'<circle cx="{(i*197)%890+5}" cy="{(i*73)%190+5}" r="1" fill="#fff" opacity=".2">'
              f'<animate attributeName="opacity" values=".1;.8;.1" dur="{2+i%4}s" repeatCount="indefinite"/></circle>')
    for c, w in enumerate(weeks):
        for d in w["contributionDays"]:
            x, y = pos(c, d["weekday"])
            b += f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{levels[d["contributionLevel"]]}"/>'
    bullets = ""
    for (c, r), t in hit.items():
        x, y = pos(c, r)
        k = t / dur
        b += (f'<circle cx="{x+6}" cy="{y+6}" r="9" fill="none" stroke="#56d364" stroke-width="1.5" opacity="0">'
              f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{k:.4f};.97" calcMode="discrete" dur="{dur:.2f}s" repeatCount="indefinite"/></circle>')
        k0 = max(0, t - step) / dur
        bullets += (f'<circle cx="{x+6}" cy="170" r="2.5" fill="#aff5b4" opacity="0">'
                    f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;{k0:.4f};{k:.4f}" calcMode="discrete" dur="{dur:.2f}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="cy" values="170;170;{y+6};{y+6}" keyTimes="0;{k0:.4f};{k:.4f};1" dur="{dur:.2f}s" repeatCount="indefinite"/></circle>')
    if n:
        xs = [pos(c, 0)[0] + 6 for c, _ in targets]
        vals = [xs[0]] + xs + [xs[0]]
        keys = [0] + [max(0, hit[t] - step * 0.6) / dur for t in targets] + [1]
        move = (f'<animateTransform attributeName="transform" type="translate" values="{";".join(f"{x} 172" for x in vals)}" '
                f'keyTimes="{";".join(f"{k:.4f}" for k in keys)}" dur="{dur:.2f}s" repeatCount="indefinite"/>')
    else:
        move = ""
    ship = ('<path d="M0 -14L6 2L14 10L4 8L0 12L-4 8L-14 10L-6 2Z" fill="#58a6ff" stroke="#1f6feb"/>'
            '<circle cy="-3" r="2.5" fill="#fff"/><path d="M-3 11L0 20L3 11Z" fill="#f0883e">'
            '<animate attributeName="opacity" values="1;.3;1" dur=".2s" repeatCount="indefinite"/></path>')
    b += bullets + f'<g transform="translate(450 172)">{ship}{move}</g>'
    return svg(900, 200, b)


def activity_lines(events):
    out = []
    for e in events:
        repo = e["repo"]["name"]
        if not visible(repo) or repo.lower() == f"{USER}/{USER}".lower():
            continue
        p, kind = e.get("payload", {}), e["type"]
        link = f"[{repo}](https://github.com/{repo})"
        msg = {
            "PushEvent": f"⬆️ Pushed code to {link}",
            "CreateEvent": f"✨ Created a {p.get('ref_type')} in {link}",
            "PullRequestEvent": f"🔀 {str(p.get('action','')).title()} a pull request in {link}",
            "IssuesEvent": f"🐞 {str(p.get('action','')).title()} an issue in {link}",
            "WatchEvent": f"⭐ Starred {link}",
            "ForkEvent": f"🍴 Forked {link}",
            "ReleaseEvent": f"🚀 Published a release in {link}",
        }.get(kind)
        if msg:
            line = f"- {msg} · {e['created_at'][:10]}"
            if line not in out:
                out.append(line)
    return "\n".join(out[:6]) or "- The next episode is loading..."


def replace(md, tag, content):
    return re.sub(rf"(<!--{tag}:START-->).*?(<!--{tag}:END-->)", lambda m: f"{m[1]}\n{content}\n{m[2]}", md, flags=re.S)


def render(user, events, photo):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    cur, best = streaks(days)
    repos = [r for r in user["repositories"]["nodes"] if visible(r["name"]) and r["name"].lower() != USER.lower()]
    rows = [("CONTRIBUTIONS", cal["totalContributions"], 365), ("CURRENT STREAK", cur, 30),
            ("LONGEST STREAK", best, 30), ("PULL REQUESTS", user["pullRequests"]["totalCount"], 25),
            ("REPOSITORIES", user["repositories"]["totalCount"], 40)]
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "cover.svg").write_text(cover(photo, cur), encoding="utf-8")
    (assets / "stats.svg").write_text(stats(rows, CFG["tagline"]), encoding="utf-8")
    (assets / "shooter.svg").write_text(shooter(cal["weeks"]), encoding="utf-8")
    now = "\n".join(f"- {icon} **{label}:** {CFG[key]}" for icon, label, key in [
        ("🔭", "Working on", "working_on"), ("🌱", "Learning", "learning"),
        ("👯", "Looking to collaborate on", "collaborate"), ("💬", "Ask me about", "ask_me")])
    listing = "\n".join(
        f"- [**{r['name']}**]({r['url']}) · {(r['primaryLanguage'] or {}).get('name', 'Docs')} · ⭐ {r['stargazerCount']}"
        for r in repos[:5])
    path = ROOT / "README.md"
    md = path.read_text(encoding="utf-8")
    for tag, content in (("NOW", now), ("ACTIVITY", activity_lines(events)), ("REPOS", listing)):
        md = replace(md, tag, content)
    path.write_text(md, encoding="utf-8")


def main():
    result = call("https://api.github.com/graphql", {"query": QUERY, "variables": {"u": USER}})
    if result.get("errors"):
        raise SystemExit(result["errors"])
    user = result["data"]["user"]
    events = call(f"https://api.github.com/users/{USER}/events/public?per_page=60")
    # Put your own picture at assets/photo.jpg, otherwise your GitHub avatar is used
    local = ROOT / "assets" / "photo.jpg"
    raw = local.read_bytes() if local.exists() else urllib.request.urlopen(user["avatarUrl"] + "&s=400", timeout=30).read()
    mime = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
    render(user, events, f"data:{mime};base64,{base64.b64encode(raw).decode()}")


if __name__ == "__main__":
    main()
