"""hu_hong.py - biến bất kỳ đạo cụ / ngôi nhà nào thành bản HỎNG nhìn khác hẳn bản LÀNH.

    import hu_hong as HH
    NHA = B.nha_ong(0, -20)                                  # bản lành: dùng nguyên như cũ
    NHA_HONG = HH.lam_hong(NHA, muc=1.0, seed=3)             # bản hỏng: dựng một lần ở mức module
    P += HH.lam_hong(NHA, muc=1.0, seed=3, tien=u)           # cảnh đang sập: u = 0 -> 1 trong ~0,8 giây
    P += HH.lam_hong(B.oto(4, -8, yaw=90), muc=0.6, seed=1)   # ô tô móp, vỡ kính, bánh xẹp

muc (mức hỏng):  0.3 = nứt (vết nứt, kính vỡ, biển lệch, đèn tắt)
                 0.6 = hư nặng (lỗ thủng tường, mái sụt một phần, đồ rơi, gạch vụn dưới chân)
                 1.0 = đổ nát (nửa trên sập, mái gãy, cháy xém, đống đổ nát lớn)
tien: tiến trình 0..1 (0 = còn lành nguyên vẹn, 1 = hỏng hẳn); các mảnh rơi theo trọng lực, xoay, đổi màu dần.
seed: cùng seed -> cùng một kiểu vỡ (giữ nguyên qua các cảnh).

Cái gì thay đổi (để bản hỏng không bao giờ trông giống bản lành):
  - khối lớn (tường, thân xe, quầy...) vỡ thành mảng có khe nứt; mảng ở cao rơi xuống đất thành đống vụn; lộ lòng nhà tối
  - mái (wedge) gãy từng đoạn, đoạn còn lại sụt xuống và nghiêng
  - kính -> lỗ đen + mảnh kính nhọn ở mép + mảnh kính dưới đất; đèn, neon tắt hẳn
  - đồ nhỏ (biển, chậu hoa, tay nắm, bánh xe...) rơi, đổ nghiêng
  - màu ám khói, bạc màu; một số mảng cháy đen
  - đống gạch vụn quanh chân
Muốn có khói / bụi / lửa thì thêm hieu_ung.khoi_bui, hieu_ung.no và sfx "no", "vo_kinh", "roi"."""
import copy, math
import numpy as np
from rbx3d import Part, rot_x, rot_y, rot_z, lin

def _rodrigues(axis, ang):
    a = np.asarray(axis, float); a = a / (np.linalg.norm(a) + 1e-9)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def _ham_khoi(col_lin, rng, muc, chay=False):
    """Màu ám khói / bạc màu (trong không gian tuyến tính của Part.col)."""
    c = np.asarray(col_lin, float)
    g = c.mean(); k = 1 - muc * rng.uniform(0.25, 0.55)
    c = (c * (1 - 0.45 * muc) + g * 0.45 * muc) * k + np.array([0.012, 0.010, 0.008]) * muc
    if chay: c = np.array([0.018, 0.016, 0.015]) + c * 0.12
    return c


class _Manh:
    """Một mảnh: tư thế lúc lành (c0, R0, col0) và lúc hỏng (c1, rot, col1)."""
    def __init__(self, p, c1=None, Rd=None, col1=None, s1=None, an=False, moc=0.0):
        self.p = p; self.c0 = p.c.copy(); self.R0 = p.R.copy(); self.col0 = np.asarray(p.col, float).copy(); self.s0 = p.s.copy()
        self.c1 = self.c0 if c1 is None else np.asarray(c1, float)
        self.Rd = Rd if Rd is not None else (np.array([0, 1.0, 0]), 0.0)
        self.col1 = self.col0 if col1 is None else col1
        self.s1 = self.s0 if s1 is None else np.asarray(s1, float)
        self.an = an            # True = chỉ hiện khi đã hỏng (đống vụn mới, mảnh kính dưới đất)
        self.moc = moc          # trễ bắt đầu rơi (0..0.5): mảng trên cao rơi sau

    def at(self, u):
        if u >= 1 - 1e-6: v = 1.0
        else: v = float(np.clip((u - self.moc) / max(1e-3, 1 - self.moc), 0, 1))
        if self.an and v <= 0: return None
        q = copy.copy(self.p)
        fall = v * v                                   # rơi nhanh dần (trọng lực)
        q.c = self.c0 + (self.c1 - self.c0) * np.array([v, fall, v])
        ax, ang = self.Rd; q.R = _rodrigues(ax, ang * v) @ self.R0
        q.col = self.col0 + (self.col1 - self.col0) * min(1.0, u * 1.4)
        q.s = self.s0 + (self.s1 - self.s0) * v if not self.an else self.s1 * max(0.05, v ** 0.5)
        q.rad = float(min(q.rad, 0.499 * q.s.min()))
        return q


