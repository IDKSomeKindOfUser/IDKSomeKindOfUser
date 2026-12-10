# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow", "fonttools"]
# ///
"""Собирает SVG-терминал с котом из assets/cat-pixel.webp. Запуск: uv run tools/build_terminal.py

Текст переведён в контуры, а кот в векторные пиксели: так SVG не зависит от шрифтов
и встроенных картинок, которые GitHub может заблокировать.
"""

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = {400: "C:/Windows/Fonts/consola.ttf", 700: "C:/Windows/Fonts/consolab.ttf"}
THEMES = {
    "dark": dict(bg="#17121f", bar="#211a2d", line="#3a2b55", text="#e6edf3", mute="#9a8fb0", a="#b794f6", b="#ff7ac6"),
    "light": dict(bg="#efe6ff", bar="#e2d4fb", line="#c9b3ee", text="#24143f", mute="#6b5a88", a="#6a36c9", b="#b3207a"),
}
ABOUT = [
    ("Into", "AI that runs in the browser"),
    ("Front end", "TypeScript, JavaScript, React, Next.js, Vite, HTML, CSS, SCSS"),
    ("Back end", "Node.js, Python, Supabase"),
    ("Databases", "PostgreSQL, MySQL, MongoDB"),
    ("Also", "Redux Toolkit, Tailwind, Webpack, Vitest, Docker, Linux, Git, Vercel, Figma"),
    ("Building", "Prepka, Na sluh"),
]
BIO = "Full-stack developer. I like taking an idea all the way to a working product."


class Glyphs:
    def __init__(self):
        self.fonts, self.defs = {}, {}
        for w, path in FONTS.items():
            f = TTFont(path)
            self.fonts[w] = (f.getBestCmap(), f.getGlyphSet())
        self.adv = f["hmtx"]["a"][0] / f["head"].unitsPerEm
        self.upm = f["head"].unitsPerEm

    def gid(self, ch, w):
        key = f"{'b' if w == 700 else 'g'}{ord(ch):x}"
        if key not in self.defs:
            cmap, gs = self.fonts[w]
            pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
            gs[cmap[ord(ch)]].draw(pen)
            self.defs[key] = f'<path id="{key}" d="{pen.getCommands()}"/>'
        return key

    def text(self, x, y, s, size, cls, w=400, type_at=None):
        out, k = [], size / self.upm
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            st = f' class="t" style="animation-delay:{type_at + i * 0.08:.2f}s"' if type_at is not None else ""
            out.append(f'<use href="#{self.gid(ch, w)}" x="{round(i * self.adv * self.upm)}"{st}/>')
        return f'<g class="{cls}" transform="translate({x} {y}) scale({k:.5f} {-k:.5f})">{"".join(out)}</g>'


def cat_frames():
    im, out = Image.open(ASSETS / "cat-pixel.webp"), []
    s = im.width // 4
    for i in range(im.n_frames):
        im.seek(i)
        px = im.convert("RGBA").resize((s, s), Image.Resampling.NEAREST).load()
        runs = {}
        for y in range(s):
            x = 0
            while x < s:
                c, x0 = px[x, y], x
                while x < s and px[x, y] == c:
                    x += 1
                if c[3]:
                    runs.setdefault("%02x%02x%02x" % c[:3], []).append((x0, y, x - x0))
        paths = []
        for c, rs in runs.items():
            d, cx, cy = "", 0, 0
            for x, y, n in rs:
                d += f"m{x - cx} {y - cy}h{n}v1h-{n}z"
                cx, cy = x, y
            paths.append(f'<path fill="#{c}" d="{d}"/>')
        out.append(f'<g class="f" style="animation-delay:{i * 0.08:.2f}s">{"".join(paths)}</g>')
    return "".join(out), s, im.n_frames


def wrap(s, n):
    lines = [""]
    for w in s.split():
        if len(lines[-1]) + len(w) + 1 > n:
            lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    return lines


