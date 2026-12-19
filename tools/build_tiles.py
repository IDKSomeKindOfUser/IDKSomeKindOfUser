# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools", "pillow"]
# ///
"""Собирает плитки проектов assets/tile-<проект>-<тема>.webp и узкие -narrow.svg. Запуск: uv run tools/build_tiles.py

Текст переведён в контуры (Segoe UI), чтобы плитка не зависела от шрифтов на чужом компьютере.
"""

import base64
import subprocess
import tempfile
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SCREENS = Path(__file__).resolve().parent / "screens"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
FONTS = {400: "C:/Windows/Fonts/segoeui.ttf", 700: "C:/Windows/Fonts/segoeuib.ttf"}
THEMES = {
    "dark": dict(bg="#17121f", line="#3a2b55", text="#e6edf3", mute="#a79bbd", a="#b794f6", b="#ff7ac6"),
    "light": dict(bg="#efe6ff", line="#c9b3ee", text="#24143f", mute="#5f4d7d", a="#6a36c9", b="#b3207a"),
}
W, H, PAD = 420, 240, 32
GAP = 8  # половина зазора между плитками: прозрачное поле внутри картинки
NW, NH, NPAD, NGAP = 172, 238, 16, 4  # узкая плитка для телефона и планшета


class Type:
    def __init__(self):
        self.f = {w: TTFont(p) for w, p in FONTS.items()}
        self.upm = self.f[400]["head"].unitsPerEm
        self.defs = {}

    def adv(self, ch, w):
        f = self.f[w]
        return f["hmtx"][f.getBestCmap()[ord(ch)]][0] / self.upm

    def width(self, s, size, w=400):
        return sum(self.adv(c, w) for c in s) * size

    def gid(self, ch, w):
        key = f"{'b' if w == 700 else 'g'}{ord(ch):x}"
        if key not in self.defs:
            f = self.f[w]
            gs, name = f.getGlyphSet(), f.getBestCmap()[ord(ch)]
            pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
            gs[name].draw(pen)
            self.defs[key] = f'<path id="{key}" d="{pen.getCommands()}"/>'
        return key

    def text(self, x, y, s, size, cls, w=400):
        k, out, cx = size / self.upm, [], 0.0
        for ch in s:
            if ch != " ":
                out.append(f'<use href="#{self.gid(ch, w)}" x="{round(cx * self.upm)}"/>')
            cx += self.adv(ch, w)
        return f'<g class="{cls}" transform="translate({x} {y}) scale({k:.5f} {-k:.5f})">{"".join(out)}</g>'

    def wrap(self, s, size, maxw):
        lines = [""]
        for word in s.split():
            trial = (lines[-1] + " " + word).strip()
            if lines[-1] and self.width(trial, size) > maxw:
                lines.append(word)
            else:
                lines[-1] = trial
        return lines


def phone(key, p, x, y, w):
    """Телефон с настоящим экраном приложения, низ уходит за край плитки."""
    data = base64.b64encode((SCREENS / f"{key}.png").read_bytes()).decode()
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="300" rx="18" fill="{p["frame"]}"/>'
        f'<clipPath id="s"><rect x="{x + 6}" y="{y + 6}" width="{w - 12}" height="300" rx="13"/></clipPath>'
        f'<image clip-path="url(#s)" x="{x + 6}" y="{y + 6}" width="{w - 12}" href="data:image/png;base64,{data}"/>'
    )


PROJECTS = {
    "remotable": dict(
        name="Remotable",
        desc="Remote jobs from ten boards, checked against your stack and your country.",
        stack="TypeScript · Next.js · PostgreSQL",
        frame="#c9ccbd",
        side="left",
    ),
    "prepka": dict(
        name="Prepka",
        desc="A weekly menu, shopping list and cooking plan that fit your calories and budget.",
        stack="TypeScript · React · Supabase",
        frame="#cfc4b6",
        side="full",
    ),
    "na-sluh": dict(
        name="Na sluh",
        desc="Four questions, three picks of what to listen to. One HTML file, works offline.",
        stack="JavaScript · PWA",
        frame="#4a3d35",
        side="right",
    ),
}


