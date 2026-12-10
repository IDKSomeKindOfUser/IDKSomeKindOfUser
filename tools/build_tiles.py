# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools"]
# ///
"""Собирает плитки проектов assets/tile-<проект>-<тема>.svg. Запуск: uv run tools/build_tiles.py

Текст переведён в контуры (Segoe UI), чтобы плитка не зависела от шрифтов на чужом компьютере.
"""

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTS = {400: "C:/Windows/Fonts/segoeui.ttf", 700: "C:/Windows/Fonts/segoeuib.ttf"}
THEMES = {
    "dark": dict(bg="#17121f", line="#3a2b55", text="#e6edf3", mute="#a79bbd", a="#b794f6", b="#ff7ac6"),
    "light": dict(bg="#efe6ff", line="#c9b3ee", text="#24143f", mute="#5f4d7d", a="#6a36c9", b="#b3207a"),
}
W, H, PAD = 420, 240, 26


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


def bar(x, y, w, h, fill, r=None):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2 if r is None else r}" fill="{fill}"/>'


def phone_prepka(x, y, w):
    s = x + 7
    iw = w - 14
    return "".join(
        [
            f'<rect x="{x}" y="{y}" width="{w}" height="220" rx="16" fill="#cfc4b6"/>',
            f'<rect x="{s}" y="{y + 7}" width="{iw}" height="220" rx="11" fill="#f3ede4"/>',
            bar(s + 10, y + 19, 8, 8, "#c0431a", 2),
            bar(s + 23, y + 21, 28, 4, "#8a7a6b"),
            bar(s + 10, y + 40, 62, 8, "#3a2a1f"),
            bar(s + 10, y + 54, 78, 4, "#a89a8b"),
            bar(s + 10, y + 68, 22, 12, "#c0431a"),
            bar(s + 36, y + 68, 16, 12, "#e3d8ca"),
            bar(s + 56, y + 68, 16, 12, "#e3d8ca"),
            f'<rect x="{s + 8}" y="{y + 90}" width="{iw - 16}" height="70" rx="8" fill="#fbf8f3"/>',
            f'<rect x="{s + 8}" y="{y + 90}" width="{iw - 16}" height="40" rx="8" fill="#8a5a3a"/>',
            f'<rect x="{s + 8}" y="{y + 118}" width="{iw - 16}" height="12" fill="#8a5a3a"/>',
            bar(s + 16, y + 140, 70, 6, "#3a2a1f"),
            bar(s + 16, y + 151, 36, 4, "#a89a8b"),
        ]
    )


def phone_nasluh(x, y, w):
    s = x + 7
    iw = w - 14
    return "".join(
        [
            f'<rect x="{x}" y="{y}" width="{w}" height="220" rx="16" fill="#3a302a"/>',
            f'<rect x="{s}" y="{y + 7}" width="{iw}" height="220" rx="11" fill="#1d1815"/>',
            bar(s + 10, y + 20, 34, 8, "#efe3cc"),
            f'<rect x="{s + 8}" y="{y + 38}" width="{iw - 16}" height="52" rx="8" fill="#6b3a6e"/>',
            f'<circle cx="{s + 8 + (iw - 16) * 0.32:.1f}" cy="{y + 64}" r="7" fill="#9d7cc9"/>',
            f'<circle cx="{s + 8 + (iw - 16) * 0.68:.1f}" cy="{y + 64}" r="7" fill="#9d7cc9"/>',
            bar(s + 10, y + 100, 70, 7, "#efe3cc"),
            bar(s + 10, y + 113, 44, 4, "#8f8378"),
            f'<rect x="{s + 8}" y="{y + 126}" width="{iw - 16}" height="34" rx="8" fill="#e5a45a"/>',
            bar(s + 16, y + 136, 62, 6, "#2a1c10"),
            bar(s + 16, y + 148, 40, 4, "#6b4a28"),
        ]
    )


PROJECTS = {
    "prepka": dict(
        name="Prepka",
        desc="A weekly menu, shopping list and cooking plan that fit your calories and budget.",
        stack="TypeScript · React · Supabase",
        phone=phone_prepka,
    ),
    "na-sluh": dict(
        name="Na sluh",
        desc="Four questions, three picks of what to listen to. One HTML file, works offline.",
        stack="JavaScript · PWA",
        phone=phone_nasluh,
    ),
}


def build(key, p, theme):
    c, t = THEMES[theme], Type()
    col = 224  # ширина текстовой колонки
    lines = t.wrap(p["desc"], 14, col)
    body = [t.text(PAD, 62, p["name"], 28, "x", 700)]
    y = 94
    for ln in lines:
        body.append(t.text(PAD, y, ln, 14, "m"))
        y += 20
    body.append(t.text(PAD, H - 62, p["stack"], 12, "a", 700))
    body.append(t.text(PAD, H - 30, "View code \u2192", 13, "b", 700))
    px, pw = 270, 124
    label = f"{p['name']}. {p['desc']} {p['stack'].replace(' · ', ', ')}."
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
        f'<style>.x{{fill:{c["text"]}}}.m{{fill:{c["mute"]}}}.a{{fill:{c["a"]}}}.b{{fill:{c["b"]}}}</style>'
        f"<defs>{''.join(t.defs.values())}"
        f'<clipPath id="k"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12"/></clipPath></defs>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{c["bg"]}"/>'
        f'<g clip-path="url(#k)">{p["phone"](px, 40, pw)}</g>'
        f'{"".join(body)}'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="none" stroke="{c["line"]}"/></svg>'
    )
    out = ASSETS / f"tile-{key}-{theme}.svg"
    out.write_text(svg, encoding="utf-8")
    print(out.name, len(svg) // 1024, "КБ", lines)


if __name__ == "__main__":
    for k, p in PROJECTS.items():
        for th in THEMES:
            build(k, p, th)
