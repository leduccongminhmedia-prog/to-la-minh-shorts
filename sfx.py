"""sfx.py - thư viện hiệu ứng âm thanh của kênh Tớ Là Minh (tự tổng hợp bằng numpy/scipy, không tải từ đâu).

Tạo lại thư viện:   python3 sfx.py            -> assets/sfx/<tên>.wav (44.1 kHz mono) + assets/sfx/danh_sach.md
Trang nghe thử:     python3 sfx.py html       -> assets/sfx/nghe_thu.html (mở trên điện thoại, bấm để nghe)
Dùng trong tập:
    import sfx
    SFX = [(0.0, "luot"), (2.4, "dong_xu", -3), (5.1, "nhun"), (9.8, "chot_hai", -2),
           (3.0, "meo", 0, 0.0, +2),                 # (giây, tên, dB, pan -1..1, cao độ nửa cung)
           dict(t=0, ten="mua", db=-6, dai=12.0)]    # tiếng nền: lặp/cắt cho đủ 12 giây, có fade
    sfx.mix(SFX, DUR, "sfx.wav")
Tên dùng được: tên tiếng Anh (khóa trong LIB) hoặc tên tiếng Việt (VI). File thật của người dùng đặt trong
assets/sfx_that/<tên>.wav|mp3 dùng bằng đúng tên (vd. meo_that, luot_that, ka_ching_that; danh mục: assets/sfx_that/NGUON.md).
PREFER_REAL = True: gọi tên thường (vd. "luot", "meo", "ka_ching") mà có bản thật "<tên>_that" thì tự dùng bản thật."""
import os, sys, glob, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve, resample

SR = 44100
_HERE = os.path.dirname(os.path.abspath(__file__))
SFX_DIR = os.path.join(_HERE, "assets", "sfx")
REAL_DIR = os.path.join(_HERE, "assets", "sfx_that")
RNG = np.random.default_rng(5)
PREFER_REAL = True


# ====================================================================== công cụ tổng hợp
def _t(d): return np.arange(int(d * SR)) / SR
def _n(d): return int(d * SR)
def _env(n, a=0.005, r=None, curve=4.0):
    t = np.linspace(0, 1, n); e = np.minimum(1, t * n / SR / max(a, 1e-4))
    return e * (np.exp(-curve * t) if r is None else np.clip(1 - t, 0, 1) ** r)
def _adsr(d, a=0.01, dc=0.1, s=0.7, r=0.2):
    n = _n(d); t = _t(d); e = np.ones(n) * s
    e[t < a] = t[t < a] / a
    m = (t >= a) & (t < a + dc); e[m] = 1 - (1 - s) * (t[m] - a) / dc
    m = t > d - r; e[m] *= np.clip((d - t[m]) / r, 0, 1)
    return e
def _bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [max(lo, 10) / (SR / 2), min(hi / (SR / 2), 0.99)], btype="band", output="sos"), x)
def _lp(x, f, order=2): return sosfilt(butter(order, min(f / (SR / 2), 0.99), output="sos"), x)
def _hp(x, f, order=2): return sosfilt(butter(order, f / (SR / 2), btype="high", output="sos"), x)
def _ph(f, d):
    f = np.broadcast_to(np.asarray(f, float), (_n(d),)); return 2 * np.pi * np.cumsum(f) / SR
def _sin(f, d): return np.sin(_ph(f, d))
def _saw(f, d): p = _ph(f, d) / (2 * np.pi); return 2 * (p % 1) - 1
def _sq(f, d, duty=0.5): p = _ph(f, d) / (2 * np.pi); return np.where(p % 1 < duty, 1.0, -1.0)
def _tri(f, d): return 2 * np.abs(_saw(f, d)) - 1
def _sweep(f0, f1, d, kind="exp"):
    t = _t(d); f = f0 * (f1 / f0) ** (t / d) if kind == "exp" else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def _noise(d): return RNG.standard_normal(_n(d))
def _tone(f, d, partials=((1, 1.0),), decay=6.0):
    t = _t(d); x = sum(a * np.sin(2 * np.pi * f * k * t) for k, a in partials)
    return x * np.exp(-decay * t)
def _bellt(f, d, ratios=((1, 1), (2.0, 0.5), (3.01, 0.25), (4.2, 0.15)), decay=2.5):
    t = _t(d); return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-decay * t * (1 + 0.6 * r)) for r, a in ratios)
def _cat(*xs): return np.concatenate(xs)
def _pad(x, d): return np.pad(x, (0, max(0, _n(d) - len(x))))
def _pan(x, p=0.0): return np.stack([x * np.sqrt((1 - p) / 2), x * np.sqrt((1 + p) / 2)], 1) * np.sqrt(2)
def _at(d, *items):
    """Đặt các đoạn vào khung dài d: items = (giây, mảng, hệ số)."""
    out = np.zeros(_n(d))
    for s, x, g in items:
        i = int(s * SR); e = min(len(out), i + len(x))
        if i < len(out): out[i:e] += x[:e - i] * g
    return out
def _rev(x, t60=0.8, wet=0.25, tone=5000, tail=None):
    """Hồi âm (phòng) bằng nhân chập với nhiễu suy giảm."""
    tail = tail or t60; ir = RNG.standard_normal(_n(tail)) * np.exp(-6.9 * _t(tail) / t60)
    ir = _lp(ir, tone); ir /= np.sqrt((ir ** 2).sum()) + 1e-9
    xx = np.concatenate([x, np.zeros(len(ir))]); y = np.zeros(len(xx)); c = fftconvolve(x, ir); y[:len(c)] = c[:len(xx)]
    return xx * (1 - wet * 0.5) + y * wet * (np.abs(x).max() / (np.abs(y).max() + 1e-9))
def _svf(x, fc, q=0.2, mode="bp"):
    """Lọc biến thiên theo thời gian (state-variable). fc: số hoặc mảng cùng độ dài x."""
    fc = np.broadcast_to(np.asarray(fc, float), x.shape); f = 2 * np.sin(np.pi * np.minimum(fc, SR / 6.5) / SR)
    low = band = 0.0; out = np.empty_like(x); bp = mode == "bp"
    for i in range(len(x)):
        low += f[i] * band; high = x[i] - low - q * band; band += f[i] * high
        out[i] = band if bp else low
    return out
def _formants(src, fs, q=0.12):
    """fs: list of (fc hoặc mảng fc, hệ số)."""
    return sum(_svf(src, fc, q) * g for fc, g in fs)
def _glide(points, d):
    """Đường cong tần số qua các điểm (giây, Hz)."""
    t = _t(d); xs, ys = zip(*points); return np.interp(t, xs, ys)
def _vib(d, rate=6, depth=0.02): return 1 + depth * np.sin(2 * np.pi * rate * _t(d))
def _ks(f, d, damp=0.996):
    """Dây gảy Karplus-Strong."""
    n = _n(d); p = max(2, int(SR / f)); buf = RNG.uniform(-1, 1, p); out = np.empty(n)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = damp * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return out
def _fade(x, a=0.005, r=0.02):
    x = x.copy(); na, nr = max(1, _n(a)), max(1, _n(r))
    x[:na] *= np.linspace(0, 1, na); x[-nr:] *= np.linspace(1, 0, nr); return x
def _pitch(x, semis):
    if not semis: return x
    return resample(x, max(16, int(len(x) / 2 ** (semis / 12))))


# ====================================================================== 1. CHUYỂN CẢNH, MÁY QUAY
def whoosh(d=0.5):
    n = _noise(d); out = np.zeros_like(n); seg = 256
    for i in range(0, len(n), seg):
        u = i / len(n); fc = 300 + 2600 * np.sin(np.pi * u) ** 1.5
        out[i:i + seg] = _bp(n[max(0, i - 2048):i + seg], fc * 0.6, fc * 1.6)[-len(n[i:i + seg]):]
    return out * np.sin(np.pi * np.linspace(0, 1, len(n))) ** 1.6
def swoosh(): return whoosh(0.26)
def zoom(): return _sweep(180, 1400, 0.22) * _env(_n(0.22), 0.01, r=0.6) * 0.6 + whoosh(0.22) * 0.5
def whoosh_low():
    d = 0.8; w = whoosh(d); u = np.linspace(0, 1, _n(d))
    sub = _sin(55 + 30 * u, d) * np.sin(np.pi * u) ** 2
    return _lp(w, 1200) * 1.2 + sub * 0.6
def swish_double(): return _at(0.5, (0, whoosh(0.2), 1), (0.17, whoosh(0.22), 0.9))
def reverse_cymbal():
    x = cymbal()[:_n(1.4)][::-1] * np.linspace(0, 1, _n(1.4)) ** 1.5
    return _fade(x, 0.01, 0.01)
def impact():
    d = 1.6; t = _t(d)
    boom = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-5 * t) + 32) / SR) * np.exp(-3 * t)
    crack = _lp(_noise(d), 3000) * np.exp(-30 * t)
    return _rev(boom + crack * 0.6, 1.2, 0.35, 2500)
