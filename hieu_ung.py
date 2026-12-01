"""Hiệu ứng: thời tiết (tuyết, mưa, lá rơi, nắng chói) và hiệu ứng tức thời (khói bụi, nổ, lấp lánh, mồ hôi, nước mắt,
dấu ?/! trên đầu, tim, zzz, gân giận, vạch tốc độ, chớp trắng). Vẽ đè lên ảnh đã render, theo vị trí 3D thật của cảnh
(dùng máy quay để chiếu), có che khuất theo độ sâu (rbx3d.LAST_Z) nên hạt tuyết không bay xuyên qua người.

    from hieu_ung import *
    img = render(cam, Lighting("snow"), P, ground="Snow", scale=SC)
    img = tuyet(img, cam, t)                                   # tuyết rơi, gió nhẹ
    img = dau_tren_dau(img, cam, dau_minh, t - 2.0, "?")       # dấu ? bật ra trên đầu từ giây 2.0
    img = khoi_bui(img, cam, (0, 0, -15), t - 3.1)              # bụi tung khi tiếp đất ở giây 3.1

Mọi hàm nhận/ trả ảnh uint8 (H, W, 3). Hàm "tức thời" nhận t = giây kể từ lúc hiệu ứng bắt đầu (âm = chưa xảy ra -> ảnh giữ
nguyên), tự tắt khi hết. Vị trí đầu nhân vật: truyền anchors={} vào character()/minh(), lấy anchors["head"].
Dựng cảnh tuyết 3D: phu_tuyet(parts), nguoi_tuyet(x, z), thong_tuyet(x, z)."""
import math
import numpy as np
import cv2
import rbx3d
from rbx3d import Part, rot_x, rot_y, rot_z

F = np.float32


# ------------------------------------------------------------------ tiện ích
def _proj(cam, P):
    xy, z = cam.project(np.asarray(P, float)); return xy, z


def _comp(img, col_layer, a_layer):
    """Trộn lớp màu (float 0..255) với độ phủ a (0..1)."""
    a = np.clip(a_layer, 0, 1)[..., None]
    return np.clip(img.astype(F) * (1 - a) + col_layer * a, 0, 255).astype(np.uint8)


def _visible(Z, x, y, z, slack=0.4):
    if Z is None: return np.ones_like(z, bool)
    h, w = Z.shape
    xi = np.clip(x.astype(int), 0, w - 1); yi = np.clip(y.astype(int), 0, h - 1)
    return Z[yi, xi] > z - slack


def _field(cam, n, size, t, vel, sway, seed, center_ahead=14.0):
    """Hạt cố định trong không gian thế giới, lặp vô tận quanh máy quay. Trả vị trí (n, 3)."""
    rng = np.random.default_rng(seed)
    p0 = rng.uniform(0, 1, (n, 3)) * size
    ph = rng.uniform(0, 2 * math.pi, n); spd = rng.uniform(0.75, 1.25, n)
    disp = np.outer(spd * t, vel)
    disp[:, 0] += sway * np.sin(t * 1.3 * spd + ph); disp[:, 2] += sway * np.cos(t * 1.1 * spd + ph * 1.7)
    f = cam.R[2]; c = cam.pos + f * center_ahead
    lo = c - size / 2
    p = np.mod(p0 + disp - lo, size) + lo
    return p, rng


