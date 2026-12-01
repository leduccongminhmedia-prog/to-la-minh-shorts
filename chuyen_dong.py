"""Thư viện chuyển động gọi bằng tên cho nhân vật người hộp (rbx3d.character / minh).

    import chuyen_dong as cd
    P += cd.minh_dong((0, 0, -16), "vay_tay", t, yaw=15)          # Minh vẫy tay, t = giây kể từ lúc bắt đầu động tác
    P += cd.nguoi_dong((2, 0, -16), "chay", t, yaw=-90, **npc_cfg)  # nhân vật khác
    tu = cd.dong("di", t)                                         # chỉ lấy dict tư thế (+ "_tien": quãng đã đi, stud)
    tu = cd.chuyen("dung", "nhay_mung", t, luc=0.6)              # chuyển mượt giữa 2 động tác ở giây 0.6

Động tác lặp (đi, chạy, vẫy…) chạy mãi theo t. Động tác một lần (ngã, cúi chào, giật mình…) dài DAI[tên] giây rồi giữ
tư thế cuối. `toc` = tốc độ (1 = chuẩn), `manh` = biên độ. Đồ cầm tay: do_vat("bua") … truyền vào holdR/holdL.
Danh sách: cd.DANH_SACH (tên -> mô tả). Bảng ảnh: assets/bang_chuyen_dong.jpg."""
import math
import numpy as np
from rbx3d import Part, rot_x, rot_y, rot_z, character, minh

TAU = 2 * math.pi


def _s(x): return math.sin(TAU * x)
def _c(x): return math.cos(TAU * x)
def _ez(u):                       # 0..1 êm hai đầu
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
def _out(u):                      # bật nhanh, chậm dần
    u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3
def _key(t, keys):
    """Nội suy khung khóa: keys = [(giây, dict), ...] (êm giữa các khóa)."""
    if t <= keys[0][0]: return dict(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1: return tron(a, b, _ez((t - t0) / max(1e-6, t1 - t0)))
    return dict(keys[-1][1])


def tron(a, b, u):
    """Trộn hai tư thế (dict): số nội suy tuyến tính, thứ khác lấy theo bên gần hơn."""
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k, _MAC.get(k, 0.0)), b.get(k, _MAC.get(k, 0.0))
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
            out[k] = va + (vb - va) * u
        elif isinstance(va, tuple) and isinstance(vb, tuple) and len(va) == len(vb) and all(isinstance(x, (int, float)) for x in va + vb):
            out[k] = tuple(x + (y - x) * u for x, y in zip(va, vb))
        else:
            out[k] = va if u < 0.5 else vb
    return out


_MAC = dict(squash=1.0, eyes=(0.0, 0.0))     # giá trị mặc định khác 0


# ------------------------------------------------------------------ đồ cầm tay (khung bàn tay: -y = hướng ngón, +z = trước)
def do_vat(ten, mau=None):
    """Đồ vật để cầm: bua, dien_thoai, hop, co, coc, sach, kiem, gay, hoa, kem, bong_bay, tui, muong.
    Truyền vào holdR=/holdL=. Đồ to (hop) đặt lệch sang giữa hai tay khi cầm bằng tay phải."""
    I = np.eye(3); X90 = rot_x(math.pi / 2)
    if ten == "bua":
        return [Part((0, 0, 0.85), (0.2, 1.9, 0.2), mau or (122, 84, 52), X90, shape="cylinder", mat="Wood"),
                Part((0, 0, 1.85), (0.46, 0.46, 0.95), (96, 96, 104), rot_y(math.pi / 2), mat="Metal", bevel=0.04)]
    if ten == "dien_thoai":
        return [Part((0, -0.15, 0.2), (0.62, 1.1, 0.1), mau or (30, 30, 34), I, shape="rbox", rad=0.08, mat="Plastic"),
                Part((0, -0.15, 0.26), (0.54, 0.98, 0.02), (60, 120, 210), I, shape="block", mat="Glass", emissive=0.6)]
    if ten == "hop":
        return [Part((-1.5, 0.3, 0.35), (2.2, 1.6, 1.7), mau or (176, 130, 80), I, mat="Cardboard" if False else "Wood", bevel=0.03),
                Part((-1.5, 0.3, 1.21), (0.5, 1.62, 0.02), (212, 190, 140), I)]
    if ten == "co":
        return [Part((0, 0, 1.6), (0.12, 3.6, 0.12), (220, 220, 225), X90, shape="cylinder", mat="Metal"),
                Part((0, -0.65, 2.8), (0.06, 1.2, 1.6), mau or (210, 40, 40), I, mat="Fabric")]
    if ten == "coc":
        return [Part((0, -0.1, 0.45), (0.55, 0.7, 0.55), mau or (240, 240, 240), I, shape="cylinder", mat="Ceramic"),
                Part((0, 0.27, 0.45), (0.48, 0.04, 0.48), (90, 55, 35), I, shape="cylinder")]
    if ten == "sach":
        return [Part((0, -0.2, 0.45), (1.2, 1.5, 0.28), mau or (170, 40, 40), I, mat="Fabric", bevel=0.02),
                Part((0, -0.2, 0.45), (1.12, 1.44, 0.3), (245, 240, 225), I)]
    if ten == "kiem":
        return [Part((0, 0, 0.1), (0.2, 0.7, 0.2), (60, 40, 30), X90, shape="cylinder", mat="Leather"),
                Part((0, 0, 0.5), (0.9, 0.12, 0.18), (200, 170, 60), I, mat="Gold"),
                Part((0, 0, 2.1), (0.3, 0.08, 3.0), mau or (210, 215, 225), I, mat="Metal")]
    if ten == "gay":
        return [Part((0, 0, 0.3), (0.18, 4.2, 0.18), mau or (120, 82, 50), X90, shape="cylinder", mat="Wood")]
    if ten == "hoa":
        return [Part((0, 0, 0.6), (0.08, 1.4, 0.08), (60, 140, 50), X90, shape="cylinder", mat="Grass"),
                Part((0, 0, 1.35), (0.45, 0.45, 0.45), mau or (235, 70, 110), I, shape="ball", mat="Fabric")]
    if ten == "kem":
        return [Part((0, 0, 0.35), (0.34, 0.8, 0.34), (210, 160, 90), X90, shape="cylinder", mat="Wood"),
                Part((0, 0, 0.85), (0.5, 0.5, 0.5), mau or (250, 190, 210), I, shape="ball", mat="SmoothPlastic")]
    if ten == "bong_bay":
        return [Part((0, 0, 1.6), (0.03, 3.2, 0.03), (240, 240, 240), X90, shape="cylinder"),
                Part((0, 0, 3.6), (1.1, 1.3, 1.1), mau or (230, 50, 60), I, shape="ball", mat="Plastic")]
    if ten == "tui":
        return [Part((0, -0.9, 0.0), (1.2, 1.2, 0.5), mau or (60, 90, 160), I, shape="rbox", rad=0.12, mat="Fabric"),
                Part((0, -0.15, 0.0), (0.08, 0.5, 0.08), (40, 40, 44), I, shape="cylinder")]
    if ten == "muong":
        return [Part((0, 0, 0.5), (0.12, 1.1, 0.12), (200, 200, 210), X90, shape="cylinder", mat="Metal"),
                Part((0, 0, 1.1), (0.34, 0.1, 0.45), (200, 200, 210), I, shape="ball", mat="Metal")]
    raise KeyError(f"không có đồ vật '{ten}'")



