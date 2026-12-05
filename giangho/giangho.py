"""giangho.py - 4 nhân vật "giang hồ mạng" dạng người hộp Roblox (bản 2: xăm quấn kín tay, trang sức 3D, vòng cổ tách riêng).

Đặt thư mục `giangho/` trong repo (cạnh rbx3d.py). Dùng:
    import giangho as G
    P += G.nv("nhan_vat_03.md", (0, 0, -10), yaw=15)                                  # mặc định bien_the đầu tiên
    P += G.nv("nhan_vat_01.md", base, bien_the="ao_dai_bang_trang", expr="happy", armR=40)
    P += G.nv_dong("nhan_vat_02.md", base, "chong_nanh", t, yaw=-20)                # động tác của chuyen_dong.py
    P += G.nv("nhan_vat_03.md", base, vong_co=False)                                  # bỏ vòng cổ
    P += G.vong_co("nhan_vat_03.md")                                                  # chỉ riêng vòng cổ (khung thân, gốc = bàn chân)

TAY PHẢI / TRÁI là tay thật của nhân vật: tay phải nằm bên TRÁI màn hình khi nhân vật quay mặt vào máy
(trong rbx3d đó là cánh tay armL, x < 0). Hình xăm là dải 4 mặt quấn quanh tay (xam.py), dán lên mặt trước của khối tay
và 3 tấm mỏng ốp mặt bên/sau, nên nhìn góc nào cũng thấy, đi theo tay khi gập khuỷu.
Mặt là mặt hộp Roblox; nhận ra nhân vật qua tóc, kính, xăm, trang sức, trang phục. Tiểu sử có nguồn: tieu_su/*.md."""
import os, sys, math
import numpy as np

_AQUI = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.dirname(_AQUI), _AQUI):
    if _p not in sys.path: sys.path.insert(0, _p)
import rbx3d as R3
from rbx3d import Part, character, rot_x, rot_y, rot_z, rad, lin
import xam as X

VANG, VANG_SAM, BAC, VANG_HONG = (222, 178, 52), (170, 124, 30), (214, 216, 222), (214, 150, 120)


def _sh(c, k): return tuple(int(np.clip(v * k, 0, 255)) for v in c)
def _mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))
def _n(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)


# =================================================================== vòng cổ: đường cong + mắt xích rời
def _catmull(P, n=600):
    P = np.asarray(P, float); m = len(P); out = []
    for i in range(m):
        p0, p1, p2, p3 = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        for t in np.linspace(0, 1, n // m, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return np.array(out)


def _duong_co(dai, rong=0.6):
    """Đường vòng cổ (khung thân): vòng sau gáy trên vai, rủ xuống ngực tới y = 4 - dai, z = mặt ngực."""
    w = 0.5 if dai < 1.0 else 0.42
    P = [(0.0, 4.06, -0.4), (rong * 0.75, 4.06, -0.3), (rong, 4.04, 0.02), (rong * 0.92, 3.98, 0.42),
         (rong * w + 0.08, 4.0 - dai * 0.55, 0.56), (0.0, 4.0 - dai, 0.58), (-(rong * w + 0.08), 4.0 - dai * 0.55, 0.56),
         (-rong * 0.92, 3.98, 0.42), (-rong, 4.04, 0.02), (-rong * 0.75, 4.06, -0.3)]
    return _catmull(P)


def _khung(p, t):
    """Ma trận: y theo dây, z hướng ra ngoài (trên vai: lên trời; trên ngực: ra trước)."""
    n0 = np.array([0, 1.0, 0]) if (p[1] > 3.97 and p[2] < 0.38) else np.array([0, 0.25, 1.0])
    x = _n(np.cross(t, n0)); z = np.cross(x, t)
    return np.stack([x, t, z], 1)


def _lo_mat_xich(w=48, h=72):
    a = np.zeros((h, w, 4), np.uint8); yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx - w / 2) / (w * 0.24)) ** 2 + ((yy - h / 2) / (h * 0.3)) ** 2 < 1
    a[m] = (40, 30, 10, 235); return a


_LO = _lo_mat_xich()


