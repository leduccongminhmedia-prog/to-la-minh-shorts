"""xam.py - vẽ hình xăm và họa tiết áo cho bộ giangho.

Một cánh tay người hộp là khối 1 x 2 x 1 stud. Hình xăm vẽ thành MỘT DẢI quấn quanh tay:
    cột 0 = mặt trước (+z) | cột 1 = mặt +x | cột 2 = mặt sau | cột 3 = mặt -x       (mỗi cột 1 stud)
    hàng 0 ở vai, hàng cuối ở đầu bàn tay (2 stud).
Tay PHẢI của nhân vật nằm ở x < 0 (bên trái màn hình khi nhân vật quay mặt vào máy): mặt ngoài là cột 3.
Tay TRÁI ở x > 0: mặt ngoài là cột 1.
Vẽ ở độ phân giải gấp đôi rồi thu nhỏ; có lớp bóng mờ (mực tán) dưới nét viền để trông như xăm thật."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PX = 160            # điểm ảnh / stud (ảnh cuối)
SS = 2              # vẽ gấp đôi
MUC = (24, 26, 30)
FONT = "/usr/share/fonts/opentype/inter/"


def _A(c, a=255): return tuple(int(v) for v in c[:3]) + (a,)
def _sh(c, k): return tuple(int(np.clip(v * k, 0, 255)) for v in c[:3])
def _mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


class Lop:
    """Vải vẽ RGBA ở độ phân giải SS lần; quấn ngang (vẽ lặp ở x ± W) để dải tay liền mạch."""
    def __init__(self, w_stud, h_stud, quan=True):
        self.W, self.H = int(w_stud * PX * SS), int(h_stud * PX * SS); self.quan = quan
        self.bong = Image.new("L", (self.W, self.H), 0)          # mực tán (xám)
        self.mau = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.net = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.db, self.dm, self.dn = ImageDraw.Draw(self.bong), ImageDraw.Draw(self.mau), ImageDraw.Draw(self.net)
    def s(self, v): return v * PX * SS                             # stud -> điểm ảnh vẽ
    def lap(self, fn, x, *a, **k):
        fn(x, *a, **k)
        if self.quan:
            if x < self.s(0.6): fn(x + self.W, *a, **k)
            if x > self.W - self.s(0.6): fn(x - self.W, *a, **k)
    def ghep(self, da, bong_mau=(34, 38, 44), mo=1.6, nhat=0.9):
        """Ghép lên màu da -> ảnh RGBA (đủ alpha). nhat: độ đậm mực (mực trong da hơi nhạt)."""
        W, H = self.W, self.H
        base = Image.new("RGBA", (W, H), _A(da))
        b = self.bong.filter(ImageFilter.GaussianBlur(self.s(0.045)))
        bl = Image.new("RGBA", (W, H), _A(bong_mau)); bl.putalpha(b.point(lambda v: int(min(255, v * 1.3 * nhat))))
        base = Image.alpha_composite(base, bl)
        m = self.mau.filter(ImageFilter.GaussianBlur(SS * 0.7))
        a = np.array(m); a[..., 3] = (a[..., 3] * nhat).astype(np.uint8)
        base = Image.alpha_composite(base, Image.fromarray(a))
        n = self.net.filter(ImageFilter.GaussianBlur(SS * 0.45))
        base = Image.alpha_composite(base, n)
        base = base.filter(ImageFilter.GaussianBlur(SS * 0.35))
        return base.resize((W // SS, H // SS), Image.LANCZOS)


# ============================================================ các mẫu xăm (tọa độ theo điểm ảnh vẽ)
def khoi(L, x, y, r, dam=150, n=7, seed=0):
    """Mảng khói / tán mực xám (bóng)."""
    rng = np.random.default_rng(seed)
    def f(x):
        for _ in range(n):
            ox, oy = rng.normal(0, r * 0.5), rng.normal(0, r * 0.5); rr = r * rng.uniform(0.35, 0.8)
            L.db.ellipse((x + ox - rr, y + oy - rr, x + ox + rr, y + oy + rr), fill=int(dam * rng.uniform(0.6, 1)))
    L.lap(f, x)


def nen(L, y0, y1, dam=120, seed=0, x0=0, x1=None):
    """Nền mực xám liền (kiểu xăm kín tay đen xám): lớp đều + biến thiên lớn, mờ mượt."""
    rng = np.random.default_rng(seed); x1 = L.W if x1 is None else x1
    L.db.rectangle((x0, y0, x1, y1), fill=dam)
    for _ in range(int((x1 - x0) * (y1 - y0) / (L.s(0.35) ** 2))):
        x, y, r = rng.uniform(x0, x1), rng.uniform(y0, y1), L.s(rng.uniform(0.12, 0.3))
        v = int(np.clip(dam + rng.normal(0, 38), 40, 230))
        L.db.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=v)


def may(L, x, y, r, seed=0, w=None):
    """Mây kiểu Nhật: các vòng xoắn nét đen + bóng trong lòng."""
    w = w or max(2, int(L.s(0.018)))
    def f(x):
        for i, (dx, dy, k) in enumerate(((0, 0, 1), (-0.9, 0.25, 0.7), (0.85, 0.3, 0.75), (-0.2, 0.55, 0.6))):
            cx, cy, rr = x + dx * r, y + dy * r, r * k * 0.55
            L.db.ellipse((cx - rr, cy - rr * 0.9, cx + rr, cy + rr * 0.9), fill=120)
            L.dn.arc((cx - rr, cy - rr, cx + rr, cy + rr), 150, 400, fill=_A(MUC), width=w)
            L.dn.arc((cx - rr * 0.5, cy - rr * 0.5, cx + rr * 0.5, cy + rr * 0.5), 200, 470, fill=_A(MUC), width=w)
    L.lap(f, x)


def gio(L, x, y, dai, goc=-0.35, w=None):
    """Vạch gió (wind bar) đậm kiểu xăm Nhật: dải đen nhọn hai đầu."""
    w = w or L.s(0.07)
    def f(x):
        ca, sa = math.cos(goc), math.sin(goc); pts = []
        for t in np.linspace(0, 1, 9): o = math.sin(t * math.pi) * w / 2; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
        for t in np.linspace(1, 0, 9): o = -math.sin(t * math.pi) * w / 2; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
        L.dn.polygon(pts, fill=_A(MUC, 235))
    L.lap(f, x)


def la(L, x, y, dai, goc, mau=(52, 92, 60), w=None):
    w = w or dai * 0.28
    def f(x):
        ca, sa = math.cos(goc), math.sin(goc); pts = []
        for t in np.linspace(0, 1, 9): o = math.sin(t * math.pi) * w; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
        for t in np.linspace(1, 0, 9): o = -math.sin(t * math.pi) * w; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
        L.db.polygon(pts, fill=90)
        L.dm.polygon(pts, fill=_A(mau, 210))
        lw = max(2, int(L.s(0.012)))
        L.dn.line(pts + [pts[0]], fill=_A(MUC), width=lw)
        L.dn.line((x, y, x + ca * dai * 0.92, y + sa * dai * 0.92), fill=_A(MUC, 200), width=max(1, lw - 1))
        for t in (0.3, 0.5, 0.7):
            bx, by = x + ca * dai * t, y + sa * dai * t
            for s in (-1, 1): L.dn.line((bx, by, bx + ca * w * 0.6 - sa * w * 0.7 * s, by + sa * w * 0.6 + ca * w * 0.7 * s), fill=_A(MUC, 150), width=max(1, lw - 1))
    L.lap(f, x)


def hong(L, x, y, r, mau=(168, 26, 38), seed=0):
    """Hoa hồng nhìn nghiêng 3/4: đài cánh ngoài, chén cánh, xoắn tâm, highlight; nét đen + mực tán."""
    rng = np.random.default_rng(seed); lw = max(2, int(r * 0.07))
    dk, md, lt = _sh(mau, 0.55), mau, _mix(mau, (255, 205, 205), 0.38)
    def f(x):
        L.db.ellipse((x - r * 1.25, y - r * 1.1, x + r * 1.25, y + r * 1.2), fill=170)       # mực tán quanh hoa
        for i in range(6):                                                                   # cánh ngoài
            a = i * math.pi / 3 + 0.25 + rng.uniform(-0.1, 0.1)
            px, py = x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.48 + r * 0.08
            box = (px - r * 0.58, py - r * 0.46, px + r * 0.58, py + r * 0.46)
            L.dm.ellipse(box, fill=_A(dk)); L.dn.arc(box, math.degrees(a) - 80, math.degrees(a) + 80, fill=_A(MUC), width=lw)
        cup = (x - r * 0.72, y - r * 0.5, x + r * 0.72, y + r * 0.62)                         # chén giữa
        L.dm.ellipse(cup, fill=_A(md)); L.dn.arc(cup, 10, 170, fill=_A(MUC), width=lw)
        for j, rr in enumerate((0.62, 0.48, 0.35, 0.23)):                                    # các lớp cánh cuộn
            b = (x - r * rr, y - r * rr * 0.85 - r * 0.05, x + r * rr, y + r * rr * 0.85 - r * 0.05)
            L.dm.chord(b, 190 + j * 30, 380 + j * 30, fill=_A(lt if j % 2 == 0 else md))
            L.dn.arc(b, 190 + j * 30, 380 + j * 30, fill=_A(MUC), width=lw)
        for j in range(3):                                                                   # xoắn tâm
            rr = r * (0.16 - 0.045 * j)
            L.dn.arc((x - rr, y - rr - r * 0.1, x + rr, y + rr - r * 0.1), j * 120, j * 120 + 260, fill=_A(MUC), width=lw)
        L.dm.ellipse((x - r * 0.06, y - r * 0.16, x + r * 0.06, y - r * 0.04), fill=_A(_sh(mau, 0.4)))
        for a0 in (200, 300):                                                                # highlight trắng (mực trắng)
            L.dn.arc((x - r * 0.55, y - r * 0.4, x + r * 0.55, y + r * 0.5), a0, a0 + 30, fill=(250, 235, 235, 170), width=max(1, lw - 1))
    L.lap(f, x)
    la(L, x - r * 0.9, y + r * 0.7, r * 1.1, math.pi * 0.85 + rng.uniform(-0.2, 0.2))
    la(L, x + r * 0.7, y + r * 0.8, r * 1.0, math.pi * 0.15 + rng.uniform(-0.2, 0.2))


def mau_don(L, x, y, r, mau=(205, 40, 60), seed=0):
    """Hoa mẫu đơn kiểu Nhật: nhiều lớp cánh mép răng cưa, đỏ chuyển hồng."""
    rng = np.random.default_rng(seed); lw = max(2, int(r * 0.06))
    def canh(x, cx, cy, rr, a, col):
        pts = []
        for t in np.linspace(-0.7, 0.7, 13):
            rad_ = rr * (0.85 + 0.15 * math.cos(t * 9)) ; pts.append((cx + math.cos(a + t) * rad_, cy + math.sin(a + t) * rad_ * 0.8))
        pts = [(cx, cy)] + pts
        L.dm.polygon(pts, fill=_A(col)); L.dn.line(pts[1:], fill=_A(MUC), width=lw)
    def f(x):
        L.db.ellipse((x - r * 1.2, y - r * 1.05, x + r * 1.2, y + r * 1.05), fill=150)
        for lop, (k, t) in enumerate(((1.0, 0.0), (0.78, 0.25), (0.56, 0.5), (0.34, 0.75))):
            col = _mix(_sh(mau, 0.7), (250, 170, 185), t)
            n = 7 - lop
            for i in range(n):
                a = 2 * math.pi * i / n + lop * 0.4 + rng.uniform(-0.15, 0.15)
                canh(x, x, y, r * k, a, col)
        L.dm.ellipse((x - r * 0.12, y - r * 0.1, x + r * 0.12, y + r * 0.1), fill=_A((250, 200, 70)))
    L.lap(f, x)
    for a in (2.4, 0.6, 4.2):
        la(L, x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.8, r * 0.9, a, (46, 120, 66))


def song(L, x, y, r, mau=(52, 120, 175)):
    """Sóng Nhật: vòng cung xanh có bọt móc."""
    lw = max(2, int(L.s(0.016)))
    def f(x):
        for i in range(4):
            cx = x + (i - 1.5) * r * 0.9; b = (cx - r * 0.55, y - r * 0.5, cx + r * 0.55, y + r * 0.6)
            L.dm.chord(b, 180, 360, fill=_A(mau, 200)); L.dn.arc(b, 180, 360, fill=_A(MUC), width=lw)
            for j in range(3):
                bb = (cx - r * (0.42 - j * 0.12), y - r * (0.38 - j * 0.1), cx + r * (0.42 - j * 0.12), y + r * 0.4)
                L.dn.arc(bb, 190, 330, fill=(240, 245, 250, 200) if j == 0 else _A(MUC, 180), width=max(1, lw - 1))
            L.dn.ellipse((cx + r * 0.3, y - r * 0.45, cx + r * 0.48, y - r * 0.28), outline=_A(MUC), width=max(1, lw - 1))
    L.lap(f, x)


def ca_chep(L, x, y, dai, goc, mau=(232, 112, 36), mau2=(245, 230, 210), seed=0):
    """Cá chép: thân thoi, vảy, vây, đuôi xòe, mắt; mực tán bao quanh."""
    rng = np.random.default_rng(seed); lw = max(2, int(dai * 0.035)); ca, sa = math.cos(goc), math.sin(goc)
    def P(u, v, x): return (x + ca * u * dai - sa * v * dai, y + sa * u * dai + ca * v * dai)
    def f(x):
        body = [P(u, math.sin(min(1, u / 0.85) * math.pi) * 0.21 * (1 if u < 0.85 else 0.4), x) for u in np.linspace(0, 0.9, 12)]
        body += [P(u, -math.sin(min(1, u / 0.85) * math.pi) * 0.21 * (1 if u < 0.85 else 0.4), x) for u in np.linspace(0.9, 0, 12)]
        L.db.polygon([P(-0.1, 0.3, x), P(1.15, 0.3, x), P(1.15, -0.3, x), P(-0.1, -0.3, x)], fill=150)
        L.dm.polygon(body, fill=_A(mau))
        for u in np.linspace(0.18, 0.75, 6):                          # vảy
            for v in (-0.08, 0.0, 0.08):
                cx, cy = P(u + (0.03 if v == 0 else 0), v, x); rr = dai * 0.045
                L.dn.arc((cx - rr, cy - rr, cx + rr, cy + rr), math.degrees(goc) + 100, math.degrees(goc) + 260, fill=_A(MUC, 200), width=max(1, lw - 1))
        for u, v in ((0.35, 0.05), (0.55, -0.06)):                    # mảng trắng
            cx, cy = P(u, v, x); L.dm.ellipse((cx - dai * 0.07, cy - dai * 0.05, cx + dai * 0.07, cy + dai * 0.05), fill=_A(mau2, 220))
        tail = [P(0.85, 0, x), P(1.12, 0.22, x), P(1.02, 0.02, x), P(1.14, -0.2, x)]
        L.dm.polygon(tail, fill=_A(_sh(mau, 0.85))); L.dn.line(tail + [tail[0]], fill=_A(MUC), width=lw)
        for s in (-1, 1):
            fin = [P(0.3, 0.15 * s, x), P(0.42, 0.3 * s, x), P(0.46, 0.14 * s, x)]
            L.dm.polygon(fin, fill=_A(_sh(mau, 0.8))); L.dn.line(fin + [fin[0]], fill=_A(MUC), width=lw)
        L.dn.line(body + [body[0]], fill=_A(MUC), width=lw)
        ex, ey = P(0.1, 0.05, x); L.dn.ellipse((ex - lw * 1.4, ey - lw * 1.4, ex + lw * 1.4, ey + lw * 1.4), fill=_A(MUC))
        for s in (-1, 1): L.dn.line((*P(0.02, 0.06 * s, x), *P(-0.04, 0.1 * s, x)), fill=_A(MUC), width=max(1, lw - 1))
    L.lap(f, x)


def vay_rong(L, x0, y0, x1, y1, r):
    lw = max(1, int(r * 0.12))
    for j, y in enumerate(np.arange(y0, y1, r * 0.75)):
        for x in np.arange(x0 + (r if j % 2 else 0), x1, r * 2):
            L.db.ellipse((x - r, y - r * 0.4, x + r, y + r * 0.6), fill=140)
            L.dn.arc((x - r, y - r, x + r, y + r), 20, 160, fill=_A(MUC, 220), width=lw)


def ngoi_sao(L, x, y, r, w=None):
    w = w or max(2, int(r * 0.12))
    def f(x):
        pts = [(x + math.cos(math.pi / 2 + i * 4 * math.pi / 5) * r, y - math.sin(math.pi / 2 + i * 4 * math.pi / 5) * r) for i in range(5)]
        L.db.polygon(pts, fill=160); L.dn.line(pts + [pts[0]], fill=_A(MUC), width=w)
    L.lap(f, x)


# ============================================================ dải tay của từng nhân vật
def _tay_huan_phai(L):
    """Tay phải Huấn Hoa Hòe: kín tay, đúng 7 bông hồng đỏ (mặt trước 3, mặt ngoài 2, mặt sau 1, mặt trong 1),
    nền khói đen xám + lá; phần dưới tay áo (vai) chỉ có khói + lá."""
    s = L.s; rose = [(0.3, 0.98, 0.17), (0.7, 1.18, 0.17), (0.34, 1.4, 0.16),          # mặt trước (cột 0)
                     (3.35, 1.1, 0.18), (3.65, 1.5, 0.18),                               # mặt ngoài (cột 3, x < 0)
                     (2.5, 1.3, 0.19),                                                   # mặt sau
                     (1.5, 1.25, 0.17)]                                                  # mặt trong
    nen(L, 0, s(1.72), 150, seed=1)
    for i, (cx, cy) in enumerate(((0.3, 0.3), (1.2, 0.5), (2.2, 0.25), (3.1, 0.55), (0.9, 0.9), (2.9, 0.95), (1.9, 1.62))):
        may(L, s(cx), s(cy), s(0.14), seed=i)
    for i, (cx, cy, r) in enumerate(rose): hong(L, s(cx), s(cy), s(r), seed=i)
    for i, cx in enumerate(np.arange(0.25, 4.0, 0.7)): la(L, s(cx), s(0.62 + (i % 2) * 0.12), s(0.2), i * 1.7 + 0.4, (70, 82, 74))


def _tay_huan_trai(L):
    """Tay trái Huấn Hoa Hòe: chỉ một mảng nhỏ ở bắp tay sát vai (ngôi sao + khói), mặt ngoài (cột 1) lấn sang mặt trước;
    áo cộc tay thì lộ ra một chút dưới mép tay áo."""
    s = L.s
    khoi(L, s(1.25), s(0.78), s(0.24), 150, 8, seed=4)
    ngoi_sao(L, s(1.3), s(0.86), s(0.13))
    la(L, s(1.0), s(0.95), s(0.2), 2.6); la(L, s(1.48), s(1.0), s(0.18), 0.4)
    may(L, s(1.2), s(0.5), s(0.13), seed=2)


def _tay_kha(L, mau_ca):
    s = L.s
    nen(L, 0, s(1.74), 150, seed=2)
    for i, (cx, cy, g) in enumerate(((0.15, 0.55, 0.5), (3.1, 0.35, 2.0), (1.4, 1.05, -2.6), (2.3, 1.5, 1.1), (0.45, 1.45, -0.7))):
        ca_chep(L, s(cx), s(cy), s(0.62), g, mau_ca if mau_ca else (110, 112, 116), seed=i)
    for i, (cx, cy) in enumerate(((0.9, 0.3), (2.0, 0.6), (3.4, 1.2), (1.0, 1.75), (2.8, 0.9))):
        may(L, s(cx), s(cy), s(0.16), seed=i)
    for i, (cx, cy) in enumerate(((0.05, 0.95), (1.8, 0.25), (2.6, 1.15), (3.5, 1.7))): gio(L, s(cx), s(cy), s(0.6), -0.4)


def _tay_pho(L, seed=0):
    s = L.s
    nen(L, 0, s(1.78), 125, seed=seed + 3)
    for i, cx in enumerate(np.arange(0.2, 4.0, 0.62)): song(L, s(cx), s(1.62 + (i % 2) * 0.08), s(0.2))
    for i, (cx, cy, r) in enumerate(((0.45, 0.42, 0.26), (1.55, 0.6, 0.25), (2.55, 0.35, 0.24), (3.45, 0.62, 0.27),
                                     (0.6, 1.12, 0.24), (2.05, 1.1, 0.22), (3.05, 1.18, 0.23))):
        mau_don(L, s(cx), s(cy), s(r), (205, 36, 56) if i % 3 else (220, 70, 100), seed=seed + i)
    for i, (cx, cy) in enumerate(((1.1, 0.95), (2.9, 0.85), (0.1, 0.8), (3.8, 1.35))): gio(L, s(cx), s(cy), s(0.5), -0.3)


def _tay_truong(L, seed=0, nua=False):
    s = L.s
    vay_rong(L, 0, s(0.05), L.W, s(1.0), s(0.07))
    nen(L, s(0.9), s(1.74), 165, seed=seed + 5)
    for i, (cx, cy) in enumerate(((0.3, 1.2), (1.3, 1.45), (2.2, 1.15), (3.2, 1.45), (0.8, 0.55), (2.7, 0.6))): may(L, s(cx), s(cy), s(0.17), seed=seed + i)
    ca_chep(L, s(0.1), s(1.0), s(0.75), -0.2, (120, 122, 126), seed=seed)
    for cx, cy in ((1.7, 0.9), (3.6, 1.0)): gio(L, s(cx), s(cy), s(0.55), -0.45)
    if nua: L.db.rectangle((0, s(1.35), L.W, L.H), fill=0)


TAY = {
    ("nhan_vat_01.md", "phai"): _tay_huan_phai, ("nhan_vat_01.md", "trai"): _tay_huan_trai,
    ("nhan_vat_02.md", "phai"): lambda L: _tay_kha(L, (230, 104, 34)), ("nhan_vat_02.md", "trai"): lambda L: _tay_kha(L, None),
    ("nhan_vat_03.md", "phai"): lambda L: _tay_pho(L, 0), ("nhan_vat_03.md", "trai"): lambda L: _tay_pho(L, 40),
    ("nhan_vat_04.md", "phai"): lambda L: _tay_truong(L, 0), ("nhan_vat_04.md", "trai"): lambda L: _tay_truong(L, 9),
}


def lop_tay_ao(img, kieu, het):
    """Vẽ tay áo (đè lên dải) từ vai tới `het` stud. kieu: (tên, màu)."""
    if not kieu: return img
    ten, mau = kieu; d = ImageDraw.Draw(img); W = img.width; h = int(het * PX)
    d.rectangle((0, 0, W, h), fill=_A(mau))
    if ten == "lua_den":            # lụa đen vệt bạc
        rng = np.random.default_rng(3)
        for i in range(14):
            x = rng.uniform(0, W); y = rng.uniform(0, h)
            d.polygon([(x, y), (x + 70, y - 18), (x + 80, y - 6), (x + 6, y + 14)], fill=_A(_sh((186, 188, 196), rng.uniform(0.6, 1))))
    elif ten == "trang_vet_do":     # trắng vệt cọ đỏ mận
        rng = np.random.default_rng(5)
        for i in range(16):
            x = rng.uniform(0, W); y = rng.uniform(0, h * 0.85)
            d.polygon([(x, y), (x + 60, y + 8), (x + 54, y + 22), (x - 4, y + 12)], fill=_A((112, 30, 38)))
    elif ten == "v_trang":
        for y in range(18, h - 6, 30):
            for x in range(12 + (15 if (y // 30) % 2 else 0), W, 30):
                d.line((x, y, x + 6, y + 12), fill=_A((22, 22, 26)), width=3); d.line((x + 12, y, x + 6, y + 12), fill=_A((22, 22, 26)), width=3)
    d.rectangle((0, h - 7, W, h), fill=_A(_sh(mau, 0.78)))       # viền gấu tay
    for c in range(4): d.line((c * PX + PX * 0.3, h * 0.35, c * PX + PX * 0.55, h * 0.55), fill=_A(_sh(mau, 0.86)), width=3)
    return img


_CACHE = {}


def dai_tay(ma, ben, da, tay_ao=None, het_ao=0.0):
    """Ảnh RGBA 4 x 2 stud của cả cánh tay (ben: 'phai' | 'trai')."""
    key = (ma, ben, tuple(da), tay_ao and (tay_ao[0], tuple(tay_ao[1])), het_ao)
    if key in _CACHE: return _CACHE[key]
    L = Lop(4, 2)
    fn = TAY.get((ma, ben))
    if fn: fn(L)
    img = L.ghep(da)
    img = lop_tay_ao(img, tay_ao, het_ao)
    a = np.array(img); _CACHE[key] = a; return a


# ============================================================ mặt trước thân (áo, ngực xăm)
def _vien(a, m=8): a[:m, :, 3] = 0; a[-m:, :, 3] = 0; a[:, :m, 3] = 0; a[:, -m:, 3] = 0; return a


def _long_vu(L, x, y, dai, goc, rong, dam, lw):
    """Một chiếc lông vũ: hình lá thuôn, đổ bóng xám, viền + cọng giữa."""
    ca, sa = math.cos(goc), math.sin(goc); pts = []
    for t in np.linspace(0, 1, 10): o = math.sin(min(1, t * 1.3) * math.pi * 0.5) * (1 - t ** 3) * rong; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
    for t in np.linspace(1, 0, 10): o = -math.sin(min(1, t * 1.3) * math.pi * 0.5) * (1 - t ** 3) * rong; pts.append((x + ca * dai * t - sa * o, y + sa * dai * t + ca * o))
    L.db.polygon(pts, fill=dam)
    L.db.polygon(pts[:10] + [(x + ca * dai * 0.9, y + sa * dai * 0.9)], fill=min(255, dam + 60))     # nửa tối
    L.dn.line(pts + [pts[0]], fill=_A(MUC, 230), width=lw)
    L.dn.line((x, y, x + ca * dai * 0.85, y + sa * dai * 0.85), fill=_A(MUC, 160), width=max(1, lw - 1))


def nguc_dai_bang(da):
    """Ngực Khá Quá Nhỉ: đại bàng giang cánh kín ngực tới vai (đen xám): 3 tầng lông cánh, thân lông vảy,
    đầu nhìn nghiêng mỏ vàng, móng quắp; hai rắn cuộn dưới ngực."""
    L = Lop(2, 2, quan=False); s = L.s; lw = max(2, int(s(0.01)))
    cx, cy = s(1.0), s(0.55)
    for side in (-1, 1):
        # tầng 3 (lông bay dài) -> tầng 1 (lông phủ ngắn) để tầng ngắn đè lên
        for tang, (n, dai, rong, dam, r0, a0, a1) in enumerate(((10, 0.64, 0.07, 190, 0.5, -40, 58), (9, 0.42, 0.065, 160, 0.34, -32, 44), (8, 0.26, 0.058, 125, 0.2, -22, 34))):
            for k in range(n):
                a = math.radians(a0 + (a1 - a0) * k / (n - 1))
                bx = cx + side * (s(0.12) + s(r0) * math.cos(a) * 0.9); by = cy - s(0.12) + s(r0) * math.sin(a) * 0.5
                g = math.radians(-12 + 18 * k / (n - 1) + tang * 5)
                goc = g if side > 0 else math.pi - g
                _long_vu(L, bx, by, s(dai), goc, s(rong), dam, lw)
    body = (cx - s(0.16), cy - s(0.2), cx + s(0.16), cy + s(0.34))
    L.db.ellipse(body, fill=170)
    for r in range(6):
        for c in range(-2, 3):
            px, py = cx + c * s(0.055) + (s(0.027) if r % 2 else 0), cy - s(0.12) + r * s(0.07)
            if abs(px - cx) < s(0.14): L.dn.arc((px - s(0.035), py - s(0.03), px + s(0.035), py + s(0.04)), 20, 160, fill=_A(MUC, 210), width=lw)
    L.dn.ellipse(body, outline=_A(MUC), width=lw)
    head = [(cx - s(0.1), cy - s(0.17)), (cx - s(0.06), cy - s(0.33)), (cx + s(0.06), cy - s(0.38)), (cx + s(0.15), cy - s(0.33)), (cx + s(0.12), cy - s(0.2))]
    L.db.polygon(head, fill=60); L.dn.line(head + [head[0]], fill=_A(MUC), width=lw)
    beak = [(cx + s(0.12), cy - s(0.34)), (cx + s(0.26), cy - s(0.3)), (cx + s(0.24), cy - s(0.25)), (cx + s(0.13), cy - s(0.26))]
    L.dm.polygon(beak, fill=_A((190, 140, 44))); L.dn.line(beak + [beak[0]], fill=_A(MUC), width=lw)
    L.dn.ellipse((cx + s(0.05), cy - s(0.33), cx + s(0.09), cy - s(0.29)), fill=_A(MUC))
    L.dn.line((cx - s(0.04), cy - s(0.31), cx + s(0.1), cy - s(0.35)), fill=_A(MUC), width=lw * 2)      # gờ mày dữ
    for side in (-1, 1):
        for k in range(3):
            ox = cx + side * s(0.06) + (k - 1) * s(0.035)
            L.dn.arc((ox - s(0.03), cy + s(0.3), ox + s(0.03), cy + s(0.4)), 300 if side > 0 else 40, 140 if side > 0 else 240, fill=_A(MUC), width=lw * 2)
    for side in (-1, 1):
        ox, oy = cx + side * s(0.42), s(1.3)
        L.db.ellipse((ox - s(0.27), oy - s(0.17), ox + s(0.27), oy + s(0.17)), fill=150)
        for k in range(3):
            L.dn.arc((ox - s(0.24 - k * 0.065), oy - s(0.15 - k * 0.04), ox + s(0.24 - k * 0.065), oy + s(0.15 - k * 0.04)), 30 + k * 40, 340, fill=_A(MUC), width=lw * 3)
            L.dn.arc((ox - s(0.24 - k * 0.065), oy - s(0.15 - k * 0.04), ox + s(0.24 - k * 0.065), oy + s(0.15 - k * 0.04)), 60 + k * 40, 300, fill=_A((200, 196, 186), 140), width=lw)
        hx = ox + side * s(0.22); L.dn.ellipse((hx - s(0.05), oy - s(0.21), hx + s(0.05), oy - s(0.12)), fill=_A(MUC))
        L.dm.line((hx, oy - s(0.2), hx + side * s(0.07), oy - s(0.26)), fill=_A((170, 40, 40)), width=lw)
    img = L.ghep(da, nhat=0.95)
    d = ImageDraw.Draw(img); W = img.width; mc = _sh(da, 0.86)
    for y in (int(0.98 * PX), int(1.34 * PX)): d.line((W * 0.36, y, W * 0.64, y), fill=_A(mc), width=2)
    d.line((W * 0.5, PX * 1.02, W * 0.5, PX * 1.62), fill=_A(mc), width=2)
    d.ellipse((W * 0.5 - 5, PX * 1.6, W * 0.5 + 5, PX * 1.68), fill=_A(_sh(da, 0.62)))
    return _vien(np.array(that_lung(img, (34, 28, 24), "tron")))


def that_lung(img, mau, khoa="vuong"):
    d = ImageDraw.Draw(img); W, H = img.size
    d.rectangle((6, H - 44, W - 6, H - 16), fill=_A(mau))
    for x in range(20, W - 10, 40): d.line((x, H - 40, x, H - 20), fill=_A(_sh(mau, 1.25)), width=1)
    g, gs = (222, 178, 52), (150, 108, 24)
    if khoa == "tron":
        d.ellipse((W / 2 - 34, H - 64, W / 2 + 34, H - 0), fill=_A(g), outline=_A(gs), width=4)
        d.ellipse((W / 2 - 20, H - 50, W / 2 + 20, H - 12), outline=_A(gs), width=3)
        for i in range(8):
            a = i * math.pi / 4; d.line((W / 2 + math.cos(a) * 22, H - 32 + math.sin(a) * 22, W / 2 + math.cos(a) * 30, H - 32 + math.sin(a) * 30), fill=_A(gs), width=2)
    else:
        d.rounded_rectangle((W / 2 - 46, H - 60, W / 2 + 46, H - 4), 8, fill=_A(g), outline=_A(gs), width=4)
        d.ellipse((W / 2 - 18, H - 46, W / 2 + 18, H - 16), fill=_A(_sh(g, 0.8)), outline=_A(gs), width=2)
    return img


def ao_dai_bang_trang():
    """Áo thun trắng Huấn Hoa Hòe (ảnh mới): vệt cọ đỏ mận tỏa từ cổ ra vai, đầu đại bàng vàng đen ở ngực. Không in chữ."""
    W = H = 2 * PX; im = Image.new("RGBA", (W * SS, H * SS), (244, 244, 241, 255)); d = ImageDraw.Draw(im); s = lambda v: v * PX * SS
    rng = np.random.default_rng(7); mr = (110, 28, 36)
    for i in range(26):                                   # vệt cọ
        a = math.radians(rng.uniform(-170, -10)) if i % 3 else math.radians(rng.uniform(150, 390))
        r0, r1 = s(rng.uniform(0.18, 0.3)), s(rng.uniform(0.55, 0.95))
        x0, y0 = s(1) + math.cos(a) * r0 * 1.6, s(0.15) + abs(math.sin(a)) * r0
        x1, y1 = s(1) + math.cos(a) * r1 * 1.4, s(0.15) + abs(math.sin(a)) * r1 * 0.9
        w = s(rng.uniform(0.04, 0.08))
        d.polygon([(x0, y0 - w / 3), (x1, y1 - w), (x1 + w * 0.3, y1 + w * 0.4), (x0, y0 + w / 3)], fill=_A(_sh(mr, rng.uniform(0.8, 1.15))))
    for k in range(10):                                   # vệt cọ nhỏ rải ở thân
        x, y = s(rng.uniform(0.2, 1.8)), s(rng.uniform(0.6, 1.2))
        d.polygon([(x, y), (x + s(0.12), y + s(0.02)), (x + s(0.1), y + s(0.05)), (x - s(0.01), y + s(0.03))], fill=_A(mr))
    cx, cy = s(0.62), s(1.02)                             # đầu đại bàng (lệch trái, mặt đồng xu treo giữa)
    d.polygon([(cx - s(0.28), cy + s(0.2)), (cx - s(0.12), cy - s(0.22)), (cx + s(0.14), cy - s(0.26)), (cx + s(0.3), cy - s(0.1)),
               (cx + s(0.2), cy + s(0.02)), (cx + s(0.06), cy + s(0.24))], fill=_A((40, 34, 32)))
    for k in range(7): d.line((cx - s(0.22) + k * s(0.06), cy + s(0.2), cx - s(0.12) + k * s(0.06), cy - s(0.12)), fill=_A((210, 210, 205)), width=int(s(0.012)))
    d.polygon([(cx + s(0.12), cy - s(0.16)), (cx + s(0.36), cy - s(0.08)), (cx + s(0.2), cy + s(0.0))], fill=_A((214, 168, 52)))
    d.ellipse((cx + s(0.03), cy - s(0.17), cx + s(0.1), cy - s(0.1)), fill=_A((214, 168, 52)), outline=_A(MUC), width=3)
    d.arc((s(0.6), -s(0.3), s(1.4), s(0.3)), 0, 180, fill=_A((205, 205, 200)), width=int(s(0.04)))
    img = im.filter(ImageFilter.GaussianBlur(1.2)).resize((W, H), Image.LANCZOS)
    return _vien(np.array(img))


def ao_lua_den(da):
    """Sơ mi lụa đen vệt bạc, cổ bẻ mở để lộ ngực có xăm mờ."""
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (26, 27, 32, 255)); d = ImageDraw.Draw(im); bac = (186, 188, 196)
    rng = np.random.default_rng(2)
    for i in range(16):
        y = rng.uniform(10, H - 30); side = 1 if i % 2 else -1; x0 = W / 2 + side * rng.uniform(30, 140)
        d.polygon([(x0, y), (x0 + side * 70, y - 22), (x0 + side * 82, y - 8), (x0 + side * 8, y + 14)], fill=_A(_sh(bac, rng.uniform(0.55, 1.0))))
    for cx, cy in ((W * 0.24, H * 0.42), (W * 0.76, H * 0.5)):
        d.polygon([(cx, cy - 20), (cx + 6, cy - 5), (cx + 20, cy), (cx + 6, cy + 5), (cx, cy + 20), (cx - 6, cy + 5), (cx - 20, cy), (cx - 6, cy - 5)], fill=_A((214, 216, 222)))
    d.polygon([(W / 2 - 38, 6), (W / 2 + 38, 6), (W / 2, 84)], fill=_A(da))                         # cổ mở lộ da
    d.arc((W / 2 - 30, 20, W / 2 + 30, 80), 200, 340, fill=_A((70, 72, 80)), width=4)                # xăm ngực mờ
    d.polygon([(W / 2, 84), (W / 2 - 70, 6), (W / 2 - 38, 6)], fill=_A((48, 50, 58))); d.polygon([(W / 2, 84), (W / 2 + 70, 6), (W / 2 + 38, 6)], fill=_A((48, 50, 58)))
    d.rectangle((W / 2 - 6, 84, W / 2 + 6, H - 6), fill=_A((16, 16, 20)))
    for y in range(110, H - 20, 46): d.ellipse((W / 2 - 4, y, W / 2 + 4, y + 8), fill=_A(bac))
    return _vien(np.array(im))


def ao_v_trang():
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (244, 244, 242, 255)); d = ImageDraw.Draw(im)
    for y in range(18, H - 6, 28):
        for x in range(14 + (14 if (y // 28) % 2 else 0), W - 6, 28):
            d.line((x, y, x + 6, y + 12), fill=_A((22, 22, 26)), width=3); d.line((x + 12, y, x + 6, y + 12), fill=_A((22, 22, 26)), width=3)
    d.polygon([(W / 2 - 60, 6), (W / 2 + 60, 6), (W / 2, 96)], fill=_A((26, 26, 30)))
    d.polygon([(W / 2 - 46, 6), (W / 2 + 46, 6), (W / 2, 74)], fill=_A((210, 56, 40)))
    rng = np.random.default_rng(1)
    for i in range(12):
        x, y = W / 2 + rng.uniform(-34, 34), rng.uniform(10, 56)
        if abs(x - W / 2) < (74 - y) * 0.6: d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=_A([(240, 170, 40), (50, 150, 90), (40, 80, 170), (250, 240, 220)][i % 4]))
    d.line((W / 2, 96, W / 2, H - 6), fill=_A((190, 190, 190)), width=2)
    return _vien(np.array(im))


def ao_tank_da(da):
    """Áo ba lỗ da bóng đen Phú Loe, khoét nách sâu lộ da xăm màu ở ngực/vai; thắt lưng khóa vàng to."""
    W = H = 2 * PX
    L = Lop(2, 2, quan=False); _tay_pho(L, 77)
    im = L.ghep(da); d = ImageDraw.Draw(im)
    body = [(W * 0.3, 0), (W * 0.7, 0), (W * 0.62, H * 0.18), (W * 0.84, H * 0.36), (W, H * 0.42), (W, H), (0, H), (0, H * 0.42),
            (W * 0.16, H * 0.36), (W * 0.38, H * 0.18)]
    d.polygon(body, fill=_A((20, 20, 24)))
    for y in (H * 0.5, H * 0.66, H * 0.8): d.line((W * 0.1, y, W * 0.9, y + 6), fill=_A((44, 44, 50)), width=3)
    d.polygon([(W * 0.24, H * 0.44), (W * 0.62, H * 0.3), (W * 0.7, H * 0.36), (W * 0.32, H * 0.56)], fill=_A((40, 40, 46)))
    d.line(body + [body[0]], fill=_A((48, 48, 54)), width=3)
    return _vien(np.array(that_lung(im, (36, 32, 26), "vuong")))


def ao_tee_dai_bang():
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (20, 20, 24, 255)); d = ImageDraw.Draw(im); g, gs = (214, 168, 52), (140, 100, 24)
    d.arc((W / 2 - 60, -50, W / 2 + 60, 50), 0, 180, fill=_A((10, 10, 12)), width=6)
    cx, cy = W / 2, H * 0.4
    for side in (-1, 1):
        for i in range(8):
            d.polygon([(cx + side * 8, cy - 10 + i * 6), (cx + side * (120 - i * 5), cy - 46 + i * 14), (cx + side * (104 - i * 6), cy - 28 + i * 16)],
                      fill=_A(_sh(g, 0.7 + i * 0.04)), outline=_A(gs))
    d.ellipse((cx - 16, cy - 20, cx + 16, cy + 40), fill=_A(g), outline=_A(gs), width=2)
    d.polygon([(cx - 10, cy - 18), (cx, cy - 46), (cx + 10, cy - 18)], fill=_A(g)); d.polygon([(cx, cy - 40), (cx + 14, cy - 34), (cx, cy - 30)], fill=_A((200, 80, 40)))
    for k in range(5): d.line((cx - 30 + k * 15, cy + 40, cx - 26 + k * 13, cy + 70), fill=_A(g), width=4)
    return _vien(np.array(im))


def ao_tee_trang_mat():
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (245, 245, 242, 255)); d = ImageDraw.Draw(im); gr = (150, 152, 158)
    d.arc((W / 2 - 56, -44, W / 2 + 56, 44), 0, 180, fill=_A((205, 205, 205)), width=6)
    d.arc((W * 0.24, H * 0.3, W * 0.76, H * 0.62), 200, 340, fill=_A(gr), width=4); d.arc((W * 0.24, H * 0.38, W * 0.76, H * 0.6), 20, 160, fill=_A(gr), width=4)
    d.ellipse((W * 0.44, H * 0.42, W * 0.56, H * 0.54), outline=_A(gr), width=4); d.ellipse((W * 0.48, H * 0.46, W * 0.52, H * 0.5), fill=_A(gr))
    d.line((W * 0.56, H * 0.46, W * 0.74, H * 0.36), fill=_A(gr), width=3); d.line((W * 0.56, H * 0.5, W * 0.72, H * 0.58), fill=_A(gr), width=3)
    return _vien(np.array(im))


def ao_tee_do():
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (200, 36, 40, 255)); d = ImageDraw.Draw(im)
    d.arc((W / 2 - 56, -44, W / 2 + 56, 44), 0, 180, fill=_A((140, 20, 26)), width=6)
    d.polygon([(W * 0.1, H * 0.36), (W * 0.48, H * 0.31), (W * 0.49, H * 0.48), (W * 0.11, H * 0.54)], fill=_A((120, 24, 30)))
    d.polygon([(W * 0.52, H * 0.31), (W * 0.9, H * 0.36), (W * 0.89, H * 0.54), (W * 0.51, H * 0.48)], fill=_A((120, 24, 30)))
    return _vien(np.array(im))


def ao_tee_v_kem(da):
    W = H = 2 * PX; im = Image.new("RGBA", (W, H), (238, 234, 204, 255)); d = ImageDraw.Draw(im)
    d.polygon([(W / 2 - 46, 0), (W / 2 + 46, 0), (W / 2, 84)], fill=_A(da))
    d.line((W / 2 - 50, 0, W / 2, 90, W / 2 + 50, 0), fill=_A((206, 200, 168)), width=6)
    return _vien(np.array(that_lung(im, (34, 28, 24), "tron")))


# ============================================================ quần
def quan_da_canh(W=PX, H=int(PX * 1.52)):
    im = Image.new("RGBA", (W, H), (22, 22, 26, 255)); d = ImageDraw.Draw(im); g, gs = (214, 168, 52), (140, 100, 24)
    for i in range(10):
        y = 12 + i * 20
        d.polygon([(W * 0.55, y), (W * 0.12 + (i % 2) * 4, y + 26), (W * 0.22, y + 40), (W * 0.58, y + 18)], fill=_A(_sh(g, 0.72 + i * 0.03)), outline=_A(gs))
        d.line((W * 0.5, y + 6, W * 0.2, y + 30), fill=_A(gs), width=1)
    d.line((W * 0.55, 8, W * 0.55, H - 30), fill=_A((60, 60, 66)), width=2)
    for y in (H * 0.75, H * 0.85): d.line((8, y, W - 8, y + 4), fill=_A((40, 40, 46)), width=2)
    return _vien(np.array(im), 4)


def quan_jeans(mau, rach=True, W=PX, H=int(PX * 1.52), seed=2):
    im = Image.new("RGBA", (W, H), _A(mau)); d = ImageDraw.Draw(im); rng = np.random.default_rng(seed)
    for _ in range(40):
        x, y = rng.uniform(8, W - 8), rng.uniform(8, H - 8); d.line((x, y, x + rng.uniform(-3, 3), y + rng.uniform(8, 20)), fill=_A(_sh(mau, 1.18)), width=1)
    d.rectangle((W * 0.25, H * 0.25, W * 0.75, H * 0.45), fill=_A(_sh(mau, 1.1)))
    if rach:
        d.polygon([(W * 0.3, H * 0.52), (W * 0.72, H * 0.54), (W * 0.68, H * 0.6), (W * 0.28, H * 0.58)], fill=_A(_mix(mau, (232, 232, 232), 0.7)))
        for k in range(4): d.line((W * 0.3, H * 0.53 + k * 3, W * 0.7, H * 0.535 + k * 3), fill=_A((240, 240, 240)), width=1)
    return _vien(np.array(im), 4)


def quan_dui_jeans(mau, W=PX, H=int(PX * 0.72)):
    im = Image.new("RGBA", (W, H), _A(mau)); d = ImageDraw.Draw(im)
    for x in range(8, W, 9): d.line((x, H - 10, x + 2, H - 2), fill=_A((230, 230, 230)), width=1)
    d.line((8, H - 12, W - 8, H - 12), fill=_A(_sh(mau, 1.3)), width=2)
    return _vien(np.array(im), 4)