def slam_zoom(): return _at(0.9, (0, zoom(), 0.8), (0.16, impact()[:_n(0.74)], 1.0))
def glitch():
    d = 0.5; out = np.zeros(_n(d)); i = 0
    while i < len(out):
        L = int(RNG.uniform(0.012, 0.05) * SR); k = RNG.integers(3)
        seg = (_sq(RNG.uniform(200, 2000), L / SR) if k == 0 else _noise(L / SR) * 0.7 if k == 1 else np.zeros(L))
        out[i:i + L] = seg[:len(out) - i] * RNG.uniform(0.3, 1); i += L
    return _hp(out, 150)
def tape_stop():
    d = 0.7; u = np.linspace(0, 1, _n(d)); f = (1 - u) ** 2
    x = _saw(220 * f, d) * 0.5 + _saw(330 * f, d) * 0.3 + _saw(110 * f, d) * 0.4
    return _lp(x, 2500) * (1 - u) ** 0.5
def rewind():
    d = 0.9; t = _t(d); f = 1800 * (1 + 0.5 * np.sin(2 * np.pi * 23 * t)) * (1 - 0.5 * t / d)
    return _lp(_saw(f, d), 4000) * 0.4 * _env(len(t), 0.02, r=0.4) + _bp(_noise(d), 2000, 6000) * 0.15
def camera_shutter():
    c1 = _hp(_noise(0.02), 2500) * _env(_n(0.02), 0.0005, curve=10)
    c2 = _bp(_noise(0.05), 600, 5000) * _env(_n(0.05), 0.001, curve=8)
    return _at(0.25, (0, c1, 1), (0.01, _bp(_noise(0.06), 200, 1500) * _env(_n(0.06), 0.002, curve=6), 0.6), (0.09, c2, 0.9))
def flash():
    d = 0.8; return _at(d, (0, _hp(_noise(0.3), 3000) * _env(_n(0.3), 0.003, curve=10), 0.7),
                       (0, _sweep(800, 4000, 0.15) * _env(_n(0.15), 0.005, r=1), 0.3), (0.05, sparkle()[:_n(0.75)], 0.6))


# ====================================================================== 2. CHỮ, GIAO DIỆN, ĐIỂM THƯỞNG
def pop(): x = _sweep(900, 260, 0.07) * _env(_n(0.07), 0.002, curve=5); return _cat(x, np.zeros(800))
def pop2(): x = _sweep(1500, 520, 0.05) * _env(_n(0.05), 0.001, curve=5); return _cat(x, np.zeros(600))
def bubble(): return _cat(_sweep(300, 1300, 0.09) * _env(_n(0.09), 0.003, curve=3), np.zeros(800))
def click(): return _hp(_noise(0.012), 2000) * _env(_n(0.012), 0.0005, curve=8)
def typewriter():
    items = []; t = 0.0
    for i in range(9):
        k = _bp(_noise(0.025), 1500, 6000) * _env(_n(0.025), 0.0005, curve=9) + _sin(180, 0.025) * _env(_n(0.025), 0.001, curve=12) * 0.5
        items.append((t, k, RNG.uniform(0.6, 1))); t += RNG.uniform(0.06, 0.12)
    items.append((t + 0.08, _bellt(2600, 0.6, decay=5), 0.35))
    return _at(t + 0.7, *items)
def notification(): return _rev(_at(0.7, (0, _bellt(880, 0.5, decay=6), 0.7), (0.12, _bellt(1320, 0.55, decay=5), 0.8)), 0.4, 0.2)
def message():
    a = _sweep(420, 900, 0.07) * _env(_n(0.07), 0.003, r=1); b = _sweep(650, 1300, 0.08) * _env(_n(0.08), 0.003, r=1)
    return _rev(_at(0.3, (0, a, 0.8), (0.08, b, 0.8)), 0.25, 0.2)
def ui_select(): return _lp(_sq(1200, 0.035), 4000) * _env(_n(0.035), 0.001, curve=4) * 0.6
def swipe(): return whoosh(0.15) * 0.8
def counter():
    items = [(i * 0.045, _tone(800 * 2 ** (i / 24), 0.03, decay=40), 0.7) for i in range(18)]
    return _at(0.9, *items, (18 * 0.045, _bellt(1600, 0.4, decay=6), 0.5))
def ding(): return _tone(1760, 1.2, ((1, 1), (2.76, 0.35), (5.4, 0.12)), decay=3.5)
def correct():
    items = [(i * 0.07, _bellt(f, 0.6, ((1, 1), (2, 0.3), (3, 0.1)), decay=5), 0.6) for i, f in enumerate((523, 659, 784, 1047))]
    return _rev(_at(1.0, *items), 0.5, 0.2)
def error():
    t = _t(0.5); sq = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 156 * t)) * 0.5
    return _lp(sq, 1800) * _env(len(t), 0.005, r=0.5) * 0.5
def buzzer():
    d = 0.9; return _lp(_saw(110, d) + _saw(117, d) + _sq(55, d) * 0.5, 1600) * _adsr(d, 0.01, 0.05, 0.9, 0.08) * 0.4
def level_up():
    notes = (523, 659, 784, 1047, 1319, 1568, 2093)
    items = [(i * 0.055, _lp(_sq(f, 0.09, 0.25), 6000) * _env(_n(0.09), 0.002, curve=3), 0.4) for i, f in enumerate(notes)]
    return _at(0.9, *items, (7 * 0.055, _lp(_sq(2093, 0.4, 0.25), 6000) * _env(_n(0.4), 0.002, curve=4), 0.35))
def power_up():
    d = 0.9; t = _t(d); f = 200 * (8 ** (t / d)) * (1 + 0.08 * np.sign(np.sin(2 * np.pi * 18 * t)))
    return _at(1.1, (0, _lp(_sq(f, d, 0.3), 5000) * _env(len(t), 0.01, r=0.3) * 0.5, 1), (0.6, sparkle()[:_n(0.5)], 0.6))
def power_down():
    d = 1.0; t = _t(d); f = 1200 * (0.1 ** (t / d)) * (1 + 0.08 * np.sign(np.sin(2 * np.pi * 14 * t)))
    return _lp(_sq(f, d, 0.3), 4000) * _env(len(t), 0.01, r=0.6) * 0.5
def coin():
    a = _tone(988, 0.08, ((1, 1), (2, 0.3), (3, 0.15)), decay=8)
    b = _tone(1319, 0.42, ((1, 1), (2, 0.3), (3, 0.15)), decay=7)
    return _cat(a, b) * 0.8
def coins_many():
    c = coin(); items = [(RNG.uniform(0, 1.1), _pitch(c, RNG.integers(-3, 5)), RNG.uniform(0.3, 0.8)) for _ in range(14)]
    return _at(1.7, *items)
def cash_register():
    clunk = _bp(_noise(0.08), 200, 2000) * _env(_n(0.08), 0.001, curve=8) + _sin(140, 0.08) * _env(_n(0.08), 0.001, curve=10)
    ring = _bellt(2350, 1.2, ((1, 1), (1.5, 0.6), (2.76, 0.3)), decay=2.5) + _bellt(3130, 1.2, decay=3) * 0.5
    return _at(1.5, (0, clunk, 1), (0.05, click(), 0.6), (0.14, ring, 0.6))
def sparkle():
    out = np.zeros(_n(0.9))
    for i in range(14):
        f = RNG.uniform(2500, 6000); st = int(RNG.uniform(0, 0.6) * SR)
        x = _tone(f, 0.25, ((1, 1), (2, 0.2)), decay=14) * RNG.uniform(0.3, 1); out[st:st + len(x)] += x[:len(out) - st]
    return out * 0.6
def magic(): return sparkle() * 0.7 + _pad(_sweep(600, 2400, 0.5) * _env(_n(0.5), 0.05, r=1.5) * 0.25, 0.9)
def twinkle():
    notes = (1047, 1175, 1319, 1568, 1760, 2093, 2349, 2637)
    return _rev(_at(1.0, *[(i * 0.05, _bellt(f, 0.5, decay=6), 0.4) for i, f in enumerate(notes)]), 0.7, 0.3)