# ------------------------------------------------------------------ đặt bàn tay vào một điểm (IK đơn giản)
from functools import lru_cache


def _grip(a, sa, el, tw, side, soft=False):
    R = rot_z(math.radians(sa * side)) @ rot_x(-math.radians(a)) @ rot_y(math.radians(-tw * side))
    J = np.array([0, -1.0, 0]); g = np.array([0, -1.98 if soft else -1.8, 0])
    return np.array([1.5 * side, 3.86, 0]) + R @ (J + rot_x(-math.radians(el)) @ (g - J))


@lru_cache(maxsize=512)
def _ik(x, y, z, side, soft, tw_hint):
    from scipy.optimize import minimize
    tgt = np.array([x, y, z])
    def f(v):
        a, sa, el, tw = v
        d = _grip(a, sa, el, tw, side, soft) - tgt
        Re = rot_z(math.radians(sa * side)) @ rot_x(-math.radians(a))
        ey = 3.86 + (Re @ np.array([0, -1.0, 0]))[1]              # khuỷu tay càng thấp càng tự nhiên
        pen = 0.006 * max(0.0, ey - 3.2) ** 2 + 0.00004 * (tw - tw_hint) ** 2 + 0.000005 * sa ** 2 + (max(0, -el) + max(0, el - 150) + max(0, abs(sa) - 95)) * 0.05
        return d @ d + pen
    best = None
    for a0 in (30, 90, 150):
        for el0 in (30, 100):
            for sa0 in (-25, 25):
                x0 = np.array([a0, sa0, el0, tw_hint])
                simp = np.vstack([x0] + [x0 + np.eye(4)[i] * 20 for i in range(4)])
                r = minimize(f, x0, method="Nelder-Mead", options=dict(xatol=0.3, fatol=1e-6, maxiter=800, initial_simplex=simp))
                if best is None or r.fun < best.fun: best = r
    a, sa, el, tw = best.x
    return float(a), float(sa), float(el), float(tw)


def tay_toi(diem, ben="R", xoan=40.0, mem=False):
    """Tư thế tay để lòng bàn tay chạm `diem` = (x, y, z) theo tọa độ thân nhân vật (gốc ở chân, +z = trước mặt, +x = bên phải,
    y = cao; vai ở (±1.5, 3.86, 0), mặt ở (0, 4.66, 0.65)). Trả dict armR/armR_side/elbowR/armR_twist (hoặc L).
    Ví dụ chống cằm: tay_toi((0.1, 4.05, 0.75)); chạm vai người bên cạnh: tay_toi((3.4, 3.8, 0.2))."""
    side = 1 if ben == "R" else -1
    a, sa, el, tw = _ik(round(diem[0], 2), round(diem[1], 2), round(diem[2], 2), side, mem, float(xoan))
    return {f"arm{ben}": a, f"arm{ben}_side": sa, f"elbow{ben}": el, f"arm{ben}_twist": tw}