# ------------------------------------------------------------------ thời tiết
def tuyet(img, cam, t, mat_do=1.0, gio=(0.8, 0.0, 0.3), roi=1.3, Z="auto", seed=7, mau=(250, 252, 255)):
    """Tuyết rơi. mat_do 0.3 (lác đác) .. 2 (bão). gio: vận tốc gió (stud/s). roi: tốc độ rơi."""
    Z = rbx3d.LAST_Z if isinstance(Z, str) else Z
    h, w = img.shape[:2]
    n = int(2600 * mat_do); size = np.array([36.0, 24.0, 30.0])
    p, rng = _field(cam, n, size, t, np.array([gio[0], -roi, gio[2]]), 0.35, seed, center_ahead=11.0)
    xy, z = _proj(cam, p)
    r_w = rng.uniform(0.05, 0.12, n)
    ok = (z > 1.0) & (xy[:, 0] > -20) & (xy[:, 0] < w + 20) & (xy[:, 1] > -20) & (xy[:, 1] < h + 20)
    ok &= _visible(Z, xy[:, 0], xy[:, 1], z)
    lay = np.zeros((h, w), F)
    rpx = r_w * cam.fy / np.maximum(z, 1e-3)
    for (x, y), r, zz in zip(xy[ok], rpx[ok], z[ok]):
        rr = max(1.0, min(r, 14.0)); a = 0.9 if zz < 25 else 0.9 * 25 / zz
        cv2.circle(lay, (int(x * 4), int(y * 4)), int(rr * 4), a, -1, cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 1.0)
    # hạt sát ống kính: to, nhòe (bokeh)
    near = (z > 0.6) & (z < 3.5) & (xy[:, 0] > 0) & (xy[:, 0] < w) & (xy[:, 1] > 0) & (xy[:, 1] < h)
    if near.any():
        bl = np.zeros((h, w), F)
        for (x, y), r in zip(xy[near], rpx[near]):
            cv2.circle(bl, (int(x), int(y)), int(min(r * 1.3, 40)), 0.35, -1, cv2.LINE_AA)
        lay = np.maximum(lay, cv2.GaussianBlur(bl, (0, 0), 6))
    return _comp(img, np.array(mau, F), lay * 0.95)


def mua(img, cam, t, mat_do=1.0, gio=(1.5, 0.0, 0.0), Z="auto", seed=9, toi=0.12):
    """Mưa: vệt nước xiên + trời tối đi một chút (toi)."""
    Z = rbx3d.LAST_Z if isinstance(Z, str) else Z
    h, w = img.shape[:2]
    out = (img.astype(F) * (1 - toi) + np.array([60, 70, 85], F) * toi).astype(np.uint8) if toi else img
    n = int(1100 * mat_do); size = np.array([40.0, 26.0, 40.0]); vel = np.array([gio[0], -22.0, gio[2]])
    p, rng = _field(cam, n, size, t, vel, 0.0, seed)
    xy, z = _proj(cam, p); xy2, z2 = _proj(cam, p - vel * 0.035)
    ok = (z > 1.0) & (z2 > 1.0) & _visible(Z, xy[:, 0], xy[:, 1], z)
    lay = np.zeros((h, w), F)
    for (x, y), (x2, y2), zz in zip(xy[ok], xy2[ok], z[ok]):
        a = 0.7 if zz < 12 else 0.7 * 12 / zz
        cv2.line(lay, (int(x), int(y)), (int(x2), int(y2)), a, 2 if zz > 6 else 3, cv2.LINE_AA)
    return _comp(out, np.array([215, 225, 240], F), lay)


def la_roi(img, cam, t, mat_do=1.0, mau=((226, 128, 40), (236, 184, 52), (196, 82, 36), (150, 170, 60)), Z="auto", seed=5):
    """Lá rơi xoay chậm (mùa thu, gió)."""
    Z = rbx3d.LAST_Z if isinstance(Z, str) else Z
    h, w = img.shape[:2]
    n = int(160 * mat_do); size = np.array([40.0, 24.0, 40.0])
    p, rng = _field(cam, n, size, t, np.array([1.2, -1.1, 0.2]), 1.2, seed)
    xy, z = _proj(cam, p)
    ok = (z > 1.0) & _visible(Z, xy[:, 0], xy[:, 1], z)
    cols = [mau[i % len(mau)] for i in range(n)]; ph = rng.uniform(0, 6.28, n)
    out = img.copy()
    for i in np.where(ok)[0]:
        x, y = xy[i]; s = 0.22 * cam.fy / z[i]
        if s < 1: continue
        ang = (t * 140 + ph[i] * 57) % 360; flip = abs(math.cos(t * 2.3 + ph[i]))
        cv2.ellipse(out, (int(x), int(y)), (max(1, int(s)), max(1, int(s * 0.45 * (0.3 + 0.7 * flip)))), ang, 0, 360,
                    tuple(int(c * (0.75 + 0.25 * flip)) for c in cols[i]), -1, cv2.LINE_AA)
    return out