# ====================================================================== 3. HÀI HƯỚC
def boing():
    t = _t(0.6); f = 220 * (1 + 0.6 * np.exp(-6 * t) * np.sin(2 * np.pi * 14 * t)) * (1 + 0.5 * np.exp(-8 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-4 * t)
def boing_big():
    t = _t(1.0); f = 110 * (1 + 0.7 * np.exp(-4 * t) * np.sin(2 * np.pi * 11 * t)) * (1 + 0.6 * np.exp(-6 * t))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(2 * np.pi * np.cumsum(2 * f) / SR)
    return x * np.exp(-3 * t)
def spring():
    d = 1.2; t = _t(d); f = 320 * (1 + 0.25 * np.sin(2 * np.pi * 22 * t) * np.exp(-2.5 * t))
    x = sum(a * np.sin(2 * np.pi * np.cumsum(f * r) / SR) for r, a in ((1, 1), (2.7, 0.4), (5.1, 0.2)))
    return x * np.exp(-3 * t)
def slide_up(): d = 0.6; return (_sin(_glide([(0, 380), (d, 1600)], d) * _vib(d, 7, 0.015), d) + _bp(_noise(d), 1000, 3000) * 0.05) * _adsr(d, 0.03, 0.05, 0.9, 0.08)
def slide_down(): d = 0.6; return (_sin(_glide([(0, 1600), (d, 360)], d) * _vib(d, 7, 0.015), d) + _bp(_noise(d), 1000, 3000) * 0.05) * _adsr(d, 0.03, 0.05, 0.9, 0.08)
def _honk1():
    d = 0.2; f = _glide([(0, 330), (d, 290)], d); src = _saw(f, d) + 0.5 * _sq(f, d)
    return _formants(src, [(900, 1.0), (1600, 0.6), (2600, 0.3)], q=0.25) * _adsr(d, 0.01, 0.03, 0.85, 0.05)
def honk(): h = _honk1(); return _at(0.55, (0, h, 1), (0.26, h, 1))
def squeak():
    d = 0.18; f = _glide([(0, 1800), (0.06, 2700), (d, 1700)], d)
    return (_sin(f, d) + 0.3 * _sin(2 * f, d)) * _adsr(d, 0.01, 0.02, 0.9, 0.04)
def slip(): return _at(0.9, (0, slide_up()[:_n(0.35)] * np.linspace(1, 0.5, _n(0.35)), 0.8), (0.42, thud(), 1.0))
def splat():
    d = 0.4; n = _noise(d); f = _glide([(0, 2500), (d, 250)], d)
    return _svf(n, f, 0.3) * _env(_n(d), 0.002, curve=6) * 0.6 + _lp(n, 300) * _env(_n(d), 0.001, curve=12) * 0.6
def cartoon_run():
    items = [(i * 0.05, _lp(_sq(700 + 60 * (i % 2), 0.03), 3000) * _env(_n(0.03), 0.002, curve=3), 0.4) for i in range(12)]
    return _at(1.0, *items, (0.6, zip_away(), 0.9))
def zip_away(): d = 0.25; return _sweep(300, 3200, d) * _env(_n(d), 0.005, r=1) * 0.6 + whoosh(d) * 0.5
def tiptoe():
    items = []
    for i, f in enumerate((392, 494, 392, 494)):
        items.append((i * 0.28, _ks(f, 0.25, 0.99), 0.8))
    return _at(1.2, *items)
def crickets():
    d = 3.0; out = np.zeros(_n(d))
    for s in np.arange(0.1, d - 0.2, 0.55):
        for j in range(3):
            L = 0.03; x = _sin(4600, L) * _env(_n(L), 0.003, r=1)
            i = int((s + j * 0.045) * SR); out[i:i + len(x)] += x * 0.5
    return out
def wobble(): d = 0.9; t = _t(d); f = 300 * (1 + 0.35 * np.sin(2 * np.pi * 8 * t) * np.exp(-2 * t)); return _sin(f, d) * np.exp(-2.5 * t)
def blink(): return _tone(2400, 0.06, ((1, 1), (2, 0.2)), decay=50)
def drum_roll():
    d = 1.8; items = []; t = 0.0
    while t < 1.5:
        a = 0.25 + 0.75 * t / 1.5
        items.append((t, _bp(_noise(0.04), 800, 6000) * _env(_n(0.04), 0.001, curve=7) + _sin(190, 0.04) * _env(_n(0.04), 0.001, curve=10) * 0.5, a))
        t += 0.04
    return _at(d + 1.5, *items, (1.5, cymbal()[:_n(1.8)], 0.8), (1.5, thud(), 0.7))
def cymbal():
    d = 2.2; t = _t(d); n = _hp(_noise(d), 5000) * np.exp(-2.2 * t)
    met = sum(np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) for f in (3400, 4570, 5310, 6860, 8120)) * np.exp(-3 * t) * 0.15
    return n * 0.7 + met
def rimshot():
    def tom(f): t = _t(0.25); return np.sin(2 * np.pi * np.cumsum(f * (1 + np.exp(-30 * t))) / SR) * np.exp(-12 * t)
    cym = _hp(_noise(1.0), 6000) * np.exp(-4 * _t(1.0)) * 0.5
    return _at(1.5, (0, tom(180), 1), (0.18, tom(120), 1), (0.4, cym, 1))
def sad_trombone():
    out = []
    for f, d in ((392, 0.35), (370, 0.35), (349, 0.35), (330, 0.9)):
        t = _t(d); vib = 1 + (0.02 * np.sin(2 * np.pi * 6 * t) if d > 0.5 else 0)
        x = sum(np.sin(2 * np.pi * np.cumsum(f * k * vib) / SR) / k for k in (1, 2, 3, 4))
        out.append(_lp(x, 1500) * _env(len(t), 0.03, r=0.8) * 0.5)
    return _cat(*out)
def tada():
    items = [(i * 0.07, _tone(f, 1.0, ((1, 1), (2, 0.4), (3, 0.2)), decay=3), 0.4) for i, f in enumerate((523, 659, 784, 1047))]
    return _at(1.4, *items)
def applause():
    d = 3.0; out = np.zeros(_n(d))
    for _ in range(140):
        s = RNG.uniform(0, d - 0.05); c = _bp(_noise(0.02), RNG.uniform(700, 1200), RNG.uniform(2500, 4500)) * _env(_n(0.02), 0.0005, curve=9)
        i = int(s * SR); out[i:i + len(c)] += c * RNG.uniform(0.3, 1)
    u = np.linspace(0, 1, len(out)); return out * np.minimum(1, u * 8) * np.minimum(1, (1 - u) * 2.5)
def _brass(f, d, br=1800):
    src = _saw(f * _vib(d, 5, 0.006), d) + 0.6 * _saw(f * 1.003, d)
    return _lp(src, br, 2) * _adsr(d, 0.03, 0.1, 0.8, 0.15)
def dun_dun():
    ch = lambda f, d: _brass(f, d) + _brass(f * 1.5, d) * 0.5 + _brass(f / 2, d) * 0.7
    return _rev(_at(2.2, (0, ch(164.8, 0.25), 0.5), (0.35, ch(164.8, 0.25), 0.5), (0.75, ch(130.8, 1.3), 0.6)), 1.0, 0.3, 3000)
def suspense():
    d = 3.0; trem = 0.6 + 0.4 * np.sin(2 * np.pi * 11 * _t(d)) ** 2
    x = sum(_lp(_saw(f * _vib(d, 5.5, 0.004), d), 1400) for f in (110, 116.5, 164.8))
    return x * trem * np.linspace(0.1, 1, _n(d)) ** 1.5 * 0.4
def horror_sting():
    d = 1.6; t = _t(d); hi = sum(_saw(f * _vib(d, 9, 0.01), d) for f in (1760, 1865, 2489)) * np.exp(-2.5 * t)
    return _rev(_hp(hi, 900) * 0.3 + impact()[:_n(d)] * 0.8, 1.2, 0.35)
def mystery():
    notes = (440, 523, 659, 831, 659, 523)
    return _rev(_at(1.8, *[(i * 0.17, _bellt(f * 2, 0.8, decay=4), 0.5) for i, f in enumerate(notes)]), 1.6, 0.45)
def question():
    d = 0.45; f = _glide([(0, 380), (0.18, 380), (0.24, 560), (d, 640)], d)
    return _formants(_saw(f, d), [(700, 1.0), (1200, 0.5)], 0.2) * _adsr(d, 0.02, 0.05, 0.8, 0.1) * 0.8
def surprise():
    d = 0.9; x = sum(_brass(f, d, 3000) for f in (261.6, 329.6, 392, 523.3)) + _bp(_noise(d), 300, 4000) * _env(_n(d), 0.002, curve=20)
    return _rev(x * _env(_n(d), 0.003, curve=4), 1.0, 0.35)
def gulp(): return _cat(_sweep(500, 180, 0.12) * _env(_n(0.12), 0.005, curve=4), np.zeros(1500)) * 0.8
def scratch():
    t = _t(0.45); rate = 1 + 0.9 * np.sin(2 * np.pi * 3.5 * t)
    return _bp(_noise(0.45), 600, 3500) * np.abs(rate) * np.exp(-2 * t) + np.sin(2 * np.pi * np.cumsum(300 * rate) / SR) * 0.3 * np.exp(-3 * t)


# ====================================================================== 4. HÀNH ĐỘNG, ĐỒ VẬT
def thud():
    t = _t(0.35); x = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-6 * t) + 45) / SR) * np.exp(-9 * t)
    return x + _lp(_noise(0.35), 400) * np.exp(-25 * t) * 0.5
def punch(): return thud() * 0.8 + _bp(_noise(0.35), 800, 4000) * np.exp(-30 * _t(0.35)) * 0.6
def kick(): return _at(0.5, (0, swoosh()[:_n(0.12)], 0.5), (0.1, punch(), 1.0))
def slap():
    d = 0.25; t = _t(d); return _hp(_noise(d), 1500) * np.exp(-45 * t) + _sin(320, d) * np.exp(-30 * t) * 0.3