# ------------------------------------------------------------------ động tác
def _dung_tho(t, toc, m):
    b = 0.5 + 0.5 * _s(t * 0.28 * toc)
    return dict(breath=b * m, armL=2 * b, armR=2 * b, head_tilt=-1 + 1.5 * b, armL_side=3, armR_side=3)


def _di(t, toc, m):
    f = 0.95 * toc; ph = t * f; sw = 28 * m
    s = _s(ph); s2 = abs(_s(ph))
    return dict(legL=sw * s, legR=-sw * s, kneeL=max(0, -s) * 35 * m + 5, kneeR=max(0, s) * 35 * m + 5,
                armL=-sw * s * 0.9, armR=sw * s * 0.9, elbowL=12 + 10 * max(0, -s), elbowR=12 + 10 * max(0, s),
                lift=0.07 * s2 - 0.05, twist=4 * s * m, head_yaw=-2 * s, _tien=4.2 * f * t * m)


def _chay(t, toc, m):
    f = 1.55 * toc; ph = t * f; s = _s(ph); s2 = abs(_s(ph))
    return dict(legL=48 * s * m, legR=-48 * s * m, kneeL=20 + 70 * max(0, -s) * m, kneeR=20 + 70 * max(0, s) * m,
                armL=-55 * s * m, armR=55 * s * m, elbowL=85, elbowR=85, lean=14 * m,
                lift=0.32 * s2 - 0.1, twist=8 * s, head_tilt=-6, _tien=11.0 * f / 1.55 * t * m)


def _ron_ren(t, toc, m):            # đi rón rén
    f = 0.6 * toc; s = _s(t * f)
    return dict(legL=22 * s, legR=-22 * s, kneeL=25 + 25 * max(0, -s), kneeR=25 + 25 * max(0, s), lift=-0.35,
                lean=18, armL=55, armR=55, elbowL=70, elbowR=70, armL_side=10, armR_side=10, head_tilt=-5,
                eyes=(0.8 * _s(t * 0.35), 0.0), _tien=1.6 * f * t)


def _nhay_tai_cho(t, toc, m):
    u = (t * toc * 1.1) % 1.0
    if u < 0.18:   # nhún
        k = _ez(u / 0.18); return dict(squash=1 - 0.18 * k, kneeL=40 * k, kneeR=40 * k, legL=25 * k, legR=25 * k, lean=10 * k, lift=-0.35 * k,
                                       armL=-30 * k, armR=-30 * k)
    if u < 0.82:   # bay
        v = (u - 0.18) / 0.64; h = 4 * v * (1 - v)
        return dict(lift=2.6 * h * m, squash=1 + 0.12 * (1 - v) * (v < 0.5), armL=150 * h + 20, armR=150 * h + 20, kneeL=30 * h, kneeR=30 * h,
                    legL=10, legR=10)
    k = 1 - _ez((u - 0.82) / 0.18)
    return dict(squash=1 - 0.2 * k, kneeL=45 * k, kneeR=45 * k, legL=25 * k, legR=25 * k, lift=-0.35 * k, lean=12 * k)


def _nhay_mung(t, toc, m):
    p = _nhay_tai_cho(t, toc * 1.2, m)
    p.update(armL=170, armR=170, armL_side=25, armR_side=25, elbowL=15, elbowR=15)
    return p


def _nhay_toi(t, toc, m):            # bật xa về phía trước, một lần (0.9 s)
    D = 0.9 / toc; u = t / D
    if u < 0.25:
        k = _ez(u / 0.25); return dict(squash=1 - 0.18 * k, kneeL=50 * k, kneeR=50 * k, legL=30 * k, legR=30 * k, lean=25 * k,
                                       lift=-0.4 * k, armL=-40 * k, armR=-40 * k, _tien=0)
    if u < 0.8:
        v = (u - 0.25) / 0.55; h = 4 * v * (1 - v)
        return dict(lift=2.2 * h * m, legL=40 - 50 * v, legR=-20 + 50 * v, kneeL=40, kneeR=40, armL=120, armR=120, lean=12,
                    _tien=6.0 * m * v)
    k = 1 - _ez(min(1, (u - 0.8) / 0.2))
    return dict(squash=1 - 0.2 * k, kneeL=55 * k, kneeR=55 * k, legL=30 * k, legR=30 * k, lift=-0.45 * k, lean=20 * k,
                armL=40 * k, armR=40 * k, _tien=6.0 * m)


def _nga_sap(t, toc, m):             # vấp, đổ úp mặt xuống đất
    return _key(t * toc, [(0, {}), (0.15, dict(legR=-40, kneeR=30, lean=20, armL=60, armR=60, head_tilt=-15)),
                          (0.45, dict(pitch=60, legR=-30, armL=150, armR=150, grounded=True, head_tilt=-20)),
                          (0.6, dict(pitch=88, armL=165, armR=165, armL_side=20, armR_side=20, grounded=True, squash=0.92)),
                          (0.75, dict(pitch=88, armL=165, armR=165, armL_side=25, armR_side=25, grounded=True, legL=-8, legR=8))])


