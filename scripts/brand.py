"""Shared look for every SVG in the profile: the ry-ops.dev palette, the ry-ops mark, fonts and motion.

- Two editions of every picture: `light` (ivory paper, ink) and `dark` (warm black, ivory ink).
  The README picks one with <picture> and prefers-color-scheme, so it follows GitHub's theme.
- Real type: Schibsted Grotesk, Source Serif 4 and JetBrains Mono (SIL OFL, in scripts/fonts)
  are subset to the characters each picture uses and embedded as woff2, so a picture weighs a
  few kilobytes more and looks like ry-ops.dev instead of whatever font the viewer has.
- Motion: every animation runs on one CSS timeline per picture, and the default styles are the
  last frame. A still render, a viewer with reduced motion, or a browser that skips animation
  all see the finished picture.

Needs fontTools with brotli (`pip install fonttools brotli`).
"""

from __future__ import annotations

import base64
import io
import re
from functools import lru_cache
from html import escape
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONTS = {  # css family, file, fallbacks
    "sans": ("RyopsSans", "schibsted-grotesk-latin-wght-normal.woff2",
             '"Avenir Next",-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'),
    "serif": ("RyopsSerif", "source-serif-4-latin-wght-normal.woff2", '"Iowan Old Style",Georgia,serif'),
    "mono": ("RyopsMono", "jetbrains-mono-latin-wght-normal.woff2",
             'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace'),
}

# ry-ops.dev tokens (fabric-forge/blog src/styles/global.css and the project-site playbook).
THEMES = {
    "light": {
        "bg": "#f2f0e9", "panel": "#faf9f5", "clay": "#e6dfd2", "clay2": "#d8cfbf",
        "ink": "#161514", "ink2": "#3d3c39", "stone": "#6f6d66", "pebble": "#97948b",
        "rule": "#d8d4c9", "soft": "#e5e1d7", "accent": "#d9442a", "accent2": "#b0331b",
        "wash": "#f6ddd3", "ok": "#3f6b4a", "okwash": "#dde9df", "blue": "#2b5fa8",
        "sun": "#e9a93a", "kraft": "#c9a46c", "code": "#161514", "codeink": "#ece9e1",
        "codedim": "#97948b", "shadow": "#3b2a1a", "shadowop": ".16",
    },
    "dark": {
        "bg": "#181715", "panel": "#1f1e1b", "clay": "#2a2825", "clay2": "#3a3733",
        "ink": "#f2f0e9", "ink2": "#d6d2c8", "stone": "#a8a49b", "pebble": "#7d7a72",
        "rule": "#3a3733", "soft": "#2c2a27", "accent": "#ff6a4d", "accent2": "#ff8a72",
        "wash": "#3a2219", "ok": "#8cc29a", "okwash": "#1f2e23", "blue": "#7fa7e0",
        "sun": "#f2b84b", "kraft": "#b08a55", "code": "#0f0e0d", "codeink": "#ece9e1",
        "codedim": "#8a867d", "shadow": "#000000", "shadowop": ".45",
    },
}

# The ry-ops mark, unchanged from fabric-forge/blog public/logo-black.svg (viewBox 163.493 x 180.469).
MARK_PATH = ("M163.493,180.469 L115.321,123.885 C137.657,113.618 153.212,91.047 153.212,64.898 "
             "C153.212,29.114 124.1,0 88.315,0 L69.534,0 L43.993,0 L19.801,0 C19.757,0.156 19.707,0.308 "
             "19.664,0.463 L0,70.088 L22.217,70.088 L15.127,180.469 L71.548,66.602 L50.893,66.602 "
             "L61.189,29.787 L88.315,29.787 C107.675,29.787 123.427,45.538 123.427,64.898 "
             "C123.427,84.257 107.675,100.007 88.315,100.007 L61.993,100.007 L48.993,129.794 "
             "L76.352,129.794 L119.493,180.469Z")
MARK_W, MARK_H = 163.493, 180.469


def mark(x: float, y: float, h: float, cls: str = "f-ink", extra: str = "") -> str:
    """The ry-ops mark with its top-left corner at (x, y), h units tall."""
    s = h / MARK_H
    return f'<path class="{cls}" {extra} transform="translate({x:g} {y:g}) scale({s:.5f})" d="{MARK_PATH}"/>'


# Small icons drawn as paths (the fonts have no arrows, stars or checks).
def star(cx: float, cy: float, r: float, cls: str = "f-ink") -> str:
    import math
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.2f},{cy + rr * math.sin(a):.2f}")
    return f'<polygon class="{cls}" points="{" ".join(pts)}" stroke-linejoin="round"/>'


def arrow_ne(x: float, y: float, s: float, cls: str = "s-ink", w: float = 1.6) -> str:
    """A north-east arrow in an s x s box whose top-left is (x, y)."""
    return (f'<path class="{cls}" fill="none" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" '
            f'd="M{x:g} {y + s:g}L{x + s:g} {y:g}M{x + s * .35:g} {y:g}H{x + s:g}V{y + s * .65:g}"/>')