def jump(): d = 0.18; return _sin(_glide([(0, 280), (d, 950)], d), d) * _env(_n(d), 0.003, r=0.8) * 0.8
def land():
    t = _t(0.3); return np.sin(2 * np.pi * np.cumsum(70 * np.exp(-8 * t) + 40) / SR) * np.exp(-14 * t) + _bp(_noise(0.3), 200, 2000) * np.exp(-20 * t) * 0.4
def explosion():
    d = 2.5; t = _t(d); body = _lp(_noise(d), 700) * np.exp(-1.8 * t)
    sub = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-3 * t) + 28) / SR) * np.exp(-2 * t)
    crack = np.zeros(_n(d))
    for _ in range(40):
        i = int(RNG.uniform(0.05, 1.6) * SR); c = _hp(_noise(0.01), 2000) * np.exp(-200 * _t(0.01)); crack[i:i + len(c)] += c * RNG.uniform(0.1, 0.4)
    return _rev(body * 0.9 + sub + crack, 1.5, 0.3, 2000)
def fire():
    d = 1.6; t = _t(d); base = _lp(_noise(d), 500) * np.sin(np.pi * t / d) * 0.5
    cr = np.zeros(_n(d))
    for _ in range(60):
        i = int(RNG.uniform(0, d - 0.02) * SR); c = _bp(_noise(0.008), 1500, 7000) * np.exp(-300 * _t(0.008)); cr[i:i + len(c)] += c * RNG.uniform(0.2, 1)
    return base + cr * 0.5 + whoosh(d) * 0.4
def glass_break():
    d = 1.4; items = [(0, _hp(_noise(0.08), 1500) * _env(_n(0.08), 0.0005, curve=8), 1.0)]
    for _ in range(26):
        f = RNG.uniform(2800, 8500); items.append((RNG.uniform(0, 0.7), _tone(f, 0.3, ((1, 1), (1.7, 0.3)), decay=RNG.uniform(10, 25)), RNG.uniform(0.15, 0.5)))
    return _rev(_at(d, *items), 0.6, 0.2)
def splash():
    d = 1.0; n = _noise(d); f = _glide([(0, 3500), (0.25, 900), (d, 500)], d)
    body = _svf(n, f, 0.6) * _env(_n(d), 0.003, curve=4)
    drops = [(RNG.uniform(0.25, 0.9), _sweep(RNG.uniform(500, 1200), RNG.uniform(1500, 3000), 0.04) * _env(_n(0.04), 0.002, curve=4), RNG.uniform(0.1, 0.3)) for _ in range(10)]
    return _at(d, (0, body, 1.0), *drops)
def bubbles():
    return _at(1.4, *[(RNG.uniform(0, 1.2), _sweep(RNG.uniform(250, 600), RNG.uniform(900, 1800), 0.06) * _env(_n(0.06), 0.003, curve=3), RNG.uniform(0.3, 0.8)) for _ in range(14)])
def _knock():
    d = 0.12; return _bp(_noise(d), 250, 1400) * _env(_n(d), 0.0008, curve=12) + _sin(190, d) * _env(_n(d), 0.001, curve=14) * 0.8
def knock(): k = _knock(); return _rev(_at(0.8, (0, k, 1), (0.17, k, 0.9), (0.34, k, 1)), 0.4, 0.2)
def door_creak():
    d = 1.3; t = _t(d); f = 70 + 40 * np.sin(2 * np.pi * 0.8 * t) + 15 * np.sin(2 * np.pi * 7 * t)
    pulses = _saw(f, d) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))
    return _formants(pulses, [(900, 1.0), (1900, 0.7), (3200, 0.3)], 0.15) * _adsr(d, 0.1, 0.1, 0.8, 0.3) * 0.7
def door_slam(): return _rev(_at(0.9, (0, thud(), 1.0), (0, _bp(_noise(0.3), 400, 3000) * _env(_n(0.3), 0.001, curve=8), 0.5)), 0.7, 0.3)
def step(): return _bp(_noise(0.07), 150, 1500) * _env(_n(0.07), 0.003, curve=10) * 0.8
def footsteps(n=4, gap=0.32):
    out = np.zeros(int((n * gap + 0.2) * SR))
    for i in range(n): x = step() * (0.8 + 0.2 * (i % 2)); s = int(i * gap * SR); out[s:s + len(x)] += x
    return out
def run_steps(): return footsteps(8, 0.15)
def sword():
    d = 1.2; t = _t(d); scrape = _bp(_noise(0.3), 3000, 9000) * np.linspace(0.2, 1, _n(0.3))
    ring = sum(np.sin(2 * np.pi * f * t) * np.exp(-k * t) for f, k in ((2150, 3), (3480, 4), (5230, 5))) * 0.3
    return _at(d + 0.2, (0, scrape, 0.5), (0.25, ring, 1.0))
def swing(): return _lp(whoosh(0.2), 2500) * 1.2
def car_horn():
    d = 0.28; b = _lp(_sq(410, d) + _sq(515, d), 2500) * _adsr(d, 0.01, 0.02, 0.9, 0.03) * 0.4
    return _at(0.75, (0, b, 1), (0.38, b, 1))
def car_engine():
    d = 2.0; t = _t(d); f = _glide([(0, 38), (0.6, 75), (1.2, 95), (d, 60)], d)
    x = _saw(f, d) + 0.5 * _sq(f * 0.5, d) + _bp(_noise(d), 80, 400) * 0.3
    return _lp(x, 700) * _adsr(d, 0.1, 0.1, 0.9, 0.4) * 0.6
def brake():
    d = 1.2; t = _t(d); f = 1900 * (1 - 0.15 * t / d) * _vib(d, 13, 0.02)
    return (_sin(f, d) * 0.5 + _sin(2 * f, d) * 0.2 + _bp(_noise(d), 1500, 4000) * 0.3) * _adsr(d, 0.03, 0.05, 0.9, 0.25)
def phone_ring():
    def burst(): d = 1.0; t = _t(d); m = (np.sin(2 * np.pi * 20 * t) > 0); return (_sin(1180, d) * m + _sin(1480, d) * (~m)) * _adsr(d, 0.01, 0.01, 1, 0.05) * 0.5
    b = burst(); return _at(2.6, (0, b, 1), (1.5, b, 1))
def phone_vibrate():
    def b(): d = 0.4; return (_sq(150, d) * 0.3 + _bp(_noise(d), 100, 600) * 0.4) * _adsr(d, 0.01, 0.01, 1, 0.03)
    return _lp(_at(1.2, (0, b(), 1), (0.6, b(), 1)), 1500)
def alarm_clock():
    beep = _lp(_sq(2000, 0.07), 6000) * _adsr(0.07, 0.002, 0.01, 1, 0.01) * 0.35
    items = [(g * 0.6 + i * 0.1, beep, 1) for g in range(3) for i in range(4)]
    return _at(1.9, *items)
def clock_tick():
    tk = lambda f: _bp(_noise(0.02), f, f * 3) * _env(_n(0.02), 0.0005, curve=10) + _tone(f * 2, 0.02, decay=150) * 0.4
    return _at(4.0, *[(i * 0.5, tk(1400 if i % 2 == 0 else 1000), 1) for i in range(8)])
def school_bell():
    d = 2.0; t = _t(d); ham = (np.sin(2 * np.pi * 24 * t) > 0.6).astype(float)
    ring = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((1650, 1), (2480, 0.5), (4150, 0.25)))
    return _lp(ham, 2000) * 0.2 + ring * (0.5 + 0.5 * ham) * _adsr(d, 0.01, 0.05, 0.9, 0.3) * 0.4
def crunch():
    items = []
    for k in range(3):
        for _ in range(14):
            items.append((k * 0.32 + RNG.uniform(0, 0.12), _bp(_noise(0.012), 1200, 7000) * np.exp(-250 * _t(0.012)), RNG.uniform(0.3, 1)))
        items.append((k * 0.32, _lp(_noise(0.1), 500) * _env(_n(0.1), 0.002, curve=8), 0.4))
    return _at(1.1, *items)
def snore():
    d = 2.6; t = _t(d); inh = (t < 1.3)
    flutter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 32 * t))
    x = _lp(_noise(d), 600) * flutter * inh + _saw(70, d) * 0.3 * flutter * inh + _bp(_noise(d), 900, 2500) * 0.25 * (~inh)
    e = np.where(inh, np.sin(np.pi * t / 1.3), np.sin(np.pi * np.clip((t - 1.3) / 1.2, 0, 1))) ** 1.5
    return x * e
def bell(): return _tone(1046, 1.6, ((1, 1), (2.0, 0.5), (3.01, 0.25), (4.2, 0.15)), decay=2.5) * 0.7
def heartbeat():
    out = np.zeros(_n(1.0))
    for s in (0.0, 0.22):
        t = _t(0.18); x = np.sin(2 * np.pi * 55 * t) * np.exp(-20 * t); i = int(s * SR); out[i:i + len(x)] += x
    return out
def riser(d=2.0):
    t = _t(d); x = _sweep(120, 900, d) * 0.4 + _bp(_noise(d), 1500, 6000) * 0.35 * (t / d) ** 2
    return x * (t / d) ** 1.5