def _nga_ngua(t, toc, m):            # trượt chân ngã ngửa
    return _key(t * toc, [(0, {}), (0.12, dict(legR=70, legL=20, lean=-15, armL=100, armR=100, armL_side=40, armR_side=40)),
                          (0.4, dict(pitch=-55, legR=80, legL=50, armL=140, armR=140, armL_side=50, armR_side=50, grounded=True)),
                          (0.6, dict(pitch=-90, legR=30, legL=10, armL=150, armR=150, armL_side=60, armR_side=60, grounded=True,
                                     squash=0.92)),
                          (0.8, dict(pitch=-90, legR=15, legL=5, armL=170, armR=170, armL_side=70, armR_side=70, grounded=True))])


def _truot_chan(t, toc, m):          # chới với giữ thăng bằng (lặp)
    s = _s(t * 1.6 * toc)
    return dict(legR=35 + 15 * s, legL=-10, kneeL=20, lean=-12 + 8 * s, side=10 * s, armL=110 + 30 * s, armR=110 - 30 * s,
                armL_side=60, armR_side=60, head_roll=8 * s)


def _lan(t, toc, m):                 # lộn vòng trên đất (1 vòng / 0.7 s)
    a = (t * toc / 0.7) * 360
    return dict(pitch=a, legL=110, legR=110, kneeL=130, kneeR=130, lean=50, armL=90, armR=90, elbowL=100, elbowR=100,
                grounded=True, _tien=4.5 * t * toc)


def _ngoi_xuong(t, toc, m):          # từ đứng ngồi xuống ghế (cao ~1.5 stud), một lần 0.6 s
    return _key(t * toc, [(0, {}), (0.6, POSE["ngoi_ghe"])])


def _dung_day(t, toc, m):            # từ nằm ngửa đứng dậy (1.2 s)
    return _key(t * toc, [(0, POSE["nam_ngua"]), (0.4, dict(pitch=-40, legL=90, legR=90, kneeL=100, kneeR=100, armL=-40, armR=-40,
                                                             grounded=True)),
                          (0.8, dict(legL=100, legR=100, kneeL=130, kneeR=130, lean=35, armL=60, armR=60, grounded=True)),
                          (1.2, {})])


def _vay_tay(t, toc, m):
    s = _s(t * 1.8 * toc)
    return dict(armR=25, armR_side=135 + 18 * s * m, elbowR=30, armR_twist=-70, head_tilt=-4, head_roll=-4 * s, breath=0.5 + 0.5 * s)


def _vay_hai_tay(t, toc, m):
    s = _s(t * 1.8 * toc)
    return dict(armR=20, armL=20, armR_side=135 + 18 * s * m, armL_side=135 - 18 * s * m, elbowR=25, elbowL=25, armR_twist=-70,
                armL_twist=-70, lift=0.1 * abs(s))


def _chi_tay(t, toc, m):             # chỉ thẳng về phía trước, nhấn nhịp
    s = _s(t * 0.9 * toc)
    return dict(armR=88 + 3 * s, elbowR=4, handR="point", lean=4, armL=5, head_tilt=-3, _gioi="chi")


def _chi_len(t, toc, m):
    s = _s(t * 0.9 * toc)
    return dict(armR=172 + 3 * s, armR_side=8, elbowR=0, handR="point", head_tilt=-12, eyes=(0, -1))


def _vo_tay(t, toc, m):
    s = abs(_s(t * 2.4 * toc))
    a = tron(tay_toi((0.3, 3.4, 1.3), "R", 60), tay_toi((0.8, 3.45, 1.2), "R", 60), s)
    b = tron(tay_toi((-0.3, 3.4, 1.3), "L", 60), tay_toi((-0.8, 3.45, 1.2), "L", 60), s)
    a.update(b); a.update(breath=s * 0.6, lift=0.04 * s)
    return a


def _khoanh_tay(t, toc, m):
    b = 0.5 + 0.5 * _s(t * 0.3)
    return dict(armL=48, armR=56, armL_side=-12, armR_side=-12, armL_twist=72, armR_twist=72, elbowL=118, elbowR=112,
                lean=-4, breath=b, head_tilt=-6)


def _chong_nanh(t, toc, m):
    b = 0.5 + 0.5 * _s(t * 0.3)
    return dict(armL=-12, armR=-12, armL_side=42, armR_side=42, armL_twist=95, armR_twist=95, elbowL=105, elbowR=105,
                lean=-6, breath=b, head_tilt=-8, legL_side=6, legR_side=6)


def _cui_chao(t, toc, m):            # một lần 1.2 s
    return _key(t * toc, [(0, {}), (0.35, dict(lean=48, head_tilt=10, armL=8, armR=8)), (0.8, dict(lean=48, head_tilt=10)), (1.2, {})])


def _up_mat(t, toc, m):              # úp mặt vào tay (facepalm)
    s = _s(t * 0.5 * toc)
    return dict(armR=82, armR_side=-22, armR_twist=25, elbowR=128, head_tilt=22 + 3 * s, lean=10, head_yaw=-8, side=-4)


def _gai_dau(t, toc, m):
    s = _s(t * 3.0 * toc)
    p = tay_toi((0.55 + 0.08 * s, 5.45, -0.1), "R", 30)
    p.update(head_roll=8, head_tilt=-4, eyes=(0.6, -0.6))
    return p


def _suy_nghi(t, toc, m):            # tay chống cằm
    b = _s(t * 0.4 * toc)
    p = tay_toi((0.15, 4.08, 0.78), "R", 45)
    p.update(tay_toi((0.3, 3.35, 0.95), "L", 70))
    p.update(head_tilt=-10 + 2 * b, head_roll=6, eyes=(0.7, -0.8))
    return p