def day_chuyen(kieu="curb", day=0.14, dai=1.0, mau=VANG, mau2=BAC, rong=0.6):
    """Dây chuyền thành từng mắt xích rời (khung thân). kieu:
       curb  - mắt dẹt xen mắt dựng, có lỗ (Khá Quá Nhỉ, Trường Nhỏ)        dan  - đốt vàng to xen khâu bạc (Phú Loe)
       thung - dây thừng xoắn bản to (Huấn Hoa Hòe)"""
    path = _duong_co(dai, rong); seg = np.linalg.norm(np.diff(path, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    out = []; L = day * (1.75 if kieu != "thung" else 1.15); gap = L * (1.04 if kieu != "thung" else 0.86)
    s, i = 0.0, 0
    while s < cum[-1] - gap * 0.5:
        j = int(np.searchsorted(cum, s)); j = min(max(j, 1), len(path) - 2)
        p = path[j]; t = _n(path[j + 1] - path[j - 1]); R = _khung(p, t)
        if kieu == "curb":
            if i % 2 == 0: out.append(Part(p + R[:, 2] * day * 0.2, (day * 1.25, L, day * 0.34), mau, R, shape="rbox", rad=day * 0.15, mat="Gold", decal=_LO))
            else: out.append(Part(p + R[:, 2] * day * 0.25, (day * 0.34, L, day * 1.15), mau, R, shape="rbox", rad=day * 0.15, mat="Gold"))
        elif kieu == "dan":     # đốt vàng thuôn (dài day*1.3) xen khâu bạc mỏng, xếp sát nhau
            if i % 2 == 0: out.append(Part(p + R[:, 2] * day * 0.45, (day * 0.95, day * 1.3, day * 0.85), mau, R, shape="rbox", rad=day * 0.38, mat="Gold"))
            else:
                out.append(Part(p + R[:, 2] * day * 0.45, (day * 0.8, day * 0.32, day * 0.8), mau2, R, shape="cylinder", mat="Metal"))
                out.append(Part(p + R[:, 2] * day * 0.45, (day * 0.98, day * 0.07, day * 0.98), _sh(mau, 0.85), R, shape="cylinder", mat="Gold"))
        else:   # thung: hạt bầu dục nghiêng xen kẽ -> xoắn
            Rk = R @ rot_z(rad(32 if i % 2 else -32))
            out.append(Part(p + R[:, 2] * day * 0.35, (day * 0.9, L * 1.2, day * 0.75), mau if i % 2 else _sh(mau, 0.9), Rk, shape="rbox", rad=day * 0.33, mat="Gold"))
        s += (gap if kieu != "dan" else day * (0.82 if i % 2 == 0 else 0.82)); i += 1
    return out, path[np.argmin(path[:, 1])]


def mat_dai_bang(diem, rong=1.25, mau=VANG):
    """Mặt dây đại bàng giang cánh (Phú Loe): đầu mỏ quặp mắt ruby, ức vảy, hai cánh dựng xòe hình chữ V
    (lớp lông phủ + 7 lông bay xếp sát thành mảng), đuôi xòe, hai móng quắp viên ruby."""
    x0, y0, z0 = diem; z0 += 0.14; out = []; k = rong
    def B(c, sz, col=mau, R=None, **kw): out.append(Part((x0 + c[0] * k, y0 + c[1] * k, z0 + c[2] * k), np.array(sz) * k, col, R, mat=kw.pop("mat", "Gold"), **kw))
    B((0, -0.05, 0), (0.06, 0.12, 0.06), shape="cylinder")
    B((0, -0.18, 0.03), (0.17, 0.16, 0.16), shape="ball")
    B((0.06, -0.21, 0.12), (0.08, 0.05, 0.09), _sh(mau, 0.82), rot_x(rad(30)) @ rot_z(rad(-20)), shape="rbox", rad=0.02)
    for s in (-1, 1): B((s * 0.05, -0.16, 0.095), (0.035,) * 3, (190, 18, 32), shape="ball", mat="Glass")
    B((0, -0.4, 0.03), (0.22, 0.34, 0.14), shape="rbox", rad=0.07)
    for r in range(4): B((0, -0.3 - r * 0.07, 0.1), (0.17 - r * 0.025, 0.035, 0.02), _sh(mau, 0.86), shape="rbox", rad=0.01)
    for s in (-1, 1):
        pv = np.array([s * 0.16, -0.32, 0.0])
        for i in range(7):                                   # lông bay: 78° (dựng) -> 18° (ngang), xếp sát
            a = math.radians(62 - i * 11); L = 0.52 - abs(i - 2) * 0.03
            dvec = np.array([s * math.cos(a), math.sin(a), 0]); c = pv + dvec * L * 0.5
            B(tuple(c + [0, 0, -0.01 - i * 0.004]), (0.1, L, 0.04), _sh(mau, 0.84 + (i % 2) * 0.12), rot_z(rad(-s * (90 - math.degrees(a)))), shape="rbox", rad=0.025)
        for i in range(4):                                   # lông phủ ngắn đè lên gốc cánh
            a = math.radians(55 - i * 16); L = 0.26
            dvec = np.array([s * math.cos(a), math.sin(a), 0]); c = pv + dvec * L * 0.45
            B(tuple(c + [0, 0, 0.03]), (0.12, L, 0.05), _sh(mau, 1.04), rot_z(rad(-s * (90 - math.degrees(a)))), shape="rbox", rad=0.04)
        B((s * 0.06, -0.6, 0.07), (0.05, 0.1, 0.05), _sh(mau, 0.9), rot_z(rad(-s * 15)), shape="rbox", rad=0.02)
        B((s * 0.075, -0.67, 0.09), (0.075,) * 3, (200, 18, 34), shape="ball", mat="Glass")
    for i in range(5): B(((i - 2) * 0.045, -0.64, -0.01), (0.05, 0.18, 0.03), _sh(mau, 0.88 + (i % 2) * 0.1), rot_z(rad((i - 2) * 12)), shape="rbox", rad=0.012)
    return out


def mat_dong_xu(diem, r=0.5, mau=VANG):
    """Mặt dây đồng xu tròn bản to (Huấn Hoa Hòe): đĩa, viền hạt, đĩa trong nổi, hoa hồng nổi ở tâm."""
    x0, y0, z0 = diem; c = np.array([x0, y0 - r - 0.04, z0 + 0.08]); Rf = rot_x(rad(90)); out = []
    out.append(Part(c + [0, r + 0.02, 0], (0.08, 0.14, 0.08), mau, shape="cylinder", mat="Gold"))
    out.append(Part(c, (2 * r, 0.1, 2 * r), _sh(mau, 0.9), Rf, shape="cylinder", mat="Gold"))
    out.append(Part(c + [0, 0, 0.06], (1.6 * r, 0.04, 1.6 * r), mau, Rf, shape="cylinder", mat="Gold"))
    for i in range(18):
        a = 2 * math.pi * i / 18; out.append(Part(c + [math.cos(a) * r * 0.9, math.sin(a) * r * 0.9, 0.06], (0.07,) * 3, _sh(mau, 1.08), shape="ball", mat="Gold"))
    for i in range(5):
        a = 2 * math.pi * i / 5; out.append(Part(c + [math.cos(a) * r * 0.22, math.sin(a) * r * 0.22, 0.1], (r * 0.24,) * 3, _sh(mau, 0.95), shape="ball", mat="Gold"))
    out.append(Part(c + [0, 0, 0.14], (r * 0.22,) * 3, _sh(mau, 1.1), shape="ball", mat="Gold"))
    return out


def mat_the(diem, mau=VANG):
    x0, y0, z0 = diem
    return [Part((x0, y0 - 0.06, z0 + 0.06), (0.05, 0.12, 0.05), mau, shape="cylinder", mat="Gold"),
            Part((x0, y0 - 0.26, z0 + 0.06), (0.22, 0.3, 0.05), mau, shape="rbox", rad=0.08, mat="Gold"),
            Part((x0, y0 - 0.26, z0 + 0.09), (0.1, 0.1, 0.03), (30, 30, 34), shape="rbox", rad=0.03, mat="Glass")]


VONG_CO = {
    "nhan_vat_01.md": dict(kieu="thung", day=0.16, dai=0.82, mat=lambda p: mat_dong_xu(p, 0.34)),
    "nhan_vat_02.md": dict(kieu="curb", day=0.1, dai=0.95, mat=None),
    "nhan_vat_03.md": dict(kieu="dan", day=0.24, dai=0.95, mat=lambda p: mat_dai_bang(p, 1.3)),
    "nhan_vat_04.md": dict(kieu="curb", day=0.12, dai=1.45, mat=lambda p: mat_the(p)),
}


def vong_co(ma, cfg=None):
    """Vòng cổ của nhân vật, đứng riêng (khung thân). Đưa vào nv() qua body_extra hoặc dựng riêng để xem."""
    c = dict(VONG_CO[ma]); c.update(cfg or {})
    out, day_ = day_chuyen(c["kieu"], c["day"], c["dai"])
    if c.get("mat"): out += c["mat"](day_)
    return out


# =================================================================== phụ kiện đầu (khung đầu: tâm đầu ở gốc, mặt +z 0.65)
def kinh_khong_vien():
    """Kính râm không gọng (Phú Loe): hai tròng đen bóng hơi xếch, cầu bạc mảnh, càng mảnh."""
    out = []
    for s in (-1, 1):
        out.append(Part((s * 0.24, 0.1, 0.68), (0.4, 0.22, 0.04), (12, 12, 14), rot_z(rad(-s * 6)), shape="rbox", rad=0.08, mat="SmoothPlastic"))
        out.append(Part((s * 0.64, 0.12, 0.35), (0.03, 0.03, 0.62), BAC, shape="block", mat="Metal"))
    out.append(Part((0, 0.16, 0.68), (0.12, 0.025, 0.03), BAC, shape="block", mat="Metal"))
    return out


def kinh_phi_cong():
    """Kính phi công gọng vàng mảnh (Trường): tròng giọt nước nghiêng, cầu đôi."""
    out = []
    for s in (-1, 1):
        R = rot_z(rad(s * 10))
        out.append(Part((s * 0.23, 0.08, 0.685), (0.3, 0.23, 0.03), (20, 18, 16), R, shape="rbox", rad=0.1, mat="SmoothPlastic"))
        out.append(Part((s * 0.23, 0.08, 0.672), (0.33, 0.26, 0.015), VANG, R, shape="rbox", rad=0.11, mat="Gold"))
        out.append(Part((s * 0.64, 0.15, 0.35), (0.025, 0.025, 0.62), VANG, shape="block", mat="Gold"))
    out.append(Part((0, 0.17, 0.685), (0.16, 0.02, 0.02), VANG, shape="block", mat="Gold"))
    out.append(Part((0, 0.1, 0.685), (0.1, 0.018, 0.018), VANG, shape="block", mat="Gold"))
    return out


def khuyen(mau=VANG, ben=(-1, 1), kim_cuong=False):
    out = []
    for s in ben:
        out.append(Part((s * 0.67, -0.1, 0.05), (0.07, 0.07, 0.07), (240, 244, 250) if kim_cuong else mau, shape="ball", mat="Glass" if kim_cuong else "Gold"))
    return out


def toc_huan(m=(18, 16, 20)):
    """Hai bên cạo sát (lớp mỏng màu chân tóc), đỉnh vuốt phồng ra trước rồi hất ngược ra sau (pompadour) - thấp, gọn."""
    fade = _mix(m, (120, 104, 94), 0.3)
    return [Part((0, 0.36, -0.05), (1.33, 0.3, 1.35), fade, shape="head", mat="Hair"),
            Part((0, -0.02, -0.45), (1.3, 0.6, 0.45), fade, shape="rbox", rad=0.2, mat="Hair"),
            Part((0, 0.62, -0.1), (1.08, 0.26, 1.1), m, shape="rbox", rad=0.12, mat="Hair"),
            Part((0, 0.7, 0.32), (1.06, 0.3, 0.52), m, rot_x(rad(-16)), shape="rbox", rad=0.13, mat="Hair"),
            Part((0, 0.68, 0.6), (0.98, 0.22, 0.2), m, rot_x(rad(-30)), shape="rbox", rad=0.09, mat="Hair")]


def toc_kha(m=(62, 42, 34)):
    """Tóc nâu dày, mái rủ xéo trán sang phải màn hình, xù nhẹ trên đỉnh, hai bên phủ tai."""
    out = [Part((0, 0.5, -0.06), (1.44, 0.5, 1.42), m, shape="head", mat="Hair"),
           Part((0, 0.06, -0.47), (1.38, 0.8, 0.5), m, shape="rbox", rad=0.2, mat="Hair")]
    for s in (-1, 1): out.append(Part((s * 0.68, 0.16, -0.06), (0.18, 0.58, 1.0), m, shape="rbox", rad=0.08, mat="Hair"))
    for i in range(6):                                             # các lọn mái chải xéo
        x = -0.52 + i * 0.2
        out.append(Part((x, 0.56 - i * 0.025, 0.5), (0.32, 0.46, 0.2), _sh(m, 0.95 + (i % 2) * 0.1), rot_z(rad(-28)) @ rot_x(rad(-10)), shape="rbox", rad=0.08, mat="Hair"))
    for i in range(7):
        a = i / 6 * math.pi; out.append(Part((math.cos(a) * 0.45, 0.8, math.sin(a) * 0.3 - 0.1), (0.3, 0.2, 0.3), _sh(m, 1.05), rot_z(rad(math.cos(a) * 20)), shape="rbox", rad=0.08, mat="Hair"))
    return out


def toc_truong(m=(72, 52, 40)):
    """Tóc dài chấm gáy lòi dưới nón (mullet) + tóc mai."""
    return [Part((0, -0.15, -0.56), (1.3, 0.95, 0.42), m, shape="rbox", rad=0.18, mat="Hair"),
            Part((0, -0.78, -0.62), (1.0, 0.55, 0.32), m, rot_x(rad(12)), shape="rbox", rad=0.13, mat="Hair"),
            Part((-0.67, 0.08, 0.12), (0.12, 0.46, 0.3), m, shape="rbox", rad=0.05, mat="Hair"),
            Part((0.67, 0.08, 0.12), (0.12, 0.46, 0.3), m, shape="rbox", rad=0.05, mat="Hair")]


def non(mau, vanh=0.9):
    return [Part((0, 0.56, -0.04), (1.52, 0.66, 1.52), mau, shape="head", mat="Cotton"),
            Part((0, 0.36, -0.04), (1.56, 0.12, 1.56), _sh(mau, 0.88), shape="cylinder", mat="Cotton"),
            Part((0, 0.36, 0.8), (1.36, 0.07, vanh), _sh(mau, 0.84), rot_x(rad(-8)), shape="rbox", rad=0.1, mat="Cotton"),
            Part((0, 0.92, -0.04), (0.18, 0.1, 0.18), _sh(mau, 0.8), shape="ball", mat="Cotton")]


def ria_3d(m=(40, 32, 30)):
    return [Part((s * 0.11, -0.11, 0.66), (0.19, 0.035, 0.025), m, rot_z(rad(s * 14)), shape="rbox", rad=0.012, mat="Hair") for s in (-1, 1)]


# =================================================================== trang sức ở tay (khung cánh tay: y từ vai 0 -> -2)
def _ts_nhan(ds, mau=VANG, da=None):
    """ds: [(x_trên_mặt_trước, màu_đá hoặc None)] -> nhẫn bản to ở đốt tay (mặt trước, y ≈ -1.9)."""
    out = []
    for x, da_ in ds:
        out.append(((x, -1.9, 0.52), (0.2, 0.1, 0.07), mau, None, dict(shape="rbox", rad=0.03, mat="Gold")))
        if da_: out.append(((x, -1.9, 0.57), (0.11, 0.08, 0.05), da_, None, dict(shape="rbox", rad=0.03, mat="Glass")))
    return out


def _ts_dong_ho(mau_day, mau_vo, mat=(240, 238, 228), y=-1.6, ngoai=1):
    """Đồng hồ: dây quấn cổ tay + mặt ở mặt trước."""
    return [((0, y, 0), (1.08, 0.16, 1.08), mau_day, None, dict(shape="rbox", rad=0.03, mat="Metal" if mau_day in (BAC,) else ("Gold" if mau_day in (VANG, VANG_HONG) else "Leather"))),
            ((0, y, 0.55), (0.36, 0.3, 0.08), mau_vo, None, dict(shape="rbox", rad=0.08, mat="Metal" if mau_vo == BAC else "Gold")),
            ((0, y, 0.6), (0.26, 0.2, 0.03), mat, None, dict(shape="rbox", rad=0.06, mat="SmoothPlastic"))]


def _ts_vong(mau=VANG, y=-1.66, day=0.1, mat="Gold"):
    return [((0, y, 0), (1.07, day, 1.07), mau, None, dict(shape="rbox", rad=0.03, mat=mat))]


TRANG_SUC = {   # (tay phải, tay trái)
    "nhan_vat_01.md": (_ts_dong_ho(BAC, BAC, (34, 44, 64), -1.68) + _ts_nhan([(-0.24, (30, 30, 30)), (0.02, None), (0.26, (200, 30, 40))]),
                      _ts_nhan([(0.1, None)])),
    "nhan_vat_02.md": (_ts_vong(VANG, -1.62, 0.08), _ts_dong_ho(VANG_HONG, VANG_HONG, (236, 230, 220), -1.62)),
    "nhan_vat_03.md": (_ts_vong(VANG, -1.56, 0.16) + _ts_vong(VANG, -1.72, 0.1) + _ts_nhan([(-0.24, None), (0.0, (200, 30, 40)), (0.24, None)]),
               _ts_dong_ho(VANG, VANG, (30, 30, 34), -1.6) + _ts_nhan([(-0.12, None), (0.16, (20, 20, 24))])),
    "nhan_vat_04.md": (_ts_vong(VANG, -1.58, 0.12) + _ts_vong((30, 30, 32), -1.7, 0.07, "Rubber") + _ts_nhan([(-0.2, (16, 16, 18)), (0.14, (240, 244, 250))]),
                   _ts_dong_ho((70, 48, 34), BAC, (240, 240, 236), -1.6) + _ts_nhan([(0.05, (16, 16, 18))])),
}


# =================================================================== hồ sơ
NHAN_VAT = {
    "nhan_vat_01.md": dict(ten="Huấn Hoa Hòe", biet_danh="Huấn Hoa Hòe", slug="huan_hoa_hoe", skin=(228, 188, 154), mat="d", expr="happy", toc=toc_huan,
        kinh=None, tai=None, shoes=(30, 30, 34), scale=1.0, bien_the={
        "ao_dai_bang_trang": dict(ao="dai_bang_trang", tay_ao=("trang_vet_do", (244, 244, 241)), het_ao=0.8, quan="dui_jeans",
            mo_ta="Áo thun trắng vệt cọ đỏ mận + đầu đại bàng, quần đùi jeans, dây thừng vàng bản to + mặt đồng xu, đồng hồ bạc tay phải, nhẫn to."),
        "ao_hoa_van": dict(ao="lua_den", tay_ao=("lua_den", (26, 27, 32)), het_ao=0.8, quan="shorts_den",
            mo_ta="Sơ mi lụa đen vệt bạc, quần đùi đen (ảnh ngồi khoe tiền)."),
        "ao_v_trang": dict(ao="v_trang", tay_ao=("v_trang", (244, 244, 242)), het_ao=1.58, quan="den_dai", expr="neutral", vong_co=False,
            mo_ta="Áo khoác trắng in chữ V đen, cổ trong nhiều màu, mặt nghiêm (ảnh hồ sơ)."),
    }),
    "nhan_vat_02.md": dict(ten="Khá Quá Nhỉ", biet_danh="Khá Quá Nhỉ", slug="kha_qua_nhi", skin=(224, 184, 150), mat="d", expr="smug", toc=toc_kha,
        kinh=None, tai=dict(ben=(1,)), shoes=(244, 244, 244), scale=0.98, bien_the={
        "coi_tran": dict(ao="nguc_xam", quan="jeans_dai",
            mo_ta="Cởi trần, ngực xăm đại bàng giang cánh, hai tay xăm kín (tay phải cá chép cam, tay trái đen xám), xích vàng mảnh, khóa thắt lưng vàng tròn, vòng vàng tay phải, đồng hồ vàng hồng tay trái."),
        "ao_thun_kem": dict(ao="tee_v_kem", tay_ao=("tron", (238, 234, 204)), het_ao=0.8, quan="jeans_dai",
            mo_ta="Áo thun cổ V kem, hai tay xăm lộ dưới tay áo (quán bar)."),
    }),
    "nhan_vat_03.md": dict(ten="Phú Loe", biet_danh="Phú Loe", slug="phu_loe", skin=(230, 194, 162), mat="d", expr="smug", toc=None,
        kinh=kinh_khong_vien, tai=dict(kim_cuong=True), shoes=(16, 16, 18), scale=1.02, bien_the={
        "ba_lo_den": dict(ao="tank", quan="da_canh",
            mo_ta="Ba lỗ da bóng đen lộ ngực xăm màu, quần da thêu cánh vàng, xích đốt vàng-bạc + đại bàng vàng mắt ruby, kính không gọng, khuyên kim cương, vòng + nhẫn + đồng hồ vàng."),
        "tee_dai_bang": dict(ao="tee_eagle", tay_ao=("tron", (20, 20, 24)), het_ao=0.8, quan="da_canh",
            mo_ta="Áo thun đen in đại bàng vàng (ảnh ngồi ghế da)."),
    }),
    "nhan_vat_04.md": dict(ten="Trường Nhỏ", biet_danh="Trường Nhỏ", slug="truong_nho", skin=(208, 164, 128), mat="d", expr="smug", toc=toc_truong,
        kinh=kinh_phi_cong, tai=dict(kim_cuong=True), shoes=(240, 240, 240), scale=1.02, ria=True, bien_the={
        "ao_trang_non_den": dict(ao="tee_trang", tay_ao=("tron", (245, 245, 242)), het_ao=0.8, quan="jeans_dai", non=(26, 26, 30),
            mo_ta="Áo thun trắng hình mắt, nón đen, kính phi công gọng vàng, ria mỏng, xích dài + mặt thẻ, nhẫn đá đen, đồng hồ dây da."),
        "ao_do_non_trang": dict(ao="tee_do", tay_ao=("tron", (200, 36, 40)), het_ao=0.8, quan="jeans_dai", non=(238, 234, 220),
            mo_ta="Áo thun đỏ, nón trắng kem, kính phi công, nhẫn vàng đá đen."),
    }),
}
MAC_DINH = {k: next(iter(v["bien_the"])) for k, v in NHAN_VAT.items()}
DANH_SACH = {k: dict(ten=v["ten"], biet_danh=v["biet_danh"], slug=v["slug"], bien_the={b: d["mo_ta"] for b, d in v["bien_the"].items()}) for k, v in NHAN_VAT.items()}
_SHIRT = {"dai_bang_trang": (244, 244, 241), "lua_den": (26, 27, 32), "v_trang": (244, 244, 242), "tee_v_kem": (238, 234, 204),
          "tee_eagle": (20, 20, 24), "tee_trang": (245, 245, 242), "tee_do": (200, 36, 40), "tank": (20, 20, 24)}


def _decal_ao(ao, da):
    return {"dai_bang_trang": X.ao_dai_bang_trang, "v_trang": X.ao_v_trang, "tee_eagle": X.ao_tee_dai_bang, "tee_trang": X.ao_tee_trang_mat,
            "tee_do": X.ao_tee_do}.get(ao, None) or {"lua_den": lambda: X.ao_lua_den(da), "nguc_xam": lambda: X.nguc_dai_bang(da),
                                                      "tank": lambda: X.ao_tank_da(da), "tee_v_kem": lambda: X.ao_tee_v_kem(da)}[ao]


def _quan(q):
    if q == "da_canh": return (22, 22, 26), X.quan_da_canh(), "long"
    if q == "jeans_dai": return (46, 64, 104), X.quan_jeans((46, 64, 104)), "long"
    if q == "dui_jeans": return (52, 70, 104), X.quan_dui_jeans((52, 70, 104)), "shorts"
    if q == "shorts_den": return (24, 24, 28), None, "shorts"
    return (26, 26, 30), None, "long"


_DC = {}


def _cache(key, fn):
    if key not in _DC: _DC[key] = fn()
    return _DC[key]


# =================================================================== bọc dải xăm quanh cánh tay (chạy bên trong character())
_CTX = {"on": False}
_ORIG_LIMB = R3._limb


def _spy_limb(out, items, pivot, Rl, joint, Rb, k):
    n0 = len(out); _ORIG_LIMB(out, items, pivot, Rl, joint, Rb, k)
    if not _CTX["on"]: return
    _CTX["n"] += 1
    if _CTX["n"] not in (3, 4): return                       # 2 lần đầu là chân, lần 3 = armL (x<0: tay PHẢI), lần 4 = armR (tay TRÁI)
    ben = "phai" if _CTX["n"] == 3 else "trai"
    strip = _CTX["strip"][ben]; ts = _CTX["ts"][ben]
    H, W = strip.shape[:2]; F = W // 4
    J = np.array([0.0, joint, 0.0]); idx = n0; recs = []
    for c, s, col, Rx, kw in items:
        top, bot = c[1] + s[1] / 2, c[1] - s[1] / 2
        if Rb is None or bot >= joint - 1e-6: recs.append((idx, bot, top, False)); idx += 1
        elif top <= joint + 1e-6 or Rx is not R3._I3: recs.append((idx, bot, top, True)); idx += 1
        else: recs.append((idx, joint, top, False)); recs.append((idx + 1, bot, joint, True)); idx += 2
    add = []
    for i, bot, top, low in recs:
        p = out[i]
        r0, r1 = int(round(-top / 2 * H)), int(round(-bot / 2 * H)); r0, r1 = max(0, r0), min(H, max(r1, r0 + 2))
        p.decal = np.ascontiguousarray(strip[r0:r1, 0:F])
        e = 0.012 * k
        for f, ang, off in ((1, 90, np.array([1, 0, 0])), (2, 180, np.array([0, 0, -1])), (3, -90, np.array([-1, 0, 0]))):
            d = np.ascontiguousarray(strip[r0:r1, f * F:(f + 1) * F])
            add.append(Part(p.c + p.R @ (off * (p.s[0] / 2 + e)), (p.s[2] + 2 * e, p.s[1], 0.02 * k), p.col, p.R @ rot_y(rad(ang)), decal=d, shadow=False))
    for c, s, col, Rx, kw in ts:                             # trang sức theo khung cánh tay
        c = np.asarray(c, float); s = np.asarray(s, float); kw = dict(kw)
        if Rb is not None and c[1] < joint: pos, R = pivot + Rl @ ((J + Rb @ (c - J)) * k), Rl @ Rb
        else: pos, R = pivot + Rl @ (c * k), Rl
        add.append(Part(pos, s * k, col, R, **kw))
    out.extend(add)


R3._limb = _spy_limb


def nv(ma, base, yaw=0.0, bien_the=None, expr=None, vong_co=True, **pose):
    """Một nhân vật giang hồ. ma: nhan_vat_01.md | nhan_vat_02.md | nhan_vat_03.md | nhan_vat_04.md. bien_the: G.DANH_SACH[ma]['bien_the'].
    vong_co=False bỏ vòng cổ. pose: mọi tham số diễn của character() (armL, armR, elbowR, lean, look_at, holdR...)."""
    L0 = NHAN_VAT[ma]; bien_the = bien_the or MAC_DINH[ma]
    L = dict(L0); L.update(L0["bien_the"][bien_the]); da = L["skin"]
    k = pose.pop("scale", L.get("scale", 1.0))
    ao = L["ao"]; shirt = _SHIRT.get(ao, da)
    td = _cache(("ao", ao, da), lambda: _decal_ao(ao, da)())
    pc, ld, plen = _cache(("quan", L["quan"]), lambda: _quan(L["quan"]))
    tay_ao = L.get("tay_ao"); het = L.get("het_ao", 0.0)
    strips = {b: X.dai_tay(ma, b, da, tay_ao, het) for b in ("phai", "trai")}
    dau, than = [], []
    if L.get("toc"): dau += L["toc"]()
    if L.get("non"): dau += non(L["non"])
    if L.get("kinh"): dau += L["kinh"]()
    if L.get("tai") is not None: dau += khuyen(**L["tai"])
    if L.get("ria"): dau += ria_3d()
    if vong_co and L.get("vong_co", True): than += _cache(("vc", ma), lambda: vong_co_fn(ma))
    for nm, lst in (("head_extra", dau), ("body_extra", than)):
        if nm in pose: lst += list(pose.pop(nm) or ())
    long = het > 1.0
    _CTX.update(on=True, n=0, strip=strips, ts=dict(zip(("phai", "trai"), TRANG_SUC[ma])) if not long else {"phai": [], "trai": []})
    try:
        parts = character(base, yaw=yaw, skin=da, shirt=shirt, pants=pc, shoes=L["shoes"], hair=(20, 18, 22), hair_style="bald",
                          sleeves="long" if long else "short", expr=expr or L["expr"], face_style=L["mat"], scale=k, outfit="tee",
                          sleeve_color=tay_ao[1] if tay_ao else da, torso_decal=td, arm_decal=None, leg_decal=ld, pants_len=plen,
                          head_extra=dau, body_extra=than, nv_ten=pose.pop("nv_ten", ma), **pose)
    finally:
        _CTX["on"] = False
    return parts


vong_co_fn = vong_co


def nv_dong(ma, base, ten, t, yaw=0.0, bien_the=None, toc=1.0, manh=1.0, them=None, expr=None, **kw):
    """Như chuyen_dong.npc_dong cho nhân vật giang hồ: G.nv_dong("nhan_vat_03.md", B, "vay_tay", t, yaw=20)."""
    import chuyen_dong as cd
    pose = cd.chuyen(ten[0], ten[1], t, ten[2], toc=toc, manh=manh) if isinstance(ten, tuple) else cd.dong(ten, t, toc, manh)
    if them: pose.update(them)
    nm0 = (ten[1] if t >= ten[2] else ten[0]) if isinstance(ten, tuple) else ten
    song = kw.pop("song", 1.0)
    pose = cd._hoan_thien(pose, nm0, t, cd._seed(ma, tuple(np.round(base, 1))), song)
    b, pose = cd._ap(base, yaw, pose)
    expr = expr or cd.GOI_Y_MAT.get(nm0, None)
    pose.update(dong_ten=nm0, dong_t=(t - ten[2]) if isinstance(ten, tuple) and t >= ten[2] else t, dong_toc=toc)
    pose.update(kw)
    return nv(ma, b, yaw, bien_the, expr, **pose)