def tower_bell():
    def strike(): return _bellt(196, 3.5, ((0.5, 0.6), (1, 1), (1.19, 0.5), (1.56, 0.35), (2.0, 0.3), (2.51, 0.2)), decay=0.9)
    s = strike(); return _rev(_at(5.0, (0, s, 1), (1.3, s, 0.9), (2.6, s, 0.85)), 2.0, 0.3, 4000)


# ====================================================================== 5. ĐỘNG VẬT (tổng hợp, kiểu hoạt hình)
def meow():
    d = 0.75; f0 = _glide([(0, 520), (0.18, 760), (0.42, 700), (d, 430)], d) * _vib(d, 6, 0.012)
    src = _saw(f0, d) + _bp(_noise(d), 2000, 6000) * 0.08
    f1 = _glide([(0, 450), (0.2, 950), (0.5, 800), (d, 420)], d); f2 = _glide([(0, 2300), (0.2, 1500), (0.5, 1100), (d, 850)], d)
    x = _formants(src, [(f1, 1.0), (f2, 0.6), (3300, 0.15)], 0.15)
    return x * _adsr(d, 0.04, 0.1, 0.85, 0.2)
def roar():
    d = 1.6; t = _t(d); f0 = _glide([(0, 85), (0.35, 140), (1.0, 120), (d, 70)], d) * (1 + 0.04 * RNG.standard_normal(len(t)).cumsum() / 300)
    am = 0.75 + 0.25 * np.sin(2 * np.pi * 28 * t)
    src = (_saw(f0, d) * 0.7 + _lp(_noise(d), 3000) * 0.6) * am
    x = _formants(src, [(420, 1.0), (950, 0.8), (2400, 0.3)], 0.25)
    return _rev(_lp(x, 4500) * _adsr(d, 0.12, 0.2, 0.85, 0.5), 0.9, 0.25)
def growl():
    d = 1.4; t = _t(d); f0 = 62 * (1 + 0.1 * np.sin(2 * np.pi * 1.3 * t))
    am = 0.6 + 0.4 * np.sin(2 * np.pi * 22 * t)
    x = _formants((_saw(f0, d) * 0.7 + _lp(_noise(d), 1500) * 0.5) * am, [(320, 1.0), (750, 0.7), (1800, 0.2)], 0.3)
    return _lp(x, 2500) * _adsr(d, 0.15, 0.2, 0.85, 0.4)
def _woof():
    d = 0.18; f0 = _glide([(0, 420), (d, 240)], d)
    src = _saw(f0, d) + _lp(_noise(d), 3000) * 0.5
    return _formants(src, [(_glide([(0, 900), (d, 500)], d), 1.0), (1700, 0.5)], 0.25) * _env(_n(d), 0.008, curve=4)
def bark(): w = _woof(); return _rev(_at(0.75, (0, w, 1), (0.28, _pitch(w, 1), 0.9)), 0.4, 0.2)
def bird():
    items = []; t = 0.0
    for i in range(7):
        L = RNG.uniform(0.05, 0.12); f = _glide([(0, RNG.uniform(2500, 3500)), (L, RNG.uniform(4000, 6000))], L) * (1 + 0.08 * np.sin(2 * np.pi * 60 * _t(L)))
        items.append((t, _sin(f, L) * _env(_n(L), 0.005, r=1), 0.6)); t += L + RNG.uniform(0.03, 0.12)
    return _at(t + 0.1, *items)
def mouse_squeak():
    def sq(): L = 0.07; return _sin(_glide([(0, 3600), (0.03, 5200), (L, 4400)], L) * _vib(L, 40, 0.03), L) * _env(_n(L), 0.004, r=1)
    return _at(0.5, (0, sq(), 0.7), (0.13, sq(), 0.6), (0.26, sq(), 0.7))
def _quack():
    d = 0.22; f0 = _glide([(0, 240), (d, 190)], d)
    return _formants(_sq(f0, d, 0.3), [(1000, 1.0), (2400, 0.6)], 0.1) * _adsr(d, 0.01, 0.05, 0.8, 0.06)
def duck(): q = _quack(); return _at(0.7, (0, q, 1), (0.3, _pitch(q, -1), 1))
def moo():
    d = 1.6; f0 = _glide([(0, 105), (0.5, 135), (d, 95)], d)
    f1 = _glide([(0, 250), (0.4, 600), (d, 380)], d)
    return _formants(_saw(f0, d), [(f1, 1.0), (1100, 0.4)], 0.2) * _adsr(d, 0.15, 0.2, 0.85, 0.4)
def frog():
    def rib(): d = 0.22; t = _t(d); return _lp(_saw(280, d), 1500) * (np.sin(2 * np.pi * 45 * t) > 0) * _env(_n(d), 0.005, r=0.5)
    return _at(0.7, (0, rib(), 1), (0.3, rib(), 0.9))
def bee():
    d = 2.0; t = _t(d); f = 220 * (1 + 0.05 * np.sin(2 * np.pi * 1.5 * t) + 0.01 * np.sin(2 * np.pi * 31 * t))
    return _bp(_saw(f, d), 200, 3500) * (0.3 + 0.7 * np.sin(np.pi * t / d) ** 2) * 0.6
def hiss(): d = 0.8; return _hp(_noise(d), 2200) * _adsr(d, 0.03, 0.1, 0.8, 0.3) * 0.6


# ====================================================================== 6. TIẾNG NỀN (dài, lặp được)
def wind():
    d = 6.0; t = _t(d); n = _noise(d); fc = 450 + 300 * np.sin(2 * np.pi * 0.17 * t) + 200 * np.sin(2 * np.pi * 0.41 * t + 1)
    return _svf(n, fc, 0.5) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t) ** 2) * 0.6
def rain():
    d = 6.0; base = _bp(_noise(d), 1500, 9000) * 0.25
    drops = np.zeros(_n(d))
    for _ in range(900):
        i = int(RNG.uniform(0, d - 0.01) * SR); c = _bp(_noise(0.006), 2000, 8000) * np.exp(-500 * _t(0.006)); drops[i:i + len(c)] += c * RNG.uniform(0.1, 0.6)
    return base + drops
def tv_static():
    d = 4.0; t = _t(d); x = _bp(_noise(d), 900, 7500) * 0.5 + _hp(_noise(d), 5000) * 0.25
    hum = 0.06 * np.sin(2 * np.pi * 60 * t) + 0.03 * np.sin(2 * np.pi * 120 * t)
    return (x + hum) * (0.85 + 0.15 * np.sin(2 * np.pi * 7.3 * t) ** 2)
def thunder():
    d = 4.5; t = _t(d); crack = _hp(_noise(0.4), 800) * np.exp(-8 * _t(0.4))
    rum = _lp(_noise(d), 160) * (np.exp(-0.7 * t) * (1 + 0.6 * np.sin(2 * np.pi * 0.9 * t) ** 2))
    return _rev(_at(d, (0, crack, 0.6), (0.05, rum, 2.5)), 2.0, 0.3, 1500)
def birds_morning():
    d = 6.0; items = [(0, wind() * 0.2, 1)]
    for _ in range(6): items.append((RNG.uniform(0, d - 1.0), bird(), RNG.uniform(0.3, 0.8)))
    return _at(d, *items)
def night_ambience():
    d = 6.0; c = crickets(); return _at(d, (0, c, 0.6), (3.0, c, 0.6), (0, _lp(_noise(d), 300) * 0.05, 1))
def city():
    d = 6.0; items = [(0, _lp(_noise(d), 250) * 0.35, 1)]
    for s in (0.5, 3.2):
        items.append((s, _lp(whoosh(2.0), 900), 0.5)); items.append((s + 0.3, car_engine() * np.linspace(0.2, 1, _n(2.0)) * np.linspace(1, 0.1, _n(2.0)), 0.3))
    items.append((4.8, car_horn(), 0.15))
    return _at(d, *items)
def stream():
    d = 6.0; base = _bp(_noise(d), 300, 3000) * 0.2
    return base + _at(d, *[(RNG.uniform(0, d - 0.1), _sweep(RNG.uniform(400, 900), RNG.uniform(1200, 2500), 0.05) * _env(_n(0.05), 0.003, curve=3), RNG.uniform(0.05, 0.25)) for _ in range(70)])
_VOW = {"a": (750, 1200), "e": (500, 1800), "i": (300, 2300), "o": (480, 900), "u": (330, 800)}
def _syl(f0, d, v, breath=0.25):
    f = f0 * np.linspace(1.05, 0.93, _n(d)); src = _saw(f, d) + _bp(_noise(d), 1000, 5000) * breath
    f1, f2 = _VOW[v]; x = _bp(src, f1 * 0.75, f1 * 1.3) + 0.6 * _bp(src, f2 * 0.85, f2 * 1.2)
    return x * _adsr(d, 0.02, 0.03, 0.8, 0.05)
