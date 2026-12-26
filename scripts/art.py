"""The profile's pictures. Each function returns a Piece: size, words for screen readers, the
drawing and its motion. build.py renders every piece twice (light and dark) through brand.py.

Everything drawn here is true of the projects as their own sites and READMEs describe them;
numbers that change (stars, forks, repos, the latest release) come in from build.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from html import escape

from brand import Timeline, arrow_ne, check, fork_icon, mark, measure, star, text, wrap


@dataclass
class Piece:
    name: str
    w: float
    h: float
    title: str
    desc: str
    body: str
    css: str = ""
    defs: str = ""
    extra: dict = field(default_factory=dict)


DOTS = ('<pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
        '<circle cx="1" cy="1" r="1" class="f-rule"/></pattern>')
STILL_CSS = ".still{display:none}@media (prefers-reduced-motion:reduce){.still{display:inline}}"


def frame(w: float, h: float, cls: str = "f-bg", r: float = 20, dots: bool = False) -> str:
    out = f'<rect x=".5" y=".5" width="{w - 1:g}" height="{h - 1:g}" rx="{r}" class="{cls} s-rule"/>'
    if dots:
        out += (f'<clipPath id="fr"><rect x="1" y="1" width="{w - 2:g}" height="{h - 2:g}" rx="{r}"/></clipPath>'
                f'<rect width="{w:g}" height="{h:g}" fill="url(#dots)" clip-path="url(#fr)"/>')
    return out


def label(x: float, y: float, s: str, cls: str = "f-accent", size: float = 11.5, anchor: str = "start") -> str:
    return text(x, y, s.upper(), "mono", size, 500, cls, anchor, tracking=0.12)


# --- 000 hero ------------------------------------------------------------------------------

KINDS = [("MCP servers", "f-accent"), ("Mac apps", "f-blue"), ("ESP32 firmware", "f-ok"), ("writing", "f-sun")]


def _globe(tl: Timeline, cx: float, cy: float, R: float, sats: list[tuple[float, float, str, str]] | None) -> str:
    o = [f'<ellipse cx="{cx}" cy="{cy + R * 1.22:g}" rx="{R * 1.05:g}" ry="{R * .12:g}" class="f-clay"/>']
    # the ring: back half before the sphere, front half after it
    rx, ry, tilt = R * 1.42, R * .34, -14
    back = f"M{cx - rx:g} {cy}A{rx:g} {ry:g} 0 0 1 {cx + rx:g} {cy}"
    front = f"M{cx + rx:g} {cy}A{rx:g} {ry:g} 0 0 1 {cx - rx:g} {cy}"
    rot = f'transform="rotate({tilt} {cx} {cy})"'
    c = tl.cue(1.4, 1.2, "draw")
    o.append(f'<g {rot}><path class="{c} f-none s-accent" stroke-width="1.4" pathLength="1" d="{back}"/></g>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" class="f-panel s-ink" stroke-width="1.3"/>')
    lines = []
    for k in (0.5, 0.866):  # meridians
        lines.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{R * k:g}" ry="{R}" pathLength="1"/>')
    lines.append(f'<path d="M{cx} {cy - R}V{cy + R}" pathLength="1"/>')
    for lat in (-60, -30, 0, 30, 60):  # parallels
        y = cy + R * math.sin(math.radians(lat))
        r2 = R * math.cos(math.radians(lat))
        lines.append(f'<ellipse cx="{cx}" cy="{y:.1f}" rx="{r2:.1f}" ry="{r2 * .16:.1f}" pathLength="1"/>')
    for i, ln in enumerate(lines):
        cls = tl.cue(0.15 + i * .1, .9, "draw")
        o.append(ln.replace("pathLength", f'class="{cls} f-none s-ink" stroke-width=".8" opacity=".6" pathLength'))
    o.append(f'<g {rot}><path class="{tl.cue(1.8, 1.0, "draw")} f-none s-accent" stroke-width="1.4" pathLength="1" d="{front}"/></g>')
    # the orbiting planet: moves along the ring, hidden while it passes behind the sphere
    ring = f"M{cx - rx:g} {cy}A{rx:g} {ry:g} 0 1 0 {cx + rx:g} {cy}A{rx:g} {ry:g} 0 1 0 {cx - rx:g} {cy}"
    o.append(f'<path id="orbit" d="{ring}" fill="none" {rot}/>')
    o.append(f'<g {rot}><g class="moving"><circle r="{R * .075:g}" class="f-accent">'
             f'<animateMotion dur="9s" repeatCount="indefinite"><mpath href="#orbit"/></animateMotion>'
             f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.47;.5;.97;1" dur="9s" repeatCount="indefinite"/>'
             f'</circle></g>'
             f'<circle class="still f-accent" cx="{cx}" cy="{cy + ry:g}" r="{R * .075:g}"/></g>')
    if sats:
        for i, (x, y, word, dot) in enumerate(sats):
            w = measure(word, "mono", 12, 500) + 34
            cls = tl.cue(2.4 + i * .35, .45, "up", dy=6)
            ax = x + (w if x < cx else 0)
            # leader line from the pill to the globe's edge
            ang = math.atan2(y - cy, (ax) - cx)
            ex, ey = cx + R * math.cos(ang), cy + R * math.sin(ang)
            o.append(f'<g class="{cls}"><path d="M{ax:g} {y:g}L{ex:.1f} {ey:.1f}" class="s-pebble" stroke-width="1" stroke-dasharray="2 3"/>'
                     f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="2.6" class="{dot}"/>'
                     f'<rect x="{x:g}" y="{y - 14:g}" width="{w:g}" height="28" rx="14" class="f-panel s-rule" filter="url(#soft)"/>'
                     f'<circle cx="{x + 15:g}" cy="{y:g}" r="4" class="{dot}"/>'
                     + text(x + 25, y + 4.3, word, "mono", 12, 500, "f-ink2") + "</g>")
    return "".join(o)


def _ticks(x: float, y0: float, y1: float) -> str:
    out = []
    for i, y in enumerate(range(int(y0), int(y1), 10)):
        ln = 9 if i % 5 == 0 else 4
        out.append(f"M{x - ln:g} {y}H{x:g}")
    return f'<path class="s-pebble" stroke-width="1" d="{"".join(out)}"/>'


NOW = ["shipping proxmox-mcp-server: 463 tools, MIT licensed",
       "giving every project a site of its own",
       "writing firmware for the M5Stack gear on my desk"]


def _now_line(tl: Timeline, x: float, y: float, size: float, period: float, base_name: str) -> tuple[str, str]:
    """Three statements typed in turn. The still frame shows the first one."""
    o = [text(x, y, "›", "mono", size, 600, "f-accent")]
    css = []
    n, slot = len(NOW), period / len(NOW)
    for i, s in enumerate(NOW):
        w = measure(s, "mono", size, 400)
        a, b = 100 * i * slot / period, 100 * (i + 1) * slot / period
        typed = 100 * (i * slot + min(2.2, slot * .4)) / period
        nm = f"{base_name}{i}"
        vis_base = "1" if i == 0 else "0"
        css.append(f"@keyframes {nm}{{0%,{max(0, a - .01):.2f}%{{opacity:0}}{a:.2f}%,{b - .5:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
                   f".{nm}{{opacity:{vis_base};animation:{nm} {period:g}s linear infinite}}"
                   f"@keyframes {nm}c{{0%,{a:.2f}%{{transform:none}}{typed:.2f}%,100%{{transform:translateX({w + 4:.0f}px)}}}}"
                   f".{nm}c{{transform:translateX({w + 4:.0f}px);animation:{nm}c {period:g}s steps({len(s)}) infinite}}")
        o.append(f'<g class="{nm}">' + text(x + size * 1.1, y, s, "mono", size, 400, "f-ink2")
                 + f'<g class="{nm}c"><rect x="{x + size * 1.1 - 1:g}" y="{y - size:g}" width="{w + 6:.0f}" height="{size * 1.4:g}" class="f-bg"/>'
                 + f'<rect class="blink f-accent" x="{x + size * 1.1:g}" y="{y - size * .82:g}" width="{size * .6:g}" height="{size * 1.05:g}"/></g></g>')
    css.append(".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    return "".join(o), "".join(css)


def hero(updated: str) -> Piece:
    W, H = 900, 450
    tl = Timeline(14)
    o = [frame(W, H, dots=True)]
    # masthead, like the top of ry-ops.dev
    o.append(mark(36, 22, 24))
    o.append(text(66, 41, "ry-ops", "sans", 20, 700, tracking=-0.02))
    x = W - 36
    o.append(arrow_ne(x - 9, 28, 9, "s-ink", 1.5))
    o.append(text(x - 16, 39, "ry-ops.dev", "mono", 12.5, 500, "f-ink", "end"))
    o.append(text(x - 120, 39, "WRITING · APPS · PROJECTS", "mono", 11.5, 400, "f-stone", "end", tracking=.08))
    o.append(f'<path d="M0 64.5H{W}" class="s-rule"/>')
    # words
    o.append(f'<g class="{tl.cue(0, .5, "fade", stays=True)}">' + label(36, 104, "No. 000 — an open workshop in Superior, Wisconsin") + "</g>")
    heads = ["Writing and projects", "that put AI to work on", "real infrastructure."]
    for i, s in enumerate(heads):
        o.append(f'<g class="{tl.cue(.15 + i * .18, .6, "up", dy=14, stays=True)}">'
                 + text(34, 158 + i * 50, s, "sans", 44, 650, tracking=-0.03) + "</g>")
    # the two underlined words, as on ry-ops.dev
    w1 = measure("Writing", "sans", 44, 650, -0.03)
    a0 = measure("Writing and ", "sans", 44, 650, -0.03)
    w2 = measure("projects", "sans", 44, 650, -0.03)
    o.append(f'<rect class="{tl.cue(.9, .5, "wipe", origin="left center", stays=True)} f-accent" x="34" y="166" width="{w1:.0f}" height="3.5"/>')
    o.append(f'<rect class="{tl.cue(1.1, .5, "wipe", origin="left center", stays=True)} f-ink" x="{34 + a0:.0f}" y="166" width="{w2:.0f}" height="3.5"/>')
    lede = wrap("AI will change how infrastructure gets built and run. ry-ops is my open workshop for doing that "
                "work in public: the wins, the failures, and the code.", "serif", 18.5, 480)
    c = tl.cue(1.0, .7, "up", dy=8, stays=True)
    o.append(f'<g class="{c}">' + "".join(text(36, 306 + i * 27, ln, "serif", 18.5, 400, "f-stone") for i, ln in enumerate(lede)) + "</g>")
    now, now_css = _now_line(tl, 36, 410, 13.5, 21, "nw")
    o.append(now)
    # globe and what comes out of the workshop
    o.append(_ticks(W - 14, 90, 430))
    sats = [(540, 132, "MCP servers", "f-accent"), (772, 160, "Mac apps", "f-blue"),
            (528, 352, "ESP32 firmware", "f-ok"), (780, 330, "writing", "f-sun")]
    o.append(_globe(tl, 706, 245, 104, sats))
    o.append(text(706, 404, "46.72° N  92.10° W", "mono", 10.5, 400, "f-pebble", "middle", tracking=.06))
    desc = ("The ry-ops masthead. Writing and projects that put AI to work on real infrastructure. "
            "AI will change how infrastructure gets built and run; ry-ops is Ryan's open workshop for doing that work in public. "
            "A wireframe globe with an orbiting planet sends out four kinds of work: MCP servers, Mac apps, ESP32 firmware and writing. "
            "Below, a typed line cycles through: " + "; ".join(NOW) + ".")
    return Piece("hero", W, H, "ry-ops: writing and projects that put AI to work on real infrastructure", desc,
                 "".join(o), tl.css() + now_css + STILL_CSS, DOTS)


def hero_narrow() -> Piece:
    W, H = 420, 640
    tl = Timeline(14)
    o = [frame(W, H, dots=True)]
    o.append(mark(24, 20, 22))
    o.append(text(52, 37, "ry-ops", "sans", 19, 700, tracking=-0.02))
    o.append(arrow_ne(W - 33, 25, 9, "s-ink", 1.5))
    o.append(text(W - 40, 36, "ry-ops.dev", "mono", 12, 500, "f-ink", "end"))
    o.append(f'<path d="M0 58.5H{W}" class="s-rule"/>')
    o.append(label(24, 92, "No. 000 — an open workshop", size=10.5))
    heads = ["Writing and", "projects that put", "AI to work on real", "infrastructure."]
    for i, s in enumerate(heads):
        o.append(f'<g class="{tl.cue(.15 + i * .15, .6, "up", dy=12, stays=True)}">' + text(22, 136 + i * 40, s, "sans", 36, 650, tracking=-0.03) + "</g>")
    w1 = measure("Writing", "sans", 36, 650, -0.03)
    w2 = measure("projects", "sans", 36, 650, -0.03)
    o.append(f'<rect class="{tl.cue(.9, .5, "wipe", origin="left center", stays=True)} f-accent" x="22" y="143" width="{w1:.0f}" height="3"/>')
    o.append(f'<rect class="{tl.cue(1.1, .5, "wipe", origin="left center", stays=True)} f-ink" x="22" y="183" width="{w2:.0f}" height="3"/>')
    lede = wrap("AI will change how infrastructure gets built and run. ry-ops is my open workshop for doing that "
                "work in public: the wins, the failures, and the code.", "serif", 16.5, 372)
    o.append(f'<g class="{tl.cue(1.0, .7, "up", stays=True)}">' + "".join(text(24, 316 + i * 24, ln, "serif", 16.5, 400, "f-stone") for i, ln in enumerate(lede)) + "</g>")
    sats = [(28, 452, "MCP servers", "f-accent"), (300, 470, "apps", "f-blue"),
            (36, 580, "firmware", "f-ok"), (290, 590, "writing", "f-sun")]
    o.append(_globe(tl, 210, 520, 64, sats))
    return Piece("hero-narrow", W, H, "ry-ops: writing and projects that put AI to work on real infrastructure",
                 "The ry-ops masthead, phone layout: the headline, the lede and the globe.", "".join(o),
                 tl.css() + STILL_CSS + ".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}", DOTS)


# --- buttons -------------------------------------------------------------------------------

def button(name: str, words: str, icon: str = "", filled: bool = False) -> Piece:
    size, h = 15, 40
    tw = measure(words, "sans", size, 600)
    lead = 22 if icon in ("star", "fork") else 0
    tail = 17 if icon == "arrow" else 0
    W = 20 + lead + tw + tail + 20
    tc, sc = ("f-bg", "s-bg") if filled else ("f-ink", "s-ink")
    o = [f'<rect x=".75" y=".75" width="{W - 1.5:g}" height="{h - 1.5}" rx="{h / 2 - .75}" class="{"f-ink" if filled else "f-none"} s-ink" stroke-width="1.5"/>']
    if icon == "star":
        o.append(star(27, h / 2, 8, "f-accent"))
    elif icon == "fork":
        o.append(fork_icon(20, h / 2 - 8, 16, sc, 1.7))
    o.append(text(20 + lead, h / 2 + 5.3, words, "sans", size, 600, tc))
    if icon == "arrow":
        o.append(arrow_ne(20 + lead + tw + 8, h / 2 - 4.5, 9, sc, 1.6))
    return Piece(name, W, h, words, f"Button: {words}", "".join(o))


# --- section heads -------------------------------------------------------------------------

def section(num: str, title: str) -> Piece:
    W, H = 900, 78
    o = [text(0, 24, num, "mono", 13, 600, "f-accent", tracking=.1),
         f'<path d="M44 19.5H{W}" class="s-rule"/>',
         text(0, 64, title, "sans", 30, 650, tracking=-0.025)]
    return Piece(f"h-{num}", W, H, f"{num} {title}", f"Section {num}: {title}", "".join(o))


# --- 001 flagship ----------------------------------------------------------------------------

def _facts(x0: float, y0: float, w: float, facts: list[tuple[str, str]], tl: Timeline, cols: int | None = None,
           size: float = 34, row_h: float = 84) -> str:
    cols = cols or len(facts)
    cw = w / cols
    o = []
    for i, (num, what) in enumerate(facts):
        r, c = divmod(i, cols)
        x, y = x0 + c * cw, y0 + r * row_h
        if c == 0:
            o.append(f'<path d="M{x0:g} {y + .5:g}H{x0 + w:g}" class="s-rule"/>')
        if c:
            o.append(f'<path d="M{x + .5:g} {y + 14:g}V{y + row_h - 12:g}" class="s-rule"/>')
        px = x + (0 if c == 0 else 16)
        cls = tl.cue(.2 + i * .12, .5, "up", dy=8, stays=True)
        star_ic = ""
        if num.startswith("★"):
            num = num[1:].strip()
            star_ic = star(px + 10, y + 32, 10, "f-accent")
            px_num = px + 26
        else:
            px_num = px
        lines = wrap(what, "sans", 12.5, cw - 24)
        o.append(f'<g class="{cls}">{star_ic}' + text(px_num, y + 44, num, "sans", size, 650, "f-ink", tracking=-0.03)
                 + "".join(text(px, y + 64 + j * 15, ln, "sans", 12.5, 400, "f-stone") for j, ln in enumerate(lines)) + "</g>")
    return "".join(o)


def _bubble(x, y, w, lines, cls) -> str:
    h = 22 + 21 * len(lines)
    o = [f'<g class="{cls}"><rect x="{x}" y="{y - h / 2:g}" width="{w}" height="{h:g}" rx="16" class="f-panel s-rule" filter="url(#soft)"/>']
    for i, ln in enumerate(lines):
        o.append(text(x + 18, y - h / 2 + 28 + i * 21, ln, "sans", 14.5, 500 if i == 0 else 400, "f-ink" if i == 0 else "f-stone"))
    return "".join(o) + "</g>"


def _pill(x, y, words, cls, kind="f-ink2", size=11.5, fill="f-panel s-rule") -> str:
    w = measure(words, "mono", size, 500) + 18
    return (f'<g class="{cls}"><rect x="{x - w / 2:g}" y="{y - 11:g}" width="{w:g}" height="22" rx="11" class="{fill}"/>'
            + text(x, y + 4, words, "mono", size, 500, kind, "middle") + "</g>")


def flagship(stars: int, forks: int, version: str) -> Piece:
    W, H = 900, 610
    tl = Timeline(14)
    o = [frame(W, H, "f-panel")]
    o.append(label(40, 50, "The flagship · MCP server for Proxmox VE"))
    o.append(text(W - 40, 50, f"{version} · MIT licence", "mono", 11.5, 500, "f-stone", "end", tracking=.06))
    o.append(f'<g class="{tl.cue(0, .6, "up", dy=10, stays=True)}">' + text(38, 104, "proxmox-mcp-server", "sans", 44, 650, tracking=-0.03) + "</g>")
    a = "Let Claude manage Proxmox VE, "
    aw = measure(a, "serif", 23)
    o.append(f'<g class="{tl.cue(.3, .6, "up", dy=8, stays=True)}">' + text(40, 142, a, "serif", 23, 400, "f-ink2")
             + text(40 + aw, 142, "within limits you set.", "serif", 23, 500, "f-accent") + "</g>")
    facts = [("374", "Proxmox VE tools"), ("89", "Datacenter Manager tools"), ("160", "tools that only read"),
             ("1,800+", "unit tests run on every change"), (f"★{stars:,}", "stars on GitHub"), (f"{forks:,}", "forks, and counting")]
    o.append(_facts(40, 170, W - 80, facts, tl))
    # the story band
    bx, by, bw, bh = 24, 276, W - 48, 310
    o.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16" class="f-bg s-rule"/>'
             f'<clipPath id="band"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="16"/></clipPath>'
             f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="url(#dots)" clip-path="url(#band)"/>')
    o.append(label(48, by + 30, "You, to Claude", "f-stone", 10.5))
    o.append(label(632, by + 30, "Your Proxmox cluster", "f-stone", 10.5))
    lanes = [by + 108, by + 228]
    o.append(_bubble(46, lanes[0], 236, ["Clone template 9000 as", "web-02 and start it."], tl.cue(.4, .5, "up")))
    o.append(_bubble(46, lanes[1], 236, ["Stop VM 104.", "It's on pve3."], tl.cue(5.4, .5, "up")))
    # the server and its four checkpoints
    sx, sw = 330, 250
    o.append(f'<rect x="{sx}" y="{by + 46}" width="{sw}" height="{bh - 74}" rx="16" class="f-panel s-ink" stroke-width="1.2"/>')
    o.append(text(sx + sw / 2, by + 72, "proxmox-mcp-server", "mono", 12, 600, "f-ink", "middle"))
    o.append(f'<path d="M{sx + 14} {by + 84.5}H{sx + sw - 14}" class="s-rule"/>')
    slabs = [("tools", sx + 44), ("guards", sx + 98), ("dry run", sx + 152), ("API·TLS", sx + 206)]
    for nm, x in slabs:
        o.append(f'<rect x="{x - 4}" y="{by + 98}" width="8" height="{bh - 152}" rx="4" class="{"f-wash s-accent" if nm == "guards" else "f-clay s-clay2"}" stroke-width="1"/>')
        o.append(text(x, by + bh - 40, nm, "mono", 10, 500, "f-stone", "middle"))
    # lane 1: the call passes every checkpoint and web-02 comes up on pve2
    y = lanes[0]
    o.append(f'<path d="M282 {y}H{sx}M{sx + sw} {y}H632" class="s-clay2" stroke-width="2"/>')
    o.append(f'<path class="{tl.cue(1.1, .5, "draw")} f-none s-accent" stroke-width="2.4" pathLength="1" d="M282 {y}H{sx}"/>')
    o.append(f'<path class="{tl.cue(1.6, 1.4, "draw", ease="linear")} f-none s-accent" stroke-width="2.4" pathLength="1" d="M{sx} {y}H{sx + sw}"/>')
    o.append(f'<path class="{tl.cue(3.0, .4, "draw")} f-none s-accent" stroke-width="2.4" pathLength="1" d="M{sx + sw} {y}H632"/>')
    for i, (_, x) in enumerate(slabs):
        o.append(f'<circle class="{tl.cue(1.7 + i * .32, .25, "scale")} f-ok" cx="{x}" cy="{y}" r="5.5"/>')
    o.append(_pill(sx + sw / 2, y + 30, "clone_vm, start_vm", tl.cue(1.5, .4, "up", dy=4)))
    # lane 2: stop_vm on a protected guest is refused at the guards
    y2 = lanes[1]
    gx = slabs[1][1]
    o.append(f'<path d="M282 {y2}H{sx}" class="s-clay2" stroke-width="2"/>')
    o.append(f'<path class="{tl.cue(6.0, .5, "draw")} f-none s-accent" stroke-width="2.4" pathLength="1" d="M282 {y2}H{gx - 10}"/>')
    o.append(f'<g class="{tl.cue(6.6, .3, "scale")}"><circle cx="{gx}" cy="{y2}" r="11" class="f-accent"/>'
             f'<path d="M{gx - 4} {y2 - 4}l8 8m0-8l-8 8" class="s-bg" stroke-width="2.2" stroke-linecap="round"/></g>')
    o.append(_pill(sx + sw / 2, y2 - 26, "stop_vm refused: 104 is protected", tl.cue(6.9, .4, "up", dy=4), "f-accent2", 10.5, "f-wash"))
    # the nodes
    for n, (yy, guests) in enumerate([(lanes[0], ["100", "101", "122", None]), (lanes[1], ["103", "104", "105", "106"])]):
        top = yy - 44
        o.append(f'<rect x="632" y="{top}" width="220" height="88" rx="12" class="f-panel s-rule" filter="url(#soft)"/>')
        o.append(text(648, top + 22, f"pve{n + 2}", "mono", 12, 600, "f-ink"))
        o.append(f'<circle cx="836" cy="{top + 17}" r="3.5" class="f-ok led"/>')
        for i, g in enumerate(guests):
            gx2 = 648 + i * 50
            if g is None:
                c = tl.cue(3.4, .4, "scale")
                o.append(f'<g class="{c}"><rect x="{gx2}" y="{top + 36}" width="44" height="36" rx="7" class="f-okwash s-ok" stroke-width="1.4"/>'
                         + text(gx2 + 22, top + 52, "123", "mono", 10.5, 600, "f-ok", "middle")
                         + text(gx2 + 22, top + 65, "web-02", "mono", 8.5, 500, "f-ok", "middle") + "</g>")
            else:
                lock = g == "104"
                o.append(f'<rect x="{gx2}" y="{top + 36}" width="44" height="36" rx="7" class="{"f-wash s-accent" if lock else "f-clay s-rule"}" stroke-width="1"/>'
                         + text(gx2 + 22, top + 52 if lock else top + 58, g, "mono", 10.5, 600, "f-accent2" if lock else "f-ink2", "middle"))
                if lock:
                    o.append(f'<g class="s-accent2 f-none" stroke-width="1.3" style="stroke:var(--accent2)"><rect x="{gx2 + 17}" y="{top + 59}" width="10" height="8" rx="1.5"/>'
                             f'<path d="M{gx2 + 19} {top + 59}v-2.5a3 3 0 0 1 6 0v2.5"/></g>')
    o.append(f'<g class="{tl.cue(3.8, .4, "up", dy=4)}">' + check(780, lanes[0] + 52, 10, "s-ok", 2)
             + text(794, lanes[0] + 62, "running", "mono", 10.5, 500, "f-ok") + "</g>")
    desc = (f"proxmox-mcp-server, the flagship: let Claude manage Proxmox VE, within limits you set. {version}, MIT licence. "
            f"374 Proxmox VE tools, 89 Datacenter Manager tools, 160 tools that only read, more than 1,800 unit tests run on every change, "
            f"{stars:,} stars and {forks:,} forks on GitHub. Two requests play out: clone template 9000 as web-02 and start it, "
            "which passes the tools, guards, dry-run and API checkpoints and brings up VM 123 web-02 on pve2; and stop VM 104 on pve3, "
            "which is refused at the guards because 104 is protected.")
    css = tl.css() + ".led{animation:blink 1.6s steps(1) infinite}@keyframes blink{50%{opacity:.25}}"
    return Piece("flagship", W, H, "proxmox-mcp-server: let Claude manage Proxmox VE, within limits you set", desc, "".join(o), css, DOTS)


def flagship_narrow(stars: int, forks: int, version: str) -> Piece:
    W, H = 420, 520
    tl = Timeline(14)
    o = [frame(W, H, "f-panel")]
    o.append(label(24, 42, "The flagship", size=10.5))
    o.append(text(W - 24, 42, f"{version} · MIT", "mono", 10.5, 500, "f-stone", "end"))
    o.append(text(22, 88, "proxmox-mcp-server", "sans", 33, 650, tracking=-0.03))
    o.append(text(24, 120, "Let Claude manage Proxmox VE,", "serif", 19, 400, "f-ink2"))
    o.append(text(24, 144, "within limits you set.", "serif", 19, 500, "f-accent"))
    facts = [("374", "Proxmox VE tools"), ("89", "Datacenter Manager tools"), ("160", "tools that only read"),
             ("1,800+", "unit tests"), (f"★{stars:,}", "stars"), (f"{forks:,}", "forks")]
    o.append(_facts(24, 168, W - 48, facts, tl, cols=3, size=28, row_h=86))
    y = 380
    o.append(f'<rect x="16" y="{y}" width="{W - 32}" height="120" rx="14" class="f-bg s-rule"/>')
    o.append(check(34, y + 26, 13, "s-ok", 2.2) + text(58, y + 38, "clone_vm, start_vm: web-02 is running", "mono", 11.5, 500, "f-ok"))
    o.append(f'<circle cx="40" cy="{y + 84}" r="9" class="f-accent"/><path d="M36.5 {y + 80.5}l7 7m0-7l-7 7" class="s-bg" stroke-width="2" stroke-linecap="round"/>'
             + text(58, y + 80, "stop_vm refused at the guards:", "mono", 11.5, 500, "f-accent2")
             + text(58, y + 96, "VM 104 is protected", "mono", 11.5, 500, "f-accent2"))
    return Piece("flagship-narrow", W, H, "proxmox-mcp-server", "proxmox-mcp-server, phone layout: headline numbers and two outcomes.",
                 "".join(o), tl.css())


# --- 002 why ry-ops ----------------------------------------------------------------------------

def why(cols: int = 4) -> Piece:
    cw, gap, ch = 213, 16, 250
    rows = -(-4 // cols)
    W, H = cols * cw + (cols - 1) * gap - 1, rows * ch + (rows - 1) * gap
    tl = Timeline(12)
    o = []
    items = [
        ("Safe by default", "Read-only modes, dry runs and guard rails before any change, so nothing happens by surprise.", "shield"),
        ("Tested on real gear", "I run each server against my own Proxmox cluster, FortiGate and UniFi console.", "rack"),
        ("Free to use and fork", "The MCP servers are MIT licensed. Use them at home or at work, change them, fork them.", "fork"),
        ("Explained plainly", "Every project has its own site, with real examples and a quick start.", "page"),
    ]
    for i, (title, words, icon) in enumerate(items):
        x = (i % cols) * (cw + gap) + .5
        y0 = (i // cols) * (ch + gap)
        cls = tl.cue(.2 + i * .25, .6, "up", dy=10, stays=True)
        g = [f'<rect x="{x}" y="{y0 + .5}" width="{cw - 1}" height="{ch - 1}" rx="16" class="f-panel s-rule"/>']
        ix, iy = x + 22, y0 + 26
        g.append(f'<rect x="{ix}" y="{iy}" width="44" height="44" rx="12" class="f-wash"/>')
        if icon == "shield":
            g.append(f'<path d="M{ix + 22} {iy + 9}l12 4.5v8c0 7.5-5.2 12.5-12 15-6.8-2.5-12-7.5-12-15v-8z" class="f-none s-accent" stroke-width="1.8" stroke-linejoin="round"/>')
            g.append(f'<path class="{tl.cue(1.2, .5, "draw")} f-none s-accent" pathLength="1" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M{ix + 16.5} {iy + 23}l4 4 7.5-8"/>')
        elif icon == "rack":
            for k in range(3):
                g.append(f'<rect x="{ix + 11}" y="{iy + 10 + k * 9}" width="22" height="7" rx="2" class="f-none s-accent" stroke-width="1.6"/>')
                g.append(f'<circle cx="{ix + 29}" cy="{iy + 13.5 + k * 9}" r="1.5" class="f-accent led" style="animation-delay:{k * .4}s"/>')
        elif icon == "fork":
            g.append(fork_icon(ix + 11, iy + 11, 22, "s-accent", 1.8))
        else:
            g.append(f'<rect x="{ix + 13}" y="{iy + 9}" width="18" height="26" rx="2.5" class="f-none s-accent" stroke-width="1.7"/>')
            for k in range(3):
                g.append(f'<path class="{tl.cue(1.2 + k * .2, .35, "wipe", origin="left center")}" d="M{ix + 17} {iy + 17 + k * 6}h{10 - k * 2}" style="stroke:var(--accent)" stroke-width="1.7" stroke-linecap="round"/>')
        g.append(text(x + 22, y0 + 106, title, "sans", 18, 650, tracking=-0.015))
        for j, ln in enumerate(wrap(words, "sans", 13.5, cw - 44)):
            g.append(text(x + 22, y0 + 134 + j * 20, ln, "sans", 13.5, 400, "f-stone"))
        o.append(f'<g class="{cls}">' + "".join(g) + "</g>")
    desc = "Why people pick ry-ops tools. " + " ".join(f"{t}: {w}" for t, w, _ in items)
    css = tl.css() + ".led{animation:blink 1.6s steps(1) infinite}@keyframes blink{50%{opacity:.25}}"
    name = "why" if cols == 4 else "why-narrow"
    return Piece(name, W, H, "Why ry-ops", desc, "".join(o), css)


# --- 003 project covers ------------------------------------------------------------------------

@dataclass
class Site:
    key: str
    repo: str
    url: str
    kicker: str
    title: str
    line: str
    chip: str
    art: str


SITES = [
    Site("proxmox", "ry-ops/proxmox-mcp-server", "https://ry-ops.github.io/proxmox-mcp-server/", "MCP · Proxmox VE",
         "proxmox-mcp-server", "Let Claude manage Proxmox VE, within limits you set.", "463 tools", "rack"),
    Site("unifi", "ry-ops/unifi-mcp-server", "https://ry-ops.github.io/unifi-mcp-server/", "MCP · UniFi",
         "unifi-mcp-server", "Ask your UniFi network anything, through api.ui.com.", "98 tools", "wifi"),
    Site("fortigate", "ry-ops/fortigate-mcp-server", "https://ry-ops.github.io/fortigate-mcp-server/", "MCP · FortiGate",
         "fortigate-mcp-server", "Audit and run a FortiGate from Claude, with guard rails before every write.", "180 tools", "wall"),
    Site("k3s", "ry-ops/k3s-mcp-server", "https://ry-ops.github.io/k3s-mcp-server/", "MCP · Kubernetes",
         "k3s-mcp-server", "Run your K3s cluster from a conversation, within its RBAC.", "80 tools", "pods"),
    Site("afm", "ry-ops/afm-studio", "https://ry-ops.github.io/afm-studio/", "Mac app · on-device AI",
         "AFM Studio", "Apple's on-device model as a Mac app, a CLI, an MCP server and a local API.", "0 prompts leave your Mac", "laptop"),
    Site("cairn", "ry-ops/cairn", "https://ry-ops.github.io/cairn/", "Mac app · notebook",
         "Cairn", "A markdown notebook for the Mac, made like a pocket memo book.", "plain .md files you own", "book"),
    Site("m0n0", "ry-ops/m0n0", "https://ry-ops.github.io/m0n0/", "Theme · Kubuntu",
         "m0n0", "A strictly monochrome theme for Kubuntu and Ubuntu Server.", "ink, paper, five grays", "mono"),
    Site("liner", "m5stack-lab/Liner", "https://m5stack-lab.github.io/Liner/", "Firmware · e-paper",
         "Liner", "Now-playing liner notes for Volumio, on six-color e-paper.", "6 e-paper inks", "epaper"),
    Site("driveiq", "ry-ops/DriveIQ", "https://ry-ops.github.io/DriveIQ/", "App · car maintenance",
         "DriveIQ", "Know what your car needs next, from its own records and manuals.", "on your own Cloudflare", "gauge"),
    Site("rawk-on", "ry-ops/rawk-on", "https://ry-ops.github.io/rawk-on/", "Chrome extension · music",
         "Rawk On", "Hear it on The Current, keep it on TIDAL or Spotify in one click.", "11 stations", "radio"),
    Site("signet", "ry-ops/signet", "https://ry-ops.github.io/signet/", "Web tool · email security",
         "Signet", "Can someone send mail as you? Your domain's records, scored out of 100.", "7 kinds of record", "envelope"),
    Site("sigil", "ry-ops/sigil", "https://ry-ops.github.io/sigil/", "Web tool · QR codes",
         "sigil", "QR codes with your logo, from a page that forgets your link.", "0 links saved or sent", "qr"),
    Site("twinports", "ry-ops/twinports-dev-tracker", "https://ry-ops.github.io/twinports-dev-tracker/", "Map · city planning",
         "Twin Ports tracker", "What's being built in Duluth, Hermantown and Superior, from city agendas.", "checked every morning", "map"),
    Site("ux-glass", "ry-ops/ux-glass", "https://ry-ops.github.io/ux-glass/", "Linux app · iPhone",
         "ux-glass", "Your iPhone in a window on Linux. Click it, and the phone taps.", "AirPlay + Bluetooth LE", "mirror"),
    Site("getoutwi", "", "https://getoutwi.com/", "Guide · state parks",
         "Get Out & Wisconsin", "Every Wisconsin state park, forest and trail, by month and activity.", "124 places, one sticker", "park"),
    Site("aiana", "ry-ops/aiana", "https://ry-ops.github.io/aiana/", "MCP · Claude Code",
         "Aiana", "A memory for Claude Code, so each session builds on the last.", "9 tools", "memory"),
    Site("cloudflare", "ry-ops/cloudflare-mcp-server", "https://ry-ops.github.io/cloudflare-mcp-server/", "MCP · Cloudflare",
         "cloudflare-mcp-server", "The whole Cloudflare API from a conversation, with deletes off.", "73 tools", "cloud"),
    Site("eagle-scout", "ry-ops/eagle-scout", "https://ry-ops.github.io/eagle-scout/", "MCP · Docker Scout",
         "eagle-scout", "Ask Claude what's vulnerable inside your container images.", "14 tools", "layers"),
    Site("starlink", "ry-ops/starlink-enterprise-mcp-server", "https://ry-ops.github.io/starlink-enterprise-mcp-server/", "MCP · Starlink",
         "starlink-enterprise-mcp", "Your whole Starlink fleet, one question away. It only reads.", "12 tools", "dish"),
    Site("ddns", "ry-ops/unifi-cloudflare-ddns", "https://ry-ops.github.io/unifi-cloudflare-ddns/", "Worker · UniFi",
         "unifi-cloudflare-ddns", "Your home IP changes. Your domain keeps up.", "IPv4 + IPv6", "house"),
]


def _art(kind: str, tl: Timeline, x: float, y: float, w: float, h: float) -> str:
    """Flat, ry-ops.dev-style illustrations in a w x h box at (x, y)."""
    cx, cy = x + w / 2, y + h / 2
    o = []
    sh = 'filter="url(#soft)"'
    if kind == "rack":
        o.append(f'<g {sh}><rect x="{cx - 92}" y="{y + 26}" width="104" height="122" rx="10" class="f-ink"/></g>')
        for i in range(4):
            yy = y + 36 + i * 27
            o.append(f'<rect x="{cx - 84}" y="{yy}" width="88" height="20" rx="4" class="f-ink2"/>'
                     f'<rect x="{cx - 77}" y="{yy + 7}" width="30" height="6" rx="3" class="f-stone"/>')
            for j, c in enumerate(["f-ok", "f-accent", "f-ok"]):
                o.append(f'<circle cx="{cx - 30 + j * 9}" cy="{yy + 10}" r="2.6" class="{c} led" style="animation-delay:{(i * 3 + j) * .23:.2f}s"/>')
        c = tl.cue(.6, .5, "up", dy=8)
        o.append(f'<g class="{c}"><g {sh}><path d="M{cx + 8} {y + 40}h74a12 12 0 0 1 12 12v24a12 12 0 0 1-12 12h-48l-12 10v-10h-14a12 12 0 0 1-12-12v-24a12 12 0 0 1 12-12z" class="f-panel"/></g>'
                 f'<rect x="{cx + 20}" y="{y + 54}" width="56" height="6" rx="3" class="f-ink"/><rect x="{cx + 20}" y="{y + 68}" width="38" height="5" rx="2.5" class="f-pebble"/></g>')
        o.append(f'<g class="{tl.cue(1.4, .4, "scale")}"><circle cx="{cx + 70}" cy="{y + 126}" r="15" class="f-ok"/>'
                 + check(cx + 63, y + 119, 14, "s-panel", 2.6) + "</g>")
    elif kind == "wifi":
        o.append(f'<g {sh}><ellipse cx="{cx}" cy="{y + 132}" rx="56" ry="17" class="f-panel"/></g>')
        o.append(f'<ellipse cx="{cx}" cy="{y + 129}" rx="18" ry="5" class="f-blue pulse"/>')
        for i, r in enumerate((26, 46, 66)):
            o.append(f'<path class="wave" style="animation-delay:{i * .3}s" d="M{cx - r * .8:.1f} {y + 98 - r * .55:.1f}A{r} {r} 0 0 1 {cx + r * .8:.1f} {y + 98 - r * .55:.1f}" fill="none" stroke="var(--blue)" stroke-width="7" stroke-linecap="round"/>')
        o.append(f'<g class="{tl.cue(.8, .4, "up")}"><rect x="{cx + 40}" y="{y + 22}" width="66" height="22" rx="11" class="f-ink"/>'
                 + text(cx + 73, y + 37, "api.ui.com", "mono", 9.5, 500, "f-bg", "middle") + "</g>")
    elif kind == "wall":
        for r in range(4):
            off = 0 if r % 2 == 0 else 15
            for k in range(4):
                bx = cx - 64 + off + k * 30 - (15 if r % 2 else 0)
                if bx + 28 > cx + 60 or bx < cx - 64:
                    continue
                o.append(f'<rect x="{bx}" y="{y + 42 + r * 22}" width="27" height="19" rx="3" class="f-accent" opacity="{.75 + .08 * ((r + k) % 3):.2f}"/>')
        o.append(f'<g {sh} class="{tl.cue(.9, .45, "scale")}"><path d="M{cx + 52} {y + 54}l26 9v19c0 16-11 26-26 31-15-5-26-15-26-31v-19z" class="f-panel"/>'
                 + check(cx + 41, y + 74, 22, "s-ok", 3) + "</g>")
        for i in range(3):
            o.append(f'<circle cx="{x + 18}" cy="{y + 60 + i * 26}" r="5" class="f-blue" style="animation:bounce 2.4s {i * .5}s ease-in-out infinite"/>')
    elif kind == "pods":
        o.append(f'<g transform="translate({cx} {cy + 4})">'
                 f'<path class="spin" d="M0-58L50-29V29L0 58-50 29V-29Z" fill="none" stroke="var(--sun)" stroke-width="2" stroke-dasharray="8 6"/>'
                 f'<g {sh}><circle r="22" class="f-ink"/></g>' + text(0, 5, "k3s", "mono", 13, 700, "f-sun", "middle"))
        for i in range(6):
            a = math.radians(i * 60 - 90)
            o.append(f'<circle class="pod" style="animation-delay:{i * .5}s" cx="{40 * math.cos(a):.1f}" cy="{40 * math.sin(a):.1f}" r="8" fill="var(--sun)"/>')
        o.append("</g>")
    elif kind == "laptop":
        o.append(f'<g {sh}><rect x="{cx - 74}" y="{y + 30}" width="148" height="96" rx="9" class="f-ink"/></g>')
        o.append(f'<rect x="{cx - 66}" y="{y + 38}" width="132" height="80" rx="4" class="f-ink2"/>')
        o.append(f'<path d="M{cx - 92} {y + 128}h184l-10 12h-164z" class="f-clay2"/>')
        o.append(f'<rect x="{cx - 18}" y="{y + 60}" width="36" height="36" rx="7" class="f-blue"/>'
                 f'<path d="M{cx - 9} {y + 60}v-6M{cx} {y + 60}v-6M{cx + 9} {y + 60}v-6M{cx - 9} {y + 96}v6M{cx} {y + 96}v6M{cx + 9} {y + 96}v6" stroke="var(--blue)" stroke-width="2"/>')
        for i in range(5):
            o.append(f'<rect class="tok" style="animation-delay:{i * .25}s" x="{cx + 24 + i * 7}" y="{y + 76}" width="4" height="4" rx="1" fill="var(--sun)"/>')
            o.append(f'<rect class="tok" style="animation-delay:{i * .25 + .1}s" x="{cx - 56 + i * 7}" y="{y + 76}" width="4" height="4" rx="1" fill="var(--sun)"/>')
    elif kind == "book":
        o.append(f'<g {sh}><rect x="{cx - 50}" y="{y + 22}" width="100" height="134" rx="6" class="f-kraft"/></g>')
        o.append(f'<rect x="{cx - 50}" y="{y + 22}" width="10" height="134" rx="3" fill="#000" opacity=".12"/>')
        o.append(f'<rect x="{cx - 30}" y="{y + 132}" width="60" height="6" rx="3" class="f-ink" opacity=".7"/>')
        stones = [(0, 116, 30, 11, "f-ink2"), (2, 96, 24, 10, "f-stone"), (-2, 79, 18, 8, "f-ink2"), (1, 65, 12, 6, "f-accent")]
        for i, (dx, yy, rx, ry, c) in enumerate(stones):
            o.append(f'<g class="{tl.cue(.5 + i * .3, .4, "up", dy=-14)}"><ellipse cx="{cx + dx}" cy="{y + yy}" rx="{rx}" ry="{ry}" class="{c}"/></g>')
    elif kind == "mono":
        o.append(f'<g {sh}><rect x="{cx - 86}" y="{y + 22}" width="172" height="112" rx="8" class="f-panel"/></g>')
        o.append(f'<path d="M{cx - 86} {y + 42}h172" class="s-rule"/><circle cx="{cx - 74}" cy="{y + 32}" r="3.5" class="f-ink"/><circle cx="{cx - 62}" cy="{y + 32}" r="3.5" class="f-pebble"/>')
        o.append(f'<rect x="{cx - 76}" y="{y + 52}" width="70" height="70" rx="4" class="f-ink"/>')
        o.append(text(cx - 68, y + 72, "$ m0n0", "mono", 10, 500, "f-bg"))
        o.append(f'<rect class="blink f-bg" x="{cx - 68}" y="{y + 80}" width="6" height="11"/>')
        grays = ["#161514", "#3d3c39", "#6f6d66", "#97948b", "#d8d4c9", "#f2f0e9"]
        for i, g in enumerate(grays):
            o.append(f'<g class="{tl.cue(.5 + i * .18, .3, "up", dy=6)}"><rect x="{cx + 4}" y="{y + 52 + i * 11.5}" width="70" height="10" rx="2" fill="{g}" stroke="var(--rule)" stroke-width=".6"/></g>')
    elif kind == "epaper":
        o.append(f'<g {sh}><rect x="{cx - 80}" y="{y + 18}" width="160" height="128" rx="10" class="f-panel"/></g>')
        o.append(f'<rect x="{cx - 70}" y="{y + 28}" width="140" height="108" rx="3" fill="#ece8dc" stroke="var(--rule)"/>')
        inks = ["#161514", "#d9442a", "#e9a93a", "#3f6b4a", "#2b5fa8", "#faf9f5"]
        o.append(f'<g class="cover"><rect x="{cx - 62}" y="{y + 36}" width="60" height="60" rx="2" fill="#2b5fa8"/>'
                 f'<circle cx="{cx - 32}" cy="{y + 66}" r="20" fill="#e9a93a"/><circle cx="{cx - 32}" cy="{y + 66}" r="5" fill="#161514"/></g>')
        o.append(f'<rect x="{cx + 6}" y="{y + 40}" width="52" height="7" rx="2" fill="#161514"/>'
                 f'<rect x="{cx + 6}" y="{y + 54}" width="40" height="5" rx="2" fill="#6f6d66"/>'
                 f'<rect x="{cx + 6}" y="{y + 66}" width="46" height="5" rx="2" fill="#6f6d66"/>')
        for i, c in enumerate(inks):
            o.append(f'<rect x="{cx - 62 + i * 21}" y="{y + 110}" width="17" height="17" rx="2" fill="{c}" stroke="#d8d4c9" stroke-width=".6"/>')
        o.append(f'<rect class="flash" x="{cx - 70}" y="{y + 28}" width="140" height="108" rx="3" fill="#161514" opacity="0"/>')
    elif kind == "gauge":
        gy = y + 112
        o.append(f'<g {sh}><circle cx="{cx}" cy="{gy - 14}" r="70" class="f-ink"/></g>')
        for i in range(9):
            a = math.radians(-210 + i * 30)
            c = "s-accent" if i > 6 else "s-panel"
            o.append(f'<path d="M{cx + 52 * math.cos(a):.1f} {gy - 14 + 52 * math.sin(a):.1f}L{cx + 61 * math.cos(a):.1f} {gy - 14 + 61 * math.sin(a):.1f}" class="{c}" style="stroke-width:3" stroke-linecap="round"/>')
        o.append(f'<g transform="translate({cx} {gy - 14})"><g class="needle"><path d="M0 0L-36-21" stroke="var(--accent)" stroke-width="4" stroke-linecap="round"/></g><circle r="7" class="f-accent"/></g>')
        o.append(f'<rect x="{cx - 28}" y="{gy + 14}" width="56" height="18" rx="4" class="f-stone"/>' + text(cx, gy + 27, "38,450", "mono", 11, 600, "f-bg", "middle"))
        for i, c in enumerate(("f-accent", "f-sun", "f-ok")):
            o.append(f'<circle cx="{cx + 100}" cy="{y + 62 + i * 26}" r="7" class="{c} led" style="animation-delay:{i * .5}s"/>')
    elif kind == "radio":
        o.append(f'<path d="M{cx + 48} {y + 50}L{cx + 78} {y + 16}" class="s-ink" style="stroke-width:3" stroke-linecap="round"/>')
        o.append(f'<g {sh}><rect x="{cx - 88}" y="{y + 48}" width="176" height="94" rx="12" class="f-accent"/></g>')
        o.append(f'<circle cx="{cx - 44}" cy="{y + 95}" r="32" class="f-ink"/>')
        for r in (22, 12):
            o.append(f'<circle class="wave" cx="{cx - 44}" cy="{y + 95}" r="{r}" fill="none" stroke="var(--sun)" stroke-width="3" style="animation-delay:{(22 - r) * .03:.1f}s"/>')
        o.append(f'<rect x="{cx + 2}" y="{y + 64}" width="74" height="24" rx="4" fill="#f2f0e9"/>'
                 f'<path d="M{cx + 10} {y + 80}h58" stroke="#97948b" stroke-width="2" stroke-dasharray="1.5 6"/><rect class="slide" x="{cx + 14}" y="{y + 67}" width="3" height="18" fill="#d9442a"/>')
        o.append(f'<g class="{tl.cue(1.0, .4, "scale")}"><rect x="{cx + 2}" y="{y + 102}" width="74" height="24" rx="12" fill="#161514"/>'
                 + check(cx + 11, y + 108, 11, "", 2.4).replace('class=""', 'style="stroke:#f2f0e9"') + text(cx + 47, y + 118, "Added", "mono", 10.5, 600, "", "middle", extra='style="fill:#f2f0e9"') + "</g>")
    elif kind == "envelope":
        o.append(f'<g {sh}><rect x="{cx - 84}" y="{y + 34}" width="136" height="92" rx="8" class="f-panel"/></g>')
        o.append(f'<path d="M{cx - 80} {y + 40}L{cx - 16} {y + 88}L{cx + 48} {y + 40}" fill="none" class="s-stone" style="stroke:var(--stone);stroke-width:2.5" stroke-linejoin="round"/>')
        o.append(f'<g class="{tl.cue(.6, .4, "scale")}"><circle cx="{cx - 16}" cy="{y + 88}" r="16" class="f-accent"/>' + star(cx - 16, y + 88, 8, "f-panel") + "</g>")
        for i, w in enumerate(("SPF", "DKIM", "DMARC")):
            yy = y + 50 + i * 32
            o.append(f'<g class="{tl.cue(1.1 + i * .35, .35, "up", dy=8)}"><g {sh}><rect x="{cx + 32}" y="{yy}" width="78" height="24" rx="12" class="f-ok"/></g>'
                     + check(cx + 42, yy + 7, 10, "s-panel", 2.4) + text(cx + 59, yy + 16, w, "mono", 10.5, 600, "f-panel") + "</g>")
    elif kind == "qr":
        # a drawing of a code, not one that scans: finder squares, a logo gap, and a fixed scatter of dots
        m, n = 6, 21
        x0, yq = cx - n * m / 2, y + 88 - n * m / 2
        o.append(f'<g {sh}><rect x="{x0 - 10}" y="{yq - 10}" width="{n * m + 20}" height="{n * m + 20}" rx="10" fill="#faf9f5"/></g>')
        for fx, fy in ((0, 0), (14, 0), (0, 14)):
            o.append(f'<rect x="{x0 + fx * m + 3}" y="{yq + fy * m + 3}" width="36" height="36" rx="9" fill="none" stroke="#161514" stroke-width="6"/>'
                     f'<rect x="{x0 + fx * m + 12}" y="{yq + fy * m + 12}" width="18" height="18" rx="5" fill="#d9442a"/>')
        dots = ""
        for r in range(n):
            for c in range(n):
                finder = (r < 8 and (c < 8 or c > 12)) or (r > 12 and c < 8)
                if finder or (7 <= r <= 13 and 7 <= c <= 13) or (r * 7 + c * 11 + r * c * 3) % 5 > 1:
                    continue
                dots += f'<circle cx="{x0 + c * m + 3}" cy="{yq + r * m + 3}" r="2.7"/>'
        o.append(f'<g fill="#161514">{dots}</g>')
        o.append(f'<g class="{tl.cue(.6, .4, "scale")}"><circle cx="{cx}" cy="{y + 88}" r="17" fill="#2b5fa8"/>' + star(cx, y + 88, 9, "").replace('class=""', 'fill="#faf9f5"') + "</g>")
    elif kind == "map":
        o.append(f'<g {sh}><rect x="{cx - 94}" y="{y + 22}" width="188" height="130" rx="8" class="f-panel"/></g>')
        o.append(f'<path d="M{cx + 94} {y + 40}C{cx + 40} {y + 62} {cx + 34} {y + 84} {cx - 10} {y + 100}S{cx - 60} {y + 128} {cx - 74} {y + 152}H{cx + 86}a8 8 0 0 0 8-8z" class="f-blue" opacity=".8"/>')
        o.append(f'<path d="M{cx + 94} {y + 112}C{cx + 60} {y + 110} {cx + 40} {y + 122} {cx + 16} {y + 152}H{cx + 86}a8 8 0 0 0 8-8z" class="f-panel"/>')
        o.append(f'<path d="M{cx - 94} {y + 58}L{cx - 20} {y + 22}M{cx - 94} {y + 96}L{cx + 50} {y + 22}M{cx - 70} {y + 22}L{cx - 34} {y + 104}M{cx - 14} {y + 22}L{cx + 8} {y + 86}" style="stroke:var(--clay2);stroke-width:3" fill="none"/>')
        for i, (dx, dy, c) in enumerate(((-56, 78, "f-accent"), (14, 62, "f-sun"), (62, 138, "f-accent"))):
            px, py = cx + dx, y + dy
            o.append(f'<g class="{tl.cue(.5 + i * .35, .4, "up", dy=-14)}"><path d="M{px} {py}c-5-9-12-14-12-23a12 12 0 0 1 24 0c0 9-7 14-12 23z" class="{c}"/><circle cx="{px}" cy="{py - 23}" r="4.5" class="f-panel"/></g>')
    elif kind == "mirror":
        o.append(f'<g {sh}><rect x="{cx - 108}" y="{y + 34}" width="56" height="108" rx="11" class="f-ink"/></g>'
                 f'<rect x="{cx - 103}" y="{y + 39}" width="46" height="98" rx="7" class="f-panel"/>')
        o.append(f'<g {sh}><rect x="{cx - 14}" y="{y + 26}" width="124" height="96" rx="7" class="f-ink"/></g>'
                 f'<rect x="{cx - 8}" y="{y + 32}" width="112" height="84" rx="3" class="f-clay"/>'
                 f'<path d="M{cx + 38} {y + 122}h20l4 18h-28z" class="f-clay2"/><rect x="{cx + 20}" y="{y + 138}" width="56" height="6" rx="3" class="f-ink"/>')
        o.append(f'<rect x="{cx + 28}" y="{y + 36}" width="40" height="76" rx="6" class="f-panel"/>')
        for ox, oy, sz, gap in ((cx - 98, y + 50, 9, 13.5), (cx + 32, y + 44, 8, 12)):
            for i, c in enumerate(("f-blue", "f-ok", "f-sun", "f-clay2", "f-accent", "f-clay2")):
                o.append(f'<rect x="{ox + i % 3 * gap}" y="{oy + i // 3 * gap}" width="{sz}" height="{sz}" rx="2.4" class="{c}"/>')
        for i in range(3):
            o.append(f'<circle class="tok" style="animation-delay:{i * .25}s" cx="{cx - 42 + i * 10}" cy="{y + 72}" r="2.6" fill="var(--blue)"/>'
                     f'<circle class="tok" style="animation-delay:{(2 - i) * .25}s" cx="{cx - 42 + i * 10}" cy="{y + 92}" r="2.6" fill="var(--accent)"/>')
        o.append(f'<circle class="pulse" cx="{cx - 80}" cy="{y + 68}" r="11" fill="none" stroke="var(--accent)" stroke-width="2.5"/>')
        o.append(f'<path d="M{cx + 48} {y + 60}l0 17 4.5-4 3.5 7 3.5-1.8-3.5-6.7 6-.6z" class="f-ink" style="stroke:var(--panel);stroke-width:1.2"/>')
    elif kind == "park":
        o.append(f'<circle cx="{cx + 62}" cy="{y + 50}" r="20" class="f-sun pulse"/>')
        o.append(f'<path d="M{x} {y + 104}Q{cx - 70} {y + 66} {cx - 4} {y + 96}T{x + w} {y + 88}V{y + h}H{x}z" class="f-clay2"/>')
        for tx, ty, k in ((cx - 98, y + 118, 1.0), (cx - 66, y + 124, 1.3), (cx + 84, y + 114, 1.1)):
            o.append(f'<g transform="translate({tx} {ty}) scale({k})"><rect x="-3" y="-4" width="6" height="12" class="f-ink"/>'
                     '<path d="M0-52l15 24h-7l12 24h-40l12-24h-7z" class="f-ok"/></g>')
        o.append(f'<path d="M{x} {y + 130}Q{cx} {y + 108} {x + w} {y + 132}V{y + h}H{x}z" class="f-ok"/>')
        o.append(f'<path d="M{cx - 6} {y + h}C{cx - 30} {y + 150} {cx + 40} {y + 142} {cx + 16} {y + 122}" fill="none" style="stroke:var(--kraft);stroke-width:7;stroke-linecap:round"/>')
        o.append(f'<g class="{tl.cue(.6, .4, "up", dy=-14)}"><path d="M{cx + 16} {y + 120}c-7-12-17-19-17-32a17 17 0 0 1 34 0c0 13-10 20-17 32z" class="f-accent"/><circle cx="{cx + 16}" cy="{y + 87}" r="6" class="f-panel"/></g>')
    elif kind == "memory":
        o.append(f'<g {sh}><rect x="{cx - 112}" y="{y + 24}" width="96" height="62" rx="8" class="f-ink"/></g>'
                 f'<g {sh}><rect x="{cx + 16}" y="{y + 24}" width="96" height="62" rx="8" class="f-ink"/></g>')
        o.append(text(cx - 102, y + 44, "monday", "mono", 10, 500, "f-stone") + text(cx - 102, y + 66, "uv, not pip", "mono", 11, 600, "f-bg"))
        o.append(text(cx + 26, y + 44, "friday", "mono", 10, 500, "f-stone")
                 + f'<g class="{tl.cue(1.8, .4, "fade")}">' + text(cx + 26, y + 66, "$ uv add", "mono", 11, 600, "f-bg") + "</g>")
        o.append(f'<path d="M{cx - 64} {y + 88}v18q0 12 12 12h12M{cx + 40} {y + 118}h12q12 0 12-12v-18" fill="none" class="s-accent" style="stroke-width:2.5" stroke-dasharray="2 6" stroke-linecap="round"/>')
        o.append(f'<g class="{tl.cue(.8, .4, "scale")}"><g {sh}><rect x="{cx - 38}" y="{y + 96}" width="76" height="52" rx="8" class="f-kraft"/></g>'
                 f'<path d="M{cx - 26} {y + 112}h52M{cx - 26} {y + 122}h40M{cx - 26} {y + 132}h46" style="stroke:var(--ink);stroke-width:2.5;opacity:.65" stroke-linecap="round"/></g>')
    elif kind == "cloud":
        o.append(f'<g {sh}><path d="M{cx - 62} {y + 98}a26 26 0 0 1 4-51a40 40 0 0 1 75-9a30 30 0 0 1 45 26a17 17 0 0 1 2 34z" class="f-accent"/></g>')
        for i, wd in enumerate(("DNS", "R2", "D1", "KV")):
            o.append(f'<g class="{tl.cue(.6 + i * .25, .35, "up", dy=8)}"><g {sh}><rect x="{cx - 98 + i * 50}" y="{y + 116}" width="44" height="28" rx="7" class="f-panel"/></g>'
                     + text(cx - 76 + i * 50, y + 134, wd, "mono", 11, 600, "f-ink", "middle") + "</g>")
        for i in range(3):
            o.append(f'<circle class="tok" style="animation-delay:{i * .25}s" cx="{cx - 14 + i * 16}" cy="{y + 74}" r="4.5" fill="#f2f0e9"/>')
    elif kind == "layers":
        for i, c in enumerate(("f-ink", "f-clay2", "f-stone", "f-accent")):
            yy = y + 28 + i * 31
            o.append(f'<g {sh}><rect x="{cx - 80}" y="{yy}" width="136" height="25" rx="6" class="{c}"/></g>')
        for i in range(3):
            o.append(f'<g class="{tl.cue(.6 + i * .3, .35, "scale")}"><circle cx="{cx + 82}" cy="{y + 40.5 + i * 31}" r="10" class="f-ok"/>' + check(cx + 77, y + 36 + i * 31, 10, "s-panel", 2.4) + "</g>")
        o.append(f'<g class="{tl.cue(1.6, .4, "scale")}"><circle cx="{cx + 82}" cy="{y + 133.5}" r="10" class="f-accent"/><path d="M{cx + 82} {y + 128}v6M{cx + 82} {y + 138.2}v.1" style="stroke:var(--panel);stroke-width:2.6" stroke-linecap="round"/></g>')
        o.append(f'<path class="pulse" d="M{cx - 94} {y + 118}h164" style="stroke:var(--accent);stroke-width:2.5" stroke-linecap="round"/>')
    elif kind == "dish":
        o.append(f'<path d="M{x} {y + 66}Q{cx} {y + 4} {x + w} {y + 66}" fill="none" class="s-rule" style="stroke-width:1.5"/>')
        for i, (sx, sy) in enumerate(((cx - 80, y + 46), (cx, y + 35), (cx + 80, y + 46))):
            o.append(f'<path class="pulse" style="animation-delay:{i * .5}s;stroke:var(--{"accent" if i == 1 else "stone"});stroke-width:2" d="M{sx} {sy + 12}L{cx + (i - 1) * 74} {y + 102}" stroke-dasharray="2 6" stroke-linecap="round"/>')
            o.append(f'<rect x="{sx - 7}" y="{sy - 6}" width="14" height="12" rx="2" class="f-ink"/><rect x="{sx - 30}" y="{sy - 4}" width="20" height="8" rx="1.5" class="f-blue"/><rect x="{sx + 10}" y="{sy - 4}" width="20" height="8" rx="1.5" class="f-blue"/>')
        o.append(f'<path d="M{x} {y + 146}Q{cx} {y + 124} {x + w} {y + 146}V{y + h}H{x}z" class="f-clay2"/>')
        for i in range(3):
            dx, dy = cx + (i - 1) * 74, y + (112 if i != 1 else 108)
            o.append(f'<path d="M{dx} {dy}v28M{dx - 13} {dy + 28}h26" class="s-ink" style="stroke-width:3" stroke-linecap="round"/>'
                     f'<ellipse cx="{dx}" cy="{dy}" rx="26" ry="9" transform="rotate(-14 {dx} {dy})" class="{"f-accent" if i == 1 else "f-ok"}"/>')
    elif kind == "house":
        o.append(f'<g {sh}><path d="M{cx - 112} {y + 84}l50-42 50 42v58h-100z" class="f-ink"/></g>')
        o.append(f'<rect x="{cx - 94}" y="{y + 104}" width="64" height="20" rx="5" class="f-stone"/>')
        for i, c in enumerate(("f-ok", "f-ok", "f-sun")):
            o.append(f'<circle cx="{cx - 84 + i * 10}" cy="{y + 114}" r="3" class="{c} led" style="animation-delay:{i * .4}s"/>')
        for i in range(4):
            o.append(f'<circle class="tok" style="animation-delay:{i * .2}s" cx="{cx - 2 + i * 10}" cy="{y + 96}" r="2.8" fill="var(--accent)"/>')
        o.append(f'<g {sh}><rect x="{cx + 40}" y="{y + 42}" width="74" height="100" rx="9" class="f-panel"/></g>')
        o.append(text(cx + 50, y + 62, "A home", "mono", 11, 600))
        o.append(text(cx + 50, y + 82, "…100.7", "mono", 11, 500, "f-stone") + f'<path d="M{cx + 49} {y + 78}h42" class="s-stone" style="stroke:var(--stone);stroke-width:1.5"/>')
        o.append(f'<g class="{tl.cue(1.2, .4, "up", dy=8)}"><rect x="{cx + 47}" y="{y + 94}" width="60" height="22" rx="6" class="f-accent"/>' + text(cx + 77, y + 109, "…113.42", "mono", 11, 600, "f-panel", "middle") + "</g>")
        o.append(f'<g class="{tl.cue(1.7, .4, "scale")}">' + check(cx + 52, y + 124, 10, "s-ok", 2.4) + text(cx + 68, y + 133, "live", "mono", 10, 500, "f-stone") + "</g>")
    return "".join(o)


ART_CSS = (".led{animation:blink 1.6s steps(1) infinite}.blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:.2}}"
           ".wave{opacity:.25;animation:wave 2.4s ease-in-out infinite}@keyframes wave{0%,100%{opacity:.25}40%{opacity:1}}"
           ".pulse{animation:wave 2.4s ease-in-out infinite}"
           "@keyframes bounce{0%{transform:none}45%{transform:translateX(46px)}55%{transform:translateX(46px)}100%{transform:none}}"
           ".spin{transform-box:fill-box;transform-origin:center;animation:spin 18s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"
           ".pod{animation:pod 3s ease-in-out infinite}@keyframes pod{0%,100%{opacity:.4}50%{opacity:1}}"
           ".tok{opacity:.2;animation:tok 1.25s linear infinite}@keyframes tok{0%,100%{opacity:.2}30%{opacity:1}}"
           ".flash{animation:flash 9s steps(1) infinite}@keyframes flash{0%,88%{opacity:0}89%{opacity:1}91%{opacity:0}92%{opacity:.85}94%,100%{opacity:0}}"
           ".needle{animation:needle 6s ease-in-out infinite}@keyframes needle{0%,100%{transform:none}50%{transform:rotate(75deg)}}"
           ".slide{animation:slide 7s ease-in-out infinite}@keyframes slide{0%,100%{transform:none}50%{transform:translateX(44px)}}")


def cover(site: Site, n: int, stars: int | None) -> Piece:
    W, H = 300, 410
    tl = Timeline(12)
    o = [frame(W, H, "f-panel", 18)]
    o.append(text(20, 34, f"No. {n:03d}", "mono", 11, 600, "f-accent", tracking=.1))
    o.append(text(W - 20, 34, site.kicker.upper(), "mono", 9.5, 500, "f-stone", "end", tracking=.08))
    ax, ay, aw, ah = 12, 48, W - 24, 176
    o.append(f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="12" class="f-bg"/>')
    o.append(f'<clipPath id="art"><rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="12"/></clipPath>')
    o.append(f'<g clip-path="url(#art)">{_art(site.art, tl, ax, ay, aw, ah)}</g>')
    size = 26 if measure(site.title, "sans", 26, 650, -0.02) <= W - 40 else 22
    o.append(text(20, 262, site.title, "sans", size, 650, tracking=-0.02))
    for i, ln in enumerate(wrap(site.line, "serif", 15, W - 40)[:3]):
        o.append(text(20, 290 + i * 20, ln, "serif", 15, 400, "f-stone"))
    o.append(f'<path d="M20 {H - 50.5}H{W - 20}" class="s-rule"/>')
    if stars is None:  # too new for the last count
        o.append(text(20, H - 22.5, site.chip, "mono", 10.5, 500, "f-stone"))
    else:
        o.append(star(28, H - 27, 7.5, "f-accent"))
        o.append(text(42, H - 22.5, f"{stars:,}", "sans", 14, 650, "f-ink tn"))
        sw = measure(f"{stars:,}", "sans", 14, 650)
        o.append(text(42 + sw + 12, H - 22.5, site.chip, "mono", 10.5, 500, "f-stone"))
    o.append(text(W - 34, H - 22.5, "site", "mono", 11, 600, "f-ink", "end"))
    o.append(arrow_ne(W - 29, H - 31, 8, "s-ink", 1.5))
    count = f" {stars:,} stars." if stars is not None else ""
    desc = f"No. {n:03d}, {site.title} ({site.kicker}): {site.line} {site.chip}.{count} Opens its site, {site.url}"
    return Piece(f"site-{site.key}", W, H, f"{site.title}: {site.line}", desc, "".join(o), tl.css() + ART_CSS)


# --- 004 the MCP fleet --------------------------------------------------------------------------

FLEET = [  # label, tools (as each project's own site counts them; blank when it doesn't say), what it reaches
    ("proxmox", "463", "Proxmox VE and Datacenter Manager · dry runs"),
    ("fortigate", "180", "FortiGate firewalls · audits, policies, NAT, VPN, logs"),
    ("unifi", "98", "UniFi Network, through api.ui.com"),
    ("k3s", "80", "K3s clusters, scoped by your kubeconfig's RBAC"),
    ("afm-studio", "15", "Apple's on-device model, from Claude"),
    ("cairn", "7", "Cairn notebooks: plain markdown on your Mac"),
    ("starlink", "12", "Starlink Enterprise · terminal fleet"),
    ("cloudflare", "73", "Cloudflare · DNS, Workers, zones"),
    ("eagle-scout", "14", "Docker Scout · CVE and SBOM scanning"),
    ("aiana", "9", "Claude Code · conversation memory"),
    ("secops", "", "Wazuh, Sandfly, Checkmk alerts · reviewable Ansible fixes"),
]


def fleet() -> Piece:
    W = 900
    y0, dy = 92, 26
    H = y0 + dy * (len(FLEET) + 2) + 30
    tl = Timeline(16, hold_until=.9)
    green, dim, ink = "#8cc29a", "var(--codedim)", "var(--codeink)"
    o = [f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="18" class="f-code s-rule"/>',
         f'<path d="M1 46.5H{W - 1}" stroke="#2e2c29"/>',
         f'<circle cx="26" cy="23" r="6" class="f-accent"/><circle cx="46" cy="23" r="6" class="f-sun"/><circle cx="66" cy="23" r="6" fill="{green}"/>',
         text(W / 2, 28, "ry-ops@homelab · claude mcp list", "mono", 12, 500, "f-codedim", "middle")]
    st = 'style="fill:{}"'
    o.append(f'<g class="{tl.cue(.2, .1, "fade")}">' + text(32, y0, "$", "mono", 14, 600, "", extra=st.format(green))
             + text(50, y0, "claude mcp list", "mono", 14, 500, "", extra=st.format(ink)) + "</g>")
    o.append(f'<g class="{tl.cue(1.0, .1, "fade")}">' + text(32, y0 + dy, "Checking MCP server health…", "mono", 14, 400, "", extra=st.format(dim)) + "</g>")
    t = 1.8
    for i, (name, tools, what) in enumerate(FLEET):
        y = y0 + dy * (i + 2) + 4
        g = [text(32, y, name, "mono", 14, 600, "", extra=st.format(ink)),
             check(178, y - 11, 11, "", 2).replace('class=""', f'style="stroke:{green}"'),
             text(196, y, "connected", "mono", 14, 400, "", extra=st.format(green))]
        if tools:
            g.append(text(346, y, tools, "mono", 14, 600, "", "end", extra='style="fill:var(--accent)"'))
            g.append(text(352, y, "tools", "mono", 12, 400, "", extra=st.format(dim)))
        g.append(text(412, y, what, "mono", 12.5, 400, "", extra=st.format(dim)))
        o.append(f'<g class="{tl.cue(t, .15, "fade")}">' + "".join(g) + "</g>")
        t += .28
    y = y0 + dy * (len(FLEET) + 2) + 10
    o.append(f'<g class="{tl.cue(t + .4, .2, "fade")}">' + text(32, y, f"{len(FLEET)} servers · all connected", "mono", 14, 500, "", extra='style="fill:var(--accent)"') + "</g>")
    desc = ("A terminal running claude mcp list: " + "; ".join(f"{n} connected{f', {t} tools' if t else ''}: {w}" for n, t, w in FLEET)
            + f". {len(FLEET)} servers, all connected.")
    return Piece("fleet", W, H, "claude mcp list", desc, "".join(o), tl.css())


# --- 005 at a glance ---------------------------------------------------------------------------

LANG_GROUPS = [("Python", {"Python"}, "f-ink"), ("C / C++", {"C", "C++"}, "f-accent"), ("TypeScript", {"TypeScript"}, "f-blue"),
               ("HTML / Astro", {"HTML", "Astro"}, "f-ok"), ("Swift", {"Swift"}, "f-sun"), ("JavaScript", {"JavaScript"}, "f-kraft"),
               ("Shell", {"Shell"}, "f-stone")]


def glance(n_repos: int, stars: int, n_mcp: int, n_sites: int, since: int, year: int, langs: dict[str, int]) -> Piece:
    W, H = 900, 226
    tl = Timeline(10)
    o = [frame(W, H, "f-panel", 18)]
    facts = [(f"{n_repos}", "public repos"), (f"★{stars:,}", "stars earned"), (f"{n_mcp}", "MCP servers"),
             (f"{n_sites}", "projects with their own site"), (f"{year - since}", f"years shipping, since {since}")]
    o.append(_facts(32, 24, W - 64, facts, tl, size=36, row_h=96).replace('<path d="M32 24.5H868" class="s-rule"/>', ""))
    total = sum(langs.values()) or 1
    segs, used = [], 0
    for nm, group, cls in LANG_GROUPS:
        n = sum(langs.get(l, 0) for l in group)
        if n:
            segs.append((nm, n, cls))
            used += n
    if total - used:
        segs.append(("Other", total - used, "f-pebble"))
    bx, bw, by = 32, W - 64, 162
    o.append(text(bx, by - 12, "LANGUAGES, BY PUBLIC REPO", "mono", 10.5, 500, "f-stone", tracking=.1))
    o.append(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="12" rx="6"/></clipPath><g clip-path="url(#bar)">')
    x = bx
    for nm, n, cls in segs:
        w = bw * n / total
        o.append(f'<rect class="{cls}" x="{x:.1f}" y="{by}" width="{max(w - 2, 1):.1f}" height="12"/>')
        x += w
    o.append("</g>")
    lx = bx
    for nm, n, cls in segs:
        pct = f"{round(100 * n / total)}%"
        o.append(f'<rect x="{lx}" y="{by + 28}" width="10" height="10" rx="2" class="{cls}"/>'
                 + text(lx + 16, by + 37.5, nm, "sans", 13, 500, "f-ink2") + text(lx + 20 + measure(nm, "sans", 13, 500), by + 37.5, pct, "sans", 13, 400, "f-stone"))
        lx += 20 + measure(nm, "sans", 13, 500) + measure(pct, "sans", 13, 400) + 14
    desc = (f"At a glance: {n_repos} public repos, {stars} stars earned, {n_mcp} MCP servers, {n_sites} projects with their own site, "
            f"shipping since {since}. Languages by public repo: " + ", ".join(f"{nm} {round(100 * n / total)}%" for nm, n, _ in segs) + ".")
    return Piece("glance", W, H, "At a glance", desc, "".join(o), tl.css())


# --- 006 hardware lab ----------------------------------------------------------------------------

def lab() -> Piece:
    W, H = 900, 330
    o = [frame(W, H, "f-panel", 18)]
    o.append(text(36, 50, "m5stack-lab", "sans", 26, 650, tracking=-0.02))
    o.append(text(W - 36, 50, "ESP32 FIRMWARE AND TOOLS FOR M5STACK GEAR", "mono", 10.5, 500, "f-stone", "end", tracking=.08))
    # Cardputer
    o.append('<g filter="url(#soft)"><rect x="44" y="82" width="252" height="212" rx="18" fill="#efece4"/></g>')
    o.append('<rect x="44" y="82" width="252" height="40" rx="18" fill="#e4692f" opacity=".9"/><rect x="44" y="104" width="252" height="20" fill="#efece4"/>')
    o.append('<rect x="58" y="96" width="224" height="104" rx="8" fill="#161514"/>')
    o.append('<rect x="66" y="104" width="150" height="88" rx="3" fill="#1b2a20"/>')
    o.append(text(72, 120, "NOW PLAYING", "mono", 9, 600, "", extra='style="fill:#8cc29a"'))
    o.append('<circle class="blink" cx="150" cy="117" r="3" fill="#ff6a4d"/>')
    bars = "".join(f'<rect class="bar b{i % 5}" x="{74 + i * 13.8:.1f}" y="128" width="9.8" height="56" rx="2"/>' for i in range(10))
    o.append(bars)
    o.append('<circle cx="250" cy="132" r="10" fill="#2a2825"/><circle cx="250" cy="164" r="10" fill="#2a2825"/>')
    keys = "".join(f'<rect x="{58 + c * 18.5:.1f}" y="{214 + r * 15}" width="15" height="11" rx="2.5" fill="#d8d4c9"/>' for r in range(4) for c in range(12))
    o.append(keys)
    # stream
    o.append('<path id="s" d="M300 190C380 190 420 150 520 150" fill="none" class="s-accent flow" stroke-width="2" stroke-dasharray="4 10" stroke-linecap="round"/>')
    o.append('<g transform="translate(408 112)">' + "".join(
        f'<path class="wave" style="animation-delay:{i * .25}s" d="M{-12 - i * 10} {-6 - i * 8}A{16 + i * 12} {16 + i * 12} 0 0 1 {12 + i * 10} {-6 - i * 8}" fill="none" stroke="var(--accent)" stroke-width="3" stroke-linecap="round"/>'
        for i in range(3)) + "</g>")
    o.append('<g class="moving"><circle r="4.5" class="f-accent"><animateMotion dur="1.4s" repeatCount="indefinite"><mpath href="#s"/></animateMotion></circle></g>')
    o.append(text(408, 226, "WebSocket stream", "mono", 11, 500, "f-stone", "middle"))
    o.append(text(408, 242, "GRAM readback over SPI", "mono", 11, 500, "f-stone", "middle"))
    # browser
    o.append('<g filter="url(#soft)"><rect x="524" y="82" width="340" height="212" rx="12" class="f-bg s-rule"/></g>')
    o.append('<path d="M525 94A11 11 0 0 1 536 83H852A11 11 0 0 1 863 94V112H525Z" class="f-clay"/>')
    o.append('<circle cx="542" cy="98" r="4.5" class="f-accent"/><circle cx="557" cy="98" r="4.5" class="f-sun"/><circle cx="572" cy="98" r="4.5" class="f-ok"/>')
    o.append('<rect x="590" y="90" width="256" height="16" rx="8" class="f-panel"/>')
    o.append(text(602, 102, "http://cardputer.local/mirror", "mono", 10, 400, "f-stone"))
    o.append('<rect x="548" y="124" width="292" height="154" rx="4" fill="#1b2a20"/>')
    o.append(text(560, 146, "NOW PLAYING", "mono", 13, 600, "", extra='style="fill:#8cc29a"'))
    o.append('<circle class="blink" cx="668" cy="141" r="4" fill="#ff6a4d"/>')
    o.append("".join(f'<rect class="bar b{i % 5}" x="{562 + i * 27.4:.1f}" y="160" width="19.3" height="104" rx="3"/>' for i in range(10)))
    desc = ("m5stack-lab: an M5Stack Cardputer whose screen is mirrored live into a web browser over WiFi, "
            "read back from the display over SPI and streamed over a WebSocket.")
    css = (".bar{fill:#8cc29a;transform-box:fill-box;transform-origin:50% 100%;animation:eq 1.6s ease-in-out infinite}"
           ".b1{animation-delay:-.3s;fill:#e9a93a}.b2{animation-delay:-.7s;fill:#ff6a4d}.b3{animation-delay:-1.1s;fill:#e9a93a}.b4{animation-delay:-1.4s}"
           "@keyframes eq{0%,100%{transform:scaleY(.3)}50%{transform:none}}"
           ".flow{animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
           ".wave{opacity:.25;animation:wave 2s ease-in-out infinite}@keyframes wave{0%,100%{opacity:.25}40%{opacity:1}}"
           ".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:0}}")
    return Piece("lab", W, H, "m5stack-lab", desc, "".join(o), css)


# --- footer --------------------------------------------------------------------------------------

def footer(updated: str) -> Piece:
    W, H = 900, 200
    o = [f'<path d="M0 .5H{W}" class="s-rule"/>']
    o.append(mark(4, 44, 56))
    o.append(text(78, 70, "ry-ops", "sans", 30, 700, tracking=-0.025))
    o.append(text(80, 98, "Hi, I'm Ryan, and ry-ops is the name I make things under.", "serif", 17, 400, "f-ink2"))
    o.append(text(80, 122, "I build tools that let AI help run real infrastructure, and I write about it.", "serif", 17, 400, "f-stone"))
    o.append(text(W, 70, "ry-ops.dev", "mono", 13, 600, "f-ink", "end"))
    o.append(text(W, 92, "SUPERIOR, WISCONSIN", "mono", 10.5, 500, "f-stone", "end", tracking=.1))
    o.append(f'<path d="M0 156.5H{W}" class="s-rule"/>')
    o.append(text(0, 182, "SET IN SCHIBSTED GROTESK, SOURCE SERIF 4 AND JETBRAINS MONO · DRAWN IN SVG, NO TRACKERS",
                  "mono", 9.5, 500, "f-pebble", tracking=.1))
    o.append(text(W, 182, f"UPDATED {updated.upper()}", "mono", 9.5, 500, "f-pebble", "end", tracking=.1))
    return Piece("footer", W, H, "ry-ops", "Hi, I'm Ryan, and ry-ops is the name I make things under. I build tools that let AI help run real infrastructure, "
                 f"and I write about it at ry-ops.dev. Superior, Wisconsin. Updated {updated}.", "".join(o))