def nang_choi(img, cam, lt, manh=1.0):
    """Lóa nắng: quầng sáng quanh mặt trời + vệt bóng ma ống kính (lens flare) khi mặt trời trong/ gần khung."""
    h, w = img.shape[:2]
    S = cam.pos + lt.L.astype(float) * 1000
    (sx, sy), sz = _proj(cam, S)
    if sz <= 0: return img
    cx, cy = w / 2, h / 2
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    d = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / h
    glow = np.exp(-d * 6) * 0.55 + np.exp(-d * 22) * 0.6
    lay = glow * manh
    col = np.zeros((h, w, 3), F) + np.array([255, 236, 200], F)
    out = _comp(img, col, np.clip(lay, 0, 0.85))
    for k, r, c in ((0.5, 0.05, (120, 200, 255)), (-0.3, 0.03, (255, 180, 120)), (-0.8, 0.08, (160, 255, 190))):
        gx, gy = cx + (cx - sx) * k, cy + (cy - sy) * k
        ov = np.zeros((h, w), F); cv2.circle(ov, (int(gx), int(gy)), int(r * h), 0.16 * manh, -1, cv2.LINE_AA)
        out = _comp(out, np.array(c, F), cv2.GaussianBlur(ov, (0, 0), 4))
    return out


# ------------------------------------------------------------------ hiệu ứng tức thời
def khoi_bui(img, cam, P, t, co=1.0, mau=(206, 196, 178), dai=0.9, seed=3):
    """Bụi tung tròn quanh chân khi tiếp đất / phanh gấp / đập búa."""
    if t < 0 or t > dai: return img
    h, w = img.shape[:2]; u = t / dai
    rng = np.random.default_rng(seed); lay = np.zeros((h, w), F)
    for i in range(12):
        a = 2 * math.pi * i / 12 + rng.uniform(-0.2, 0.2)
        rr = (0.6 + 2.2 * (1 - (1 - u) ** 3)) * co * rng.uniform(0.8, 1.2)
        Q = np.asarray(P, float) + np.array([math.cos(a) * rr, 0.25 * co + 0.6 * u * co * rng.uniform(0.3, 1), math.sin(a) * rr])
        (x, y), z = _proj(cam, Q)
        if z < 0.5: continue
        s = (0.35 + 0.6 * u) * co * cam.fy / z
        cv2.circle(lay, (int(x), int(y)), int(max(2, s)), 1.0, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 3 + 6 * u) * (0.85 * (1 - u) ** 1.4)
    return _comp(img, np.array(mau, F), lay)


def no(img, cam, P, t, co=1.0, seed=11):
    """Nổ hoạt hình: chớp trắng, cầu lửa vàng-cam, tia lửa, khói đen bốc lên (1.6 s). Nên kèm máy rung + sfx "no"."""
    if t < 0 or t > 1.6: return img
    h, w = img.shape[:2]; rng = np.random.default_rng(seed); out = img
    if t < 0.08: out = _comp(out, np.array([255, 250, 235], F), np.full((h, w), 0.75 * (1 - t / 0.08), F))
    (x0, y0), z0 = _proj(cam, P)
    if z0 < 0.5: return out
    k = cam.fy / z0 * co
    # khói (dưới lửa)
    sm = np.zeros((h, w), F)
    if t > 0.15:
        v = min(1, (t - 0.15) / 1.45)
        for i in range(10):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.4, 1.6) * (0.5 + v)
            cv2.circle(sm, (int(x0 + math.cos(a) * r * k), int(y0 - (0.6 + 2.2 * v) * k + math.sin(a) * r * 0.5 * k)),
                       int((0.7 + 1.1 * v) * k), 1.0, -1, cv2.LINE_AA)
        out = _comp(out, np.array([60, 58, 60], F), cv2.GaussianBlur(sm, (0, 0), 5) * 0.8 * (1 - v) ** 0.7)
    # cầu lửa
    if t < 0.55:
        u = t / 0.55; R = (0.6 + 2.2 * (1 - (1 - u) ** 2)) * k
        fb = np.zeros((h, w), F); core = np.zeros((h, w), F)
        for i in range(9):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.2, 0.7) * R
            cv2.circle(fb, (int(x0 + math.cos(a) * r), int(y0 + math.sin(a) * r * 0.8 - 0.3 * R)), int(R * rng.uniform(0.45, 0.7)), 1.0, -1,
                       cv2.LINE_AA)
        cv2.circle(core, (int(x0), int(y0 - 0.3 * R)), int(R * 0.55), 1.0, -1, cv2.LINE_AA)
        fade = 1 - _ease(max(0, (u - 0.6) / 0.4))
        out = _comp(out, np.array([238, 92, 30], F), cv2.GaussianBlur(fb, (0, 0), 3) * fade)
        out = _comp(out, np.array([255, 222, 110], F), cv2.GaussianBlur(core, (0, 0), 4) * fade)
    # tia lửa
    if t < 0.9:
        sp = np.zeros((h, w), F)
        for i in range(18):
            a = rng.uniform(0, 6.28); sp_ = rng.uniform(3, 7)
            r1 = sp_ * t * k; r0 = max(0, r1 - 0.6 * k)
            cv2.line(sp, (int(x0 + math.cos(a) * r0), int(y0 + math.sin(a) * r0 + 2 * t * t * k)),
                     (int(x0 + math.cos(a) * r1), int(y0 + math.sin(a) * r1 + 2 * t * t * k)), 1.0, max(1, int(0.08 * k)), cv2.LINE_AA)
        out = _comp(out, np.array([255, 210, 120], F), sp * (1 - t / 0.9))
    return out