def crowd():
    d = 6.0; items = []
    for v in range(10):
        f0 = RNG.uniform(100, 230); t = RNG.uniform(0, 0.4)
        while t < d - 0.3:
            L = RNG.uniform(0.1, 0.22); items.append((t, _syl(f0 * RNG.uniform(0.9, 1.1), L, "aeiou"[RNG.integers(5)]), RNG.uniform(0.2, 0.5)))
            t += L + (RNG.uniform(0.3, 0.8) if RNG.random() < 0.2 else 0.02)
    return _lp(_at(d, *items), 3000)
def laugh_crowd():
    d = 3.0; items = []
    for v in range(9):
        f0 = RNG.uniform(140, 300); t = RNG.uniform(0, 0.3); k = 0
        while t < 2.4:
            items.append((t, _syl(f0 * (1 - 0.03 * k), 0.11, "a", 0.6), RNG.uniform(0.3, 0.6))); t += RNG.uniform(0.14, 0.2); k += 1
    x = _at(d, *items); u = np.linspace(0, 1, len(x))
    return _rev(_lp(x, 3500) * np.minimum(1, u * 10) * np.minimum(1, (1 - u) * 2.5), 0.8, 0.3)


# ====================================================================== danh mục
def rooster():                     # gà gáy ò ó o o
    def note(f_a, f_b, d, v=1.0):
        f0 = _glide([(0, f_a), (d * 0.3, f_b), (d, f_b * 0.92)], d) * _vib(d, 7, 0.01)
        src = _saw(f0, d) + _bp(_noise(d), 1500, 5000) * 0.15
        x = _formants(src, [(_glide([(0, 700), (d, 900)], d), 1.0), (1800, 0.7), (3000, 0.25)], 0.18)
        return x * _adsr(d, 0.03, 0.05, 0.9, 0.12) * v
    return _rev(_at(1.6, (0, note(500, 620, 0.22), 1), (0.24, note(640, 820, 0.22), 1), (0.48, note(800, 900, 0.7), 1),
                    (1.2, note(760, 560, 0.32, 0.8), 1)), 0.6, 0.18)
def oink():                        # heo ụt ịt
    def gr(d=0.2, f=160):
        t = _t(d); f0 = _glide([(0, f), (d, f * 0.8)], d)
        src = (_saw(f0, d) * 0.8 + _lp(_noise(d), 2500) * 0.6) * (0.6 + 0.4 * np.sin(2 * np.pi * 35 * t))
        return _formants(src, [(600, 1.0), (1300, 0.7), (2600, 0.2)], 0.25) * _env(_n(d), 0.01, curve=3)
    return _rev(_at(0.7, (0, gr(0.18, 170), 1), (0.26, gr(0.24, 150), 1)), 0.3, 0.15)
def neigh():                       # ngựa hí
    d = 1.3; t = _t(d)
    f0 = _glide([(0, 700), (0.15, 1100), (0.5, 950), (1.0, 600), (d, 420)], d) * (1 + 0.06 * np.sin(2 * np.pi * 16 * t))
    src = _saw(f0, d) + _bp(_noise(d), 1500, 6000) * 0.2
    x = _formants(src, [(_glide([(0, 900), (d, 700)], d), 1.0), (2100, 0.6), (3300, 0.2)], 0.15)
    return _rev(x * _adsr(d, 0.04, 0.1, 0.85, 0.3), 0.6, 0.2)
def baa():                         # cừu be be
    d = 0.9; t = _t(d); f0 = _glide([(0, 380), (0.1, 430), (d, 360)], d) * (1 + 0.05 * np.sin(2 * np.pi * 9 * t))
    src = _saw(f0, d) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t)) + _bp(_noise(d), 1000, 4000) * 0.1
    x = _formants(src, [(_glide([(0, 500), (0.15, 750), (d, 700)], d), 1.0), (1500, 0.6), (2600, 0.2)], 0.15)
    return _rev(x * _adsr(d, 0.03, 0.1, 0.85, 0.25), 0.5, 0.15)
def squeak_small():                # thỏ / sóc kêu chíp
    items = []
    for i, tt in enumerate((0, 0.13, 0.26)):
        d = 0.07; f = _glide([(0, 2600 + 200 * i), (d, 3400)], d)
        items.append((tt, _sin(f, d) * _env(_n(d), 0.004, curve=3), 0.7))
    return _at(0.45, *items)
def fox():                         # cáo kêu ăng ẳng
    d = 0.35; f0 = _glide([(0, 900), (0.08, 1300), (d, 700)], d)
    src = _saw(f0, d) + _bp(_noise(d), 2000, 6000) * 0.2
    x = _formants(src, [(_glide([(0, 1100), (d, 800)], d), 1.0), (2500, 0.5)], 0.2) * _adsr(d, 0.01, 0.05, 0.8, 0.12)
    return _rev(_at(0.9, (0, x, 1), (0.42, x, 0.85)), 0.5, 0.2)