def _nhun_vai(t, toc, m):            # nhún vai "chịu"
    u = 0.5 + 0.5 * _s(t * 0.8 * toc)
    return dict(armL=25, armR=25, armL_side=35, armR_side=35, elbowL=60 + 10 * u, elbowR=60 + 10 * u, armL_twist=-40, armR_twist=-40,
                breath=1.0 + 1.2 * u, head_roll=6 * u, head_tilt=-3)


def _lac_dau(t, toc, m):
    return dict(head_yaw=28 * _s(t * 1.6 * toc) * m, breath=0.3)


def _gat_dau(t, toc, m):
    return dict(head_tilt=6 + 12 * _s(t * 1.5 * toc) * m, breath=0.3)


def _dang_tay(t, toc, m):            # dang rộng hai tay (khoe, chào đón)
    b = 0.5 + 0.5 * _s(t * 0.5 * toc)
    return dict(armL=40, armR=40, armL_side=80 + 6 * b, armR_side=80 + 6 * b, elbowL=8, elbowR=8, lean=-5, head_tilt=-8, breath=b)


def _gio_tay_hoi(t, toc, m):
    s = _s(t * 1.2 * toc)
    return dict(armR=170, armR_side=4 + 4 * s, elbowR=8, head_tilt=-6, lift=0.06 * max(0, s), side=-3)


def _dap_bua(t, toc, m):             # đập búa lặp (0.8 s một nhát)
    u = (t * toc / 0.8) % 1.0
    if u < 0.55: k = _ez(u / 0.55); a, e, ln = 60 + 115 * k, 50 - 30 * k, -8 * k
    else: k = _out((u - 0.55) / 0.2); a, e, ln = 175 - 135 * k, 20 + 10 * k, -8 + 26 * k
    return dict(armR=a, elbowR=e, armL=a * 0.8, elbowL=e, armL_side=-12, armL_twist=30, lean=ln, holdR=do_vat("bua"),
                squash=1 - 0.05 * (u > 0.7 and u < 0.85), _sfx_moc=0.75)


def _nem(t, toc, m):                 # ném (một lần 0.7 s)
    return _key(t * toc, [(0, {}), (0.35, dict(armR=175, armR_side=10, elbowR=70, lean=-12, twist=-25, legL=20, legR=-20, armL=70)),
                          (0.5, dict(armR=70, elbowR=0, lean=18, twist=20, legL=25, legR=-25, armL=-20)),
                          (0.7, dict(armR=55, elbowR=10, lean=12, twist=10, legL=20, legR=-20, armL=-10))])


def _day(t, toc, m):                 # đẩy vật nặng (lặp, đi chậm)
    s = _s(t * 0.6 * toc)
    return dict(armL=90, armR=90, elbowL=25, elbowR=25, lean=30, legL=30 * s - 5, legR=-30 * s - 20, kneeL=25, kneeR=25,
                lift=-0.2, head_tilt=-15, _tien=1.2 * t * toc)


def _keo(t, toc, m):                 # kéo dây/vật lùi lại
    s = _s(t * 0.6 * toc)
    return dict(armL=80, armR=80, elbowL=30, elbowR=30, armL_side=-10, armR_side=-10, lean=-20, legL=25 + 10 * s, legR=-10 + 10 * s,
                kneeL=30, kneeR=20, lift=-0.3, _tien=-0.9 * t * toc)


def _be_do(t, toc, m):               # bê thùng trước bụng, có thể đi kèm
    s = _s(t * 0.9 * toc)
    return dict(armL=62, armR=62, elbowL=30, elbowR=30, armL_side=-4, armR_side=-4, lean=-6, holdR=do_vat("hop"),
                legL=18 * s, legR=-18 * s, kneeL=8, kneeR=8, lift=0.04 * abs(s) - 0.04)


def _be_qua_dau(t, toc, m):
    s = _s(t * 1.2 * toc)
    return dict(armL=170, armR=170, armL_side=20 + 3 * s, armR_side=20 + 3 * s, elbowL=20, elbowR=20, side=4 * s, legL_side=8,
                legR_side=8, kneeL=10, kneeR=10, lift=-0.1)


def _goi_dien(t, toc, m):            # nghe điện thoại
    b = _s(t * 0.3 * toc)
    p = tay_toi((0.85, 4.62, 0.12), "R", 60)
    p.update(holdR=do_vat("dien_thoai"), head_roll=-8, head_tilt=-3 + 2 * b, armL=-5, eyes=(-0.4, 0.2))
    return p


def _xem_dien_thoai(t, toc, m):
    return dict(armR=35, armR_side=-14, armR_twist=35, elbowR=85, holdR=do_vat("dien_thoai"), head_tilt=24, eyes=(0, 1),
                armL=30, armL_side=-14, armL_twist=50, elbowL=70)


def _an(t, toc, m):                  # đưa thìa lên miệng (lặp)
    u = _ez(0.5 + 0.5 * _s(t * 0.9 * toc))
    p = tron(tay_toi((0.7, 3.2, 1.25), "R", 40), tay_toi((0.25, 4.3, 0.95), "R", 40), u)
    p.update(holdR=do_vat("muong"), head_tilt=8 - 8 * u)
    return p


