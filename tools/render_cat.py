# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Рендер вращающегося 3D-котёнка. Запуск: uv run tools/render_cat.py [--test]"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "assets"
N = 60  # кадров в обороте
TAU = 2 * np.pi
HEAD = np.array([0, 1.08, 0.1])


def rgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)]) / 255


FUR, STRIPE, WHITE = rgb("c4a5fb"), rgb("8d63dd"), rgb("f8f0ff")
PINK, DARK, GOLD = rgb("ff7ac6"), rgb("24143f"), rgb("ffd97a")


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def ellipsoid(p, c, r):
    q = p - c
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / np.square(r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def cone(p, a, b, ra, rb):
    """Капсула от a до b с радиусом от ra до rb."""
    ab = b - a
    h = np.clip((p - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - h[:, None] * ab, axis=1) - (ra + (rb - ra) * h)


def tail_points(phase):
    s = 0.16 * np.sin(phase)
    ctrl = np.array([[0, -0.2, -0.4], [0.35 + s, -0.25, -0.95], [0.75 + s, 0.2, -0.85], [0.5 + 2 * s, 0.75, -0.75]])
    t = np.linspace(0, 1, 8)[:, None]
    a, b, c, d = ctrl
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t**3 * d


def parts(p, phase):
    """Расстояния до частей: мех, уши, хвост, ошейник, бубенчик."""
    s = p.copy()
    s[:, 0] = np.abs(s[:, 0])
    v = lambda *x: np.array(x)
    body = cone(p, v(0, 0.08, -0.08), v(0, 0.62, 0.04), 0.5, 0.33)
    body = smin(body, ellipsoid(s, v(0.4, -0.16, 0.02), v(0.22, 0.28, 0.36)), 0.15)
    body = smin(body, cone(s, v(0.18, 0.4, 0.3), v(0.18, -0.26, 0.42), 0.12, 0.13), 0.1)
    body = smin(body, ellipsoid(s, v(0.18, -0.3, 0.5), v(0.15, 0.11, 0.18)), 0.06)
    body = smin(body, ellipsoid(s, v(0.43, -0.31, 0.3), v(0.16, 0.1, 0.23)), 0.06)
    head = ellipsoid(s, HEAD, v(0.66, 0.53, 0.54))
    head = smin(head, ellipsoid(s, HEAD + v(0, -0.18, 0.46), v(0.2, 0.13, 0.11)), 0.12)
    q = s * v(1, 1, 1.7) - v(0, 0, 0.12)
    ear = cone(q, v(0.38, 1.38, 0.05), v(0.52, 1.82, 0.05), 0.24, 0.05) * 0.6
    pts = tail_points(phase)
    tail = np.min([cone(p, pts[i], pts[i + 1], 0.13, 0.13) for i in range(7)], axis=0)
    r = np.hypot(p[:, 0], p[:, 2] - 0.06)
    collar = np.hypot(r - 0.36, p[:, 1] - 0.64) - 0.065
    bell = np.linalg.norm(p - v(0, 0.55, 0.47), axis=1) - 0.1
    return smin(smin(body, head, 0.08), ear, 0.12), ear, tail, collar, bell


def scene(p, phase):
    fur, _, tail, collar, bell = parts(p, phase)
    return np.min([smin(fur, tail, 0.08), collar, bell], axis=0)


def paint(p, n, phase, blink):
    fur, ear, tail, collar, bell = parts(p, phase)
    col = np.tile(FUR, (len(p), 1))
    x, y, z = p.T
    u, (hx, hy, hz) = np.abs(x), (p - HEAD).T
    head, body = y > 0.68, y <= 0.68

    def put(mask, c, a=1.0):
        col[mask] = col[mask] * (1 - a) + c * a

    put(body & (z < 0.1) & (np.sin(y * 17) > 0.45) & (tail > 0.04), STRIPE)
    put(body & (z > 0.1) & ((x / 0.27) ** 2 + ((y - 0.2) / 0.36) ** 2 < 1), WHITE)
    put((y < -0.17) & (z > 0.25) & (u < 0.62), WHITE)
    along = np.linalg.norm(p[:, None] - tail_points(phase)[None], axis=2).argmin(1)
    is_tail = tail < 0.04
    put(is_tail & np.isin(along, [2, 4]), STRIPE)
    put(is_tail & (along >= 6), WHITE)
    # лоб и затылок
    put(head & (hy > 0.24) & (hz < 0.5) & (u < 0.05) & (y < 1.7), STRIPE)
    put(head & (hy > 0.28) & (np.abs(u - 0.17) < 0.04) & (y < 1.7), STRIPE)
    put(head & (u > 0.5) & (hz < 0.22) & (np.abs(np.abs(hy + 0.08) - 0.09) < 0.035), STRIPE)
    # уши изнутри
    ex = u - 0.38 - 0.32 * (y - 1.38)
    put((z > 0.12) & (y > 1.5) & (np.abs(ex) < 0.17 - 0.42 * (y - 1.42)) & (n[:, 2] > 0.2), PINK)
    # морда
    f = head & (hz > 0.1)
    put(f & ((u / 0.23) ** 2 + ((hy + 0.2) / 0.16) ** 2 < 1), WHITE)
    put(f & (((u - 0.44) / 0.1) ** 2 + ((hy + 0.17) / 0.06) ** 2 < 1), PINK, 0.75)
    if blink:
        put(f & (np.abs(np.hypot(u - 0.27, hy + 0.07) - 0.1) < 0.022) & (hy > -0.07), DARK)
    else:
        put(f & (((u - 0.27) / 0.105) ** 2 + ((hy + 0.02) / 0.15) ** 2 < 1), DARK)
        lx = hx - np.sign(hx) * 0.27
        put(f & (np.hypot(lx + 0.035, hy - 0.04) < 0.048), WHITE)
        put(f & (np.hypot(lx - 0.04, hy + 0.09) < 0.025), WHITE)
    put(f & ((u / (0.06 + 0.4 * (hy + 0.13))) ** 2 < 1) & (np.abs(hy + 0.12) < 0.035), rgb("f0559f"))
    put(f & (np.abs(np.hypot(u - 0.06, hy + 0.2) - 0.06) < 0.015) & (hy < -0.2), DARK)
    put(collar < 0.01, PINK)
    put(bell < 0.01, GOLD)
    put((bell < 0.01) & (np.abs(y - 0.54) < 0.013), DARK)
    return col


def render(size, frame):
    t = frame / N
    th = TAU * t - 0.45 * np.sin(TAU * t)  # лицом к зрителю крутится медленнее
    phase = 2 * TAU * t
    g = (np.arange(size) + 0.5) / size * 2 - 1
    X, Y = np.meshgrid(g * 1.28, -g * 1.28)
    pitch = 0.2
    fw = np.array([0, -np.sin(pitch), -np.cos(pitch)])
    up = np.array([0, np.cos(pitch), -np.sin(pitch)])
    R = np.array([[np.cos(th), 0, np.sin(th)], [0, 1, 0], [-np.sin(th), 0, np.cos(th)]])
    o = X.reshape(-1, 1) * np.array([1, 0, 0]) + Y.reshape(-1, 1) * up - 4 * fw + np.array([0, 0.73, 0])
    to_obj = lambda a: a @ R  # мир -> объект
    o, d = to_obj(o), to_obj(fw[None])[0]
    T = np.full(len(o), 2.0)
    act, hit = np.arange(len(o)), np.zeros(len(o), bool)
    for _ in range(90):
        dist = scene(o[act] + T[act, None] * d, phase)
        T[act] += dist * 0.8
        h = dist < 0.002
        hit[act[h]] = True
        act = act[~h & (T[act] < 6)]
        if not len(act):
            break
    p = o[hit] + T[hit, None] * d
    e = 0.004
    ks = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]])
    n = sum(k * scene(p + e * k, phase)[:, None] for k in ks)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    col = paint(p, n, phase, frame in (3, 4, 5))
    nw = n @ R.T  # объект -> мир
    key = np.array([-0.5, 0.7, 0.6])
    key /= np.linalg.norm(key)
    lam = nw @ key
    ks1 = 1 / (1 + np.exp(-(lam - 0.12) * 14))  # мягкая мультяшная тень
    shade = rgb("7a55c8") * 0.75 + 0.2
    c = col * (shade + (1 - shade) * ks1[:, None])
    rim = np.clip(1 + n @ d, 0, 1) ** 3 * np.clip(nw[:, 0] * 0.9 + 0.2, 0, 1)
    c += (PINK - c) * np.clip(rim * 1.2, 0, 0.8)[:, None]
    img = np.zeros((size * size, 4))
    img[hit, :3], img[hit, 3] = np.clip(c, 0, 1), 1
    return img.reshape(size, size, 4)


