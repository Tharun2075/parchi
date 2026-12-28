"""Page damage: stamps and blots on the paper, then camera/scanner geometry and optics. Seeded."""
import io
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INKS = {"violet": (86, 40, 150), "blue": (28, 52, 160), "red": (178, 30, 40), "green": (20, 110, 70)}


def _noise(g, size, cell, lo, hi):
    w, h = size
    small = g.uniform(lo, hi, (h // cell + 2, w // cell + 2)).astype(np.float32)
    return np.asarray(Image.fromarray(small, "F").resize((w, h), Image.BICUBIC))


def _ink(page, layer_alpha, colour, origin):
    """Multiply-blend an ink mask (0..1) onto the page at origin."""
    base = np.asarray(page).astype(np.float32)
    ah, aw = layer_alpha.shape
    x0, y0 = origin
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + aw, base.shape[1]), min(y0 + ah, base.shape[0])
    a = layer_alpha[ya - y0:yb - y0, xa - x0:xb - x0, None]
    c = np.array(colour, np.float32) / 255
    base[ya:yb, xa:xb] *= 1 - a * (1 - c)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def stamp(page, g, box, fontfile, text, date_text, strength):
    """Rubber stamp across part of a value. box = (x0,y0,x1,y1) in page pixels."""
    x0, y0, x1, y1 = box
    s = page.width / 1240
    round_ = g.random() < 0.4
    w, h = (int(230 * s), int(230 * s)) if round_ else (int(280 * s), int(108 * s))
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    big = ImageFont.truetype(fontfile, int(34 * s))
    small = ImageFont.truetype(fontfile, int(19 * s))
    if round_:
        d.ellipse([4, 4, w - 5, h - 5], outline=255, width=int(7 * s))
        d.ellipse([24 * s, 24 * s, w - 24 * s, h - 24 * s], outline=255, width=int(3 * s))
        d.text((w / 2, h / 2 - 16 * s), text, font=big, fill=255, anchor="mm")
        d.text((w / 2, h / 2 + 22 * s), date_text, font=small, fill=255, anchor="mm")
        d.text((w / 2, 48 * s), "ACCOUNTS", font=small, fill=255, anchor="mm")
    else:
        d.rounded_rectangle([3, 3, w - 4, h - 4], radius=int(14 * s), outline=255, width=int(6 * s))
        d.text((w / 2, h / 2 - 15 * s), text, font=big, fill=255, anchor="mm")
        d.text((w / 2, h / 2 + 27 * s), date_text, font=small, fill=255, anchor="mm")
    m = m.rotate(float(g.uniform(-24, 24)), expand=True, resample=Image.BICUBIC)
    a = np.asarray(m).astype(np.float32) / 255
    a = a * np.clip(_noise(g, m.size, 5, 0.35, 1.35), 0, 1) * np.clip(_noise(g, m.size, 40, 0.55, 1.25), 0, 1) * strength
    colour = list(INKS.values())[int(g.integers(3))]
    cx = (x0 + x1) / 2 + float(g.uniform(-0.3, 0.3)) * (x1 - x0)
    cy = (y0 + y1) / 2 + float(g.uniform(-22, 22)) * s
    cx = min(max(cx, m.width / 2 + 4), page.width - m.width / 2 - 4)
    return _ink(page, a, colour, (int(cx - m.width / 2), int(cy - m.height / 2)))


def blot(page, g, box):
    """Ink spill that hides a value completely (unreadable by construction). It stays within
    about a third of a line height of the box, so neighbouring rows remain readable."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    pad = int(bh) + 12
    w, h = int(bw) + 2 * pad, int(bh) + 2 * pad
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([pad - bh * 0.7, pad - bh * 0.2, pad + bw + bh * 0.7, pad + bh * 1.2], fill=255)
    d.rectangle([pad - 3, pad - 2, pad + bw + 3, pad + bh + 2], fill=255)
    for _ in range(38):
        cx = g.uniform(pad - bh * 0.4, pad + bw + bh * 0.4)
        cy = pad + bh / 2 + g.choice([-1, 1]) * g.uniform(0.3, 0.55) * bh
        r = g.uniform(0.08, 0.25) * bh
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.6))
    a = np.asarray(m).astype(np.float32) / 255 * np.clip(_noise(g, m.size, 11, 0.96, 1.04), 0, 1)
    return _ink(page, a, (16, 18, 44), (int(x0) - pad, int(y0) - pad))


# ---- geometry: everything is one homography original -> output, applied once
def _H_from_quad(src, dst):
    A, b = [], []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    return np.append(h, 1).reshape(3, 3)


def _warp(img, H, size, fill):
    inv = np.linalg.inv(H)
    inv /= inv[2, 2]
    return img.transform(size, Image.PERSPECTIVE, tuple(inv.ravel()[:8]), Image.BICUBIC, fillcolor=fill)


def map_box(H, box):
    x0, y0, x1, y1 = box
    p = H @ np.array([[x0, x1, x1, x0], [y0, y0, y1, y1], [1, 1, 1, 1]], float)
    p = p[:2] / p[2]
    return [float(p[0].min()), float(p[1].min()), float(p[0].max()), float(p[1].max())]


def _rot_H(w, h, deg):
    t = np.radians(deg)
    c, s = np.cos(t), np.sin(t)
    T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]], float)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)
    W, Hh = abs(w * c) + abs(h * s), abs(w * s) + abs(h * c)
    return np.array([[1, 0, W / 2], [0, 1, Hh / 2], [0, 0, 1]], float) @ R @ T, (int(W), int(Hh))


def _sensor(img, g, sigma):
    a = np.asarray(img).astype(np.float32)
    a += g.normal(0, sigma, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _motion(img, length, angle):
    a = np.asarray(img).astype(np.float32)
    acc = np.zeros_like(a)
    t = np.radians(angle)
    steps = int(length) + 1
    for k in np.linspace(-length / 2, length / 2, steps):
        acc += np.roll(a, (int(round(k * np.sin(t))), int(round(k * np.cos(t)))), axis=(0, 1))
    return Image.fromarray(np.clip(acc / steps, 0, 255).astype(np.uint8))


def _scale_to(img, H, f):
    size = (int(img.width * f), int(img.height * f))
    return img.resize(size, Image.LANCZOS if f > 0.6 else Image.BILINEAR), np.diag([size[0] / img.width, size[1] / img.height, 1]) @ H


def _desk(g, w, h):
    base = np.array([(104, 74, 48), (58, 60, 66), (142, 116, 86), (36, 52, 46)][int(g.integers(4))], np.float32)
    streak = _noise(g, (w // 12 + 2, h), 3, -1, 1)
    streak = np.asarray(Image.fromarray(streak.astype(np.float32), "F").resize((w, h), Image.BICUBIC))
    a = base + streak[..., None] * 16 + _noise(g, (w, h), 2, -9, 9)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def camera(page, g, mode, motion=None):
    """Returns (image, H original->image, jpeg quality, description)."""
    W, Hh = page.size
    H = np.eye(3)
    paper = page.getpixel((3, 3))
    if mode == "clean":
        return page, H, 92, "direct render"
    if mode == "scan":
        deg = float(g.uniform(-0.8, 0.8))
        H, size = _rot_H(W, Hh, deg)
        img = _warp(page, H, size, (236, 236, 232))
        a = np.asarray(img).astype(np.float32) * np.array([float(g.uniform(.95, .99)), float(g.uniform(.95, .985)), float(g.uniform(.92, .97))], np.float32)
        img = Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
        img, H = _scale_to(img, H, 0.85)
        return _sensor(img, g, 3.0), H, 80, f"light scan rot={deg:.1f}"
    if mode == "blur":
        deg = float(g.uniform(-1.2, 1.2))
        H, size = _rot_H(W, Hh, deg)
        img = _warp(page, H, size, paper)
        img, H = _scale_to(img, H, 0.85)
        if g.random() < 0.5:
            r = float(g.uniform(1.15, 1.65))
            img, desc = img.filter(ImageFilter.GaussianBlur(r)), f"defocus sigma={r:.1f}"
        else:
            ln, an = float(g.uniform(2.8, 4.2)), float(g.uniform(0, 180))
            ln = motion or ln  # per-page override; the random draw is kept so nothing else moves
            img, desc = _motion(img.filter(ImageFilter.GaussianBlur(0.7)), ln, an), f"motion blur {ln:.0f}px angle={an:.0f}"
        return _sensor(img, g, 3.5), H, 72, desc
    if mode == "lowres":
        deg = float(g.uniform(-1.5, 1.5))
        H, size = _rot_H(W, Hh, deg)
        img = _warp(page, H, size, paper)
        f = float(g.uniform(0.40, 0.50)) * (1.0 if W >= 1200 else 1.12)
        img, H = _scale_to(img, H, f)
        q = int(g.integers(48, 70))
        return _sensor(img, g, 3.0), H, q, f"low resolution width={img.width}px jpeg={q}"
    if mode == "photocopy":
        deg = float(g.uniform(-2.0, 2.0))
        H, size = _rot_H(W, Hh, deg)
        img = _warp(page.convert("L").convert("RGB"), H, size, (250, 250, 250)).convert("L")
        img, H = _scale_to(img, H, float(g.uniform(0.66, 0.78)))
        img = img.filter(ImageFilter.GaussianBlur(0.8))
        a = np.asarray(img).astype(np.float32)
        w, h = img.size
        ink = (255 - a) * np.clip(_noise(g, (w, h), int(g.integers(90, 170)), 0.74, 1.28), 0.7, 1.3)
        for _ in range(int(g.integers(1, 4))):
            x = int(g.integers(0, w - 40)); bw = int(g.integers(6, 34))
            ink[:, x:x + bw] *= float(g.uniform(0.68, 0.84))
        a = 255 - ink + g.normal(0, 14, ink.shape)
        black, white = float(g.uniform(70, 100)), float(g.uniform(196, 220))
        a = np.clip((a - black) / (white - black) * 255, 0, 255)
        dots = g.random(a.shape)
        a[dots < 0.0022] = 40
        yy, xx = np.mgrid[0:h, 0:w]
        edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        a -= np.clip((14 - edge) / 14, 0, 1) * 150
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGB"), H, 62, "second-generation photocopy"
    if mode == "rotated":
        deg = float(g.choice([-1, 1]) * g.uniform(3.5, 8.0))
        H, size = _rot_H(W, Hh, deg)
        img = _warp(page, H, size, (222, 222, 218))
        img, H = _scale_to(img, H, float(g.uniform(0.68, 0.76)))
        return _sensor(img.filter(ImageFilter.GaussianBlur(0.5)), g, 4.0), H, 70, f"skewed scan rot={deg:.1f}"
    if mode == "phone":
        cw, ch = int(W * 1.12), int(Hh * 1.1)
        mx, my = (cw - W) / 2, (ch - Hh) / 2
        j = lambda ax, ay: (float(g.uniform(-ax, ax)), float(g.uniform(-ay, ay)))
        inset = float(g.uniform(0.06, 0.13)) * W
        dst = [(mx + inset, my + inset * 0.3), (cw - mx - inset, my + inset * 0.3), (cw - mx, ch - my), (mx, ch - my)]
        dst = [(x + dx, y + dy) for (x, y), (dx, dy) in zip(dst, [j(W * .035, Hh * .025) for _ in range(4)])]
        H = _H_from_quad([(0, 0), (W, 0), (W, Hh), (0, Hh)], dst)
        desk = _desk(g, cw, ch)
        mask = _warp(Image.new("L", page.size, 255), H, (cw, ch), 0)
        desk.paste(_warp(page, H, (cw, ch), paper), (0, 0), mask)
        a = np.asarray(desk).astype(np.float32)
        yy, xx = np.mgrid[0:ch, 0:cw]
        t = np.radians(float(g.uniform(0, 360)))
        ramp = ((xx / cw - 0.5) * np.cos(t) + (yy / ch - 0.5) * np.sin(t))
        light = 0.82 - ramp * float(g.uniform(0.35, 0.55))
        # soft edge of the hand / phone shadow crossing the page
        sh = 1 / (1 + np.exp(-((xx - cw * g.uniform(0.3, 0.7)) * np.cos(t + 1.3) + (yy - ch * g.uniform(0.3, 0.7)) * np.sin(t + 1.3)) / 28))
        light *= 1 - float(g.uniform(0.2, 0.34)) * sh
        a *= np.clip(light, 0.3, 1.02)[..., None] * np.array([1.0, 0.96, 0.89], np.float32)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        img, H = _scale_to(img, H, float(g.uniform(0.7, 0.8)))
        img = img.filter(ImageFilter.GaussianBlur(float(g.uniform(0.6, 1.0))))
        return _sensor(img, g, 5.0), H, 68, "phone photo (perspective, shadow, warm light)"
    raise ValueError(mode)


def jpeg_bytes(img, quality):
    b = io.BytesIO()
    img.save(b, "JPEG", quality=quality, optimize=True)
    return b.getvalue()