def _run_so(t, toc, m):              # run bần bật
    j = math.sin(t * 55) * 0.6 + math.sin(t * 37) * 0.4
    return dict(armL=55, armR=55, armL_side=-15, armR_side=-15, armL_twist=60, armR_twist=60, elbowL=110 + 6 * j, elbowR=110 - 6 * j,
                kneeL=18, kneeR=18, lift=-0.15 + 0.03 * j, lean=-6, side=2 * j, head_yaw=4 * j, eyes=(0.5 * j, 0))


def _giat_minh(t, toc, m):           # giật nảy người (một lần 0.6 s)
    return _key(t * toc, [(0, {}), (0.1, dict(lift=0.9, squash=1.1, armL=120, armR=120, armL_side=50, armR_side=50, elbowL=40, elbowR=40,
                                              lean=-14, legL_side=10, legR_side=10)),
                          (0.3, dict(lift=0.0, squash=0.95, armL=90, armR=90, armL_side=45, armR_side=45, elbowL=60, elbowR=60, lean=-10)),
                          (0.6, dict(armL=70, armR=70, armL_side=35, armR_side=35, elbowL=70, elbowR=70, lean=-8))])


def _cuoi_rung_vai(t, toc, m):
    s = abs(_s(t * 3.2 * toc))
    return dict(breath=0.5 + 1.2 * s, lean=10 + 6 * s, head_tilt=-6 - 6 * s, armL=40, armR=40, armL_side=-10, armR_side=-10,
                armL_twist=60, armR_twist=60, elbowL=70, elbowR=70, lift=0.05 * s)


def _cuoi_lan(t, toc, m):            # cười ngặt nghẽo, ngửa ra sau ôm bụng
    s = abs(_s(t * 2.6 * toc))
    return dict(lean=-18 - 6 * s, head_tilt=-20, armL=30, armR=30, armL_side=-16, armR_side=-16, armL_twist=80, armR_twist=80,
                elbowL=80, elbowR=80, breath=1 + s, legL_side=6, legR_side=6)


def _guc_dau(t, toc, m):             # thất vọng gục đầu, vai xuôi
    b = _s(t * 0.25 * toc)
    return dict(lean=18, head_tilt=28 + 2 * b, armL=-4, armR=-4, armL_side=-4, armR_side=-4, kneeL=6, kneeR=6, lift=-0.05, breath=0.2)


def _khoc(t, toc, m):                # hai tay dụi mắt, vai run
    j = math.sin(t * 18) * 0.5
    return dict(armL=78, armR=78, armL_side=-20, armR_side=-20, armL_twist=25, armR_twist=25, elbowL=130, elbowR=130,
                head_tilt=15 + 2 * j, lean=8, breath=0.8 + 0.4 * j)


def _gian_dam_chan(t, toc, m):       # giận dậm chân
    u = (t * toc * 1.6) % 1.0; up = 4 * u * (1 - u) if u < 1 else 0
    sideR = int(t * toc * 1.6) % 2 == 0
    p = dict(armL=-12, armR=-12, armL_side=14, armR_side=14, elbowL=20, elbowR=20, lean=8, head_tilt=-6)
    if sideR: p.update(legR=45 * up, kneeR=70 * up)
    else: p.update(legL=45 * up, kneeL=70 * up)
    p["squash"] = 1 - 0.05 * (u > 0.85)
    return p


def _ngai(t, toc, m):                # ngại ngùng: tay sau lưng, lắc người, mũi chân di
    s = _s(t * 0.5 * toc)
    return dict(armL=-28, armR=-28, armL_side=-10, armR_side=-10, armL_twist=-60, armR_twist=-60, elbowL=40, elbowR=40,
                side=5 * s, twist=10 * s, head_tilt=10, head_roll=8, legR=12, kneeR=20, legR_side=-6, eyes=(0.6 * s, 0.6))


def _chay_tron(t, toc, m):           # chạy hoảng loạn, tay vung lên trời
    p = _chay(t, toc * 1.1, m)
    s = _s(t * 1.7 * toc)
    p.update(armL=150 + 25 * s, armR=150 - 25 * s, armL_side=35, armR_side=35, elbowL=20, elbowR=20, lean=8, head_tilt=-10)
    return p


def _ngu_gat(t, toc, m):             # đứng ngủ gật
    u = (t * toc / 3.0) % 1.0; d = _ez(min(1, u / 0.8)) if u < 0.8 else 1 - _out((u - 0.8) / 0.2)
    return dict(head_tilt=32 * d, lean=6 * d, armL=-3, armR=-3, kneeL=6 * d, kneeR=6 * d, breath=0.6)