CATALOG = [  # (khóa, tên tiếng Việt, nhóm, mô tả)
    ("whoosh", "luot", "Chuyển cảnh", "lướt qua, chuyển cảnh, máy quay lướt"),
    ("swoosh", "luot_nhanh", "Chuyển cảnh", "lướt nhanh, chữ bay vào"),
    ("whoosh_low", "luot_tram", "Chuyển cảnh", "lướt trầm, nặng (cảnh lớn, nhân vật to)"),
    ("swish_double", "luot_doi", "Chuyển cảnh", "hai cú lướt liền (đổi cảnh nhanh)"),
    ("zoom", "giat_zoom", "Chuyển cảnh", "giật zoom vào mặt"),
    ("slam_zoom", "dap_zoom", "Chuyển cảnh", "giật zoom + nện mạnh (câu chốt cực mạnh)"),
    ("impact", "va_dap", "Chuyển cảnh", "tiếng nện điện ảnh, trầm vang"),
    ("reverse_cymbal", "hut_nguoc", "Chuyển cảnh", "tiếng chũm chọe hút ngược, dồn vào cú cắt"),
    ("glitch", "nhieu_so", "Chuyển cảnh", "nhiễu kỹ thuật số, lỗi game"),
    ("tape_stop", "dung_bang", "Chuyển cảnh", "băng chậm dần rồi tắt (mọi thứ khựng lại)"),
    ("rewind", "tua_nguoc", "Chuyển cảnh", "tua ngược thời gian"),
    ("camera_shutter", "chup_anh", "Chuyển cảnh", "bấm máy chụp ảnh"),
    ("flash", "chop_sang", "Chuyển cảnh", "chớp sáng lấp lánh"),
    ("pop", "bat_ra", "Chữ & giao diện", "bật ra (chữ, biểu tượng)"),
    ("pop2", "bat_ra_2", "Chữ & giao diện", "bật ra cao, nhỏ"),
    ("bubble", "bong_bong", "Chữ & giao diện", "bong bóng chữ hiện ra"),
    ("click", "bam", "Chữ & giao diện", "bấm, nhấp"),
    ("ui_select", "chon", "Chữ & giao diện", "chọn mục, tíc"),
    ("swipe", "vuot", "Chữ & giao diện", "vuốt màn hình"),
    ("typewriter", "go_chu", "Chữ & giao diện", "gõ phím chữ hiện dần"),
    ("notification", "thong_bao", "Chữ & giao diện", "thông báo điện thoại"),
    ("message", "tin_nhan", "Chữ & giao diện", "tin nhắn đến"),
    ("counter", "dem_so", "Chữ & giao diện", "số chạy tăng dần"),
    ("ding", "ting", "Chữ & giao diện", "ting! có ý tưởng"),
    ("correct", "dung", "Chữ & giao diện", "trả lời đúng"),
    ("error", "sai", "Chữ & giao diện", "sai, bíp lỗi"),
    ("buzzer", "coi_sai", "Chữ & giao diện", "còi sai kiểu gameshow"),
    ("level_up", "len_cap", "Chữ & giao diện", "lên cấp kiểu game 8-bit"),
    ("power_up", "tang_suc", "Chữ & giao diện", "nhận sức mạnh"),
    ("power_down", "mat_suc", "Chữ & giao diện", "mất sức mạnh, xì hơi"),
    ("coin", "dong_xu", "Chữ & giao diện", "nhặt đồng xu"),
    ("coins_many", "mua_xu", "Chữ & giao diện", "mưa đồng xu, trúng lớn"),
    ("cash_register", "ka_ching", "Chữ & giao diện", "máy tính tiền ka-ching"),
    ("sparkle", "lap_lanh", "Chữ & giao diện", "lấp lánh (vàng, phép)"),
    ("magic", "phep_thuat", "Chữ & giao diện", "phép thuật"),
    ("twinkle", "lung_linh", "Chữ & giao diện", "chuỗi chuông lung linh"),
    ("boing", "nhun", "Hài hước", "nhún lò xo"),
    ("boing_big", "nhun_to", "Hài hước", "nhún to, trầm"),
    ("spring", "lo_xo", "Hài hước", "lò xo rung đoing đoing"),
    ("slide_up", "huyt_len", "Hài hước", "huýt sáo trượt lên"),
    ("slide_down", "huyt_xuong", "Hài hước", "huýt sáo trượt xuống (rơi, tụt)"),
    ("honk", "bop_coi", "Hài hước", "còi hề bóp bóp"),
    ("squeak", "chit", "Hài hước", "đồ chơi cao su chít"),
    ("slip", "truot_chan", "Hài hước", "trượt chân rồi ngã"),
    ("splat", "bet", "Hài hước", "bẹt! (ném bánh, rơi bẹp)"),
    ("cartoon_run", "chay_vut", "Hài hước", "chạy vụt kiểu hoạt hình"),
    ("zip_away", "vut_di", "Hài hước", "vụt biến mất"),
    ("tiptoe", "rinh_rinh", "Hài hước", "rón rén"),
    ("crickets", "im_lang", "Hài hước", "dế kêu – im lặng ngượng ngùng"),
    ("wobble", "lac_lu", "Hài hước", "lắc lư, chóng mặt"),
    ("blink", "chop_mat", "Hài hước", "chớp mắt"),
    ("gulp", "nuot", "Hài hước", "nuốt nước bọt"),
    ("scratch", "khung_lai", "Hài hước", "rít đĩa, khoan đã"),
    ("rimshot", "chot_hai", "Hài hước", "ba-dum-tss chốt câu đùa"),
    ("sad_trombone", "that_vong", "Hài hước", "kèn thất vọng wah wah"),
    ("tada", "thanh_cong", "Hài hước", "ta-da thành công"),
    ("drum_roll", "trong_cuon", "Hài hước", "trống cuộn + chũm chọe (công bố)"),
    ("cymbal", "chum_choe", "Hài hước", "chũm chọe"),
    ("applause", "vo_tay", "Hài hước", "vỗ tay"),
    ("laugh_crowd", "cuoi_dam_dong", "Hài hước", "cả đám cười (tổng hợp)"),
    ("question", "thac_mac", "Hài hước", "hả? thắc mắc"),
    ("surprise", "bat_ngo", "Hài hước", "dàn nhạc đánh mạnh – bất ngờ"),
    ("dun_dun", "dun_dun", "Căng thẳng", "dun dun duuun kịch tính"),
    ("riser", "cang_thang", "Căng thẳng", "căng thẳng tăng dần trước cú lật"),
    ("suspense", "hoi_hop", "Căng thẳng", "đàn dây rung hồi hộp"),
    ("horror_sting", "rung_ron", "Căng thẳng", "rùng rợn, giật mình"),
    ("mystery", "bi_an", "Căng thẳng", "bí ẩn, phát hiện manh mối"),
    ("heartbeat", "tim_dap", "Căng thẳng", "tim đập"),
    ("clock_tick", "dong_ho", "Căng thẳng", "đồng hồ tích tắc"),
    ("thud", "roi", "Hành động", "rơi, ngã, đặt mạnh"),
    ("punch", "dam", "Hành động", "đấm"),
    ("kick", "da", "Hành động", "đá"),
    ("slap", "tat", "Hành động", "tát, vỗ"),
    ("jump", "nhay", "Hành động", "nhảy lên"),
    ("land", "tiep_dat", "Hành động", "tiếp đất"),
    ("swing", "vung", "Hành động", "vung tay, vung gậy"),
    ("sword", "rut_kiem", "Hành động", "rút kiếm, kim loại ngân"),
    ("explosion", "no", "Hành động", "nổ"),
    ("fire", "lua", "Hành động", "lửa bùng"),
    ("glass_break", "vo_kinh", "Hành động", "vỡ kính"),
    ("splash", "te_nuoc", "Hành động", "té nước, rơi xuống nước"),
    ("bubbles", "suc_suc", "Hành động", "sủi bọt dưới nước"),
    ("step", "buoc", "Hành động", "một bước chân"),
    ("footsteps", "buoc_chan", "Hành động", "bước chân đi"),
    ("run_steps", "chay_bo", "Hành động", "chạy bộ"),
    ("knock", "go_cua", "Đồ vật", "gõ cửa cốc cốc cốc"),
    ("door_creak", "mo_cua", "Đồ vật", "cửa kẽo kẹt"),
    ("door_slam", "dong_cua", "Đồ vật", "đóng sầm cửa"),
    ("car_horn", "coi_xe", "Đồ vật", "còi ô tô bim bim"),
    ("car_engine", "no_may", "Đồ vật", "nổ máy, rồ ga"),
    ("brake", "phanh_gap", "Đồ vật", "phanh gấp két"),
    ("phone_ring", "chuong_dt", "Đồ vật", "điện thoại reo"),
    ("phone_vibrate", "rung_dt", "Đồ vật", "điện thoại rung"),
    ("alarm_clock", "bao_thuc", "Đồ vật", "đồng hồ báo thức"),
    ("school_bell", "chuong_truong", "Đồ vật", "chuông trường reng"),
    ("bell", "chuong", "Đồ vật", "chuông nhỏ (đoạn kết logo)"),
    ("tower_bell", "chuong_thap", "Đồ vật", "chuông tháp đồng hồ boong boong"),
    ("crunch", "nhai", "Đồ vật", "nhai giòn rôm rốp"),
    ("snore", "ngay", "Đồ vật", "ngáy khò khò"),
    ("meow", "meo", "Động vật", "mèo kêu meo (tổng hợp)"),
    ("roar", "gam", "Động vật", "hổ gầm"),
    ("growl", "gau_gu", "Động vật", "gấu gừ gừ"),
    ("bark", "cho_sua", "Động vật", "chó sủa gâu gâu"),
    ("bird", "chim_hot", "Động vật", "chim hót"),
    ("mouse_squeak", "chuot_keu", "Động vật", "chuột kêu chít chít"),
    ("duck", "vit_keu", "Động vật", "vịt kêu quạc quạc"),
    ("moo", "bo_rong", "Động vật", "bò rống"),
    ("frog", "ech_keu", "Động vật", "ếch kêu"),
    ("bee", "ong_vo_ve", "Động vật", "ong vo ve"),
    ("hiss", "meo_xi", "Động vật", "mèo xì giận"),
    ("rooster", "ga_gay", "Động vật", "gà gáy ò ó o"),
    ("oink", "heo_keu", "Động vật", "heo kêu ụt ịt"),
    ("neigh", "ngua_hi", "Động vật", "ngựa hí"),
    ("baa", "cuu_keu", "Động vật", "cừu kêu be be"),
    ("squeak_small", "chip_chip", "Động vật", "thỏ, sóc kêu chíp chíp"),
    ("fox", "cao_keu", "Động vật", "cáo kêu ăng ẳng"),
    ("wind", "gio", "Tiếng nền", "gió thổi (lặp được)"),
    ("rain", "mua", "Tiếng nền", "mưa rơi (lặp được)"),
    ("tv_static", "nhieu_tivi", "Tiếng nền", "tivi mất sóng rè rè (lặp được)"),
    ("thunder", "sam", "Tiếng nền", "sấm"),
    ("birds_morning", "buoi_sang", "Tiếng nền", "buổi sáng chim hót"),
    ("night_ambience", "dem", "Tiếng nền", "ban đêm dế kêu"),
    ("city", "pho_xa", "Tiếng nền", "phố xá, xe qua lại"),
    ("stream", "suoi", "Tiếng nền", "suối chảy"),
    ("crowd", "dam_dong", "Tiếng nền", "đám đông rì rầm (tổng hợp)"),
]
LIB = {k: globals()[k] for k, *_ in CATALOG}
VI = {vi: k for k, vi, *_ in CATALOG}
AMBIENT = {k for k, _, g, _ in CATALOG if g == "Tiếng nền"} | {"crickets", "suspense"}

# Mức to: mọi hiệu ứng được cân theo độ to trung bình (RMS) rồi cộng thêm số dB ở đây.
TARGET_RMS_DB = -21.0          # hiệu ứng ngắn
AMBIENT_RMS_DB = -30.0         # tiếng nền (nằm dưới giọng)
TRIM_DB = {"click": -4, "ui_select": -3, "blink": -4, "step": -3, "error": -4, "buzzer": -5, "level_up": -4, "power_up": -3,
           "power_down": -3, "honk": -3, "squeak": -3, "brake": -5, "school_bell": -5, "alarm_clock": -5, "horror_sting": -2,
           "explosion": 2, "impact": 1, "thud": 1, "cymbal": -3, "phone_ring": -4, "glitch": -4, "car_horn": -4}


def _norm(x, peak_db=-1.0):
    return x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)

def _rms_db(x):
    a = np.abs(x); thr = a.max() * 0.05; act = x[a > thr] if (a > thr).sum() > 100 else x
    return 20 * np.log10(np.sqrt((act ** 2).mean()) + 1e-9)

def _key(name):
    if PREFER_REAL and not name.endswith("_that") and os.path.exists(os.path.join(REAL_DIR, name + "_that.wav")): return name + "_that"
    if name in LIB or os.path.exists(os.path.join(REAL_DIR, name + ".wav")): return name
    return VI.get(name, name)

def _real(name):
    for ext in (".wav", ".mp3", ".ogg", ".m4a"):
        f = os.path.join(REAL_DIR, name + ext)
        if os.path.exists(f):
            if ext != ".wav":
                o = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
                return np.frombuffer(o, np.int16).astype(np.float32) / 32768
            sr, x = wavfile.read(f); x = x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)
            x = x.mean(1) if x.ndim == 2 else x
            return x if sr == SR else resample(x, int(len(x) * SR / sr)).astype(np.float32)
    return None

