"""nhanvat.py - nhân vật phụ chi tiết kiểu Roblox: áo có cổ, nút, nếp tay áo, yếm, tạp dề, váy, áo blouse, khăn quàng đỏ,
tóc xoăn/bob/buộc/đuôi ngựa, mũ len, nón lá, mũ rộng vành, kính, tai nghe... Không đụng tới minh() (trang phục cố định).

    from nhanvat import npc, CAST
    P += npc((2, 0.2, -17), yaw=-20, look="co_giao", expr="smile")              # dùng nhân vật có sẵn
    P += npc(base, look=dict(CAST["hoc_sinh_nam"], shirt=(200, 60, 60)))         # sửa một chi tiết
    P += npc(base, look="ba_ngoai", armR=60, legswing=20, head_yaw=15)            # mọi tham số diễn của character()

look (dict) gồm: skin, shirt, ao (kiểu áo), sleeve (màu tay áo), sleeves ("long"/"short"), pants, quan ("long"/"shorts"/"vay"),
vay (màu váy), shoes, hair, toc (kiểu tóc), mu (mũ), phu_kien (list), mat (kiểu mặt, vd "d+kinh"), scale, chu (chữ in trên áo),
mau2/mau3 (màu phụ của áo: kẻ sọc, áo trong, cà vạt...).
Kiểu áo (ao): tron, so_mi, ke_ngang, cham_bi, bong_chay, cardigan, vest, blouse_lab, yem, tap_de, dong_phuc, vo_phuc, ao_bep,
              ao_phan_quang, hoodie_tron.
Kiểu tóc (toc): ngan, re_ngoi, xoan, xu, bob, buoc_hai_ben, duoi_ngua, bui, bui_roi, dai, dinh, troc + kiểu gốc (short/messy/long/spiky/bun).
Mũ (mu): mu_len, mu_noi, non_la, mu_rong_vanh, mu_bao_ho, mu_dau_bep, cap, tophat.
Tuổi: look["tuoi"] hoặc npc(..., tuoi="tre_em"): em_be | tre_nho | tre_em | thieu_nien | nguoi_lon | nguoi_lon_to (rbx3d.TUOI).
Tóc, mũ, phụ kiện được gắn vào khung đầu/thân của character() nên luôn đi theo đầu khi cúi, ngã, nhảy, quay đầu.
Phụ kiện: tai_nghe, kinh_tren_dau, kinh_bao_ho, khan_quang_do, day_deo_the, vong_ngoc, deo_cheo, ca_vat, no, ong_nghe, dai_vo, mat_na, but."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rbx3d import Part, character, rot_x, rot_y, rot_z, rad, BC, _look, TUOI

_DC = {}
FD = "/usr/share/fonts/opentype/inter/"


def _rgb(c): return tuple(BC[c]) if isinstance(c, str) else tuple(int(v) for v in c)
def _sh(c, k): c = _rgb(c); return tuple(int(np.clip(v * k, 0, 255)) for v in c)
def _A(c, a=255): return _rgb(c) + (a,)
def _font(n, s): return ImageFont.truetype(FD + n + ".otf", s)


# ====================================================================== ảnh dán lên áo (decal)
def torso_decal(ao, shirt, mau2=None, mau3=None, chu=None, phu_kien=(), pants=None, W=400, H=400):
    """Mặt trước thân áo (2 x 2 stud). Viền ảnh luôn trong suốt (để cạnh hông không bị kéo dài)."""
    key = ("T", ao, _rgb(shirt), mau2 and _rgb(mau2), mau3 and _rgb(mau3), chu, tuple(phu_kien), pants and _rgb(pants))
    if key in _DC: return _DC[key]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dk = _A(_sh(shirt, 0.72)); lt = _A(_sh(shirt, 1.18)); m = 10           # m: lề trong suốt
    def fold(x0, y0, x1, y1, w=3): d.line((x0, y0, x1, y1), fill=_A(_sh(shirt, 0.82), 150), width=w)
    def buttons(x, ys, col=(235, 235, 230)):
        for y in ys: d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=_A(col), outline=_A(_sh(col, 0.6)), width=2)
    # nếp nhăn nhẹ kiểu áo Roblox
    if ao not in ("yem", "tap_de", "ao_phan_quang"):
        fold(120, 230, 150, 330); fold(285, 235, 255, 340); fold(170, 360, 200, 380, 2)
    if ao == "tron":
        d.arc((130, -60, 270, 60), 0, 180, fill=dk, width=8)
    elif ao in ("so_mi", "dong_phuc", "vo_phuc"):
        col = _A(mau2 or _sh(shirt, 1.12))
        d.polygon([(200, 70), (120, m), (200, m)], fill=col, outline=dk); d.polygon([(200, 70), (280, m), (200, m)], fill=col, outline=dk)
        d.line((200, 70, 200, H - m), fill=dk, width=4)
        if ao != "vo_phuc": buttons(214, (110, 170, 230, 290, 350))
        if ao == "dong_phuc":   # túi ngực + phù hiệu
            d.rectangle((250, 120, 320, 190), outline=dk, width=4)
    elif ao == "ke_ngang":
        c2 = _A(mau2 or (60, 160, 70))
        for y in range(70, H - m, 80): d.rectangle((m, y, W - m, y + 26), fill=c2)
        d.arc((130, -60, 270, 60), 0, 180, fill=dk, width=8)
    elif ao == "cham_bi":
        rng = np.random.default_rng(3); cs = [mau2 or (240, 90, 140), mau3 or (60, 200, 200)]
        for i in range(16):
            x, y, r = rng.uniform(40, 360), rng.uniform(60, 370), rng.uniform(14, 24)
            d.ellipse((x - r, y - r, x + r, y + r), fill=_A(cs[i % 2]))
        d.line((200, 40, 200, H - m), fill=dk, width=4); d.polygon([(200, 70), (150, m), (250, m)], fill=dk)
    elif ao == "bong_chay":   # áo khoác bóng chày (varsity)
        c2 = _A(mau2 or (20, 30, 80))
        d.rectangle((m, m, W - m, 40), fill=c2); d.rectangle((m, H - 50, W - m, H - m), fill=c2)
        d.rectangle((185, m, 215, H - m), fill=c2)
        for y in (90, 160, 230, 300): d.ellipse((193, y, 207, y + 14), fill=(240, 240, 240, 255))
        if chu:
            d.rectangle((250, 100, 330, 190), fill=(245, 245, 245, 255), outline=c2, width=6)
            d.text((290, 145), chu, font=_font("InterDisplay-Black", 64), fill=_A(shirt), anchor="mm")
        chu = None
    elif ao in ("cardigan", "vest", "blouse_lab", "ao_bep"):
        inner = _A(mau2 or ((240, 238, 228) if ao != "blouse_lab" else (110, 60, 170)))
        if ao == "ao_bep":
            d.rectangle((m, m, W - m, H - m), fill=_A(shirt))
            for x in (160, 240):
                for y in (110, 190, 270): d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=_A((220, 220, 215)), outline=dk, width=2)
            d.polygon([(130, m), (200, 60), (270, m)], fill=dk)
        else:
            d.polygon([(150, m), (250, m), (230, H - m), (170, H - m)], fill=inner)
            if ao in ("vest", "blouse_lab"):    # ve áo
                d.polygon([(150, m), (200, 140), (135, 200)], fill=lt, outline=dk); d.polygon([(250, m), (200, 140), (265, 200)], fill=lt, outline=dk)
            if ao == "cardigan": buttons(150, (120, 200, 280, 350), _sh(shirt, 1.25))
            if mau3 and ao in ("vest", "blouse_lab"):   # cà vạt
                d.polygon([(190, 40), (210, 40), (218, 240), (200, 270), (182, 240)], fill=_A(mau3))
            if ao == "blouse_lab":
                d.rectangle((265, 230, 335, 300), outline=dk, width=4)
                for i, c in enumerate(((40, 90, 200), (210, 50, 50))): d.rectangle((280 + i * 16, 215, 288 + i * 16, 250), fill=_A(c))
    elif ao == "yem":         # quần yếm: áo bên trong + yếm màu quần
        pc = _A(pants or (110, 70, 40)); d.arc((130, -60, 270, 60), 0, 180, fill=dk, width=8)
        d.rectangle((95, 150, 305, H - m), fill=pc); d.rectangle((95, m, 125, 160), fill=pc); d.rectangle((275, m, 305, 160), fill=pc)
        for x in (110, 290): d.rectangle((x - 16, 140, x + 16, 168), fill=(225, 185, 60, 255), outline=(120, 90, 20, 255), width=3)
        d.rectangle((160, 200, 240, 215), fill=_A(_sh(pc[:3], 0.7)))
    elif ao == "tap_de":
        d.arc((130, -60, 270, 60), 0, 180, fill=dk, width=8)
        c2 = _A(mau2 or (245, 245, 240)); d.rectangle((105, 130, 295, H - m), fill=c2, outline=_A(_sh(c2[:3], 0.8)), width=4)
        d.line((120, 130, 160, m), fill=c2, width=10); d.line((280, 130, 240, m), fill=c2, width=10)
        d.rectangle((160, 260, 240, 320), outline=_A(_sh(c2[:3], 0.75)), width=4)
    elif ao == "ao_phan_quang":
        c2 = _A(mau2 or (250, 120, 30)); d.rectangle((m, m, W - m, H - m), fill=c2)
        d.rectangle((m, 170, W - m, 200), fill=(220, 220, 220, 255)); d.rectangle((m, 290, W - m, 320), fill=(220, 220, 220, 255))
        d.rectangle((130, m, 270, H - m), fill=_A(shirt)); d.line((200, m, 200, H - m), fill=dk, width=4)
    elif ao == "hoodie_tron":
        d.rounded_rectangle((110, 240, 290, 340), 20, outline=dk, width=5)
    if chu:
        d.text((200, 200), chu, font=_font("InterDisplay-Black", 74), fill=(245, 245, 245, 255), anchor="mm", stroke_width=3, stroke_fill=dk)
    # phụ kiện vẽ phẳng
    for pk in phu_kien:
        if pk == "khan_quang_do":
            r = (215, 30, 35, 255); d.polygon([(110, m), (290, m), (240, 70), (160, 70)], fill=r)
            d.polygon([(185, 60), (215, 60), (230, 200), (200, 175), (170, 200)], fill=r); d.ellipse((186, 52, 214, 80), fill=_A((180, 20, 25)))
        elif pk == "day_deo_the":
            d.line((150, m, 185, 170), fill=(210, 40, 40, 255), width=7); d.line((250, m, 215, 170), fill=(210, 40, 40, 255), width=7)
            d.rectangle((165, 165, 235, 250), fill=(250, 250, 250, 255), outline=(120, 120, 120, 255), width=3)
            d.rectangle((175, 180, 225, 195), fill=(60, 170, 160, 255))
        elif pk == "vong_ngoc":
            for i in range(13):
                a = math.pi * (0.1 + 0.8 * i / 12); x = 200 - 85 * math.cos(a); y = 15 + 75 * math.sin(a)
                d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(250, 248, 240, 255), outline=(170, 165, 150, 255), width=2)
        elif pk == "deo_cheo":
            d.polygon([(70, m), (130, m), (350, H - m), (290, H - m)], fill=(245, 240, 225, 255))
            d.polygon([(92, m), (108, m), (328, H - m), (312, H - m)], fill=(215, 170, 40, 255))
        elif pk == "ca_vat":
            d.polygon([(190, 40), (210, 40), (218, 240), (200, 270), (182, 240)], fill=_A(mau3 or (180, 30, 40)))
        elif pk == "no":
            c = _A(mau3 or (180, 30, 40)); d.polygon([(200, 50), (160, 30), (160, 75)], fill=c); d.polygon([(200, 50), (240, 30), (240, 75)], fill=c)
            d.ellipse((190, 40, 210, 62), fill=c)
        elif pk == "ong_nghe":
            k = (40, 40, 45, 255); d.arc((120, -40, 280, 200), 20, 160, fill=k, width=9); d.line((200, 195, 200, 250), fill=k, width=8)
            d.ellipse((185, 245, 215, 275), fill=(180, 180, 185, 255), outline=k, width=4)
        elif pk == "dai_vo":
            c = _A(mau3 or (40, 40, 40)); d.rectangle((m, 330, W - m, 365), fill=c)
            d.polygon([(185, 345), (150, 395), (175, 395), (200, 360)], fill=c); d.polygon([(215, 345), (250, 395), (225, 395), (200, 360)], fill=c)
            d.ellipse((182, 330, 218, 368), fill=_A(_sh(c[:3], 0.8)))
        elif pk == "but":
            for i, c in enumerate(((40, 90, 200), (30, 30, 30))): d.rectangle((272 + i * 14, 112, 280 + i * 14, 150), fill=_A(c))
    a = np.array(im); a[:m, :, 3] = 0; a[-m:, :, 3] = 0; a[:, :m, 3] = 0; a[:, -m:, 3] = 0
    _DC[key] = a; return a


def arm_decal(shirt, ao=None, mau2=None, short=False):
    """Mặt trước tay áo: nếp gấp hình ">" kiểu áo Roblox + bo tay; áo kẻ thì có sọc."""
    key = ("A", _rgb(shirt), ao, mau2 and _rgb(mau2), short)
    if key in _DC: return _DC[key]
    W, H = (200, 160) if short else (200, 316)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); dk = _A(_sh(shirt, 0.78), 170)
    if ao == "ke_ngang":
        for y in range(30, H - 20, 80): d.rectangle((6, y, W - 6, y + 26), fill=_A(mau2 or (60, 160, 70)))
    cy = H * 0.42
    d.line((70, cy - 42, 120, cy), fill=dk, width=5); d.line((120, cy, 70, cy + 42), fill=dk, width=5)
    if not short: d.line((6, H - 26, W - 6, H - 26), fill=_A(_sh(shirt, 0.8), 200), width=4)
    a = np.array(im); a[:6, :, 3] = 0; a[-6:, :, 3] = 0; a[:, :6, 3] = 0; a[:, -6:, 3] = 0
    _DC[key] = a; return a


# ====================================================================== tóc, mũ, phụ kiện 3D
def _frame(base, yaw, k, head_yaw=0.0, head_tilt=0.0):
    Ry = rot_y(rad(yaw)); B = np.array(base, float); Rh = Ry @ rot_y(rad(head_yaw)) @ rot_x(rad(head_tilt))
    hc = B + Ry @ (np.array([0, 4.66, 0]) * k)
    H = lambda l: hc + Rh @ (np.array(l, float) * k)
    T = lambda l: B + Ry @ (np.array(l, float) * k)
    S = lambda v: np.array(v, float) * k
    return Ry, Rh, H, T, S


def hair(base, yaw, k, toc, col, head_yaw=0.0, head_tilt=0.0, seed=3):
    Ry, Rh, H, T, S = _frame(base, yaw, k, head_yaw, head_tilt); out = []; rng = np.random.default_rng(seed)
    cap = lambda y=0.5, h=0.52, w=1.42: Part(H([0, y, -0.09]), S([w, h, w]), col, Rh, shape="head", mat="Hair")
    back = lambda h=0.85, y=0.12, z=-0.44, w=1.38: Part(H([0, y, z]), S([w, h, 0.56]), col, Rh, shape="rbox", rad=0.24 * k, mat="Hair")
    if toc in ("ngan", "re_ngoi", "dinh", "bob", "buoc_hai_ben", "duoi_ngua", "bui", "bui_roi", "dai"):
        out += [cap(), back()]
    if toc == "dinh":       # đầu đinh: sát, mỏng
        out = [cap(0.47, 0.4, 1.36), back(0.6, 0.18, -0.42, 1.34)]
    if toc == "re_ngoi":    # rẽ ngôi, mái hất sang một bên
        out.append(Part(H([-0.18, 0.66, 0.42]), S([1.05, 0.34, 0.42]), col, Rh @ rot_z(rad(-12)), shape="rbox", rad=0.15 * k, mat="Hair"))
    if toc in ("bob", "dai"):
        L = 1.05 if toc == "bob" else 1.9
        for s in (-1, 1):
            out.append(Part(H([0.64 * s, 0.32 - L / 2 + 0.25, -0.05]), S([0.3, L, 1.18]), col, Rh, shape="rbox", rad=0.14 * k, mat="Hair"))
        out.append(Part(H([0, 0.32 - L / 2 + 0.25, -0.48]), S([1.5, L, 0.5]), col, Rh, shape="rbox", rad=0.2 * k, mat="Hair"))
        if toc == "bob": out.append(Part(H([0, 0.55, 0.5]), S([1.25, 0.34, 0.3]), col, Rh, shape="rbox", rad=0.12 * k, mat="Hair"))
    if toc == "buoc_hai_ben":
        for s in (-1, 1):
            out.append(Part(H([0.78 * s, 0.05, -0.15]), S([0.42, 0.42, 0.42]), col, Rh, shape="ball", mat="Hair"))
            out.append(Part(H([0.92 * s, -0.4, -0.18]), S([0.5, 0.85, 0.5]), col, Rh @ rot_z(rad(-15 * s)), shape="rbox", rad=0.22 * k, mat="Hair"))
    if toc == "duoi_ngua":
        out.append(Part(H([0, 0.2, -0.72]), S([0.38, 0.38, 0.38]), col, Rh, shape="ball", mat="Hair"))
        out.append(Part(H([0, -0.55, -0.82]), S([0.46, 1.35, 0.42]), col, Rh @ rot_x(rad(12)), shape="rbox", rad=0.2 * k, mat="Hair"))
    if toc in ("bui", "bui_roi"):
        out.append(Part(H([0, 0.88, -0.32]), S([0.72, 0.62, 0.72]), col, Rh, shape="ball", mat="Hair"))
        if toc == "bui_roi":
            for i in range(6):     # vài lọn tóc rủ xuống
                a = 2 * math.pi * i / 6 + 0.3; dvec = np.array([math.cos(a), -0.3 + rng.uniform(0, 0.3), math.sin(a) - 0.2])
                out.append(Part(H(np.array([0, 0.82, -0.32]) + dvec * 0.28), S([0.2, 0.42, 0.16]), col, Rh @ _look(dvec), shape="spike", rad=0.03 * k, mat="Hair"))
            for s in (-1, 1):
                out.append(Part(H([0.66 * s, 0.05, 0.25]), S([0.12, 0.6, 0.12]), col, Rh @ rot_z(rad(8 * s)), shape="spike", rad=0.02 * k, mat="Hair"))
    if toc in ("xoan", "xu"):   # tóc xoăn: nhiều cụm tròn
        n = 34 if toc == "xu" else 26; R0 = 0.86 if toc == "xu" else 0.74
        out.append(cap(0.5, 0.56, 1.44))
        for i in range(n):
            ph = 2 * math.pi * rng.uniform(); el = rng.uniform(-0.15, 1.3)
            if math.cos(ph) > 0.55 and el < 0.55: continue
            o = np.array([math.sin(ph) * math.cos(el), math.sin(el), math.cos(ph) * math.cos(el)])
            out.append(Part(H(np.array([0, 0.28, -0.12]) + o * np.array([R0, R0 * 0.75, R0])), S([rng.uniform(0.36, 0.5)] * 3), col, Rh, shape="ball", mat="Hair"))
    if toc == "troc":
        pass
    return out


def hat(base, yaw, k, mu, col=None, head_yaw=0.0, head_tilt=0.0):
    Ry, Rh, H, T, S = _frame(base, yaw, k, head_yaw, head_tilt); out = []
    if mu == "mu_len":
        c = col or (60, 160, 70)
        out += [Part(H([0, 0.55, -0.05]), S([1.48, 0.7, 1.48]), c, Rh, shape="head", mat="Knit"),
                Part(H([0, 0.38, -0.05]), S([1.52, 0.26, 1.52]), _sh(c, 0.85), Rh, shape="cylinder", mat="Knit"),
                Part(H([0, 1.02, -0.05]), S([0.42, 0.42, 0.42]), (240, 240, 240), Rh, shape="ball", mat="Knit")]
    elif mu == "mu_noi":       # mũ nồi lưỡi trai (ông già)
        c = col or (50, 90, 60)
        out += [Part(H([0, 0.62, -0.02]), S([1.56, 0.42, 1.6]), c, Rh, shape="head", mat="Cotton"),
                Part(H([0, 0.56, 0.68]), S([1.2, 0.08, 0.45]), _sh(c, 0.8), Rh @ rot_x(rad(-14)), shape="rbox", rad=0.04 * k, mat="Cotton")]
    elif mu == "non_la":
        c = col or (222, 192, 128)
        for i in range(7):        # nón lá: chồng đĩa nhỏ dần thành hình nón
            r = 3.0 * (1 - i / 7) + 0.12; out.append(Part(H([0, 0.62 + i * 0.15, 0]), S([r, 0.16, r]), _sh(c, 1 - 0.03 * (i % 2)), Rh,
                                                         shape="cylinder", mat="Fabric"))
        out.append(Part(H([0, 0.55, 0]), S([1.42, 0.08, 1.42]), _sh(c, 0.8), Rh, shape="cylinder", mat="Fabric"))
    elif mu == "mu_rong_vanh":
        c = col or (130, 90, 200)
        out += [Part(H([0, 0.74, 0]), S([2.1, 0.08, 2.1]), c, Rh, shape="cylinder", mat="Fabric"),
                Part(H([0, 1.05, 0]), S([1.4, 0.6, 1.4]), c, Rh, shape="cylinder", mat="Fabric"),
                Part(H([0, 0.84, 0]), S([1.43, 0.14, 1.43]), _sh(c, 0.7), Rh, shape="cylinder", mat="Fabric")]
        for x, cc in ((-0.42, (240, 100, 150)), (-0.12, (240, 160, 190))):
            out.append(Part(H([x, 0.95, 0.66]), S([0.32] * 3), cc, Rh, shape="ball", mat="Knit"))
    elif mu == "mu_bao_ho":
        c = col or (250, 200, 40)
        out += [Part(H([0, 0.6, 0]), S([1.56, 0.7, 1.62]), c, Rh, shape="head", mat="Plastic"),
                Part(H([0, 0.52, 0.1]), S([1.7, 0.08, 1.8]), c, Rh, shape="cylinder", mat="Plastic")]
    elif mu == "mu_dau_bep":
        out += [Part(H([0, 0.62, 0]), S([1.45, 0.3, 1.45]), (245, 245, 245), Rh, shape="cylinder", mat="Fabric"),
                Part(H([0, 1.25, 0]), S([1.7, 1.0, 1.7]), (250, 250, 250), Rh, shape="ball", mat="Fabric")]
    return out


def acc3d(base, yaw, k, items, head_yaw=0.0, head_tilt=0.0, hair_col=(30, 30, 30), chi=None):
    """chi: None = tất cả, "dau" = chỉ đồ đeo trên đầu, "than" = chỉ đồ đeo trên thân."""
    Ry, Rh, H, T, S = _frame(base, yaw, k, head_yaw, head_tilt); out = []
    for it in items:
        if chi is not None and (it in ACC_DAU) != (chi == "dau"): continue
        if it == "tai_nghe":         # đeo quanh cổ
            out += [Part(T([0, 3.98, -0.15]), S([1.5, 0.22, 1.2]), (30, 30, 34), Ry, shape="rbox", rad=0.1 * k, mat="Plastic")]
            for s in (-1, 1):
                out.append(Part(T([0.68 * s, 4.05, 0.32]), S([0.5, 0.5, 0.25]), (30, 30, 34), Ry @ rot_y(rad(20 * s)), shape="cylinder" if False else "rbox", rad=0.12 * k, mat="Plastic"))
        elif it == "kinh_tren_dau":  # kính râm gác trên tóc
            out += [Part(H([0, 0.78, 0.42]), S([1.3, 0.22, 0.12]), (25, 25, 30), Rh @ rot_x(rad(-30)), shape="rbox", rad=0.05 * k, mat="Glass")]
        elif it == "kinh_bao_ho":    # kính bảo hộ trên trán
            out += [Part(H([0, 0.52, 0.0]), S([1.46, 0.16, 1.46]), (110, 60, 200), Rh, shape="cylinder", mat="Rubber")]
            for s in (-1, 1):
                out.append(Part(H([0.3 * s, 0.6, 0.62]), S([0.42, 0.42, 0.18]), (60, 90, 120), Rh @ rot_x(rad(80)), shape="cylinder", mat="Glass"))
        elif it == "mat_na":
            pass
        elif it == "tui_xach":
            out.append(Part(T([1.75, 1.9, 0.2]), S([0.3, 0.9, 1.0]), (150, 80, 60), Ry, shape="rbox", rad=0.1 * k, mat="Leather"))
    return out


ACC_DAU = {"kinh_tren_dau", "kinh_bao_ho", "mat_na"}
_HEAD0 = (0.0, -4.66, 0.0)          # base sao cho tâm đầu nằm ở gốc tọa độ -> Part trong khung đầu


def skirt(base, yaw, k, col, lab=False):
    Ry, Rh, H, T, S = _frame(base, yaw, k)
    if lab:   # vạt áo blouse dài
        return [Part(T([0, 1.55, 0]), S([2.16, 1.3, 1.14]), col, Ry, shape="rbox", rad=0.08 * k, mat="Cotton")]
    return [Part(T([0, 1.78, 0]), S([2.08, 0.5, 1.08]), col, Ry, shape="rbox", rad=0.1 * k, mat="Cotton"),
            Part(T([0, 1.32, 0]), S([2.3, 0.62, 1.26]), col, Ry, shape="rbox", rad=0.16 * k, mat="Cotton")]


def apron_lower(base, yaw, k, col=(245, 245, 240)):
    Ry, Rh, H, T, S = _frame(base, yaw, k)
    return [Part(T([0, 1.3, 0.53]), S([1.7, 1.55, 0.06]), col, Ry, shape="rbox", rad=0.03 * k, mat="Cotton")]


# ====================================================================== nhân vật có sẵn (nhân vật gốc của kênh)
CAST = {
    "hoc_sinh_nam": dict(skin=(234, 190, 150), shirt=(246, 246, 244), ao="dong_phuc", phu_kien=["khan_quang_do"], pants=(30, 40, 80),
                         shoes=(40, 40, 44), hair=(25, 22, 28), toc="re_ngoi", mat="d"),
    "hoc_sinh_nu": dict(skin=(238, 196, 160), shirt=(246, 246, 244), ao="dong_phuc", phu_kien=["khan_quang_do"], pants=(238, 196, 160),
                        quan="vay", vay=(30, 40, 80), shoes=(250, 250, 250), hair=(28, 22, 26), toc="buoc_hai_ben", mat="d+mi", scale=0.95),
    "ban_than": dict(skin=(200, 140, 100), shirt=(40, 110, 200), ao="ke_ngang", mau2=(245, 245, 245), pants=(205, 185, 135),
                     quan="shorts", shoes=(240, 80, 60), hair=(25, 22, 28), toc="ngan", mu="mu_len", mu_mau=(220, 50, 50),
                     acc=["tai_nghe"], mat="d"),
    "lop_truong": dict(skin=(240, 205, 175), shirt=(200, 40, 50), ao="bong_chay", mau2=(250, 250, 250), sleeve=(245, 245, 245),
                       chu="L", pants=(25, 30, 60), shoes=(250, 250, 250), hair=(150, 95, 50), toc="re_ngoi", acc=["kinh_tren_dau"], mat="d"),
    "co_giao": dict(skin=(232, 186, 150), shirt=(40, 160, 170), ao="cardigan", mau2=(248, 246, 240), phu_kien=["day_deo_the"],
                    pants=(110, 70, 45), shoes=(70, 45, 35), hair=(25, 20, 22), toc="bui_roi", mat="d+mi"),
    "thay_giao": dict(skin=(226, 180, 140), shirt=(235, 238, 245), ao="so_mi", phu_kien=["ca_vat"], mau3=(30, 60, 140),
                      pants=(60, 60, 66), shoes=(40, 30, 25), hair=(30, 28, 30), toc="re_ngoi", mat="d+kinh", scale=1.08),
    "bac_nong_dan": dict(skin=(200, 145, 105), shirt=(130, 180, 230), ao="yem", pants=(120, 75, 40), shoes=(60, 45, 35),
                         hair=(150, 150, 150), toc="ngan", mu="non_la", mat="d+ria", scale=1.1),
    "ba_ngoai": dict(skin=(236, 200, 170), shirt=(200, 50, 90), ao="tap_de", mau2=(245, 245, 240), pants=(40, 40, 60),
                     shoes=(60, 50, 45), hair=(236, 236, 236), toc="bui", mat="d+kinh", tap_de=True, scale=1.0),
    "ong_ngoai": dict(skin=(150, 95, 65), shirt=(120, 175, 225), ao="so_mi", phu_kien=[], pants=(60, 45, 35), shoes=(40, 30, 25),
                      hair=(30, 28, 30), toc="xoan", mu="mu_noi", mu_mau=(40, 40, 44), mat="d+ria_trang", tap_de=True,
                      tap_de_mau=(120, 75, 45), scale=1.1),
    "nha_khoa_hoc": dict(skin=(140, 90, 60), shirt=(246, 246, 246), ao="blouse_lab", mau2=(110, 60, 190), mau3=(110, 60, 190),
                         pants=(90, 90, 110), shoes=(110, 60, 190), hair=(25, 20, 22), toc="xoan", acc=["kinh_bao_ho"], mat="d", blouse=True),
    "bac_si": dict(skin=(190, 130, 95), shirt=(246, 246, 246), ao="blouse_lab", mau2=(60, 170, 170), phu_kien=["ong_nghe"],
                   pants=(60, 170, 170), shoes=(250, 250, 250), hair=(25, 20, 22), toc="duoi_ngua", mat="d+mi", blouse=True),
    "thi_truong": dict(skin=(236, 205, 180), shirt=(150, 110, 220), ao="vest", mau2=(150, 110, 220), phu_kien=["deo_cheo"],
                       pants=(150, 110, 220), quan="vay", vay=(160, 120, 230), shoes=(90, 60, 140), hair=(110, 65, 40), toc="bui",
                       mu="mu_rong_vanh", mat="d+mi", scale=1.08),
    "dj": dict(skin=(110, 70, 50), shirt=(240, 150, 50), ao="cham_bi", pants=(30, 35, 60), shoes=(240, 240, 240), hair=(25, 22, 26),
               toc="xu", acc=["tai_nghe"], mat="d"),
    "doanh_nhan": dict(skin=(240, 214, 190), shirt=(50, 60, 90), ao="vest", mau2=(245, 245, 245), pants=(50, 60, 90),
                       shoes=(30, 30, 34), hair=(240, 230, 200), toc="bob", mat="d", scale=1.05),
    "be_gai": dict(skin=(240, 200, 170), shirt=(240, 140, 190), ao="cardigan", mau2=(250, 250, 250), pants=(240, 200, 170), quan="vay",
                   vay=(60, 100, 200), shoes=(240, 120, 170), hair=(30, 22, 26), toc="buoc_hai_ben", mat="d+ma_hong", tuoi="tre_nho"),
    # trẻ con (tuoi= thu nhỏ người + đầu to hơn): dùng khi truyện có trẻ nhỏ
    "be_trai": dict(skin=(236, 194, 158), shirt=(70, 150, 230), ao="ke_ngang", mau2=(250, 220, 70), pants=(236, 194, 158),
                    quan="shorts", shoes=(240, 80, 60), hair=(30, 24, 22), toc="ngan", mat="d+ma_hong", tuoi="tre_nho"),
    "hs_tieu_hoc_nam": dict(skin=(234, 190, 150), shirt=(246, 246, 244), ao="dong_phuc", phu_kien=["khan_quang_do"], pants=(30, 40, 80),
                            quan="shorts", shoes=(40, 40, 44), hair=(25, 22, 28), toc="ngan", mat="d", tuoi="tre_em"),
    "hs_tieu_hoc_nu": dict(skin=(238, 196, 160), shirt=(246, 246, 244), ao="dong_phuc", phu_kien=["khan_quang_do"], pants=(238, 196, 160),
                           quan="vay", vay=(30, 40, 80), shoes=(250, 250, 250), hair=(28, 22, 26), toc="buoc_hai_ben", mat="d+mi", tuoi="tre_em"),
    "vo_si": dict(skin=(236, 190, 150), shirt=(240, 200, 60), ao="vo_phuc", phu_kien=["dai_vo"], mau3=(120, 120, 130), pants=(30, 50, 140),
                  shoes=(236, 190, 150), hair=(40, 30, 25), toc="dinh", mat="d"),
    "dau_bep": dict(skin=(236, 190, 150), shirt=(248, 248, 248), ao="ao_bep", pants=(40, 40, 44), shoes=(30, 30, 34), hair=(40, 30, 25),
                    toc="ngan", mu="mu_dau_bep", mat="d+ria", scale=1.1),
    "cong_nhan": dict(skin=(205, 150, 110), shirt=(70, 90, 130), ao="ao_phan_quang", mau2=(250, 120, 30), pants=(60, 70, 90),
                      shoes=(110, 75, 45), hair=(30, 28, 30), toc="ngan", mu="mu_bao_ho", mat="d", scale=1.1),
    "ten_trom": dict(skin=(220, 180, 150), shirt=(30, 30, 34), ao="hoodie_tron", outfit="hoodie", pants=(40, 40, 46), shoes=(30, 30, 34),
                     hair=(30, 28, 30), toc="ngan", mu="mu_len", mu_mau=(30, 30, 34), mat="d+kinh_den"),
}


def npc(base, yaw=0.0, look="hoc_sinh_nam", expr="smile", **pose):
    """Một nhân vật phụ chi tiết. look: tên trong CAST hoặc dict. pose: tham số diễn của character()
    (armL, armR, armL_side, armR_side, legswing, head_yaw, head_tilt, scale...)."""
    L = dict(CAST[look]) if isinstance(look, str) else dict(look)
    tuoi = pose.pop("tuoi", L.get("tuoi"))
    k = pose.pop("scale", L.get("scale", TUOI[tuoi][0] if tuoi else 1.0))
    shirt = L.get("shirt", (200, 60, 60)); ao = L.get("ao", "tron"); pants = L.get("pants", (40, 50, 80))
    quan = L.get("quan", "long"); outfit = L.get("outfit", "tee")
    sleeves = L.get("sleeves", "long")
    td = torso_decal(ao, shirt, L.get("mau2"), L.get("mau3"), L.get("chu"), L.get("phu_kien", ()), pants)
    ad = arm_decal(L.get("sleeve") or shirt, ao, L.get("mau2"), short=sleeves == "short")
    toc = L.get("toc", "ngan"); base_hair = toc if toc in ("short", "messy", "long", "spiky", "bun") else "bald"
    hat_core = L.get("mu") if L.get("mu") in ("cap", "tophat", "crown") else None
    hc = L.get("hair", (30, 28, 30))
    # Tóc, mũ, phụ kiện dựng trong khung của đầu/thân/hông rồi giao cho character() gắn vào -> cúi, ngã, nhảy, quay đầu,
    # nhìn theo (look_at), co giãn... tóc và mũ luôn đi theo đầu, không bao giờ bay ra.
    dau, than, goc = [], [], []
    if base_hair == "bald" and toc != "troc":
        hidden_top = L.get("mu") in ("mu_len", "mu_bao_ho", "mu_noi", "mu_dau_bep")
        hp = hair(_HEAD0, 0.0, 1.0, toc, hc)
        dau += hp[1:] if hidden_top and toc in ("ngan", "re_ngoi", "dinh") else hp
    if L.get("mu") and not hat_core: dau += hat(_HEAD0, 0.0, 1.0, L["mu"], L.get("mu_mau"))
    if L.get("acc"):
        dau += acc3d(_HEAD0, 0.0, 1.0, L["acc"], hair_col=hc, chi="dau")
        than += acc3d((0, 0, 0), 0.0, 1.0, L["acc"], hair_col=hc, chi="than")
    if quan == "vay": goc += skirt((0, 0, 0), 0.0, 1.0, L.get("vay", (60, 60, 140)))
    if L.get("blouse"): goc += skirt((0, 0, 0), 0.0, 1.0, shirt, lab=True)
    if L.get("tap_de"): goc += apron_lower((0, 0, 0), 0.0, 1.0, L.get("tap_de_mau", L.get("mau2") or (245, 245, 240)))
    for nm, lst in (("head_extra", dau), ("body_extra", than), ("root_extra", goc)):
        if nm in pose: lst += list(pose.pop(nm) or ())
    if tuoi and "head_k" not in pose: pose["head_k"] = TUOI[tuoi][1]
    pose.setdefault("nv_ten", look if isinstance(look, str) else L.get("ten", "npc"))
    return character(base, yaw=yaw, skin=L.get("skin", "Light orange"), shirt=shirt, pants=pants, shoes=L.get("shoes", "White"),
                     hair=hc, hair_style=base_hair, sleeves=sleeves, expr=expr, face_style=L.get("mat", "d"),
                     scale=k, hat=hat_core, outfit=outfit, sleeve_color=L.get("sleeve"), torso_decal=td, arm_decal=ad,
                     pants_len="shorts" if quan == "shorts" else "long", head_extra=dau, body_extra=than, root_extra=goc, **pose)
