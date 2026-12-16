"""15 con vật kiểu khối Roblox, mỗi con 12 động tác, gọi bằng tên.

    import dong_vat as dv
    P += dv.con_vat("meo", (2, 0, -15), t, yaw=-30, dong="di")          # mèo đang đi; t = giây
    P += dv.con_vat("cho", (-2, 0, -15), t, dong="ve_duoi", mau=(90, 60, 40), co=1.2, look_at=cam.pos)

Loài: meo cho ga heo tho chuot chim vit bo ngua cuu cao gau ech soc   (dv.LOAI: tên -> mô tả)
Động tác: tho (đứng thở) di chay ngoi ngu nhay keu ve_duoi giat_tai nhin an so  (dv.DONG)
mau / mau2: đổi màu lông chính / phụ.  co: cỡ (1 = chuẩn).  look_at: điểm cần nhìn (vd. vị trí máy quay).
Đi/chạy: con vật tự tiến theo hướng yaw (dv.toc_do(loai, dong) = stud/giây).  Tiếng kêu: dv.TIENG[loai] = tên trong sfx.py."""
import math
import numpy as np
from rbx3d import Part, rot_x, rot_y, rot_z

I3 = np.eye(3)
TAU = 2 * math.pi


def _s(x): return math.sin(TAU * x)


