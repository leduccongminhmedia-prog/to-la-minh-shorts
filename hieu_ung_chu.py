"""hieu_ung_chu.py - chữ, emoji, nhãn tên bật ra trên khung hình (vẽ bằng PIL sau render).
    from hieu_ung_chu import sprite, put, pop, tag, scr, PLUM
    fr = Image.fromarray(render(...)).convert("RGBA")
    tag(fr, t, 0.2, "MINH", "HỔ", "🐯")                                   # nhãn tên: trắng + đỏ mận + emoji, bật ra lúc 0,2 s
    pop(fr, t, 0.1, sprite([("MEO!", PLUM)], 210, 14), 540, 400, rot=-8)  # chữ hiệu ứng bật ra
    pop(fr, t, 0.6, sprite([("@🐯", None), ("=", (255, 255, 255)), ("@🐱", None)], 110, 10), 540, 330)
sprite(): danh sách (chữ, màu) hoặc ("@emoji", None); box=(r,g,b,a) để có nền viên thuốc. Không dùng chữ màu vàng."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PLUM = (206, 32, 82)
FD = "/usr/share/fonts/opentype/inter/"; EMOF = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
_fc, _ec, _sc = {}, {}, {}
def font(name, size):
    if (name, size) not in _fc: _fc[(name, size)] = ImageFont.truetype(FD + name + ".otf", size)
    return _fc[(name, size)]

def emoji(e, h):
    if (e, h) not in _ec:
        f = ImageFont.truetype(EMOF, 109); im = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((20, 20), e, font=f, embedded_color=True)
        im = im.crop(im.getbbox()); _ec[(e, h)] = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return _ec[(e, h)]

def sprite(segs, size=84, stroke=10, box=None, emo_h=None):
    """segs: list of (text, colour) or ('@emoji', None). Returns RGBA sprite (cached). box: background pill colour."""
    key = (tuple(segs), size, stroke, box)
    if key in _sc: return _sc[key]
    f = font("InterDisplay-Black", size); eh = emo_h or int(size * 1.05); pad = stroke + 4
    ws = [emoji(t[1:], eh).width if t.startswith("@") else f.getlength(t) for t, _ in segs]
    gap = int(size * 0.18); W_ = int(sum(ws) + gap * (len(segs) - 1)) + 2 * pad; H_ = int(max(size * 1.35, eh + 10)) + 2 * pad
    bx = int(size * 0.55) if box else 0; bh = int(size * 0.35) if box else 0
    im = Image.new("RGBA", (W_ + 2 * bx, H_ + 2 * bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if box:
        d.rounded_rectangle((4, 4, im.width - 5, im.height - 5), radius=im.height // 2, fill=box, outline=(255, 255, 255, 255), width=6)
    x = bx + pad; cy = im.height / 2
    for (t, col), w in zip(segs, ws):
        if t.startswith("@"):
            e = emoji(t[1:], eh); im.alpha_composite(e, (int(x), int(cy - e.height / 2)))
        else:
            d.text((x, cy), t, font=f, fill=col + (255,), anchor="lm", stroke_width=stroke, stroke_fill=(10, 10, 14, 255))
        x += w + gap
    _sc[key] = im; return im

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d)
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, s=1.9): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

def put(fr, spr, cx, cy, sc=1.0, rot=0.0, a=1.0):
    if sc <= 0.02 or a <= 0.01: return
    s = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.LANCZOS)
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 0.999: s.putalpha(s.getchannel("A").point(lambda v: int(v * a)))
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); lay.paste(s, (int(cx - s.width / 2), int(cy - s.height / 2)), s)
    fr.alpha_composite(lay)

def pop(fr, t, t0, spr, cx, cy, rot=0.0, dur=0.35, out=None, sc=1.0):
    if t < t0: return
    a = 1.0 if out is None else 1 - prog(t, out, 0.2)
    put(fr, spr, cx, cy, sc * back(prog(t, t0, dur)), rot, a * clamp((t - t0) / 0.06))

def tag(fr, t, t0, name, animal, emo):
    pop(fr, t, t0, sprite([(name + " –", (255, 255, 255)), (animal, PLUM), ("@" + emo, None)], 74, 8, box=(18, 20, 32, 225)), 540, 300)

def scr(cam, p):
    (x, y), z = cam.project(np.asarray(p, float)); return float(x), float(y)