def _ground_y(p_list):
    return float(min(((np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]) * p.s) @ p.R.T + p.c)[:, 1].min()
                     for p in p_list))


def lam_hong(parts, muc=1.0, seed=0, tien=1.0, nen_y=None, vun=True):
    """Trả về list Part mới (không sửa list gốc). Xem docstring đầu file."""
    if not parts: return []
    if tien <= 0: return [copy.copy(p) for p in parts]
    muc = float(np.clip(muc, 0.15, 1.0))
    rng = np.random.default_rng(seed)
    gy = _ground_y(parts) if nen_y is None else nen_y
    allc = np.array([p.c for p in parts]); cx, cz = allc[:, 0].mean(), allc[:, 2].mean()
    ytop = max(p.c[1] + p.s.max() / 2 for p in parts); H = max(ytop - gy, 1.0)
    vols = [p.s.prod() for p in parts]; big_cut = max(6.0, 0.02 * max(vols))
    xs = [p.c[0] for p in parts]; zs = [p.c[2] for p in parts]
    span = max(max(xs) - min(xs), max(zs) - min(zs), 2.0)
    M = []
    rubble_cols = []

    def ra_dat(c, s, xa=None):
        """Chỗ một mảnh rơi xuống đất: lệch ra ngoài theo hướng từ tâm vật."""
        d = np.array([c[0] - cx, c[2] - cz]); n = np.linalg.norm(d)
        d = d / n if n > 1e-3 else np.array([math.cos(rng.uniform(0, 6.3)), math.sin(rng.uniform(0, 6.3))])
        r = rng.uniform(0.3, 1.0) * min(4.0, 0.25 * span + 1.0) * muc
        hmin = float(min(s)) / 2
        return np.array([c[0] + d[0] * r + rng.normal(0, 0.6), gy + hmin * rng.uniform(0.5, 0.9), c[2] + d[1] * r + rng.normal(0, 0.6)])

    for p, vol in zip(parts, vols):
        p = copy.copy(p)
        is_glass = p.mat in ("Glass",) or (p.mat == "Neon")
        # ---------------- đèn tắt
        if p.light is not None or p.em > 0.05 or p.mat == "Neon":
            p.light = None; p.em = 0.0
            if p.mat == "Neon": p.mat = "Glass"; p.col = lin((40, 40, 46))
        hf = float(np.clip((p.c[1] - gy) / H, 0, 1))
        # ---------------- kính vỡ -> lỗ đen (+ mảnh nhọn ở mép nếu là tấm kính phẳng) + mảnh kính dưới đất
        if is_glass:
            planar = min(p.s[0], p.s[1]) > 0.5 and p.s[2] < 0.5 * max(p.s[0], p.s[1])
            M.append(_Manh(p, col1=np.asarray(lin((22, 22, 26)), float)))
            M[-1].p.mat = "SmoothPlastic"; M[-1].p.em = 0.0; M[-1].p.decal = None
            if planar and rng.uniform() < 0.9:
                for j in range(int(rng.integers(3, 6))):          # mảnh kính nhọn còn dính mép khung
                    if rng.uniform() < 0.5: ex, ey = rng.uniform(-0.4, 0.4), float(rng.choice([-0.5, 0.5]))
                    else: ex, ey = float(rng.choice([-0.5, 0.5])), rng.uniform(-0.4, 0.4)
                    ln = rng.uniform(0.3, 0.6) * min(p.s[0], p.s[1]); wd = ln * rng.uniform(0.3, 0.55)
                    inward = np.array([-ex if abs(ex) == 0.5 else 0.0, -ey if abs(ey) == 0.5 else 0.0]) * 2
                    loc = np.array([ex * p.s[0] + inward[0] * ln * 0.45, ey * p.s[1] + inward[1] * ln * 0.45, p.s[2] * 0.8])
                    Rs = p.R @ rot_z(math.atan2(inward[1], inward[0]) - math.pi / 2)
                    sh = Part(p.c + p.R @ loc, (wd, ln, 0.05), (170, 200, 215), Rs, shape="spike", mat="Glass", rad=0.01)
                    M.append(_Manh(sh, an=True))
            for j in range(int(rng.integers(2, 5))):              # mảnh kính dưới đất
                s = np.array([rng.uniform(0.2, 0.5), 0.04, rng.uniform(0.15, 0.4)])
                gp = ra_dat(p.c, s); gp[1] = gy + 0.03
                M.append(_Manh(Part(gp, s, (175, 205, 220), rot_y(rng.uniform(0, 6.3)), mat="Glass"), an=True))
            continue
        solid = p.shape in ("block", "rbox") and vol >= big_cut and p.s.min() >= 0.25
        # ---------------- khối lớn -> vỡ thành mảng
        if solid:
            cs = float(np.clip((vol ** (1 / 3)) * 0.45, 1.4, 3.2))
            n = np.clip(np.round(p.s / cs), 1, 7).astype(int)
            step = p.s / n
            hollow = n.min() >= 3 and p.s.min() >= 3.0
            rubble_cols.append(np.asarray(p.col))
            if hollow:                                            # lòng nhà tối, chỉ thấy qua lỗ thủng
                inner = Part(p.c, p.s - 2 * step * 0.98, (30, 26, 24), p.R, mat="Concrete")
                M.append(_Manh(inner, an=True))
            for i in range(n[0]):
                for j in range(n[1]):
                    for k in range(n[2]):
                        if hollow and 0 < i < n[0] - 1 and 0 < j < n[1] - 1 and 0 < k < n[2] - 1: continue
                        loc = (np.array([i, j, k]) + 0.5) * step - p.s / 2
                        c = p.c + p.R @ loc; h_ = float(np.clip((c[1] - gy) / H, 0, 1))
                        q = Part(c, step, (0, 0, 0), p.R, shape="block", mat=p.mat if p.mat not in ("Glass",) else "Concrete",
                                 bevel=0.04, rad=getattr(p, "rad", 0.1))
                        q.col = np.asarray(p.col, float).copy(); q.decal = None; q.split = None
                        chay = rng.uniform() < 0.22 * muc
                        col1 = _ham_khoi(q.col, rng, muc, chay)
                        pr = muc * (0.08 + 0.72 * h_ ** 1.3) if muc >= 0.45 else muc * 0.12 * h_
                        if rng.uniform() < pr:                    # mảng rơi xuống thành vụn
                            sc = rng.uniform(0.55, 0.9)
                            s1 = step * sc
                            M.append(_Manh(q, c1=ra_dat(c, s1), Rd=(rng.normal(size=3), rng.uniform(0.6, 2.2)), col1=col1, s1=s1,
                                           moc=0.35 * (1 - h_)))
                        else:                                     # mảng còn lại: khe nứt, xô lệch
                            jit = rng.normal(0, 0.09, 3) * muc * step.min()
                            drop = muc * 0.25 * h_ * rng.uniform(0, 1) * step[1]
                            M.append(_Manh(q, c1=c + jit - np.array([0, drop, 0]), Rd=(rng.normal(size=3), muc * math.radians(rng.uniform(1, 7))),
                                           col1=col1, s1=step * (1 - 0.07 * muc - rng.uniform(0, 0.04))))
            continue
        # ---------------- mái (wedge) -> gãy từng đoạn theo bề ngang
        if p.shape == "wedge" and vol >= 4:
            nx = int(np.clip(round(p.s[0] / 2.6), 2, 8)); sx = p.s[0] / nx
            for i in range(nx):
                loc = np.array([(i + 0.5) * sx - p.s[0] / 2, 0, 0]); c = p.c + p.R @ loc
                q = copy.copy(p); q.c = c; q.s = np.array([sx * 0.97, p.s[1], p.s[2]]); q.decal = None
                col1 = _ham_khoi(np.asarray(p.col), rng, muc, rng.uniform() < 0.3 * muc)
                if rng.uniform() < muc * 0.6:
                    s1 = q.s * rng.uniform(0.5, 0.8)
                    M.append(_Manh(q, c1=ra_dat(c, s1), Rd=(rng.normal(size=3), rng.uniform(0.8, 2.4)), col1=col1, s1=s1, moc=0.2))
                else:
                    sag = muc * rng.uniform(0.4, 1.8)
                    M.append(_Manh(q, c1=c - np.array([0, sag, 0]), Rd=(p.R[:, 0] * rng.choice([-1, 1]), muc * math.radians(rng.uniform(6, 22))),
                                   col1=col1))
            continue
        # ---------------- đồ nhỏ, trụ, cầu: rơi / đổ / lệch
        col1 = _ham_khoi(np.asarray(p.col), rng, muc * 0.8, rng.uniform() < 0.12 * muc)
        roi = rng.uniform() < (0.55 * muc if vol < big_cut else 0.25 * muc) and hf > 0.03
        if roi:
            M.append(_Manh(p, c1=ra_dat(p.c, p.s), Rd=(rng.normal(size=3), rng.uniform(0.6, 1.8)), col1=col1, moc=0.15 * (1 - hf)))
        else:
            M.append(_Manh(p, c1=p.c + rng.normal(0, 0.06, 3) * muc, Rd=(rng.normal(size=3), muc * math.radians(rng.uniform(2, 14))), col1=col1))
    # ---------------- đống gạch vụn quanh chân
    if vun and muc >= 0.3:
        base = rubble_cols or [np.asarray(p.col) for p in parts[:6]]
        nv = int(np.clip(muc * span * 2.2, 8, 70))
        for i in range(nv):
            s = np.array([rng.uniform(0.35, 1.5), rng.uniform(0.25, 0.9), rng.uniform(0.35, 1.4)]) * (0.6 + 0.6 * muc)
            ang = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.2, 0.62) * span
            c = np.array([cx + math.cos(ang) * r, gy + s[1] * 0.4, cz + math.sin(ang) * r])
            col = _ham_khoi(base[i % len(base)], rng, muc) if i % 3 else np.asarray(lin((120, 116, 110)), float)
            q = Part(c, s, (0, 0, 0), rot_y(rng.uniform(0, 6.3)) @ rot_x(rng.uniform(-0.4, 0.4)), mat="Concrete", bevel=0.05)
            q.col = np.asarray(col, float)
            M.append(_Manh(q, an=True))
    out = []
    for m in M:
        q = m.at(float(tien))
        if q is not None:
            q.hong = muc                  # đánh dấu đồ hỏng (lien_mach.py kiểm: cảnh sau không được lành lại)
            out.append(q)
    return out


def lanh_va_hong(ham, *a, muc=1.0, seed=0, **kw):
    """Tiện: trả (bản_lành, bản_hỏng) của một đạo cụ, ví dụ: NHA, NHA_HONG = HH.lanh_va_hong(B.nha_ong, 0, -20, muc=1)."""
    P = ham(*a, **kw)
    return P, lam_hong(P, muc=muc, seed=seed)