def check(x: float, y: float, s: float, cls: str = "s-ok", w: float = 2) -> str:
    return (f'<path class="{cls}" fill="none" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" '
            f'd="M{x:g} {y + s * .55:g}L{x + s * .38:g} {y + s * .9:g}L{x + s:g} {y + s * .1:g}"/>')


def fork_icon(x: float, y: float, s: float, cls: str = "s-ink", w: float = 1.6) -> str:
    k = s / 16
    return (f'<g class="{cls}" fill="none" stroke-width="{w}" stroke-linecap="round" transform="translate({x:g} {y:g}) scale({k:g})">'
            '<circle cx="4" cy="3" r="2"/><circle cx="12" cy="3" r="2"/><circle cx="8" cy="13" r="2"/>'
            '<path d="M4 5v1.5a2 2 0 0 0 2 2h4a2 2 0 0 0 2-2V5M8 8.5V11"/></g>')


# --- type ----------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _font(kind: str) -> TTFont:
    return TTFont(FONT_DIR / FONTS[kind][1])


@lru_cache(maxsize=None)
def _static(kind: str, weight: int) -> TTFont:
    f = TTFont(FONT_DIR / FONTS[kind][1])
    lo, hi = {"sans": (400, 900), "serif": (200, 900), "mono": (100, 800)}[kind]
    return instancer.instantiateVariableFont(f, {"wght": max(lo, min(hi, weight))})


def measure(text: str, kind: str, size: float, weight: int = 400, tracking: float = 0) -> float:
    """Width of `text` in px, with letter-spacing `tracking` em."""
    f = _static(kind, weight)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    adv = sum(hmtx[cmap.get(ord(c), cmap[ord("?")])][0] for c in text)
    return adv / upm * size + tracking * size * len(text)


def wrap(text: str, kind: str, size: float, width: float, weight: int = 400) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and measure(trial, kind, size, weight) > width:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def _embed(kind: str, chars: str) -> str:
    f = TTFont(FONT_DIR / FONTS[kind][1])
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "tnum", "lnum"]
    opts.name_IDs = []
    opts.drop_tables += ["BASE", "STAT"]  # browsers reject Source Serif's subset BASE table
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    fam = FONTS[kind][0]
    rng = {"sans": "400 900", "serif": "200 900", "mono": "100 800"}[kind]
    return (f'@font-face{{font-family:"{fam}";font-weight:{rng};font-display:block;'
            f'src:url(data:font/woff2;base64,{base64.b64encode(buf.getvalue()).decode()}) format("woff2")}}')


_TEXT_RE = re.compile(r"<(text|tspan)\b([^>]*)>([^<]*)")


def _chars_by_font(body: str) -> dict[str, str]:
    """Which characters each font has to carry. A <text>'s class picks its font; tspans inherit,
    so to stay simple every font that appears in the picture carries every character drawn."""
    used = {k for k in FONTS if re.search(rf'class="[^"]*\b{k}\b', body)}
    chars = "".join(sorted({c for m in _TEXT_RE.finditer(body) for c in _unescape(m.group(3))}))
    return {k: chars for k in used}


def _unescape(s: str) -> str:
    from html import unescape
    return unescape(s)


# --- documents ---------------------------------------------------------------------------

BASE_CSS = """
.sans{font-family:RyopsSans,%(sansfb)s}
.serif{font-family:RyopsSerif,%(seriffb)s}
.mono{font-family:RyopsMono,%(monofb)s}
.tn{font-variant-numeric:tabular-nums}
.f-bg{fill:var(--bg)}.f-panel{fill:var(--panel)}.f-clay{fill:var(--clay)}.f-clay2{fill:var(--clay2)}
.f-ink{fill:var(--ink)}.f-ink2{fill:var(--ink2)}.f-stone{fill:var(--stone)}.f-pebble{fill:var(--pebble)}
.f-rule{fill:var(--rule)}.f-soft{fill:var(--soft)}.f-accent{fill:var(--accent)}.f-accent2{fill:var(--accent2)}
.f-wash{fill:var(--wash)}.f-ok{fill:var(--ok)}.f-okwash{fill:var(--okwash)}.f-blue{fill:var(--blue)}
.f-sun{fill:var(--sun)}.f-kraft{fill:var(--kraft)}.f-code{fill:var(--code)}.f-codeink{fill:var(--codeink)}
.f-codedim{fill:var(--codedim)}.f-none{fill:none}
.s-ink{stroke:var(--ink)}.s-ink2{stroke:var(--ink2)}.s-stone{stroke:var(--stone)}.s-pebble{stroke:var(--pebble)}
.s-rule{stroke:var(--rule)}.s-accent{stroke:var(--accent)}.s-ok{stroke:var(--ok)}.s-blue{stroke:var(--blue)}
.s-clay2{stroke:var(--clay2)}.s-bg{stroke:var(--bg)}.s-panel{stroke:var(--panel)}.s-codedim{stroke:var(--codedim)}
.s-sun{stroke:var(--sun)}.s-kraft{stroke:var(--kraft)}
"""

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.moving{display:none}}"