def save(key, p, theme, t, body, w, h, gap, art="", suffix=""):
    c = THEMES[theme]
    left = 0 if p["side"] == "left" else gap
    label = f"{p['name']}. {p['desc']} {p['stack'].replace(' · ', ', ')}."
    box = f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12"'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + gap}" height="{h}" viewBox="{-left} 0 {w + gap} {h}" role="img" aria-label="{label}">'
        f'<style>.x{{fill:{c["text"]}}}.m{{fill:{c["mute"]}}}.a{{fill:{c["a"]}}}.b{{fill:{c["b"]}}}</style>'
        f"<defs>{''.join(t.defs.values())}"
        f'<clipPath id="k">{box}/></clipPath></defs>'
        f'{box} fill="{c["bg"]}"/><g clip-path="url(#k)">{art}</g>{"".join(body)}'
        f'{box} fill="none" stroke="{c["line"]}"/></svg>'
    )
    if suffix:
        out = ASSETS / f"tile-{key}-{theme}{suffix}.svg"
        out.write_text(svg, encoding="utf-8")
    else:
        out = raster(svg, f"tile-{key}-{theme}", w + gap, h)
    print(out.name, out.stat().st_size // 1024, "КБ")


def raster(svg, name, w, h):
    """Плитка со снимком экрана: GitHub может не показать картинку внутри SVG, поэтому WebP в двойном размере."""
    with tempfile.TemporaryDirectory() as tmp:
        src, png = Path(tmp) / "t.svg", Path(tmp) / "t.png"
        src.write_text(svg, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
             "--default-background-color=00000000", f"--window-size={w},{h}", f"--screenshot={png}", src.as_uri()],
            check=True, capture_output=True, timeout=60,
        )  # fmt: skip
        out = ASSETS / f"{name}.webp"
        Image.open(png).save(out, quality=92, method=6)
    return out


def wide(key, p, theme):
    full = p["side"] == "full"
    w, gap = (2 * (W + GAP), 0) if full else (W, GAP)
    t, pw = Type(), 232 if full else 148
    px = w - PAD - pw
    body = [t.text(PAD, PAD + 20, p["name"], 28, "x", 700)]
    for i, ln in enumerate(t.wrap(p["desc"], 14, 420 if full else px - PAD - 16)):
        body.append(t.text(PAD, 84 + i * 20, ln, 14, "m"))
    body.append(t.text(PAD, H - PAD - 30, p["stack"], 12, "a", 700))
    body.append(t.text(PAD, H - PAD, "Try it \u2192", 13, "b", 700))
    save(key, p, theme, t, body, w, H, gap, phone(key, p, px, PAD, pw))


def narrow(key, p, theme):
    w, h, gap = (2 * (NW + NGAP), 160, 0) if p["side"] == "full" else (NW, NH, NGAP)
    t, col = Type(), w - 2 * NPAD
    body = [t.text(NPAD, NPAD + 16, p["name"], 22, "x", 700)]
    for i, ln in enumerate(t.wrap(p["desc"], 13, col)):
        body.append(t.text(NPAD, 58 + i * 18, ln, 13, "m"))
    stack = t.wrap(p["stack"].replace(" · ", ", "), 12, col)
    for i, ln in enumerate(stack):
        body.append(t.text(NPAD, h - NPAD - 28 - (len(stack) - 1 - i) * 16, ln, 12, "a", 700))
    body.append(t.text(NPAD, h - NPAD, "Try it \u2192", 13, "b", 700))
    save(key, p, theme, t, body, w, h, gap, suffix="-narrow")


if __name__ == "__main__":
    for k, p in PROJECTS.items():
        for th in THEMES:
            wide(k, p, th)
            narrow(k, p, th)