def _ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def _star(lay, x, y, r, a=1.0):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.28; an = i * math.pi / 4
        pts.append((x + rr * math.sin(an), y - rr * math.cos(an)))
    cv2.fillPoly(lay, [np.array(pts, np.int32)], a, cv2.LINE_AA)


def lap_lanh(img, cam, P, t, co=1.0, so=7, dai=1.2, mau=(255, 240, 150), seed=2, lap=False):
    """Sao lấp lánh quanh điểm P (đồ vật quý, ý tưởng hay, nhân vật xịn). lap=True: lấp lánh mãi."""
    if t < 0 or (t > dai and not lap): return img
    h, w = img.shape[:2]; rng = np.random.default_rng(seed); lay = np.zeros((h, w), F)
    (x0, y0), z0 = _proj(cam, P)
    if z0 < 0.5: return img
    k = cam.fy / z0 * co
    for i in range(so):
        ph = rng.uniform(0, 1); per = rng.uniform(0.5, 0.9)
        u = ((t / per + ph) % 1.0) if lap else min(1, t / dai * 1.4 - ph * 0.4)
        if u <= 0 or u >= 1: continue
        s = math.sin(math.pi * u)
        dx, dy = rng.uniform(-1.3, 1.3) * k, rng.uniform(-1.3, 1.0) * k
        _star(lay, x0 + dx, y0 + dy, 0.35 * k * s, 1.0)
    glow = cv2.GaussianBlur(lay, (0, 0), 3)
    out = _comp(img, np.array(mau, F), np.clip(glow * 0.6, 0, 1))
    return _comp(out, np.array([255, 255, 245], F), lay)


def mo_hoi(img, cam, head, t, ben=1, lap=True, co=1.0):
    """Giọt mồ hôi xanh trượt xuống bên thái dương (lo lắng, ngượng). head = anchors["head"]."""
    if t < 0: return img
    u = (t % 1.1) / 1.1 if lap else min(1, t / 1.1)
    if not lap and t > 1.1: return img
    (x0, y0), z0 = _proj(cam, head)
    if z0 < 0.5: return img
    k = cam.fy / z0 * co; h, w = img.shape[:2]
    x = x0 + ben * 0.74 * k; y = y0 - 0.45 * k + u * 0.6 * k; r = 0.2 * k
    lay = np.zeros((h, w), F)
    pts = np.array([(x, y - r * 2.2), (x - r, y), (x, y + r), (x + r, y)], np.int32)
    cv2.circle(lay, (int(x), int(y)), int(r), 1.0, -1, cv2.LINE_AA); cv2.fillPoly(lay, [pts], 1.0, cv2.LINE_AA)
    a = min(1, u * 5) * (1 - max(0, u - 0.8) / 0.2)
    out = _comp(img, np.array([120, 200, 255], F), lay * a)
    hl = np.zeros((h, w), F); cv2.circle(hl, (int(x - r * 0.35), int(y - r * 0.2)), max(1, int(r * 0.3)), 1.0, -1, cv2.LINE_AA)
    out = _comp(out, np.array([250, 255, 255], F), hl * a)
    ol = np.zeros((h, w), F); cv2.circle(ol, (int(x), int(y)), int(r), 1.0, max(1, int(r * 0.15)), cv2.LINE_AA)
    return _comp(out, np.array([40, 90, 160], F), ol * a * 0.8)