def document(w: float, h: float, title: str, desc: str, body: str, css: str, theme: str, defs: str = "") -> str:
    t = THEMES[theme]
    vars_ = "svg{" + ";".join(f"--{k}:{v}" for k, v in t.items()) + "}"
    fonts = "".join(_embed(k, c) for k, c in _chars_by_font(body).items())
    base = BASE_CSS % {"sansfb": FONTS["sans"][2], "seriffb": FONTS["serif"][2], "monofb": FONTS["mono"][2]}
    shadow = (f'<filter id="soft" x="-20%" y="-20%" width="140%" height="160%">'
              f'<feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="{t["shadow"]}" flood-opacity="{t["shadowop"]}"/></filter>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}" '
            f'role="img" aria-labelledby="t d">\n'
            f'<title id="t">{escape(title)}</title>\n<desc id="d">{escape(desc)}</desc>\n'
            f'<defs>{shadow}{defs}</defs>\n'
            f'<style>{vars_}{fonts}{base}{css}{REDUCED}</style>\n{body}\n</svg>\n')


def text(x: float, y: float, s: str, kind: str = "sans", size: float = 16, weight: int = 400,
         cls: str = "f-ink", anchor: str = "start", tracking: float = 0, extra: str = "") -> str:
    ls = f' letter-spacing="{tracking * size:.2f}"' if tracking else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x:g}" y="{y:g}" class="{kind} {cls}" font-size="{size:g}" font-weight="{weight}"{an}{ls} {extra}>'
            f'{escape(s)}</text>')


class Timeline:
    """One looping CSS timeline for a picture. Each cue's keyframes hold the element at its
    starting state until its moment, play it in, hold the final frame (the default style), and
    clear just before the loop restarts."""

    def __init__(self, period: float, hold_until: float = 0.93):
        self.period, self.hold, self.rules, self.n = period, hold_until, [], 0

    def _pct(self, t: float) -> str:
        return f"{max(0.0, min(100.0, 100 * t / self.period)):.2f}%"

    def cue(self, start: float, dur: float = 0.5, kind: str = "fade", dy: float = 8, origin: str = "center",
            ease: str = "cubic-bezier(.2,.7,.2,1)", stays: bool = False) -> str:
        """Returns a class name to put on the element."""
        self.n += 1
        name = f"c{self.n}"
        a, b = self._pct(start), self._pct(start + dur)
        out1, out2 = f"{100 * self.hold:.2f}%", f"{min(99.9, 100 * self.hold + 3):.2f}%"
        if kind == "fade":
            frm, to = "opacity:0", "opacity:1"
        elif kind == "up":
            frm, to = f"opacity:0;transform:translateY({dy}px)", "opacity:1;transform:none"
        elif kind == "scale":
            frm, to = "opacity:0;transform:scale(.6)", "opacity:1;transform:none"
        elif kind == "wipe":
            frm, to = "transform:scaleX(0)", "transform:none"
        elif kind == "grow":
            frm, to = "transform:scaleY(0)", "transform:none"
        elif kind == "draw":
            frm, to = "stroke-dashoffset:1", "stroke-dashoffset:0"
        else:
            raise ValueError(kind)
        if stays:  # plays once and keeps its final frame, so words never blink out on a loop
            self.rules.append(
                f"@keyframes {name}{{from{{{frm}}}to{{{to}}}}}"
                f".{name}{{animation:{name} {dur:g}s {ease} {start:g}s both;transform-box:fill-box;transform-origin:{origin}"
                + (";stroke-dasharray:1" if kind == "draw" else "") + "}")
            return name
        end = f"{out1}{{{to}}}{out2},100%{{{frm}}}"
        self.rules.append(
            f"@keyframes {name}{{0%,{a}{{{frm}}}{b},{end}}}"
            f".{name}{{animation:{name} {self.period:g}s {ease} infinite;transform-box:fill-box;transform-origin:{origin}"
            + (";stroke-dasharray:1" if kind == "draw" else "") + "}")
        return name

    def css(self) -> str:
        return "".join(self.rules)


def picture(name: str, alt: str, width: str = "100%", narrow: bool = False, link: str | None = None,
            folder: str = "assets") -> str:
    """README markup that shows the light or dark edition (and a phone edition when there is one)."""
    src = []
    if narrow:
        src.append(f'<source media="(prefers-color-scheme: dark) and (max-width: 640px)" srcset="{folder}/dark/{name}-narrow.svg">')
        src.append(f'<source media="(max-width: 640px)" srcset="{folder}/light/{name}-narrow.svg">')
    src.append(f'<source media="(prefers-color-scheme: dark)" srcset="{folder}/dark/{name}.svg">')
    img = f'<img src="{folder}/light/{name}.svg" width="{width}" alt="{escape(alt, quote=True)}">'
    pic = f'<picture>{"".join(src)}{img}</picture>'
    return f'<a href="{link}">{pic}</a>' if link else pic