def down(img, k):
    s = img.shape[0] // k
    b = img.reshape(s, k, s, k, 4)
    a = b[..., 3:].sum((1, 3))
    c = (b[..., :3] * b[..., 3:]).sum((1, 3)) / np.maximum(a, 1e-6)
    return np.concatenate([c, a / k**2], 2)


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
PAL = np.array([rgb(h) for h in "24143f 4a2f86 6f48bd 8d63dd c4a5fb f8f0ff ff7ac6 d1509f ffd97a".split()])


def pixelate(img, scale):
    s = img.shape[0]
    c = img[..., :3] + np.tile(BAYER, (s // 4, s // 4))[..., None] * 0.06
    i = ((c[:, :, None] - PAL) ** 2).sum(3).argmin(2)
    o = np.dstack([PAL[i], img[..., 3] > 0.5])
    return o.repeat(scale, 0).repeat(scale, 1)


def to_pil(a):
    return Image.fromarray((a * 255 + 0.5).astype("uint8"))


def job(frame):
    return to_pil(down(render(640, frame), 2)), to_pil(pixelate(down(render(288, frame), 3), 4))


if __name__ == "__main__":
    test = "--test" in sys.argv
    frames = [0, 4, 12, 22, 30, 42] if test else list(range(N))
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(job, frames))
    if test:
        sheet = Image.new("RGBA", (6 * 320, 320 + 384), "#0d1117")
        for i, (a, b) in enumerate(res):
            sheet.alpha_composite(a, (i * 320, 0))
            sheet.alpha_composite(b.resize((320, 320), 0), (i * 320, 350))
        sheet.save(sys.argv[-1])
    else:
        OUT.mkdir(exist_ok=True)
        for k, name in enumerate(("cat-smooth", "cat-pixel")):
            im = [r[k] for r in res]
            opt = {"lossless": True} if k else {"quality": 82}
            im[0].save(OUT / f"{name}.webp", save_all=True, append_images=im[1:], duration=80, loop=0, method=6, **opt)
            print(name, (OUT / f"{name}.webp").stat().st_size)