def nuoc_mat(img, cam, head, t, co=1.0, kieu="suoi"):
    """Nước mắt: kieu="suoi" = hai vòi phun kiểu hoạt hình; "chay" = hai dòng chảy dọc má."""
    if t < 0: return img
    (x0, y0), z0 = _proj(cam, head)
    if z0 < 0.5: return img
    k = cam.fy / z0 * co; h, w = img.shape[:2]; lay = np.zeros((h, w), F)
    ex = 0.3 * k; ey = y0 - 0.05 * k
    if kieu == "chay":
        L = min(1, t / 0.5) * 0.55 * k
        for s in (-1, 1):
            cv2.line(lay, (int(x0 + s * ex), int(ey + 0.08 * k)), (int(x0 + s * ex * 1.05), int(ey + 0.08 * k + L)), 1.0, max(2, int(0.1 * k)),
                     cv2.LINE_AA)
    else:
        for s in (-1, 1):
            for j in range(14):
                tt = (t * 2.2 + j / 14) % 1.0
                xx = x0 + s * (ex + tt * 1.6 * k); yy = ey - 0.3 * k * math.sin(math.pi * tt) * 1.4 + tt * tt * 0.9 * k
                cv2.circle(lay, (int(xx), int(yy)), max(2, int(0.1 * k * (1 - 0.4 * tt))), 1.0, -1, cv2.LINE_AA)
    return _comp(img, np.array([110, 190, 255], F), lay * 0.92)


def _text_icon(lay_rgb, lay_a, txt, x, y, size, col):
    font = cv2.FONT_HERSHEY_DUPLEX
    sc = size / 30.0; th = max(2, int(sc * 3.2)); ol = th + max(4, int(sc * 5))
    (tw, tht), _ = cv2.getTextSize(txt, font, sc, th)
    org = (int(x - tw / 2), int(y + tht / 2))
    h, w = lay_a.shape
    m = np.zeros((h, w), np.uint8); c = np.zeros((h, w, 3), np.uint8)
    cv2.putText(m, txt, org, font, sc, 255, ol, cv2.LINE_AA)
    cv2.putText(c, txt, org, font, sc, (20, 20, 24), ol, cv2.LINE_AA)
    cv2.putText(c, txt, org, font, sc, tuple(int(v) for v in col), th, cv2.LINE_AA)
    mm = m.astype(F) / 255
    sel = mm > lay_a
    lay_rgb[sel] = c[sel]; lay_a[:] = np.maximum(lay_a, mm)