MOTIONS = {
    # di chuyển
    "dung": (lambda t, toc, m: {}, "đứng thẳng"), "dung_tho": (_dung_tho, "đứng thở nhẹ (nền cho mọi cảnh nói)"),
    "di": (_di, "đi bộ ~4 stud/giây"), "chay": (_chay, "chạy ~11 stud/giây"), "ron_ren": (_ron_ren, "đi rón rén"),
    "chay_tron": (_chay_tron, "chạy hoảng, tay vung trời"),
    "nhay_tai_cho": (_nhay_tai_cho, "nhảy tại chỗ (lặp)"), "nhay_toi": (_nhay_toi, "bật xa về trước (0.9 s)"),
    "nga_sap": (_nga_sap, "vấp ngã úp mặt (0.75 s)"), "nga_ngua": (_nga_ngua, "trượt chân ngã ngửa (0.8 s)"),
    "truot_chan": (_truot_chan, "chới với giữ thăng bằng"), "lan": (_lan, "lộn vòng trên đất"),
    "ngoi_xuong": (_ngoi_xuong, "ngồi xuống ghế (0.6 s)"), "dung_day": (_dung_day, "nằm -> đứng dậy (1.2 s)"),
    # cử chỉ
    "vay_tay": (_vay_tay, "vẫy một tay"), "vay_hai_tay": (_vay_hai_tay, "vẫy hai tay"), "chi_tay": (_chi_tay, "chỉ thẳng trước"),
    "chi_len": (_chi_len, "chỉ lên trời"), "vo_tay": (_vo_tay, "vỗ tay"), "khoanh_tay": (_khoanh_tay, "khoanh tay"),
    "chong_nanh": (_chong_nanh, "chống nạnh"), "cui_chao": (_cui_chao, "cúi chào (1.2 s)"), "up_mat": (_up_mat, "úp mặt vào tay"),
    "gai_dau": (_gai_dau, "gãi đầu"), "suy_nghi": (_suy_nghi, "tay chống cằm suy nghĩ"), "nhun_vai": (_nhun_vai, "nhún vai"),
    "lac_dau": (_lac_dau, "lắc đầu"), "gat_dau": (_gat_dau, "gật đầu"), "dang_tay": (_dang_tay, "dang rộng hai tay"),
    "gio_tay_hoi": (_gio_tay_hoi, "giơ tay xin hỏi"),
    # hành động
    "dap_bua": (_dap_bua, "đập búa (0.8 s/nhát, cầm búa sẵn)"), "nem": (_nem, "ném (0.7 s)"), "day": (_day, "đẩy vật nặng"),
    "keo": (_keo, "kéo lùi"), "be_do": (_be_do, "bê thùng trước bụng"), "be_qua_dau": (_be_qua_dau, "nâng vật qua đầu"),
    "goi_dien": (_goi_dien, "nghe điện thoại"), "xem_dien_thoai": (_xem_dien_thoai, "cúi xem điện thoại"), "an": (_an, "xúc ăn"),
    # cảm xúc
    "run_so": (_run_so, "run sợ"), "giat_minh": (_giat_minh, "giật nảy mình (0.6 s)"), "cuoi_rung_vai": (_cuoi_rung_vai, "cười rung vai"),
    "cuoi_lan": (_cuoi_lan, "cười ngửa ôm bụng"), "nhay_mung": (_nhay_mung, "nhảy mừng"), "guc_dau": (_guc_dau, "thất vọng gục đầu"),
    "khoc": (_khoc, "khóc dụi mắt"), "gian_dam_chan": (_gian_dam_chan, "giận dậm chân"), "ngai": (_ngai, "ngại ngùng"),
    "ngu_gat": (_ngu_gat, "đứng ngủ gật"),
}
DANH_SACH = {k: v[1] for k, v in MOTIONS.items()}
DAI = {"nhay_toi": 0.9, "nga_sap": 0.75, "nga_ngua": 0.8, "ngoi_xuong": 0.6, "dung_day": 1.2, "cui_chao": 1.2, "nem": 0.7,
       "giat_minh": 0.6}
# biểu cảm gợi ý khi không truyền expr
GOI_Y_MAT = {"nga_sap": "shocked", "nga_ngua": "shocked", "truot_chan": "scared", "run_so": "scared", "giat_minh": "shocked",
             "cuoi_rung_vai": "laugh", "cuoi_lan": "laugh", "nhay_mung": "happy", "guc_dau": "disappointed", "khoc": "crying",
             "gian_dam_chan": "angry", "ngai": "embarrassed", "up_mat": "annoyed", "gai_dau": "embarrassed", "suy_nghi": "thinking",
             "chay_tron": "scared", "ngu_gat": "sleepy", "vay_tay": "happy", "vay_hai_tay": "happy", "chong_nanh": "smug",
             "khoanh_tay": "smug", "nhun_vai": "doubt", "ron_ren": "nervous", "lac_dau": "annoyed", "dap_bua": "determined",
             "day": "determined", "keo": "determined", "be_qua_dau": "determined", "dang_tay": "happy", "vo_tay": "happy",
             # thêm theo bộ biểu cảm mới
             "nhay_toi": "excited", "chi_tay": "surprised", "chi_len": "idea", "cui_chao": "blush", "gio_tay_hoi": "confused",
             "nem": "determined", "be_do": "determined", "goi_dien": "smile", "xem_dien_thoai": "thinking", "an": "yum",
             "gat_dau": "smile", "lan": "dizzy"}
GOI_Y_MAT.update({"chay_tron": "panic", "run_so": "terrified", "khoc": "bawling", "gian_dam_chan": "furious", "nga_sap": "dizzy"})