def build(theme, narrow):
    c, g = THEMES[theme], Glyphs()
    W, size, lh = (380, 13, 22) if narrow else (860, 15, 25)
    tx = 20 if narrow else 348
    cols = int((W - tx - 20) / (size * g.adv))
    cw, pad = size * g.adv, 11 if narrow else 14
    body, t = [], 0.4
    scale = 2 if narrow else 3
    cat, s, n = cat_frames()
    y = 36 + (s * 2 + 34 if narrow else 44)

    def prompt(cmd):
        nonlocal t, y
        body.append(g.text(tx, y, "~ $", size, "b", 700))
        if cmd:
            body.append(g.text(tx + 4 * cw, y, cmd, size, "x", 700, t))
            t += len(cmd) * 0.08 + 0.25

    def reveal(*items):
        body.append(f'<g class="t" style="animation-delay:{t:.2f}s">{"".join(items)}</g>')

    prompt("whoami")
    y += 42 if narrow else 48
    reveal(g.text(tx - 2, y, "Alisher", 34 if narrow else 40, "a", 700))
    y += lh + 6
    for line in wrap(BIO, min(cols, 50)):
        reveal(g.text(tx, y, line, size, "x"))
        y += lh
    y += 14
    t += 0.5
    prompt("cat about.txt")
    y += lh
    for k, v in ABOUT:
        dots = "" if narrow else "." * (pad - len(k) - 2)
        vl = wrap(v, cols - pad)
        reveal(
            g.text(tx, y, k, size, "a"),
            g.text(tx + (len(k) + 1) * cw, y, dots, size, "m"),
            *[g.text(tx + pad * cw, y + i * lh, ln, size, "x") for i, ln in enumerate(vl)],
        )
        t += 0.12
        y += lh * len(vl)
    y += 14
    t += 0.3
    prompt("")
    body.append(f'<rect class="b cur" x="{tx + 4 * cw:.1f}" y="{y - size + 1}" width="{cw:.1f}" height="{size + 3}"/>')
    H = round(y + 26)
    catw = s * scale
    cx, cy = ((W - catw) // 2, 46) if narrow else (30, 36 + (H - 36 - catw) // 2)
    dots = "".join(f'<rect x="{16 + i * 16}" y="14" width="9" height="9" fill="{c[k]}"/>' for i, k in enumerate("ba"))
    title = "alisher@github"
    dur = n * 0.08
    # шаг чуть длиннее кадра, чтобы между кадрами не было пустоты
    css = f""".x{{fill:{c["text"]}}}.m{{fill:{c["mute"]};opacity:.55}}.a{{fill:{c["a"]}}}.b{{fill:{c["b"]}}}.n{{fill:{c["mute"]}}}
.f{{visibility:hidden;animation:f {dur:g}s step-end infinite}}.f:first-child{{visibility:visible}}
@keyframes f{{0%{{visibility:visible}}{100 / n:.4f}%{{visibility:hidden}}}}
.t{{animation:t .01s both}}@keyframes t{{from{{opacity:0}}}}
.cur{{animation:c 1.1s step-end infinite}}@keyframes c{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.f,.t,.cur{{animation:none}}}}"""
    label = f"Terminal window. Alisher. {BIO} " + " ".join(f"{k}: {v}." for k, v in ABOUT)
    title_svg = g.text((W - len(title) * 12 * g.adv) / 2, 23, title, 12, "n")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">'
        f"<style>{css}</style><defs>{''.join(g.defs.values())}</defs>"
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="{c["bg"]}"/>'
        f'<path d="M.5 36.5V10.5a10 10 0 0 1 10-10H{W - 10.5}a10 10 0 0 1 10 10V36.5z" fill="{c["bar"]}"/>'
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="none" stroke="{c["line"]}"/>'
        f"{dots}{title_svg}"
        f'<g transform="translate({cx} {cy}) scale({scale})" shape-rendering="crispEdges">{cat}</g>{"".join(body)}</svg>'
    )
    p = ASSETS / f"terminal-{theme}{'-narrow' if narrow else ''}.svg"
    p.write_text(svg, encoding="utf-8")
    print(p.name, W, H, len(svg) // 1024, "КБ")


if __name__ == "__main__":
    for th in THEMES:
        for nar in (False, True):
            build(th, nar)