def _ez(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def _mix(c, k):
    return tuple(int(np.clip(v * k, 0, 255)) for v in c)


# ------------------------------------------------------------------ thông số loài (đơn vị stud, Minh cao ~5.3)
# body (rộng, cao, dài); leg (dày, dài); head (r, c, d) + vị trí so với mép trên-trước của thân (cao, tới);
# snout (r, c, d) đặt ở mặt trước đầu, lệch xuống; ear (kiểu, r, c, d); tail (kiểu, dài, dày); eye (cỡ, cách, cao)
SPEC = {
    "meo": dict(ten="mèo", body=(1.05, 0.95, 1.9), leg=(0.36, 0.85), head=(1.25, 1.1, 1.0), head_at=(0.38, 0.1),
                snout=(0.55, 0.3, 0.22, -0.2), ear=("nhon", 0.38, 0.42, 0.14), tail=("cong", 1.6, 0.24),
                eye=(0.22, 0.25, 0.06), mau=(236, 150, 70), mau2=(250, 236, 220), mui=(235, 130, 150),
                soc=True, mat="Fur", ria=True, toc=(3.2, 8.0)),
    "cho": dict(ten="chó", body=(1.25, 1.15, 2.3), leg=(0.44, 1.05), head=(1.35, 1.2, 1.15), head_at=(0.45, 0.05),
                snout=(0.7, 0.5, 0.55, -0.22), ear=("cup", 0.34, 0.7, 0.16), tail=("ngan", 0.9, 0.26),
                eye=(0.22, 0.28, 0.12), mau=(196, 140, 84), mau2=(244, 230, 206), mui=(30, 26, 26), mat="Fur", toc=(3.6, 9.5)),
    "heo": dict(ten="heo", body=(1.6, 1.4, 2.3), leg=(0.5, 0.6), head=(1.4, 1.3, 1.1), head_at=(0.15, -0.05),
                snout=(0.62, 0.48, 0.3, -0.15), ear=("nho", 0.42, 0.38, 0.1), tail=("xoan", 0.6, 0.12),
                eye=(0.18, 0.3, 0.16), mau=(246, 172, 182), mau2=(236, 140, 156), mui=(214, 110, 130),
                mat="SmoothPlastic", toc=(2.2, 5.5), mui_lo=True),
    "tho": dict(ten="thỏ", body=(1.0, 0.95, 1.35), leg=(0.34, 0.5), head=(1.05, 1.0, 0.95), head_at=(0.42, 0.0),
                snout=(0.45, 0.28, 0.14, -0.2), ear=("dai", 0.3, 1.15, 0.12), tail=("bong_tron", 0.42, 0.42),
                eye=(0.2, 0.26, 0.08), mau=(238, 236, 236), mau2=(248, 210, 216), mui=(236, 140, 160), mat="Fur",
                rang=True, toc=(2.4, 7.0), chan_sau=1.5),
    "chuot": dict(ten="chuột", body=(0.6, 0.52, 0.95), leg=(0.18, 0.28), head=(0.62, 0.55, 0.6), head_at=(0.12, 0.12),
                  snout=(0.3, 0.2, 0.22, -0.08), ear=("tron", 0.34, 0.34, 0.06), tail=("chuot", 1.3, 0.07),
                  eye=(0.12, 0.16, 0.06), mau=(150, 150, 158), mau2=(236, 196, 204), mui=(236, 140, 160), mat="Fur",
                  ria=True, toc=(2.6, 7.5)),
    "bo": dict(ten="bò", body=(2.1, 2.0, 3.6), leg=(0.62, 1.75), head=(1.55, 1.5, 1.35), head_at=(0.35, 0.25),
               snout=(1.2, 0.62, 0.35, -0.38), ear=("ngang", 0.62, 0.26, 0.14), tail=("bo", 1.9, 0.14),
               eye=(0.2, 0.36, 0.2), mau=(246, 246, 244), mau2=(232, 176, 170), mui=(40, 30, 30), mat="SmoothPlastic",
               sung=True, dom=(30, 30, 32), mong=(52, 44, 40), toc=(2.4, 6.5)),
    "ngua": dict(ten="ngựa", body=(1.6, 1.7, 3.5), leg=(0.5, 2.5), head=(1.05, 1.1, 1.9), head_at=(1.05, 0.55),
                 snout=(0.9, 0.62, 0.3, -0.25), ear=("nhon", 0.26, 0.5, 0.12), tail=("ngua", 2.4, 0.5),
                 eye=(0.2, 0.42, 0.25), mau=(140, 88, 52), mau2=(120, 74, 44), mui=(44, 32, 28), mat="SmoothPlastic",
                 co_ngua=True, bom=(52, 36, 28), mong=(46, 36, 32), toc=(3.4, 13.0)),
    "cuu": dict(ten="cừu", body=(1.7, 1.5, 2.3), leg=(0.36, 1.0), head=(0.95, 1.05, 1.0), head_at=(0.15, 0.25),
                snout=(0.6, 0.4, 0.2, -0.25), ear=("ngang", 0.48, 0.22, 0.1), tail=("bong_tron", 0.55, 0.5),
                eye=(0.17, 0.28, 0.1), mau=(246, 244, 236), mau2=(52, 46, 46), mui=(30, 26, 26), mat="Cotton",
                len=True, toc=(2.4, 6.5)),
    "cao": dict(ten="cáo", body=(1.1, 1.0, 2.1), leg=(0.34, 1.0), head=(1.25, 1.1, 1.05), head_at=(0.42, 0.1),
                snout=(0.48, 0.38, 0.6, -0.25), ear=("nhon", 0.46, 0.58, 0.14), tail=("bong", 1.6, 0.6),
                eye=(0.2, 0.27, 0.1), mau=(222, 108, 40), mau2=(250, 244, 234), mui=(26, 24, 24), mat="Fur",
                chan_den=(48, 36, 32), toc=(3.6, 11.0)),
    "gau": dict(ten="gấu", body=(2.2, 2.0, 3.0), leg=(0.8, 1.1), head=(1.75, 1.6, 1.5), head_at=(0.25, 0.15),
                snout=(0.85, 0.62, 0.5, -0.3), ear=("tron", 0.5, 0.5, 0.2), tail=("bong_tron", 0.45, 0.4),
                eye=(0.24, 0.42, 0.34), mau=(124, 82, 52), mau2=(196, 156, 116), mui=(30, 24, 22), mat="Fur", toc=(2.6, 8.0)),
    "ech": dict(ten="ếch", body=(1.4, 0.75, 1.35), leg=(0.32, 0.42), head=(1.45, 0.6, 1.0), head_at=(-0.05, -0.2),
                snout=None, ear=None, tail=None, eye=(0.42, 0.42, 0.34), mau=(96, 176, 66), mau2=(222, 236, 160),
                mui=(60, 110, 40), mat="SmoothPlastic", ech=True, toc=(1.6, 4.5)),
    "soc": dict(ten="sóc", body=(0.75, 0.85, 1.0), leg=(0.24, 0.42), head=(0.8, 0.75, 0.75), head_at=(0.15, 0.0),
                snout=(0.34, 0.24, 0.18, -0.12), ear=("nhon", 0.24, 0.32, 0.08), tail=("soc", 1.5, 0.7),
                eye=(0.16, 0.2, 0.05), mau=(186, 104, 54), mau2=(244, 222, 190), mui=(40, 30, 30), mat="Fur",
                toc=(2.8, 8.5), ngoi_san=True),
    # chim (2 chân)
    "ga": dict(ten="gà", chim=True, body=(1.15, 1.1, 1.4), leg=(0.12, 0.7), head=(0.72, 0.8, 0.7), mo=("ngan", (246, 190, 40)),
               mau=(250, 250, 248), mau2=(240, 70, 60), chan=(246, 186, 60), mao=True, duoi=("ga", (250, 250, 248)),
               eye=(0.15, 0.2, 0.08), mat="Fabric", toc=(2.4, 6.5)),
    "vit": dict(ten="vịt", chim=True, body=(1.2, 1.0, 1.6), leg=(0.14, 0.55), head=(0.75, 0.75, 0.75), mo=("det", (246, 150, 40)),
                mau=(250, 236, 120), mau2=(250, 236, 120), chan=(246, 150, 40), duoi=("vit", (250, 236, 120)),
                eye=(0.15, 0.22, 0.1), mat="Fabric", co_dai=0.35, toc=(1.8, 5.0)),
    "chim": dict(ten="chim", chim=True, body=(0.6, 0.6, 0.75), leg=(0.06, 0.3), head=(0.48, 0.48, 0.46), mo=("ngan", (246, 186, 50)),
                 mau=(70, 140, 220), mau2=(250, 236, 210), chan=(220, 150, 60), duoi=("chim", (50, 110, 190)),
                 eye=(0.11, 0.14, 0.05), mat="Fabric", toc=(2.0, 6.0)),
}
LOAI = {k: v["ten"] for k, v in SPEC.items()}
TIENG = {"meo": "meo", "cho": "cho_sua", "ga": "ga_gay", "heo": "heo_keu", "tho": "chip_chip", "chuot": "chuot_keu",
         "chim": "chim_hot", "vit": "vit_keu", "bo": "bo_rong", "ngua": "ngua_hi", "cuu": "cuu_keu", "cao": "cao_keu",
         "gau": "gau_gu", "ech": "ech_keu", "soc": "chip_chip"}
DONG = {"tho": "đứng thở, đuôi đung đưa", "di": "đi", "chay": "chạy", "ngoi": "ngồi", "ngu": "nằm ngủ (nhắm mắt)",
        "nhay": "nhảy (lặp)", "keu": "ngẩng lên kêu (mở miệng)", "ve_duoi": "vẫy đuôi mừng", "giat_tai": "giật tai, nghiêng đầu",
        "nhin": "quay đầu nhìn máy (dùng look_at)", "an": "cúi ăn / mổ", "so": "sợ: co rúm, run, cụp tai"}


def toc_do(loai, dong):
    """stud/giây khi đi / chạy."""
    sp = SPEC[loai]["toc"]
    return {"di": sp[0], "chay": sp[1]}.get(dong, 0.0)


# ------------------------------------------------------------------ tư thế theo thời gian
def _nay(x, e=0.18):
    """|x| bo tròn ở đáy (x trong -1..1): nảy theo bước chân mà không gãy góc lúc chạm đất -> thân không giật."""
    return (math.sqrt(x * x + e * e) - e) / (math.sqrt(1 + e * e) - e)


def tu_the_tron(loai, dong, t, toc=1.0):
    """Như tu_the, nhận thêm dong = (cũ, mới, giây[, dai]): đổi động tác êm (tư thế, vị trí tiến đều trộn liền mạch)."""
    if not isinstance(dong, tuple): return tu_the(loai, dong, t, toc)
    a_ten, b_ten, luc = dong[:3]; dai = dong[3] if len(dong) > 3 and dong[3] is not None else 0.4
    a = tu_the(loai, a_ten, t, toc)
    if t <= luc: return a
    from chuyen_dong import tien_tron
    b = tu_the(loai, b_ten, t - luc, toc)
    X = tien_tron(lambda tt: tu_the(loai, a_ten, tt, toc)["tien"], lambda tt: tu_the(loai, b_ten, max(tt - luc, 0.0), toc)["tien"], luc, t, dai)
    u = min(1.0, max(0.0, (t - luc) / dai)); u = u * u * (3 - 2 * u)
    if u >= 1: b = dict(b); b["tien"] = X; return b
    out = {k: a[k] + (b[k] - a[k]) * u for k in a}
    out["tien"] = X                                    # vận tốc trộn êm: chạy -> ngồi thì chậm dần rồi dừng
    return out


def tu_the(loai, dong, t, toc=1.0):
    S = SPEC[loai]; chim = S.get("chim", False)
    p = dict(lf=0.0, rf=0.0, lb=0.0, rb=0.0, pitch=0.0, lift=0.0, squash=1.0, hy=0.0, hp=0.0, hr=0.0, ty=0.0, tp=0.0,
             ear=0.0, mouth=0.0, blink=0.0, sit=0.0, lie=0.0, wing=0.0, shiver=0.0, tien=0.0, body_roll=0.0)
    b = _s(t * 0.3 * toc)
    if dong == "tho":
        p.update(squash=1 + 0.012 * b, ty=12 * _s(t * 0.25), hp=-2 * b, hy=6 * _s(t * 0.11))
    elif dong in ("di", "chay"):
        run = dong == "chay"; f = (2.0 if run else 1.15) * toc * (1.4 if loai in ("chuot", "chim") else 1.0)
        ph = t * f; A = 40 if run else 24
        if chim:
            s = _s(ph); p.update(lf=A * s, rf=-A * s, lift=0.06 * _nay(s), hp=6 * _s(ph * 2), pitch=-8 if run else 0,
                                 wing=0.35 * _nay(s) if run else 0.0)
        elif run:     # phi: hai chân trước cùng nhịp, hai chân sau cùng nhịp
            s = _s(ph); s2 = _s(ph - 0.25)
            p.update(lf=A * s, rf=A * _s(ph - 0.08), lb=-A * s2, rb=-A * _s(ph - 0.33), pitch=6 * _s(ph), lift=0.18 * _nay(_s(ph * 1)),
                     tp=-25, ear=-25, hp=-5)
        else:
            s = _s(ph); s2 = _s(ph + 0.5)
            p.update(lf=A * s, rb=A * s, rf=A * s2, lb=A * s2, lift=0.03 * _nay(_s(ph * 2)), hp=3 * _s(ph * 2), ty=10 * s)
        p["tien"] = toc_do(loai, dong) * t * toc
    elif dong == "ngoi" and loai in ("bo", "ngua"):      # bò, ngựa ngoài đời không ngồi kiểu chó: "ngồi" = nằm phục gập chân, ngẩng đầu
        p.update(lie=1.0, ty=8 * _s(t * 0.2), hp=-6 * b, squash=1 + 0.01 * b)
    elif dong == "ngoi":
        p.update(sit=1.0, ty=8 * _s(t * 0.2), hp=-4 * b, squash=1 + 0.01 * b)
    elif dong == "ngu":
        p.update(lie=1.0, blink=1.0, hp=12, squash=1 + 0.02 * _s(t * 0.22), hy=-12, ty=30)
    elif dong == "nhay":
        u = (t * toc * 1.1) % 1.0
        if u < 0.2: k = _ez(u / 0.2); p.update(squash=1 - 0.2 * k, lift=-0.15 * k, lf=-15 * k, rf=-15 * k, lb=15 * k, rb=15 * k)
        elif u < 0.8:
            v = (u - 0.2) / 0.6; h = 4 * v * (1 - v)
            p.update(lift=1.6 * h * (0.6 if loai in ("bo", "ngua", "gau") else 1.0), squash=1 + 0.1 * (v < 0.4), lf=35, rf=35, lb=-35,
                     rb=-35, pitch=10 * (0.5 - v), tp=30, ear=-15, wing=0.8 if chim else 0)
        else: k = 1 - _ez((u - 0.8) / 0.2); p.update(squash=1 - 0.22 * k, lift=-0.15 * k)
    elif dong == "keu":
        u = (t * toc) % 1.6; o = _ez(u / 0.15) * (1 - _ez((u - 0.7) / 0.2)) if u < 0.9 else 0.0
        p.update(mouth=o, hp=-22 * o, pitch=5 * o, ear=10 * o, squash=1 + 0.03 * o, tp=15 * o)
    elif dong == "ve_duoi":
        p.update(ty=45 * _s(t * 3.2 * toc), tp=35, body_roll=3 * _s(t * 3.2 * toc), hp=-8, ear=8, lift=0.02 * _nay(_s(t * 3.2)))
    elif dong == "giat_tai":
        u = (t * toc) % 1.8; tw = 1.0 if (u % 0.6) < 0.08 else 0.0
        p.update(ear=-28 * tw, hr=14 * _ez(u / 0.4) * (1 - _ez((u - 1.2) / 0.4)), ty=10 * _s(t * 0.3))
    elif dong == "nhin":
        p.update(ty=15 * _s(t * 0.3), hp=-4)
    elif dong == "an":
        u = (t * toc * (1.6 if chim else 0.7)) % 1.0
        if chim: p.update(pitch=35 * _ez(min(1, u / 0.2)) * (1 - _ez((u - 0.4) / 0.2)) if u < 0.6 else 0.0)
        else: p.update(hp=48, pitch=-8, mouth=0.25 * (u > 0.5) * abs(_s(t * 3)), ty=8 * _s(t * 0.3), lf=8, rf=8)
    elif dong == "so":
        j = math.sin(t * 50) * 0.6 + math.sin(t * 31) * 0.4
        p.update(lift=-0.25, squash=0.88, ear=-45, tp=-40, ty=0, hp=12, shiver=j, hy=4 * j, wing=0.1 * abs(j) if chim else 0)
    else:
        raise KeyError(f"không có động tác '{dong}' (có: {', '.join(DONG)})")
    if dong == "ngoi" and (S.get("ngoi_san") or S.get("ech")): p["sit"] = 1.0
    if S.get("ngoi_san") or S.get("ech"):            # sóc, ếch: tư thế nghỉ là ngồi
        if dong in ("tho", "keu", "ve_duoi", "giat_tai", "nhin", "so", "ngoi"): p["sit"] = 1.0
    return p


# ------------------------------------------------------------------ dựng hình
class _K:
    """Bộ dựng: khối theo khung (R, O)."""
    def __init__(self): self.out = []
    def add(self, F, c, s, col, R=I3, **kw):
        Rf, Of = F; self.out.append(Part(Of + Rf @ np.asarray(c, float), np.asarray(s, float), col, Rf @ R, **kw))


def _sub(F, o, R=I3):
    Rf, Of = F; return (Rf @ R, Of + Rf @ np.asarray(o, float))



def _chain(K, F, pts, r, col, mat, end_col=None):
    """Ống tròn nối các điểm (đuôi mèo, đuôi chuột)."""
    from rbx3d import _look
    pts = [np.asarray(p, float) for p in pts]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = b - a; ln = float(np.linalg.norm(d))
        c = end_col if (end_col is not None and i == len(pts) - 2) else col
        rr = r[i] if hasattr(r, "__len__") else r
        K.add(F, (a + b) / 2, (rr, ln + rr * 0.6, rr), c, R=_look(d), shape="cylinder" if rr < 0.12 else "rbox", rad=rr * 0.45, mat=mat)


def _curve(L, n, th0, th1, wave=0.0):
    """Điểm dọc đường cong trong mặt phẳng y-z, bắt đầu đi ra sau (-z); th = góc ngẩng lên (độ)."""
    pts = [np.zeros(3)]; p = np.zeros(3)
    for i in range(n):
        th = math.radians(th0 + (th1 - th0) * (i + 0.5) / n)
        p = p + (L / n) * np.array([wave * math.sin(i * 1.3) * 0.3, math.sin(th), -math.cos(th)]); pts.append(p.copy())
    return pts

def _mat(K, F, z, x, y, e, blink, lo=False):
    """Mắt đen bóng có đốm sáng (đặt trên mặt phẳng z của đầu)."""
    for sx in (-1, 1):
        if blink >= 0.75:
            K.add(F, (sx * x, y, z + 0.01), (e * 1.1, e * 0.16, 0.05), (24, 22, 26), mat="SmoothPlastic"); continue
        sy = 1.0 if blink < 0.25 else 0.45
        K.add(F, (sx * x, y, z - e * 0.18), (e, e * 1.15 * sy, e * 0.7), (22, 20, 24), shape="ball", mat="SmoothPlastic")
        if sy > 0.5:
            K.add(F, (sx * x + e * 0.18, y + e * 0.24, z + e * 0.12), (e * 0.36, e * 0.36, e * 0.2), (250, 250, 250), shape="ball",
                  mat="Neon", emissive=0.25)


def _quadruped(S, p, mau, mau2):
    K = _K(); W, Hh, L = S["body"]; lt, ll = S["leg"]; mat = S.get("mat", "SmoothPlastic")
    hw, hh, hl = S["head"]; hy_, hz_ = S["head_at"]
    sit, lie = p["sit"], p["lie"]
    by = ll + Hh / 2 - 0.12                         # tâm thân khi đứng
    # tư thế thân: ngồi = ngửa thân quanh mép sau-dưới; nằm = hạ thân xuống đất
    sit_ang = 38 if not S.get("ngoi_san") else 62
    if S.get("ech"): sit_ang = 14
    ngoi_bet = S["key"] in ("heo", "cuu")                   # heo, cừu ngồi bệt: mông chạm đất, chân trước giữ đúng độ dài
    if ngoi_bet: sit_ang = math.degrees(math.asin(min(0.9, (ll - 0.05) / (L - lt * 0.75))))
    pitch = p["pitch"] + sit * sit_ang
    piv = np.array([0, by - Hh / 2, -L / 2])
    drop = lie * (ll - 0.1) + p["shiver"] * 0.0
    Rb = rot_z(math.radians(p["body_roll"])) @ rot_x(-math.radians(pitch))
    Ob = piv + Rb @ (np.array([0, by, 0]) - piv) + np.array([0, p["lift"] - drop, 0])
    Ob = Ob + np.array([0, -sit * (0.12 if not S.get("ngoi_san") else 0.05), 0])
    if ngoi_bet: Ob = Ob + np.array([0, -sit * (ll - 0.24), 0])
    FB = (Rb, Ob)
    # thân
    K.add(FB, (0, 0, 0), (W, Hh, L), mau, shape="rbox", rad=min(W, Hh) * 0.22, mat=mat)
    if S.get("len"):                                   # cừu: lông xù = cụm bông
        rng = np.random.default_rng(4)
        for i in range(22):
            u = rng.uniform(-1, 1, 3); u[1] = abs(u[1]) * 0.9
            K.add(FB, u * np.array([W * 0.42, Hh * 0.45, L * 0.42]), (0.75,) * 3 * np.array([1, 0.85, 1]) * rng.uniform(0.8, 1.2), mau,
                  shape="ball", mat="Cotton")
    if mau2 is not None and not S.get("len") and not S.get("ech"):   # bụng / ngực sáng màu
        K.add(FB, (0, -Hh * 0.3, L * 0.04), (W * 0.8, Hh * 0.44, L * 0.62), mau2, shape="rbox", rad=0.14, mat=mat)
        K.add(FB, (0, -Hh * 0.05, L / 2 - 0.02), (W * 0.5, Hh * 0.5, 0.08), mau2, shape="rbox", rad=0.03, mat=mat)   # ngực
    if S.get("ech"):
        K.add(FB, (0, -Hh * 0.2, 0.1), (W * 0.9, Hh * 0.62, L * 0.9), mau2, shape="rbox", rad=0.2, mat=mat)
        for sx, sz in ((-0.3, -0.2), (0.35, 0.15), (0.05, -0.45)):
            K.add(FB, (sx, Hh * 0.5, sz), (0.3, 0.08, 0.3), _mix(mau, 0.7), shape="cylinder")
    if S.get("dom"):                                    # bò: đốm đen
        for (x, y, z, w, d) in ((W / 2, 0.2, 0.6, 0.06, 1.2), (-W / 2, -0.1, -0.7, 0.06, 1.0), (0.3, Hh / 2, -0.4, 0.9, 0.8),
                                (W / 2, 0.1, -1.1, 0.06, 0.7)):
            K.add(FB, (x, y, z), (max(w, 0.05) if w > 0.1 else 0.05, 0.75, d) if w <= 0.1 else (w, 0.05, d), S["dom"], shape="rbox",
                  rad=0.02)
    if S.get("ria") and False: pass
    # chân: khớp ở mép dưới thân
    fz, bz = L / 2 - lt * 0.75, -L / 2 + lt * 0.75; xx = W / 2 - lt / 2 - 0.02
    foot = S.get("mong") or S.get("chan_den") or _mix(mau, 0.95)
    for key, x, z, front in (("lf", -xx, fz, True), ("rf", xx, fz, True), ("lb", -xx, bz, False), ("rb", xx, bz, False)):
        sw = p[key]; th = lt * (S.get("chan_sau", 1.0) if not front else 1.0)
        hip_b = np.array([x, -Hh / 2 + 0.12, z])
        hip = Ob + Rb @ hip_b
        if front and sit > 0:                           # chân trước dựng thẳng xuống đất khi ngồi
            Rl = rot_x(-math.radians(sw * (1 - sit)))
            Ln = max(0.2, hip[1]); Lr = ll + (Ln - ll) * sit
        elif not front and sit > 0:                     # chân sau gập nằm dọc đất
            Rl = Rb @ rot_x(math.radians(-(sit_ang + 0) * sit * 0 - sw))
            Rl = rot_x(-math.radians(80 * sit + sw * (1 - sit))) if not S.get("ech") else rot_x(-math.radians(70 * sit))
            Lr = ll * (1 - 0.35 * sit) if not S.get("ech") else ll * 1.6
        elif lie > 0 and S["key"] in ("bo", "ngua", "cuu", "heo"):   # thú móng guốc nằm: chân trước gập dưới ngực, một chân sau duỗi chếch ra hông
            if front:
                Rl = Rb @ rot_x(math.radians(84 * lie + sw * (1 - lie))); Lr = ll * (1 - 0.42 * lie)
                hip = Ob + Rb @ (hip_b * np.array([1.12, 1, 1]))
            elif x > 0:
                Rl = Rb @ rot_y(math.radians(-28 * lie)) @ rot_x(-math.radians(82 * lie + sw * (1 - lie))); Lr = ll * (1 - 0.25 * lie)
                hip = Ob + Rb @ (hip_b * np.array([1.25, 1, 1]))
            else:
                Rl = Rb @ rot_x(-math.radians(84 * lie + sw * (1 - lie))); Lr = ll * (1 - 0.45 * lie)
        elif lie > 0:
            Rl = Rb @ rot_x(-math.radians((80 if front else -80) * lie + sw * (1 - lie))); Lr = ll * (1 - 0.3 * lie)
        else:
            Rl = Rb @ rot_x(-math.radians(sw)); Lr = ll
        FL = (Rl, hip)
        K.add(FL, (0, -Lr / 2 + 0.06, 0), (th, Lr + 0.12, th), mau if not S.get("len") else S["mau2"], shape="rbox", rad=th * 0.25, mat=mat)
        K.add(FL, (0, -Lr + 0.07, 0.03), (th * 1.06, min(0.22, Lr * 0.3), th * 1.12), foot, shape="rbox", rad=0.05,
              mat="SmoothPlastic" if S.get("mong") else mat)
        if S.get("ech") and not front:                  # ếch: đùi sau to
            K.add(_sub(FB, (x * 1.05, -Hh * 0.25, bz + 0.15)), (0, 0, 0), (0.5, 0.42, 0.8), mau, shape="rbox", rad=0.18, mat=mat)
    # cổ ngựa
    FH0 = _sub(FB, (0, Hh / 2 + hy_, L / 2 + hz_))
    if S.get("co_ngua"):
        nk = _sub(FB, (0, Hh * 0.3, L / 2 - 0.4), rot_x(-math.radians(35)))
        K.add(nk, (0, 0.9, 0.1), (0.9, 2.0, 1.0), mau, shape="rbox", rad=0.3, mat=mat)
        for i in range(6):                              # bờm
            K.add(nk, (0, 0.2 + i * 0.32, -0.45), (0.3, 0.42, 0.34), S["bom"], shape="rbox", rad=0.1, mat="Hair")
    # đầu
    Rh = rot_x(math.radians(sit * sit_ang)) @ rot_y(math.radians(p["hy"])) @ rot_x(math.radians(p["hp"])) @ rot_z(math.radians(p["hr"]))
    if lie > 0: FH0 = (FH0[0], FH0[1] + FB[0] @ np.array([0, -0.35 * lie, 0.1 * lie]))
    FH = (FH0[0] @ Rh, FH0[1]); K.head = FH[1].copy()
    K.add(FH, (0, 0, 0), (hw, hh, hl), mau, shape="rbox", rad=min(hw, hh) * 0.3, mat=mat)
    zf = hl / 2
    if S.get("cao") or S.get("chan_den"):               # cáo: má trắng
        K.add(FH, (0, -hh * 0.2, zf - 0.12), (hw * 0.86, hh * 0.45, 0.3), mau2, shape="rbox", rad=0.1, mat=mat)
    if S.get("ngoi_san"):
        K.add(FH, (0, -hh * 0.15, zf - 0.1), (hw * 0.7, hh * 0.45, 0.24), mau2, shape="rbox", rad=0.08, mat=mat)
    if S["key"] == "cuu":
        K.add(FH, (0, -0.05, 0.02), (hw * 0.96, hh * 0.92, hl * 0.98), S["mau2"], shape="rbox", rad=0.28, mat="SmoothPlastic")
        K.add(FH, (0, hh * 0.42, -0.1), (hw * 1.05, 0.45, hl * 0.8), mau, shape="ball", mat="Cotton")
    # mõm + miệng
    if S.get("snout"):
        sw_, sh_, sl_, sy_ = S["snout"]; mo = p["mouth"]
        scol = mau2 if S["key"] not in ("heo", "cuu", "ngua", "bo") else (S["mau2"] if S["key"] in ("heo", "cuu") else _mix(mau, 1.05))
        if S["key"] == "bo": scol = S["mau2"]
        Fm = _sub(FH, (0, sy_, zf))
        K.add(Fm, (0, sh_ * 0.12, sl_ / 2 - 0.02), (sw_, sh_ * 0.76, sl_ + 0.04), scol, shape="rbox", rad=min(sw_, sh_) * 0.3, mat=mat)
        Fj = _sub(Fm, (0, -sh_ * 0.26, 0), rot_x(math.radians(28 * mo)))
        K.add(Fj, (0, 0, sl_ / 2 - 0.04), (sw_ * 0.9, sh_ * 0.34, sl_ * 0.92), scol, shape="rbox", rad=0.05, mat=mat)
        if mo > 0.05:
            K.add(Fm, (0, -sh_ * 0.22, sl_ * 0.35), (sw_ * 0.78, sh_ * 0.4 * mo + 0.04, sl_ * 0.7), (120, 36, 44), shape="rbox", rad=0.03)
        # mũi
        mui = S["mui"]
        if S.get("mui_lo"):                             # heo: lỗ mũi
            K.add(Fm, (0, sh_ * 0.12, sl_ + 0.0), (sw_ * 0.98, sh_ * 0.78, 0.06), mui, shape="cylinder", R=rot_x(math.pi / 2))
            for sx in (-1, 1): K.add(Fm, (sx * sw_ * 0.2, sh_ * 0.12, sl_ + 0.03), (0.1, 0.16, 0.04), (120, 50, 70), shape="ball")
        else:
            nz = 0.16 if S["key"] not in ("bo", "ngua") else 0.25
            K.add(Fm, (0, sh_ * 0.4, sl_ + 0.01), (nz * (1.6 if S["key"] in ("bo", "ngua") else 1.0), nz * 0.7, 0.12), mui, shape="ball",
                  mat="SmoothPlastic")
        if S.get("rang") and mo < 0.5:
            K.add(Fm, (0, -sh_ * 0.32, sl_ + 0.02), (0.14, 0.14, 0.04), (250, 250, 250))
        if S.get("ria"):
            for sx in (-1, 1):
                for dy, a in ((0.02, 8), (-0.06, -8)):
                    K.add(Fm, (sx * (sw_ / 2 + 0.25), sh_ * 0.1 + dy, sl_ * 0.7), (0.5, 0.025, 0.025), (250, 250, 250),
                          R=rot_z(math.radians(a * sx)), shape="cylinder" if False else "block")
    # mắt
    if S.get("ech"):
        for sx in (-1, 1):
            K.add(FH, (sx * 0.42, hh / 2 + 0.06, zf - 0.32), (0.5, 0.5, 0.5), mau, shape="ball", mat=mat)
        e, ex, ey = S["eye"]
        Fe = _sub(FH, (0, hh / 2 + 0.08, zf - 0.12))
        _mat(K, Fe, 0.0, ex, 0, 0.3, p["blink"])
        K.add(FH, (0, -hh * 0.15, zf), (hw * 0.6, 0.04, 0.04), (40, 70, 30))    # miệng ếch
    else:
        e, ex, ey = S["eye"]
        _mat(K, FH, zf, ex, ey, e, p["blink"])
    # tai
    if S.get("ear"):
        kind, ew, eh, ed = S["ear"]; ea = p["ear"]
        for sx in (-1, 1):
            if kind == "nhon":
                Fe = _sub(FH, (sx * hw * 0.3, hh / 2 - 0.05, -0.05), rot_z(math.radians(-12 * sx)) @ rot_x(math.radians(-ea)))
                K.add(Fe, (0, eh / 2, 0), (ew, eh, ed), mau, shape="spike", rad=0.01, mat=mat)
                K.add(Fe, (0, eh * 0.42, ed * 0.35), (ew * 0.55, eh * 0.65, ed * 0.4), (240, 170, 175) if S["key"] != "cao" else (40, 34, 30),
                      shape="spike", rad=0.02)
            elif kind == "dai":
                Fe = _sub(FH, (sx * hw * 0.22, hh / 2 - 0.05, -0.1), rot_z(math.radians(-8 * sx)) @ rot_x(math.radians(-ea * 1.5 + 6)))
                K.add(Fe, (0, eh / 2, 0), (ew, eh, ed), mau, shape="rbox", rad=0.1, mat=mat)
                K.add(Fe, (0, eh * 0.5, ed * 0.4), (ew * 0.55, eh * 0.8, 0.04), (248, 196, 206), shape="rbox", rad=0.05)
            elif kind == "cup":
                Fe = _sub(FH, (sx * (hw / 2 + 0.05), hh * 0.32, -0.12), rot_z(math.radians((14 - ea * 0.6) * sx)))
                K.add(Fe, (0, -eh / 2 + 0.1, 0), (ed, eh, ew * 1.4), _mix(mau, 0.78), shape="rbox", rad=0.08, mat=mat)
            elif kind == "tron":
                Fe = _sub(FH, (sx * hw * 0.36, hh / 2 - 0.02, -0.1), rot_x(math.radians(-ea * 0.5)))
                K.add(Fe, (0, ew * 0.35, 0), (ew, ew, ed), mau, shape="cylinder", R=rot_x(math.pi / 2), mat=mat)
                K.add(Fe, (0, ew * 0.35, ed * 0.5), (ew * 0.6, ew * 0.6, 0.03), _mix(mau2 or mau, 1.0), shape="cylinder", R=rot_x(math.pi / 2))
            elif kind == "nho":
                Fe = _sub(FH, (sx * hw * 0.34, hh / 2, 0.0), rot_x(math.radians(35 - ea)) @ rot_z(math.radians(-20 * sx)))
                K.add(Fe, (0, eh / 2, 0), (ew, eh, ed), _mix(mau, 0.95), shape="spike", rad=0.05, mat=mat)
            elif kind == "ngang":
                Fe = _sub(FH, (sx * (hw / 2 + ew / 2 - 0.05), hh * 0.28, -0.15), rot_z(math.radians((-10 + ea * 0.4) * sx)))
                K.add(Fe, (0, 0, 0), (ew, eh, ed + 0.1), mau if S["key"] != "cuu" else S["mau2"], shape="rbox", rad=0.08, mat=mat)
    if S.get("sung"):
        for sx in (-1, 1):
            Fs = _sub(FH, (sx * hw * 0.33, hh / 2, -0.2), rot_z(math.radians(-30 * sx)))
            K.add(Fs, (0, 0.25, 0), (0.18, 0.5, 0.18), (236, 226, 196), shape="cylinder")
    if S.get("co_ngua"):
        for i in range(3):
            K.add(FH, (0, hh / 2 + 0.05, -hl / 2 + 0.25 + i * 0.3), (0.28, 0.3, 0.3), S["bom"], shape="rbox", rad=0.08, mat="Hair")
    # đuôi
    if S.get("tail"):
        kind, tl, tt = S["tail"]
        Ft = _sub(FB, (0, Hh * 0.25, -L / 2), rot_y(math.radians(p["ty"])) @ rot_x(math.radians(-p["tp"])))
        if kind == "cong":                               # mèo: đuôi cong vút lên
            _chain(K, Ft, _curve(tl, 7, 25, 105), tt, mau, mat, end_col=_mix(mau, 0.8))
        elif kind == "ngan":
            K.add(Ft, (0, tl * 0.35, -tl * 0.25), (tt, tl, tt), mau, R=rot_x(math.radians(-40)), shape="rbox", rad=tt * 0.45, mat=mat)
        elif kind == "xoan":
            for i in range(5):
                a = i * 1.4
                K.add(Ft, (0.12 * math.cos(a), 0.12 * math.sin(a) + 0.05, -0.1 - i * 0.07), (tt * 1.4,) * 3, mau, shape="ball", mat=mat)
        elif kind == "bong_tron":
            K.add(Ft, (0, 0.05, -tl * 0.25), (tl, tl, tl), S["mau2"] if S["key"] == "tho" else mau, shape="ball",
                  mat="Cotton" if S["key"] in ("tho", "cuu") else mat)
        elif kind == "chuot":
            _chain(K, Ft, _curve(tl, 8, 5, -25, wave=1.0), tt, S["mau2"], mat)
        elif kind == "bong":                              # cáo: đuôi xù, chóp trắng
            Rt = rot_x(math.radians(-60))
            K.add(Ft, (0, -0.15, -tl * 0.4), (tt, tt * 0.9, tl * 0.8), mau, R=Rt, shape="rbox", rad=tt * 0.45, mat=mat)
            K.add(Ft, (0, -0.5, -tl * 0.78), (tt * 0.85, tt * 0.8, tl * 0.32), (250, 246, 240), R=Rt, shape="rbox", rad=tt * 0.4, mat=mat)
        elif kind == "soc":                               # sóc: đuôi to dựng cong sau lưng
            for i in range(5):
                a = math.radians(-20 + 28 * i)
                pt = np.array([0, 0.2 + tl * 0.22 * i, -0.35 - tl * 0.25 * math.cos(a)])
                K.add(Ft, pt, (tt, tt * 0.95, tt), mau if i % 2 == 0 else _mix(mau, 1.08), shape="ball", mat=mat)
        elif kind == "ngua":
            K.add(Ft, (0, -tl * 0.35, -0.35), (tt * 0.8, tl, tt * 0.8), S["bom"], R=rot_x(math.radians(18)), shape="rbox", rad=0.18, mat="Hair")
        elif kind == "bo":
            K.add(Ft, (0, -tl * 0.45, -0.1), (tt, tl, tt), mau, shape="cylinder", R=rot_x(math.radians(8)))
            K.add(Ft, (0, -tl * 0.95, -0.17), (tt * 2.6, 0.4, tt * 2.6), S["dom"], shape="ball", mat="Hair")
    return K


def _bird(S, p, mau, mau2):
    K = _K(); W, Hh, L = S["body"]; lt, ll = S["leg"]; hw, hh, hl = S["head"]; mat = S.get("mat", "Fabric")
    sit, lie = p["sit"], p["lie"]
    low = max(sit, lie)
    by = ll + Hh / 2 - 0.05 - low * (ll - 0.05)
    Rb = rot_z(math.radians(p["body_roll"])) @ rot_x(math.radians(p["pitch"]))
    Ob = np.array([0, by + p["lift"], 0])
    FB = (Rb, Ob)
    K.add(FB, (0, 0, 0), (W, Hh, L), mau, shape="rbox", rad=min(W, Hh) * 0.42, mat=mat)
    K.add(FB, (0, -Hh * 0.12, L * 0.28), (W * 0.8, Hh * 0.6, L * 0.4), _mix(mau if S["key"] != "chim" else mau2, 1.02), shape="rbox",
          rad=0.2, mat=mat)
    # cánh
    for sx in (-1, 1):
        fl = p["wing"] * (0.6 + 0.4 * math.sin(p["wing"] * 0 + 1))
        Fw = _sub(FB, (sx * W / 2, Hh * 0.22, 0.05), rot_z(math.radians(sx * (8 + 70 * fl))))
        K.add(Fw, (sx * 0.02, -Hh * 0.28, -0.05), (0.14, Hh * 0.62, L * 0.72), _mix(mau, 0.94), shape="rbox", rad=0.06, mat=mat)
    # đuôi
    kind, tc = S["duoi"]
    Ft = _sub(FB, (0, Hh * 0.2, -L / 2), rot_y(math.radians(p["ty"] * 0.5)) @ rot_x(math.radians(-p["tp"] * 0.5)))
    if kind == "ga":
        for i, a in enumerate((-20, 5, 30)):
            K.add(Ft, (0, 0.3, -0.12), (0.16, 0.85, 0.35), tc if i != 1 else _mix(tc, 0.9), R=rot_x(math.radians(-25 + a)), shape="rbox",
                  rad=0.06, mat=mat)
    elif kind == "vit":
        K.add(Ft, (0, 0.12, -0.12), (W * 0.5, 0.25, 0.4), tc, R=rot_x(math.radians(-35)), shape="spike", rad=0.05, mat=mat)
    else:
        K.add(Ft, (0, 0.0, -0.25), (0.34, 0.08, 0.6), tc, R=rot_x(math.radians(-15)), shape="rbox", rad=0.03, mat=mat)
    # chân
    for key, sx in (("lf", -1), ("rf", 1)):
        if low > 0.5: break
        hip = Ob + Rb @ np.array([sx * W * 0.22, -Hh / 2 + 0.1, 0.0])
        Rl = rot_x(-math.radians(p[key]))
        FL = (Rl, hip)
        K.add(FL, (0, -ll / 2, 0), (lt, ll + 0.1, lt), S["chan"], shape="cylinder")
        for a in (-30, 0, 30):
            K.add(FL, (0, -ll, 0.14), (lt * 0.9, lt * 0.9, 0.38), S["chan"], R=rot_y(math.radians(a)), shape="rbox", rad=0.03)
    # cổ + đầu
    cd = S.get("co_dai", 0.15)
    FH0 = _sub(FB, (0, Hh * 0.38 + cd + hh * 0.3, L * 0.38))
    Rh = rot_y(math.radians(p["hy"])) @ rot_x(math.radians(p["hp"] + (25 if lie else 0))) @ rot_z(math.radians(p["hr"]))
    if lie: FH0 = (FH0[0], FH0[1] + np.array([0, -0.25, -0.15]))
    FH = (FH0[0] @ Rh, FH0[1]); K.head = FH[1].copy()
    if cd > 0.2: K.add(FB, (0, Hh * 0.38 + cd * 0.5, L * 0.38), (hw * 0.6, cd + 0.3, hw * 0.6), mau, shape="rbox", rad=0.15, mat=mat)
    K.add(FH, (0, 0, 0), (hw, hh, hl), mau, shape="rbox", rad=min(hw, hh) * 0.4, mat=mat)
    kind, mc = S["mo"]; mo = p["mouth"]
    zf = hl / 2
    if kind == "det":            # mỏ vịt dẹt
        K.add(FH, (0, -hh * 0.12, zf + 0.18), (hw * 0.62, 0.13, 0.48), mc, shape="rbox", rad=0.06)
        Fj = _sub(FH, (0, -hh * 0.2, zf), rot_x(math.radians(25 * mo)))
        K.add(Fj, (0, -0.04, 0.2), (hw * 0.56, 0.08, 0.44), _mix(mc, 0.9), shape="rbox", rad=0.04)
    else:
        bw = hw * 0.32
        K.add(FH, (0, -hh * 0.05, zf + 0.1), (bw, bw * 0.55, 0.3), mc, shape="spike", R=rot_x(math.pi / 2), rad=0.02)
        Fj = _sub(FH, (0, -hh * 0.14, zf), rot_x(math.radians(30 * mo)))
        K.add(Fj, (0, 0, 0.08), (bw * 0.8, 0.08, 0.2), _mix(mc, 0.9), shape="rbox", rad=0.02)
    if S.get("mao"):             # gà: mào + yếm đỏ
        for i in range(3):
            K.add(FH, (0, hh / 2 + 0.1, 0.18 - i * 0.18), (0.12, 0.3 - 0.04 * abs(i - 1), 0.2), mau2, shape="rbox", rad=0.06)
        K.add(FH, (0, -hh * 0.42, zf - 0.02), (0.14, 0.3, 0.12), mau2, shape="rbox", rad=0.06)
    e, ex, ey = S["eye"]
    for sx in (-1, 1):           # mắt chim ở hai bên đầu
        Fe = _sub(FH, (sx * (hw / 2 - 0.03), ey, zf * 0.5), rot_y(math.radians(sx * 50)))
        _mat(K, (Fe[0], Fe[1]), 0.0, 0, 0, e, p["blink"]) if False else None
        if p["blink"] >= 0.75:
            K.add(Fe, (0, 0, 0.01), (e * 1.1, e * 0.18, 0.05), (24, 22, 26)); continue
        K.add(Fe, (0, 0, -e * 0.15), (e, e * 1.1, e * 0.6), (22, 20, 24), shape="ball")
        K.add(Fe, (e * 0.15, e * 0.22, e * 0.1), (e * 0.36, e * 0.36, e * 0.2), (250, 250, 250), shape="ball", mat="Neon", emissive=0.25)
    return K


def con_vat(loai, base, t=0.0, yaw=0.0, dong="tho", toc=1.0, co=1.0, mau=None, mau2=None, look_at=None, them=None, anchors=None,
            nang=0.5, va_cham=True):
    """Trả danh sách Part của con vật `loai` đang làm động tác `dong` ở giây t. base = (x, y, z) mặt đất dưới thân.
    them: dict ghi đè tư thế (vd. dict(hy=30, mouth=1, blink=1)). anchors: dict rỗng -> nhận anchors["head"] (tâm đầu, tọa độ thế giới).
    nang: độ nặng khi chạm người (0.5: con vật bị đẩy ra trước). va_cham=False: cho phép chạm (mèo ngồi trong lòng, chim đậu vai)."""
    S = dict(SPEC[loai]); S["key"] = loai
    mau = mau or S["mau"]; mau2 = mau2 if mau2 is not None else S.get("mau2")
    p = tu_the_tron(loai, dong, t, toc)
    if isinstance(dong, tuple): dong = dong[1] if t > dong[2] else dong[0]
    if them: p.update(them)
    a = math.radians(yaw)
    x, y, z = base; x += math.sin(a) * p["tien"] * co; z += math.cos(a) * p["tien"] * co
    if look_at is not None or dong == "nhin":
        tgt = np.asarray(look_at if look_at is not None else (x + math.sin(a) * 10, y + 3, z + math.cos(a) * 10), float)
        K0 = _bird(S, p, mau, mau2) if S.get("chim") else _quadruped(S, p, mau, mau2)     # lượt nháp: lấy chỗ đầu thật
        hd = np.array([x, y, z]) + rot_y(a) @ (K0.head * co)
        d = rot_y(a).T @ (tgt - hd)
        yw = math.degrees(math.atan2(d[0], d[2])); pt = math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
        p["hy"] += float(np.clip(yw, -70, 70)); p["hp"] += float(np.clip(-pt, -30, 30))
    if p["shiver"]: x += 0.03 * p["shiver"] * co
    Kb = _bird(S, p, mau, mau2) if S.get("chim") else _quadruped(S, p, mau, mau2); parts = Kb.out
    # co giãn + đặt vào thế giới
    q = p["squash"]; sq = np.array([1 / math.sqrt(q), q, 1 / math.sqrt(q)]) * co
    Ry = rot_y(a); B = np.array([x, y, z])
    for P in parts:
        if abs(q - 1) > 1e-6: P.s = P.s * np.linalg.norm(sq[:, None] / co * P.R, axis=0) * co
        else: P.s = P.s * co
        P.rad = P.rad * co
        P.c = B + Ry @ (P.c * sq); P.R = Ry @ P.R
    dau_w = B + Ry @ (Kb.head * sq)
    if anchors is not None: anchors["head"] = dau_w
    tag = dict(loai="vat", hong=B.copy(), dau_diem=dau_w, nang=float(nang), yaw=float(yaw), anchors=anchors, k=co, tat=not va_cham,   # chống xuyên (va_cham.py)
               ten=loai, dong=dong, dong_t=t, toc=toc, bay=dong in ("nhay",) or bool(S.get("chim") and dong in ("bay",)),
               sig=(loai, tuple(int(v) for v in (mau if not isinstance(mau, str) else (0, 0, 0))), round(float(co), 2)))
    for P in parts: P.nv = tag
    return parts
