"""Draws every panel as a self-contained SVG (fonts, icons and photos embedded)."""
import base64
import json
import math
from html import escape
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "assets" / "static"
METRICS = json.loads((STATIC / "fonts" / "metrics.json").read_text())
FAMILY = {"anton": "YgAnton", "grotesk": "YgGrotesk", "comic": "YgComic"}
FALLBACK = {"anton": "Impact,sans-serif", "grotesk": "Arial,sans-serif", "comic": "'Comic Sans MS',cursive"}

ICONS = {"Python": "python", "Java": "java", "C++": "cplusplus", "JavaScript": "javascript", "HTML": "html5",
         "CSS": "css3", "FastAPI": "fastapi", "Flask": "flask", "Spring Boot": "spring", "React": "react",
         "Selenium": "selenium", "NumPy": "numpy", "Pandas": "pandas", "Matplotlib": "matplotlib",
         "Scikit-learn": "scikitlearn", "OpenCV": "opencv", "Transformers": "huggingface", "Git": "git",
         "GitHub": "github", "Docker": "docker", "Firebase": "firebase", "Figma": "figma",
         "Google Colab": "googlecolab", "Google Cloud": "googlecloud", "Chart.js": "chartdotjs",
         "Leaflet.js": "leaflet", "LinkedIn": "linkedin", "LeetCode": "leetcode", "Email": "gmail",
         "Portfolio": "vercel"}


def width(s, size, font):
    m = METRICS[font]
    return sum(m.get(c, .6) for c in s) * size