def dau_tren_dau(img, cam, head, t, ky="?", dai=1.4, co=1.0, mau=None):
    """Biểu tượng bật ra trên đầu: "?", "!", "?!", "!!", "...", "tim", "zzz", "gian" (gân giận), "y_tuong" (bóng đèn).
    head = anchors["head"]. Bật lên có nảy, rung nhẹ, rồi tắt sau `dai` giây (dai=None: giữ mãi)."""
    if t < 0 or (dai is not None and t > dai): return img
    (x0, y0), z0 = _proj(cam, np.asarray(head, float) + np.array([0, 2.0 * co, 0]))
    if z0 < 0.5: return img
    k = cam.fy / z0 * co; h, w = img.shape[:2]
    pop = 1.25 * _ease(t / 0.12) - 0.25 * _ease((t - 0.12) / 0.12) if t < 0.24 else 1.0
    fade = 1.0 if dai is None else 1 - _ease((t - (dai - 0.2)) / 0.2)
    s = 1.5 * k * pop
    if s < 2: return img
    x = x0 + (0.04 * k * math.sin(t * 40) if t < 0.4 else 0); y = y0
    rgb = np.zeros((h, w, 3), F); a = np.zeros((h, w), F)
    if ky in ("?", "!", "?!", "!!", "..."):
        col = mau or {"?": (255, 214, 40), "!": (240, 50, 40), "?!": (255, 130, 30), "!!": (240, 50, 40), "...": (240, 240, 240)}[ky]
        _text_icon(rgb, a, ky, x, y, s * (1.0 if ky != "..." else 0.7), col)
    elif ky == "tim":
        col = mau or (240, 60, 90); r = s * 0.32; bt = 1 + 0.1 * math.sin(t * 12)
        for cx in (-0.5, 0.5): cv2.circle(a, (int(x + cx * r * bt), int(y - 0.2 * r)), int(r * 0.62 * bt), 1.0, -1, cv2.LINE_AA)
        cv2.fillPoly(a, [np.array([(x - r * 1.05 * bt, y), (x + r * 1.05 * bt, y), (x, y + r * 1.15 * bt)], np.int32)], 1.0, cv2.LINE_AA)
        rgb[:] = col
        ol = cv2.dilate(a, np.ones((5, 5), np.uint8)) - a
        out = _comp(img, np.array([30, 20, 24], F), ol * fade)
        return _comp(out, rgb, a * fade)
    elif ky == "zzz":
        for i, ch in enumerate("zZZ"):
            tt = (t * 0.8 + i / 3) % 1.0
            _text_icon(rgb, a, ch, x + (0.3 + 0.5 * tt) * k * 0.8, y - tt * 0.9 * k + 0.4 * k, s * (0.4 + 0.3 * tt), mau or (240, 240, 255))
    elif ky == "gian":
        col = mau or (230, 40, 40); r = s * 0.28; xx, yy = x + 0.6 * k, y + 0.3 * k
        for q in range(4):
            an = q * math.pi / 2 + math.pi / 4; cx, cy = xx + math.cos(an) * r, yy + math.sin(an) * r
            cv2.ellipse(a, (int(cx), int(cy)), (int(r * 0.7), int(r * 0.7)), math.degrees(an) + 90, 200, 340, 1.0, max(2, int(r * 0.25)), cv2.LINE_AA)
        rgb[:] = col
    elif ky == "y_tuong":
        r = s * 0.3
        cv2.circle(a, (int(x), int(y - r * 0.3)), int(r), 1.0, -1, cv2.LINE_AA)
        cv2.rectangle(a, (int(x - r * 0.45), int(y + r * 0.5)), (int(x + r * 0.45), int(y + r * 1.0)), 1.0, -1)
        rgb[:] = mau or (255, 230, 90)
        rgb[int(max(0, y + r * 0.5)):int(min(h, y + r * 1.05)), :] = (150, 150, 160)
        glow = cv2.GaussianBlur(a, (0, 0), r * 0.5)
        out = _comp(img, np.array([255, 245, 170], F), glow * 0.6 * fade)
        return _comp(out, rgb, a * fade)
    else:
        raise KeyError(ky)
    return _comp(img, rgb, a * fade)


def vach_toc_do(img, t, manh=1.0, kieu="tron", tam=None, mau=(255, 255, 255), seed=0):
    """Vạch tốc độ kiểu anime: kieu="tron" (dồn về tâm, câu chốt/sốc) | "ngang" (chạy nhanh ngang khung). Mỗi khung đổi vạch."""
    h, w = img.shape[:2]; rng = np.random.default_rng(seed + int(t * 30)); lay = np.zeros((h, w), F)
    cx, cy = tam if tam is not None else (w / 2, h * 0.42)
    if kieu == "tron":
        for i in range(int(70 * manh)):
            a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0.33, 0.5) * h; L = rng.uniform(0.25, 0.6) * h
            wd = rng.uniform(2, 9)
            p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0); p1 = (cx + math.cos(a) * (r0 + L), cy + math.sin(a) * (r0 + L))
            n = np.array([-math.sin(a), math.cos(a)]) * wd
            cv2.fillPoly(lay, [np.array([p0, (p1[0] + n[0], p1[1] + n[1]), (p1[0] - n[0], p1[1] - n[1])], np.int32)], 1.0, cv2.LINE_AA)
    else:
        for i in range(int(40 * manh)):
            y = rng.uniform(0, h); x = rng.uniform(-0.2, 1.0) * w; L = rng.uniform(0.2, 0.6) * w
            cv2.line(lay, (int(x), int(y)), (int(x + L), int(y)), rng.uniform(0.4, 0.9), int(rng.uniform(1, 4)), cv2.LINE_AA)
    return _comp(img, np.array(mau, F), lay * 0.85)


def chop_trang(img, t, dai=0.15, mau=(255, 255, 255), manh=0.85):
    """Chớp trắng toàn khung (nổ, chụp ảnh, ý tưởng bừng sáng)."""
    if t < 0 or t > dai: return img
    a = manh * (1 - t / dai) ** 2
    return _comp(img, np.array(mau, F), np.full(img.shape[:2], a, F))


