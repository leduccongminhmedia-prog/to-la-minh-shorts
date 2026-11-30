"""ket_logo.py - đoạn kết logo "Tớ Là Minh" (~6,3 giây) dùng cho mọi video (SKILL.md mục E).
    from ket_logo import outro_frame, OUTRO_DUR, OUTRO_SFX
    khung = outro_frame(t)        # ảnh PIL RGB 1080x1920, t tính từ lúc bắt đầu đoạn kết
    SFX += [(t0 + t, ten, db) for t, ten, db in OUTRO_SFX]      # t0 = giây bắt đầu đoạn kết trên video
Câu kết lời đọc bắt đầu ~0,4 s sau khi đoạn kết bắt đầu."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from rbx3d import Lighting, Camera, render, minh
from hieu_ung_chu import sprite, put, pop, emoji, ease, back, prog, clamp, PLUM

OUTRO_DUR = 6.3
OUTRO_SFX = [(0.08, "chuong", 0), (1.0, "bat_ra", 0), (1.4, "bat_ra", 0), (1.7, "bat_ra", 0), (2.0, "bat_ra", 0), (0.5, "lap_lanh", -6)]

_OUT = {}
def _outro_assets():
    if _OUT: return _OUT
    yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float32)
    r = np.sqrt((xx - 540) ** 2 + (yy - 760) ** 2) / 1300
    c0, c1 = np.array([28, 70, 170], np.float32), np.array([3, 7, 28], np.float32)
    _OUT["bg"] = (c0 * (1 - np.clip(r, 0, 1))[..., None] ** 0.8 + c1 * np.clip(r, 0, 1)[..., None] ** 0.8).astype(np.uint8)
    lg = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "logo_to_la_minh.png")).convert("RGBA"); n = lg.width
    yy2, xx2 = np.mgrid[0:n, 0:n].astype(np.float32); d = np.sqrt((xx2 - n / 2) ** 2 + (yy2 - n / 2) ** 2)
    a = np.clip((622 - d) / 6, 0, 1) * (np.array(lg.getchannel("A"), np.float32) / 255)
    lg.putalpha(Image.fromarray((a * 255).astype(np.uint8))); _OUT["logo"] = lg.resize((780, 780), Image.LANCZOS)
    g = Image.new("RGBA", (1100, 1100), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse((150, 150, 950, 950), fill=(70, 160, 255, 210))
    _OUT["glow"] = g.filter(ImageFilter.GaussianBlur(70))
    # Minh nhỏ ở góc (nền xanh lá rồi tách nền)
    lt = Lighting("day", zen=(0, 255, 0), hor=(0, 255, 0), clouds=0, haze=0.0)
    cam = Camera((2.0, 4.0, 10), (0, 3.3, 0), fov=40)
    im = render(cam, lt, minh((0, 0, 0), yaw=12, expr="wink", armR=88), ground=None, bloom=0, sunrays=0, vignette=0, grain=0,
                scale=0.6, shadow_res=1024).astype(np.float32)
    rr, gg, bb = im[..., 0], im[..., 1], im[..., 2]
    al = np.clip(1 - (gg - np.maximum(rr, bb) - 60) / 60, 0, 1)
    im[..., 1] = np.minimum(gg, np.maximum(rr, bb) + 25)       # bỏ ánh xanh lá ở viền
    mi = Image.fromarray(np.dstack([im, al * 255]).astype(np.uint8), "RGBA"); mi = mi.crop(mi.getbbox())
    _OUT["minh"] = mi.resize((int(mi.width * 380 / mi.height), 380), Image.LANCZOS)
    rng = np.random.default_rng(5)
    _OUT["sq"] = [(rng.uniform(0, 1080), rng.uniform(0, 2100), rng.uniform(26, 70), rng.uniform(60, 160), rng.uniform(0, 90)) for _ in range(18)]
    _OUT["cf"] = [(rng.uniform(-math.pi, 0), rng.uniform(500, 1300), rng.uniform(0, 6.3), rng.uniform(4, 14),
                   [(206, 32, 82), (255, 255, 255), (80, 170, 255), (255, 120, 190), (60, 230, 220)][i % 5]) for i in range(70)]
    _OUT["sp"] = [(rng.uniform(140, 940), rng.uniform(330, 1190), rng.uniform(0, 6.3), rng.uniform(18, 40)) for _ in range(14)]
    return _OUT

def _star(d, x, y, s, a):
    pts = [(x, y - s), (x + s * 0.22, y - s * 0.22), (x + s, y), (x + s * 0.22, y + s * 0.22), (x, y + s), (x - s * 0.22, y + s * 0.22),
           (x - s, y), (x - s * 0.22, y - s * 0.22)]
    d.polygon(pts, fill=(255, 255, 255, int(255 * a)))

def outro_frame(t):
    A = _outro_assets(); fr = Image.fromarray(A["bg"]).convert("RGBA")
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(14):                                            # tia sáng xoay
        a0 = math.radians(i * 360 / 14 + t * 14); a1 = a0 + math.radians(9)
        d.polygon([(540, 760), (540 + 2400 * math.cos(a0), 760 + 2400 * math.sin(a0)), (540 + 2400 * math.cos(a1), 760 + 2400 * math.sin(a1))],
                  fill=(90, 170, 255, 26))
    for x, y0, s, v, r0 in A["sq"]:                                # ô vuông trôi lên
        y = (y0 - t * v) % 2100 - 90; an = math.radians(r0 + t * 20)
        pts = [(x + s / 2 * math.cos(an + q * math.pi / 2) * 1.414, y + s / 2 * math.sin(an + q * math.pi / 2) * 1.414) for q in range(4)]
        d.polygon(pts, outline=(255, 255, 255, 110), width=4)
    fr.alpha_composite(lay)
    pulse = 1 + 0.06 * math.sin(t * 5)                             # hào quang
    put(fr, A["glow"], 540, 760, pulse * (0.4 + 0.6 * ease(prog(t, 0.0, 0.5))), 0, ease(prog(t, 0.0, 0.4)))
    u = prog(t, 0.0, 0.7)                                          # logo bật ra
    sc = back(u) * (1 + 0.015 * math.sin(2 * math.pi * t / 1.6)); rot = -25 * (1 - ease(u))
    lg = A["logo"]
    if 1.4 <= t <= 2.4:                                            # vệt sáng chéo
        arr = np.array(lg).astype(np.float32); hh, ww = arr.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww]
        dd = (xx + yy * 0.6) / (ww * 1.6) - (prog(t, 1.4, 1.0) * 1.3 - 0.15)
        band = np.exp(-(dd / 0.045) ** 2)[..., None] * 0.65 * (arr[..., 3:4] / 255)
        arr[..., :3] = arr[..., :3] * (1 - band) + 255 * band; lg = Image.fromarray(arr.astype(np.uint8), "RGBA")
    put(fr, lg, 540, 760, sc, rot, clamp(t / 0.05))
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y, ph, s in A["sp"]:                                    # lấp lánh
        a = max(0.0, math.sin(t * 3 + ph)) ** 3 * ease(prog(t, 0.5, 0.4)); _star(d, x, y, s, a)
    if t > 0.5:                                                    # pháo giấy
        tc = t - 0.5
        for an, v, rp, s, col in A["cf"]:
            x = 540 + math.cos(an) * v * tc; y = 760 + math.sin(an) * v * tc + 900 * tc * tc
            if y > 1980: continue
            rr = rp + tc * 8; dx, dy = s * math.cos(rr), s * 0.5 * math.sin(rr)
            d.polygon([(x - dx, y - dy - 4), (x + dx, y + dy - 4), (x + dx, y + dy + 4), (x - dx, y - dy + 4)], fill=col + (int(255 * (1 - prog(tc, 2.5, 1.0))),))
    fr.alpha_composite(lay)
    pop(fr, t, 1.0, sprite([("Hãy nhớ", (255, 255, 255)), ("FOLLOW", PLUM), ("nhé!", (255, 255, 255))], 84, 12), 540, 1290)
    for i, (e, t0) in enumerate((("👍", 1.4), ("❤️", 1.7), ("🔔", 2.0))):
        rot = 18 * math.sin((t - t0) * 18) * math.exp(-((t - t0) % 1.6) * 2.5) if e == "🔔" and t > t0 else 0
        pop(fr, t, t0, emoji(e, 120), 330 + i * 210, 1450, rot=rot)
    mt = ease(prog(t, 0.6, 0.5)); put(fr, A["minh"], 905, 1735 + 400 * (1 - mt) + 8 * math.sin(t * 3), 1.0, 0, mt)
    if t >= 0.08:                                                  # chớp trắng
        a = 0.75 * (1 - prog(t, 0.08, 0.3))
        if a > 0: fr.alpha_composite(Image.new("RGBA", fr.size, (255, 255, 255, int(255 * a))))
    return fr.convert("RGB")


