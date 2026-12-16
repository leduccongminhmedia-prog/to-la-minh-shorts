import math
from PIL import Image, ImageDraw
from PIL import ImageFont
W = 1080
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, d): return clamp((t - a) / d)
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
_fc = {}
def F(name, size):
    if (name, size) not in _fc: _fc[(name, size)] = ImageFont.truetype("/usr/share/fonts/opentype/inter/" + name + ".otf", size)
    return _fc[(name, size)]

PLUM = (206, 32, 82)          # đỏ mận
SUB_Y = 1240                  # thấp hơn giữa khung một chút (~65% chiều cao)
MAXW = 4                      # tối đa 4 chữ, 1 dòng
K = 1 / 1.15                  # giọng đã tăng tốc 1.15x (chế độ Việt Nam); ghep_giong.py đặt lại theo chế độ

def _sizes(n):
    m = math.ceil(n / MAXW); base, extra = divmod(n, m)
    return [base + (1 if i < extra else 0) for i in range(m)]

PUNCT = ",.;:!?…\"“”‘’()"       # phụ đề không có dấu câu; dấu thanh và dấu mũ/móc của chữ giữ nguyên
def _clean(w):
    return "".join(c for c in w if c not in PUNCT)

def build(lines, scene_starts):
    """lines: (target_start, [(src_s, src_e), ...], "phần 1 | phần 2") -> [(t0, t1, chunk)]"""
    out = []
    for t, segs, text in lines:
        parts = [[w for w in (_clean(x) for x in p.split()) if w] for p in text.split("|")]
        s0 = segs[0][0]
        for (ss, se), words in zip(segs, parts):
            a, b = t + (ss - s0) * K, t + (se - s0) * K
            if "/" in words:   # ngắt cụm thủ công: "cậu bé / *tốt* *bụng* ấy"
                chunks = [c.split() for c in " ".join(words).split("/") if c.split()]
            else:
                chunks, i0 = [], 0
                for n in _sizes(len(words)): chunks.append(words[i0:i0 + n]); i0 += n
            nw, pos = sum(len(c) for c in chunks), 0
            for ch in chunks:
                c0 = a + (b - a) * pos / nw; pos += len(ch)
                out.append([c0 - 0.05, None, " ".join(ch), b])
    for i, c in enumerate(out):
        nxt = out[i + 1][0] if i + 1 < len(out) else 1e9
        end = min(nxt, c[3] + 0.6) if nxt - c[3] > 0.7 else nxt
        cut = min([s for s in scene_starts if s > c[0]] + [1e9]) - 0.12
        c[1] = min(end, cut)
    return [(c[0], c[1], c[2]) for c in out]

def draw(frame, gt, subs, y=SUB_Y):
    for t0, t1, text in subs:
        if not (t0 <= gt < t1): continue
        a = ease(prog(gt, t0, 0.08)) * (1 - prog(gt, t1 - 0.06, 0.06))
        if a <= 0.003: continue
        pop = 1 + 0.12 * (1 - ease(prog(gt, t0, 0.14)))
        words = [(w.replace("*", ""), w.startswith("*")) for w in text.split()]   # "*lâm*." -> "lâm." tô đỏ mận
        size = 76
        while True:
            f = F("InterDisplay-Black", int(size * pop))
            sp = f.getlength(" ")
            ws = [f.getlength(w) for w, _ in words]
            tw = sum(ws) + sp * (len(words) - 1)
            if tw <= 980 or size <= 40: break
            size -= 4
        lay = Image.new("RGBA", frame.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        x = W / 2 - tw / 2
        for (w, hl), ww in zip(words, ws):
            d.text((x, y), w, font=f, fill=(PLUM if hl else (255, 255, 255)) + (255,), anchor="lm", stroke_width=10, stroke_fill=(10, 10, 14, 255))
            x += ww + sp
        if a < 0.997: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        frame.alpha_composite(lay)