# ------------------------------------------------------------------ cảnh tuyết 3D
def phu_tuyet(parts, day=0.14, mau=(240, 244, 250)):
    """Thêm lớp tuyết lên mặt trên của các khối nằm ngang (mái, tường rào, ghế, xe, hộp). Trả danh sách mới."""
    out = list(parts)
    for p in parts:
        if p.shape not in ("block", "rbox", "wedge") or p.mat in ("Neon", "Glass", "Water", "Snow"): continue
        up = p.R[:, 1]
        if up[1] < 0.95 or p.s[0] < 0.5 or p.s[2] < 0.5: continue
        top = p.c + up * p.s[1] / 2
        out.append(Part(top + np.array([0, day / 2, 0]), (p.s[0] + 0.06, day, p.s[2] + 0.06), mau, p.R, shape="rbox",
                        rad=day * 0.45, mat="Snow"))
    return out


def nguoi_tuyet(x, z, s=1.0, yaw=0.0, y=0.0, khan=(210, 40, 40)):
    """Người tuyết 3 tầng có mũi cà rốt, khăn quàng, mũ."""
    R = rot_y(math.radians(yaw))
    def Q(l): return np.array([x, y, z]) + R @ (np.array(l, float) * s)
    out = [Part(Q([0, 1.3, 0]), np.array([2.6, 2.5, 2.6]) * s, (244, 246, 250), R, shape="ball", mat="Snow"),
           Part(Q([0, 3.2, 0]), np.array([1.9, 1.8, 1.9]) * s, (244, 246, 250), R, shape="ball", mat="Snow"),
           Part(Q([0, 4.6, 0]), np.array([1.4, 1.35, 1.4]) * s, (244, 246, 250), R, shape="ball", mat="Snow"),
           Part(Q([0, 4.55, 0.9]), np.array([0.16, 0.7, 0.16]) * s, (240, 120, 30), R @ rot_x(math.pi / 2), shape="spike", rad=0.02),
           Part(Q([0, 3.95, 0]), np.array([1.45, 0.3, 1.45]) * s, khan, R, shape="cylinder", mat="Knit"),
           Part(Q([0.45, 3.55, 0.62]), np.array([0.35, 0.8, 0.12]) * s, khan, R, mat="Knit", bevel=0.03),
           Part(Q([0, 5.3, 0]), np.array([1.2, 0.08, 1.2]) * s, (30, 30, 34), R, shape="cylinder", mat="Fabric"),
           Part(Q([0, 5.7, 0]), np.array([0.85, 0.8, 0.85]) * s, (30, 30, 34), R, shape="cylinder", mat="Fabric")]
    for ex in (-0.25, 0.25):
        out.append(Part(Q([ex, 4.85, 0.6]), np.array([0.14, 0.14, 0.1]) * s, (20, 20, 22), R, shape="ball"))
    for by in (3.5, 3.1, 2.7):
        out.append(Part(Q([0, by, 0.93 - abs(by - 3.1) * 0.1]), np.array([0.14, 0.14, 0.1]) * s, (20, 20, 22), R, shape="ball"))
    for sx in (-1, 1):   # tay cành cây
        out.append(Part(Q([sx * 1.4, 3.6, 0]), np.array([0.1, 1.6, 0.1]) * s, (100, 70, 45), R @ rot_z(math.radians(sx * 60)),
                        shape="cylinder", mat="Wood"))
    return out


def thong_tuyet(x, z, s=1.0, y=0.0, la=(46, 96, 62)):
    """Cây thông kiểu khối (các tầng tròn nhỏ dần) phủ tuyết."""
    out = [Part((x, y + 1.2 * s, z), np.array([0.8, 2.4, 0.8]) * s, (98, 66, 44), shape="cylinder", mat="Wood")]
    for yy, r in ((2.5, 3.4), (3.7, 2.8), (4.9, 2.2), (6.1, 1.6), (7.2, 1.0)):
        out.append(Part((x, y + yy * s, z), np.array([r * 2, 1.1, r * 2]) * s, la, shape="cylinder", mat="Grass"))
        out.append(Part((x, y + (yy + 0.58) * s, z), np.array([r * 1.75, 0.16, r * 1.75]) * s, (240, 244, 250), shape="cylinder",
                        mat="Snow"))
    out.append(Part((x, y + 7.95 * s, z), np.array([0.7, 0.7, 0.7]) * s, (240, 244, 250), shape="ball", mat="Snow"))
    return out