def wrap(s, size, font, max_w, max_lines=9):
    lines, cur = [], ""
    for word in str(s).split():
        while width(word, size, font) > max_w and len(word) > 4:  # very long single word
            word = word[:-2] + "…" if not word.endswith("…") else word[:-2] + "…"
        trial = f"{cur} {word}".strip()
        if cur and width(trial, size, font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and width(last + "…", size, font) > max_w:
            last = last[:-1]
        lines[-1] = last.rstrip(" ,.;:") + "…"
    return lines


def fit(s, size, font, max_w):
    return min(size, size * max_w / max(width(s, size, font), 1))


class Art:
    def __init__(self, theme, anim=True):
        self.c = theme
        self.anim = anim

    # ---------- primitives ----------
    def t(self, x, y, s, size, fill=None, font="grotesk", anchor="start", extra=""):
        return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[font]},{FALLBACK[font]}" font-size="{size:.1f}" '
                f'fill="{fill or self.c["ink"]}" text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')

    def para(self, x, y, s, size, max_w, fill=None, font="grotesk", leading=1.4, lines=9, anchor="start"):
        out = wrap(s, size, font, max_w, lines)
        return "".join(self.t(x, y + i * size * leading, ln, size, fill, font, anchor) for i, ln in enumerate(out)), len(out)

    def rect(self, x, y, w, h, fill, rx=0, sw=0, extra=""):
        stroke = f'stroke="{self.c["ink"]}" stroke-width="{sw}"' if sw else ""
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" {stroke} {extra}/>'

    def panel(self, x, y, w, h, fill, rx=8, sw=4, shadow=7):
        return self.rect(x + shadow, y + shadow, w, h, self.c["ink"], rx) + self.rect(x, y, w, h, fill, rx, sw)

    def dots(self, x, y, w, h, op=.13, rx=0):
        return self.rect(x, y, w, h, "url(#dots)", rx, extra=f'opacity="{op}"')

    def move(self, inner, kind, values, dur, extra=""):
        if not self.anim:
            return f"<g>{inner}</g>"
        return (f'<g>{inner}<animateTransform attributeName="transform" type="{kind}" values="{values}" dur="{dur}" '
                f'repeatCount="indefinite" {extra}/></g>')

    def rays(self, cx, cy, color, r=700):
        d = "".join(f"M{cx} {cy}L{cx + r * math.cos(math.radians(a)):.0f} {cy + r * math.sin(math.radians(a)):.0f}"
                    f"L{cx + r * math.cos(math.radians(a + 9)):.0f} {cy + r * math.sin(math.radians(a + 9)):.0f}Z"
                    for a in range(0, 360, 18))
        return self.move(f'<path d="{d}" fill="{color}"/>', "rotate", f"0 {cx} {cy};360 {cx} {cy}", "70s")

    def burst(self, cx, cy, r, big, small, fill):
        pts = " ".join(f"{(r if i % 2 == 0 else r * .76) * math.cos(i * math.pi / 14):.1f},"
                       f"{(r if i % 2 == 0 else r * .76) * math.sin(i * math.pi / 14):.1f}" for i in range(28))
        inner = (f'<polygon points="{pts}" fill="{fill}" stroke="{self.c["ink"]}" stroke-width="4" stroke-linejoin="round"/>'
                 + self.t(0, -r * .02, big, fit(big, r * .46, "anton", r * 1.3), "#fff", "anton", "middle")
                 + self.t(0, r * .36, small, fit(small, r * .3, "anton", r * 1.3), self.c["primary"], "anton", "middle"))
        return (f'<g transform="translate({cx} {cy}) rotate(-8)">'
                f'{self.move(inner, "scale", "1;1.07;1", "1.8s")}</g>')

    def icon(self, name, x, y, s):
        key = ICONS.get(name)
        if key:
            b = base64.b64encode((STATIC / "icons" / f"{key}.svg").read_bytes()).decode()
            return f'<image x="{x}" y="{y}" width="{s}" height="{s}" href="data:image/svg+xml;base64,{b}"/>'
        # concepts and tools without an official logo get a neutral spark mark
        cx, cy, r = x + s / 2, y + s / 2, s / 2
        return (f'<path d="M{cx} {cy-r}Q{cx} {cy} {cx+r} {cy}Q{cx} {cy} {cx} {cy+r}Q{cx} {cy} {cx-r} {cy}'
                f'Q{cx} {cy} {cx} {cy-r}Z" fill="{self.c["accent"]}"/>')

    def doc(self, w, h, body, title):
        used = [f for f in FAMILY if FAMILY[f] in body]
        css = "".join(
            f"@font-face{{font-family:{FAMILY[f]};src:url(data:font/woff2;base64,"
            f"{base64.b64encode((STATIC / 'fonts' / f'{f}.woff2').read_bytes()).decode()}) format('woff2')}}" for f in used)
        defs = (f'<defs><style>{css}</style><pattern id="dots" width="9" height="9" patternUnits="userSpaceOnUse">'
                f'<circle cx="2" cy="2" r="1.6" fill="{self.c["ink"]}"/></pattern></defs>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h:.0f}" viewBox="0 0 {w} {h:.0f}" role="img">'
                f"<title>{escape(title)}</title>{defs}{body}</svg>\n")

    # ---------- shared heading ----------
    def heading(self, w, title, kicker=""):
        c = self.c
        size = fit(title.upper(), 34 if w < 600 else 40, "anton", w - 60)
        tw = width(title.upper(), size, "anton")
        b = self.panel(4, 8, tw + 40, 60, c["primary"], 6)
        b += self.t(24, 52, title.upper(), size, font="anton")
        if kicker and w >= 600:
            kw = width(kicker, 18, "comic") + 30
            if tw + 80 + kw < w:
                b += self.rect(w - kw - 8, 22, kw, 34, c["paper"], 17, 3)
                b += self.t(w - kw / 2 - 8, 45, kicker, 18, font="comic", anchor="middle")
        return b

    def head(self, w, title, kicker=""):
        return self.doc(w, 82, self.heading(w, title, kicker), title)

    # ---------- A. hero ----------
    def ticker(self, w, y, words, secs):
        unit = "".join(f"✦  {s.upper()}   " for s in words)
        uw = width(unit, 19, "anton") + len(words) * 6
        strip = "".join(self.t(i * uw, y + 27, unit, 19, font="anton",
                               extra=f'textLength="{uw - 10:.0f}" xml:space="preserve"') for i in range(int(w // uw) + 2))
        return self.rect(-5, y, w + 10, 38, self.c["warm"], 0, 3) + self.move(strip, "translate", f"0 0;{-uw:.1f} 0", f"{secs}s")

    def hero(self, w, cfg, photo, streak, secs):
        c, m = self.c, w < 600
        h = 800 if m else 520
        b = self.rect(0, 0, w, h, c["paper"]) + self.dots(0, 0, w, h, .1)
        b += self.rect(0, 0, w, 128, c["primary"], 0, 5)
        b += self.t(22, 34, f"@{cfg['username'].upper()} PRESENTS", 16, font="anton")
        name = cfg["name"].upper()
        size = fit(name, 76, "anton", w - (44 if m else 190))
        b += self.t(22, 110, name, size, "#fff", "anton",
                    extra=f'stroke="{c["ink"]}" stroke-width="8" paint-order="stroke" stroke-linejoin="round"')
        if not m:
            b += self.rect(w - 138, 18, 112, 88, "#fff", 0, 4)
            b += self.t(w - 82, 40, "ISSUE", 16, font="anton", anchor="middle")
            b += self.t(w - 82, 78, "#1", 36, c["accent"], "anton", "middle")
            b += self.t(w - 82, 99, "AI & ML", 14, font="anton", anchor="middle")
        # portrait
        px, py, pw, ph = (30, 340, w - 60, 340) if m else (520, 148, 348, 306)
        cx, cy = px + pw / 2, py + ph / 2
        b += self.panel(px, py, pw, ph, c["cool"], 0, 6, 9)
        b += f'<clipPath id="pc"><rect x="{px}" y="{py}" width="{pw}" height="{ph}"/></clipPath><g clip-path="url(#pc)">'
        b += self.rays(cx, cy, c["paper"])
        s = ph - 36
        b += self.rect(cx - s / 2, py + 18, s, s, "#fff", 0, 5)
        if photo:
            b += (f'<image href="{photo}" x="{cx - s / 2 + 3}" y="{py + 21}" width="{s - 6}" height="{s - 6}" '
                  f'preserveAspectRatio="xMidYMid slice"/>')
        b += "</g>" + self.rect(px, py, pw, ph, "none", 0, 6)
        # speech bubble
        bx, by, bw = 30, 150, (w - 60 if m else 430)
        lines = wrap(cfg["speech_bubble"], 25, "comic", bw - 50, 4)
        bh = len(lines) * 31 + 34
        tail = (f"M{bx+bw*.55} {by+bh-3}L{bx+bw*.68} {by+bh+32}L{bx+bw*.72} {by+bh-3}" if m
                else f"M{bx+bw-3} {by+bh*.45}L{bx+bw+52} {by+bh*.8}L{bx+bw-12} {by+bh*.76}")
        bubble = self.rect(bx, by, bw, bh, "#fff", 38, 4) + f'<path d="{tail}" fill="#fff" stroke="{c["ink"]}" stroke-width="4" stroke-linejoin="round"/>'
        bubble += "".join(self.t(bx + bw / 2, by + 41 + i * 31, ln, 25, font="comic", anchor="middle") for i, ln in enumerate(lines))
        b += self.move(bubble, "translate", "0 0;0 -6;0 0", "3.2s")
        # identity
        if m:
            tag, n = self.para(w / 2, 715, cfg["tagline"], 21, w - 40, font="comic", lines=2, anchor="middle")
            b += tag
            if streak:
                b += self.burst(w - 62, 350, 52, f"{streak}-DAY", "STREAK!", c["accent"])
        else:
            y = 307
            head, n = self.para(30, y, cfg["headline"].upper(), 28, 450 if not streak else 440, font="anton", leading=1.3, lines=2)
            b += head
            tag, _ = self.para(30, y + n * 36 + 14, cfg["tagline"], 22, 300 if streak else 450, font="comic", lines=3)
            b += tag
            if streak:
                b += self.burst(440, 408, 58, f"{streak}-DAY", "STREAK!", c["accent"])
        b += self.ticker(w, h - 48, cfg["ticker"], secs)
        b += self.rect(3, 3, w - 6, h - 6, "none", 0, 6)
        return self.doc(w, h, b, f"{cfg['speech_bubble']} {cfg['headline']}. {cfg['tagline']}")

    # ---------- B. about ----------
    def chips(self, x, y, items, max_w, size=19):
        out, cx, cy = "", x, y
        fills = [self.c["primary"], self.c["cool"], self.c["warm"], "#ffffff"]
        for i, s in enumerate(items):
            cw = width(s, size, "anton") + 28
            if cx + cw > x + max_w and cx > x:
                cx, cy = x, cy + size + 30
            out += self.panel(cx, cy, cw, size + 18, fills[i % 4], 5, 3, 4)
            out += self.t(cx + cw / 2, cy + size + 8, s, size, font="anton", anchor="middle")
            cx += cw + 14
        return out, cy + size + 22

    def about(self, w, cfg):
        body = self.heading(w, "About me", "origin story!")
        text, n = self.para(30, 130, cfg["introduction"], 22 if w < 600 else 25, w - 70, font="comic", leading=1.35)
        y = 130 + n * 34
        chips, bottom = self.chips(30, y, cfg["highlights"], w - 56)
        h = bottom + 36
        body += self.panel(5, 88, w - 16, h - 100, "#fff") + self.dots(8, 91, w - 22, h - 106, .06) + text + chips
        return self.doc(w, h, body, f"About me. {cfg['introduction']} {', '.join(cfg['highlights'])}")

    # ---------- C. currently ----------
    def now(self, w, cfg):
        c, m = self.c, w < 600
        cols = 1 if m else 2
        cw = (w - 16 - (cols - 1) * 22) / cols
        fills = [c["accent"], c["ink"], c["cool"], c["warm"]]
        items = cfg["interests"]
        ch = 56 + 62 + max(len(wrap(i["text"], 19, "grotesk", cw - 44)) for i in items) * 27
        b = self.heading(w, "Currently building & exploring", "next episode →")
        for k, it in enumerate(items):
            x, y = 5 + (k % cols) * (cw + 22), 92 + (k // cols) * (ch + 22)
            light = k % 4 < 2
            fg = "#ffffff" if light else c["ink"]
            card = self.panel(x, y, cw, ch, fills[k % 4]) + self.dots(x, y, cw, ch, .12, 8)
            card += self.t(x + 22, y + 34, it["label"] + "…", 21, c["primary"] if light else c["ink"], "comic")
            card += self.t(x + 22, y + 76, it["title"], fit(it["title"], 36, "anton", cw - 44), fg, "anton")
            card += self.para(x + 22, y + 112, it["text"], 19, cw - 44, fg)[0]
            b += self.move(card, "translate", "0 0;0 -4;0 0", f"{3 + k * .4}s")
        h = 92 + math.ceil(len(items) / cols) * (ch + 22)
        return self.doc(w, h, b, "Currently: " + "; ".join(f"{i['title']}: {i['text']}" for i in items))

    # ---------- D. stats ----------
    def stats(self, w, d):
        c, m = self.c, w < 600
        rows = [(label, d.get(key), cap) for label, key, cap in [
            ("Public repositories", "public_repos", 40), ("Stars earned", "stars", 25), ("Followers", "followers", 50),
            ("Contributions (year)", "contributions", 500), ("Commits (year)", "commits", 400),
            ("Pull requests", "prs", 25), ("Current streak (days)", "current_streak", 30),
            ("Longest streak (days)", "longest_streak", 30)] if d.get(key) is not None]
        b = self.heading(w, "Developer stats", "power levels!")
        pw = w - 16 if m else 600
        h = 92 + len(rows) * 40 + 46
        b += self.panel(5, 92, pw, h - 104, c["paper"])
        sw, gap = (10, 3) if m else (19, 5)
        for i, (label, val, cap) in enumerate(rows):
            y = 132 + i * 40
            b += self.t(24, y, label.upper(), 16 if m else 18, font="anton")
            vx = pw - 10 * (sw + gap) - 12
            b += self.t(vx, y, f"{val:,}", 21, c["accent"], "anton", "end")
            filled = min(10, math.ceil(10 * val / cap)) if val else 0
            for j in range(10):
                x = vx + 12 + j * (sw + gap)
                b += self.rect(x, y - 16, sw, 18, "#fff", 2, 2)
                if j < filled:
                    anim = (f'<animate attributeName="opacity" values="1;1;.25;1;1" keyTimes="0;{(j+1)/40};{(j+2)/40};{(j+4)/40};1" '
                            f'dur="9s" repeatCount="indefinite"/>') if self.anim else ""
                    b += f'<rect x="{x}" y="{y-16}" width="{sw}" height="18" rx="2" fill="{c["cool"]}" stroke="{c["ink"]}" stroke-width="2">{anim}</rect>'
        if not m:
            x, hh = 630, h - 104
            b += self.panel(x, 92, w - x - 11, hh, c["warm"])
            b += f'<clipPath id="sc"><rect x="{x}" y="92" width="{w-x-11}" height="{hh}"/></clipPath><g clip-path="url(#sc)">{self.rays(x + (w-x-11)/2, 92 + hh/2, c["paper"])}</g>'
            b += self.rect(x, 92, w - x - 11, hh, "none", 8, 4)
            b += self.burst(x + (w - x - 11) / 2, 92 + hh / 2, min(105, hh / 2 - 14),
                            str(d.get("longest_streak", 0)), "DAY BEST!", c["accent"])
        return self.doc(w, h, b, "Developer stats: " + ", ".join(f"{l} {v}" for l, v, _ in rows))

    # ---------- E. arsenal ----------
        # ---------- E. arsenal ----------
    def arsenal(self, w, skills):
        c, m = self.c, w < 600
        names = [s for items in skills.values() for s in items]
        logos = [s for s in names if s in ICONS or s == "SQL"]
        words = [s for s in names if s not in logos]
        size, gap = (30, 12) if m else (36, 11)
        per = (w - 30 + gap) // (size + gap)
        # heading
        tw = width("My Tech Arsenal", 36, "anton") + 48
        b = self.rect(0, 0, w, 10, c["space"])
        b += self.rect(12, 16, tw, 56, "#a9c6dc")
        b += self.t(36, 57, "My Tech Arsenal", 36, font="anton")
        for i in range(3):
            x = tw + 30 + i * 17
            b += f'<path d="M{x} 64L{x + 13} 26" stroke="#a9c6dc" stroke-width="6"/>'
        # centred rows of logos
        y = 94
        for r in range(0, len(logos), per):
            row = logos[r:r + per]
            x = (w - len(row) * (size + gap) + gap) / 2
            for s in row:
                if s == "SQL":
                    mid = x + size / 2
                    b += (f'<path d="M{x+4} {y+7}V{y+size-7}A{size/2-4} 6 0 0 0 {x+size-4} {y+size-7}V{y+7}Z" fill="#1b7fc4"/>'
                          f'<ellipse cx="{mid}" cy="{y+7}" rx="{size/2-4}" ry="6" fill="#6fc0f0"/>')
                    b += self.t(mid, y + size * .7, "SQL", size * .3, "#fff", "anton", "middle")
                else:
                    if s in ("GitHub", "Flask"):  # black logos need a light backing
                        b += f'<circle cx="{x+size/2}" cy="{y+size/2}" r="{size/2+2}" fill="#fff"/>'
                    b += self.icon(s, x, y, size)
                x += size + gap
            y += size + gap
        # skills without a logo, as a centred text line
        lines, cur = [], ""
        for s in words:
            trial = f"{cur} · {s}" if cur else s
            if cur and width(trial, 15, "grotesk") > w - 40:
                lines.append(cur)
                cur = s
            else:
                cur = trial
        lines += [cur] if cur else []
        for i, line in enumerate(lines):
            b += self.t(w / 2, y + 22 + i * 22, line, 15, "#fff", anchor="middle")
        h = y + 22 + len(lines) * 22
        back = self.rect(0, 0, w, h, c["space"], 12)
        return self.doc(w, h, back + b, "Tech arsenal: " + ", ".join(names))

    # ---------- F. project cards ----------
    def project(self, w, i, p):
        c = self.c
        h = 410
        fills = [c["cool"], c["warm"], c["primary"], c["accent"], c["cool"], c["warm"]]
        b = self.panel(4, 4, w - 14, h - 14, "#fff", 10)
        b += f'<clipPath id="v"><rect x="4" y="4" width="{w-14}" height="160" rx="10"/></clipPath><g clip-path="url(#v)">'
        if p.get("preview"):
            b += f'<image href="{p["preview"]}" x="4" y="4" width="{w-14}" height="160" preserveAspectRatio="xMidYMid slice"/>'
        else:
            b += self.rect(4, 4, w - 14, 160, fills[i % 6]) + self.rays(w / 2, 90, c["paper"], 400)
            word = ["WHAM!", "ZAP!", "POW!", "BOOM!", "BAM!", "WOW!"][i % 6]
            inner = self.t(0, 18, word, 58, c["accent"] if i % 6 != 3 else c["primary"], "anton", "middle",
                           f'stroke="{c["ink"]}" stroke-width="8" paint-order="stroke" stroke-linejoin="round"')
            b += f'<g transform="translate({w/2} 90) rotate(-8)">{self.move(inner, "scale", "1;1.12;1", "1.6s")}</g>'
        b += "</g>" + self.rect(4, 164, w - 14, 4, c["ink"])
        b += self.rect(4, 4, 112, 30, c["primary"], 0, 3) + self.t(60, 26, f"CHAPTER {i+1}", 16, font="anton", anchor="middle")
        b += self.t(22, 208, p["name"], max(17, fit(p["name"], 28, "anton", w - 56)), font="anton")
        desc = p["description"] or "No description yet. Add one on GitHub and it shows up here."
        b += self.para(22, 238, desc, 15.5, w - 52, lines=4)[0]
        cx, cy, shown = 22, 324, 0
        for s in p["stack"]:
            cw = width(s, 13, "grotesk") + 18
            if cx + cw > w - 24:
                cx, cy = 22, cy + 30
            if cy > 354:
                break
            b += self.rect(cx, cy, cw, 23, c["paper"], 11, 2) + self.t(cx + 9, cy + 16, s, 13)
            cx += cw + 8
        b += self.t(w - 28, h - 24, f"★ {p['stars']}   VIEW REPO →", 16, c["accent"], "anton", "end", 'xml:space="preserve"')
        return self.doc(w, h, b, f"{p['name']}: {desc}")

    # ---------- G. universe ----------
    def universe(self, w, d, secs):
        c, m = self.c, w < 600
        weeks = d["weeks"]
        step = (w - 40) / max(len(weeks), 1)
        cell = step * .78
        gy = 150 if m else 140
        grid_h = 7 * step
        h = gy + grid_h + (90 if m else 70)
        levels = {"NONE": "#151b23", "FIRST_QUARTILE": "#033a16", "SECOND_QUARTILE": "#196c2e",
                  "THIRD_QUARTILE": "#2ea043", "FOURTH_QUARTILE": "#56d364"}
        b = self.heading(w, "My coding universe", "to infinity!")
        b += self.rect(4, 86, w - 8, h - 90, c["space"], 14, 5)
        for i in range(70):
            x, y = 14 + (i * 197.3) % (w - 28), 96 + (i * 89.7) % (h - 112)
            tw = f'<animate attributeName="opacity" values=".15;.9;.15" dur="{2 + i % 5}s" repeatCount="indefinite"/>' if self.anim else ""
            b += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{1 + (i % 7 == 0)}" fill="#fff" opacity=".35">{tw}</circle>'
        b += f'<circle cx="{w-52}" cy="122" r="17" fill="{c["warm"]}"/><ellipse cx="{w-52}" cy="122" rx="30" ry="7" fill="none" stroke="{c["primary"]}" stroke-width="3" transform="rotate(-18 {w-52} 122)"/>'
        total = f"{d['contributions']:,} contributions in the last year" if d.get("contributions") is not None else "Last 12 months"
        b += self.t(22, 116, total, 17 if m else 19, "#fff", "comic")
        # flight path: a wave across the whole heatmap, then back over the top
        mid, amp, n = gy + grid_h / 2, grid_h * .42, 4
        x0, span = 24, w - 48
        path = f"M{x0} {mid:.1f}"
        for k in range(n):
            a = x0 + span * k / n
            sign = -1 if k % 2 == 0 else 1
            path += f" Q{a + span/n/2:.1f} {mid + sign * amp * 2:.1f} {a + span/n:.1f} {mid:.1f}"
        path += f" C{w-4} {gy-44} {w*.7:.0f} {gy-26} {w/2:.0f} {gy-22} S{x0-16} {gy-30} {x0} {mid:.1f}"
        for wi, week in enumerate(weeks):
            for day in week:
                x, y = 20 + wi * step, gy + day["weekday"] * step
                b += f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="2" fill="{levels[day["level"]]}">'
                if self.anim and day["level"] != "NONE":  # lights flare as the rocket goes by
                    k = .01 + .5 * wi / len(weeks)
                    b += (f'<animate attributeName="fill" values="{levels[day["level"]]};{levels[day["level"]]};#eaffd0;{levels[day["level"]]};{levels[day["level"]]}" '
                          f'keyTimes="0;{k:.3f};{k+.025:.3f};{k+.11:.3f};1" dur="{secs}s" repeatCount="indefinite"/>')
                b += "</rect>"
        ship = (f'<path d="M20 0C12 -10 0 -10 -10 -7L-10 7C0 10 12 10 20 0Z" fill="#f4f7ff" stroke="{c["cool"]}" stroke-width="2"/>'
                f'<path d="M-4 -8L-15 -16L-11 -4ZM-4 8L-15 16L-11 4Z" fill="{c["accent"]}"/><circle cx="6" r="4" fill="{c["cool"]}"/>'
                f'<path d="M-11 -5L-26 0L-11 5Z" fill="{c["primary"]}">'
                + ('<animate attributeName="opacity" values="1;.35;1" dur=".22s" repeatCount="indefinite"/>' if self.anim else "") + "</path>")
        if self.anim:
            for length, sw, op, col in ((200, 10, .18, c["cool"]), (130, 5, .45, c["cool"]), (60, 2.5, .95, "#ffffff")):
                b += (f'<path d="{path}" pathLength="1000" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
                      f'opacity="{op}" stroke-dasharray="{length} {1000-length}">'
                      f'<animate attributeName="stroke-dashoffset" values="{length};{length-1000}" dur="{secs}s" repeatCount="indefinite"/></path>')
            scale = .85 if m else 1.15
            b += f'<g><g transform="scale({scale})">{ship}</g><animateMotion path="{path}" dur="{secs}s" rotate="auto" repeatCount="indefinite"/></g>'
        else:
            b += f'<g transform="translate({w*.6} {gy-22})">{ship}</g>'
        ly = gy + grid_h + 34
        first, last = (weeks[0][0].get("date"), weeks[-1][-1].get("date")) if weeks else (None, None)
        if first:
            b += self.t(22, ly, f"{first}  →  {last}", 14, "#9fb0c8", extra='xml:space="preserve"')
        lx = w - 180
        b += self.t(lx - 8, ly + (24 if m else 0), "Less", 13, "#9fb0c8", anchor="end")
        for i, col in enumerate(levels.values()):
            b += f'<rect x="{lx + i*18}" y="{ly - 11 + (24 if m else 0)}" width="13" height="13" rx="2" fill="{col}"/>'
        b += self.t(lx + 96, ly + (24 if m else 0), "More", 13, "#9fb0c8")
        return self.doc(w, h, b, f"Contribution heatmap with a travelling rocket. {total}.")

    # ---------- H. beyond GitHub ----------
    def beyond(self, w, cfg, lc):
        c, m = self.c, w < 600
        name = cfg["leetcode_username"]
        b = self.heading(w, "Coding beyond GitHub", "side quest!")
        h = 560 if m else 330
        b += self.panel(5, 92, w - 16, h - 104, c["paper"]) + self.dots(5, 92, w - 16, h - 104, .07, 8)
        b += self.icon("LeetCode", 26, 112, 38) + self.t(76, 142, f"LeetCode · @{name}", fit(f"LeetCode · @{name}", 28, "anton", w - 110), font="anton")
        stats = [(k, lc.get(v)) for k, v in [("Solved", "solved"), ("Easy", "easy"), ("Medium", "medium"),
                                             ("Hard", "hard"), ("Active days", "active_days"), ("Ranking", "ranking")]
                 if lc and lc.get(v) is not None]
        area = w - 60 if m else 570
        if stats:
            tw = area / 3 - 12
            for i, (label, val) in enumerate(stats):
                x, y = 26 + (i % 3) * (tw + 18), 172 + (i // 3) * 68
                s = f"{val:,}"
                b += self.panel(x, y, tw, 54, "#fff", 6, 3, 4)
                b += self.t(x + tw / 2, y + 28, s, fit(s, 25, "anton", tw - 10), c["accent"], "anton", "middle")
                b += self.t(x + tw / 2, y + 46, label, 12, anchor="middle")
        else:
            b += self.para(26, 196, "Live numbers appear here after a successful sync. Until then, tap to see my problem-solving on LeetCode.",
                           21, area, font="comic")[0]
        badge = lc and lc.get("badge")
        bx, by = (w / 2, 415) if m else (750, 205)
        label = badge["name"] if badge else "50 Days of Coding Badge"
        b += self.burst(bx, by, 80, "50 DAYS", "BADGE!", c["accent"])
        note = f"Verified on LeetCode · earned {badge['date']}" if badge else "Badge listed on my resume"
        b += self.para(bx, by + 102, label, 16, 260, font="grotesk", anchor="middle", lines=1)[0]
        b += self.para(bx, by + 122, note, 13, 270, anchor="middle", lines=1)[0]
        return self.doc(w, h, b, f"LeetCode profile {name}. {label}. {note}.")

    # ---------- I. connect ----------
    def button(self, label, i):
        c = self.c
        fill = [c["primary"], c["cool"], "#ffffff", c["warm"], c["primary"]][i % 5]
        w, h = 156, 62
        b = self.panel(3, 3, w - 12, h - 12, fill, 8, 3, 6)
        tw = width(label.upper(), 19, "anton")
        x = (w - 6 - (28 + 10 + tw)) / 2
        b += self.icon(label, round(x), 14, 28) + self.t(x + 38, 35, label.upper(), 19, font="anton")
        tilt = -1.5 if i % 2 == 0 else 1.5
        return self.doc(w, h, f'<g transform="rotate({tilt} {w/2} {h/2})">{b}</g>', label)