# Tư thế tĩnh
POSE = {
    "ngoi_ghe": dict(legL=88, legR=88, kneeL=88, kneeR=88, lift=-0.72, armL=22, armR=22, elbowL=40, elbowR=40, lean=-3),
    "ngoi_xom": dict(legL=105, legR=105, kneeL=140, kneeR=140, legL_side=14, legR_side=14, lean=28, armL=60, armR=60, elbowL=30,
                     elbowR=30, grounded=True),
    "ngoi_bet": dict(legL=88, legR=88, lean=-8, armL=-28, armR=-28, grounded=True),
    "ngoi_bo_goi": dict(legL=100, legR=100, kneeL=130, kneeR=130, lean=20, armL=58, armR=58, armL_side=-18, armR_side=-18,
                        armL_twist=70, armR_twist=70, elbowL=40, elbowR=40, grounded=True),
    "quy": dict(kneeL=90, kneeR=90, grounded=True, armL=8, armR=8),
    "quy_mot_goi": dict(legL=85, kneeL=85, legR=-5, kneeR=90, grounded=True),
    "nam_ngua": dict(pitch=-90, grounded=True, armL_side=12, armR_side=12),
    "nam_up": dict(pitch=90, grounded=True, armL=170, armR=170, armL_side=15, armR_side=15),
    "nam_nghieng": dict(roll=88, grounded=True, legL=30, legR=20, kneeL=40, kneeR=30, armL=60, armR=40, elbowL=60),
}


def dong(ten, t, toc=1.0, manh=1.0):
    """Dict tư thế của động tác `ten` ở giây t. Khóa "_tien" = quãng đã đi về phía trước (stud), các khóa "_" khác bỏ qua."""
    if ten in POSE: return dict(POSE[ten])
    fn = MOTIONS[ten][0]
    if ten in DAI: t = min(t, DAI[ten] / toc)
    return fn(max(0.0, t), toc, manh)


def chuyen(ten1, ten2, t, luc, dai=0.25, toc=1.0, manh=1.0):
    """Đổi từ động tác ten1 sang ten2 ở giây `luc`, trộn trong `dai` giây (ten2 bắt đầu tính giờ từ `luc`)."""
    a = dong(ten1, t, toc, manh)
    if t <= luc: return a
    b = dong(ten2, t - luc, toc, manh)
    u = _ez((t - luc) / dai)
    if u >= 1: return b
    out = tron(a, b, u)
    if "_tien" in a: out["_tien"] = a["_tien"] if "_tien" not in b else out["_tien"]
    return out


def _ap(base, yaw, pose):
    pose = dict(pose); tien = pose.pop("_tien", 0.0)
    for k in [k for k in pose if k.startswith("_")]: pose.pop(k)
    if pose.get("grounded") is not True: pose.pop("grounded", None)
    if isinstance(pose.get("grounded"), float): pose.pop("grounded")
    x, y, z = base; a = math.radians(yaw)
    return (x + math.sin(a) * tien, y, z + math.cos(a) * tien), pose


def nguoi_dong(base, ten, t, yaw=0.0, toc=1.0, manh=1.0, them=None, **kw):
    """character() đang làm động tác `ten`. them: dict cộng thêm/ghi đè tư thế. kw: tham số character (màu áo, expr...)."""
    pose = chuyen(ten[0], ten[1], t, ten[2], toc=toc, manh=manh) if isinstance(ten, tuple) else dong(ten, t, toc, manh)
    if them: pose.update(them)
    b, pose = _ap(base, yaw, pose)
    nm = (ten[1] if t >= ten[2] else ten[0]) if isinstance(ten, tuple) else ten   # đang chuyển: mặt theo động tác đang làm
    if "expr" not in kw and nm in GOI_Y_MAT: kw["expr"] = GOI_Y_MAT[nm]          # không ghi expr -> mặt tự theo động tác
    for k, v in kw.items():
        if k in pose and isinstance(v, (int, float)) and isinstance(pose[k], (int, float)) and k not in ("scale", "seed"):
            pose[k] = pose[k] + v; continue
        pose[k] = v
    return character(b, yaw=yaw, **pose)


def minh_dong(base, ten, t, yaw=0.0, toc=1.0, manh=1.0, them=None, **kw):
    """Minh đang làm động tác `ten` (hoặc (ten1, ten2, luc) để chuyển). Ví dụ: minh_dong(B, "vay_tay", t, yaw=15, blink=dien.chop(t))."""
    from rbx3d import MINH
    cfg = dict(MINH); cfg.update(kw)
    return nguoi_dong(base, ten, t, yaw, toc, manh, them, **cfg)


def npc_dong(base, ten, t, yaw=0.0, look="hoc_sinh_nam", toc=1.0, manh=1.0, them=None, **kw):
    """Nhân vật phụ của nhanvat.py (CAST) đang làm động tác: npc_dong(B, "vo_tay", t, yaw=20, look="co_giao")."""
    from nhanvat import npc
    pose = chuyen(ten[0], ten[1], t, ten[2], toc=toc, manh=manh) if isinstance(ten, tuple) else dong(ten, t, toc, manh)
    if them: pose.update(them)
    b, pose = _ap(base, yaw, pose)
    nm = ten[1] if isinstance(ten, tuple) else ten
    expr = kw.pop("expr", GOI_Y_MAT.get(nm, "smile"))
    pose.update(kw)
    return npc(b, yaw, look=look, expr=expr, **pose)