_REALCAT = {}
def _real_catalog():
    """Danh mục âm thật: [(tên, tên, nhóm, mô tả)] đọc từ assets/sfx_that/danh_muc.json."""
    global _REALCAT
    import json
    f = os.path.join(REAL_DIR, "danh_muc.json")
    _REALCAT = json.load(open(f)) if os.path.exists(f) else {}
    for p in sorted(glob.glob(os.path.join(REAL_DIR, "*.wav"))):
        k = os.path.splitext(os.path.basename(p))[0]; _REALCAT.setdefault(k, dict(nhom="Âm thật khác", mo="", nguon=""))
    return [(k, k, "Âm thật – " + v["nhom"], v["mo"]) for k, v in sorted(_REALCAT.items(), key=lambda kv: (kv[1]["nhom"], kv[0]))]

_cache = {}
def get(name):
    """Mảng mono float32 của một hiệu ứng, đã cân độ to. Ưu tiên assets/sfx_that, rồi assets/sfx, rồi tổng hợp."""
    k = _key(name)
    if k in _cache: return _cache[k]
    x = _real(k)
    if x is None:
        f = os.path.join(SFX_DIR, k + ".wav")
        if os.path.exists(f):
            sr, x = wavfile.read(f); x = x.astype(np.float32) / 32768; x = x.mean(1) if x.ndim == 2 else x
        elif k in LIB:
            x = _norm(_fade(np.asarray(LIB[k](), float), 0.001, 0.01))
        else:
            raise KeyError(f"không có hiệu ứng '{name}' (xem assets/sfx/danh_sach.md)")
    tgt = AMBIENT_RMS_DB if k in AMBIENT else TARGET_RMS_DB
    g = 10 ** ((tgt + TRIM_DB.get(k, 0) - _rms_db(x)) / 20); g = min(g, 0.95 / (np.abs(x).max() + 1e-9))
    _cache[k] = (x * g).astype(np.float32); return _cache[k]


def mix(events, dur, out="sfx.wav"):
    """events: (giây, tên) | (giây, tên, dB) | (giây, tên, dB, pan) | (giây, tên, dB, pan, nửa_cung)
    hoặc dict(t=, ten=, db=0, pan=0, cao=0, dai=None). dai: lặp/cắt cho đủ số giây (tiếng nền), fade 0,5 giây."""
    buf = np.zeros((int(dur * SR) + 1, 2), np.float32)
    for ev in events:
        if isinstance(ev, dict):
            t, name = ev["t"], ev["ten"]; db = ev.get("db", 0); p = ev.get("pan", 0.0); semi = ev.get("cao", 0); L = ev.get("dai")
        else:
            t, name = ev[0], ev[1]; db = ev[2] if len(ev) > 2 else 0; p = ev[3] if len(ev) > 3 else 0.0
            semi = ev[4] if len(ev) > 4 else 0; L = None
        x = _pitch(get(name), semi) * 10 ** (db / 20)
        if L:
            n = int(L * SR); x = np.tile(x, n // len(x) + 1)[:n]; f = min(int(0.5 * SR), n // 3)
            x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        x = _pan(x, p); s = int(t * SR); e = min(len(buf), s + len(x))
        if 0 <= s < len(buf): buf[s:e] += x[:e - s]
    pk = np.abs(buf).max()
    if pk > 0.95: buf *= 0.95 / pk
    wavfile.write(out, SR, (buf * 32767).astype(np.int16))
    return out


def build(out_dir=SFX_DIR, only=None):
    os.makedirs(out_dir, exist_ok=True)
    for k in (only or LIB):
        global RNG; RNG = np.random.default_rng(sum(map(ord, k)))      # cố định để build lại ra y hệt
        x = _norm(_fade(np.asarray(LIB[k](), float), 0.001, 0.01))
        wavfile.write(os.path.join(out_dir, k + ".wav"), SR, (x * 32767).clip(-32768, 32767).astype(np.int16))
    with open(os.path.join(out_dir, "danh_sach.md"), "w") as f:
        f.write("# Thư viện hiệu ứng âm thanh – Tớ Là Minh\n\nDùng tên tiếng Việt hoặc tiếng Anh trong `SFX`. Nghe thử: mở `nghe_thu.html`.\n"
                "Âm thanh thật (CC0/MIT) nằm trong `assets/sfx_that/`, danh mục và nguồn: `assets/sfx_that/NGUON.md`.\n")
        g0 = None
        for k, vi, g, mo in _real_catalog():
            if g != g0: f.write(f"\n## {g}\n\n| Tên | Dùng khi |\n|---|---|\n"); g0 = g
            f.write(f"| `{k}` | {mo} |\n")
        for k, vi, g, mo in CATALOG:
            if g != g0: f.write(f"\n## {g}\n\n| Tên | Tên tiếng Anh | Dùng khi |\n|---|---|---|\n"); g0 = g
            f.write(f"| `{vi}` | {k} | {mo} |\n")
    print(len(only or LIB), "hiệu ứng ->", out_dir)


def html(out=os.path.join(SFX_DIR, "nghe_thu.html")):
    """Trang nghe thử: mỗi hiệu ứng một nút bấm (mp3 nhúng sẵn)."""
    import base64, html as H
    rows = []; g0 = None
    for k, vi, g, mo in _real_catalog() + CATALOG:
        x = get(k) if k.endswith("_that") else _norm(np.asarray(LIB[k](), float)); x = x / (np.abs(x).max() + 1e-9) * 0.8
        mp3 = subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "64k", "-f", "mp3", "-"],
                             input=(x * 32767).astype(np.int16).tobytes(), capture_output=True).stdout
        if g != g0: rows.append(f'<h2>{H.escape(g)}</h2>'); g0 = g
        tag = "âm thật" if k.endswith("_that") else "tổng hợp"
        rows.append(f'<button class="s" data-src="data:audio/mpeg;base64,{base64.b64encode(mp3).decode()}"><b>{vi}</b><span>{H.escape(mo)}</span><i>{tag} · {k if not k.endswith("_that") else H.escape(_REALCAT.get(k, {}).get("nguon", ""))} · {len(x) / SR:.1f}s</i></button>')
    page = """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hiệu ứng âm thanh – Tớ Là Minh</title><style>
:root{--bg:#0e1424;--card:#18213a;--plum:#ce2052;--tx:#eef1f8;--mu:#9aa6c4}
body{margin:0;background:var(--bg);color:var(--tx);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:16px 14px 60px}
h1{font-size:22px;margin:4px 0 2px}p{color:var(--mu);margin:0 0 12px;font-size:14px}
h2{font-size:15px;color:var(--plum);text-transform:uppercase;letter-spacing:.06em;margin:22px 0 8px}
.s{display:flex;flex-direction:column;align-items:flex-start;gap:2px;width:100%;text-align:left;background:var(--card);border:1px solid #26314f;
color:var(--tx);border-radius:12px;padding:10px 12px;margin:6px 0;font:inherit;cursor:pointer}
.s b{font-family:ui-monospace,Menlo,monospace;font-size:15px}.s span{font-size:14px}.s i{font-size:12px;color:var(--mu);font-style:normal}
.s.on{border-color:var(--plum);box-shadow:0 0 0 2px var(--plum) inset}
#q{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:10px;border:1px solid #26314f;background:#0b1020;color:var(--tx);font-size:15px}
@media(min-width:760px){body{max-width:900px;margin:auto}.g{display:grid;grid-template-columns:1fr 1fr;gap:0 10px}}
</style></head><body><h1>Hiệu ứng âm thanh – Tớ Là Minh</h1>
<p>Bấm để nghe. Tên in đậm là tên dùng trong <code>SFX</code> của tập (vd. <code>(2.4, "dong_xu")</code>). Phần đầu là âm thanh thật (CC0/MIT, tải từ GitHub), phần sau là âm tự tổng hợp. Gọi tên thường (vd. <code>"luot"</code>) mà có bản <code>_that</code> thì tự dùng bản thật.</p>
<input id="q" placeholder="Tìm: mèo, ngã, tiền, cửa…"><div id="l">""" + "\n".join(rows) + """</div>
<script>
let a=new Audio(),cur=null;
document.querySelectorAll('.s').forEach(b=>b.onclick=()=>{a.pause();if(cur)cur.classList.remove('on');a=new Audio(b.dataset.src);a.play();cur=b;b.classList.add('on');a.onended=()=>b.classList.remove('on')});
const strip=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/đ/g,'d').toLowerCase();
document.getElementById('q').oninput=e=>{const q=strip(e.target.value);document.querySelectorAll('.s').forEach(b=>b.style.display=strip(b.textContent).includes(q)?'':'none')};
</script></body></html>"""
    open(out, "w").write(page); print("->", out, f"{os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["html"]: html()
    elif a[:1] == ["chi"]: build(only=a[1:])
    else: build(a[0] if a else SFX_DIR)
