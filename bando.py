"""bando.py - đạo cụ và bối cảnh dựng sẵn kiểu thị trấn Roblox (dùng với rbx3d.render).

Bối cảnh có sẵn (trả về list Part, dựng một lần ở mức module rồi dùng lại):
    PHO(dem=False)            phố chính: đường vạch vàng, vỉa hè bê tông, nhà ván ốp 2 tầng, cây mùa thu, đèn lồng, ô tô đỗ
    QUANG_TRUONG(dem=False)   quảng trường: ủy ban có tháp đồng hồ, băng rôn, đài phun nước, ghế
    TRUONG_HOC()              trường học gạch đỏ, cột cờ, xe buýt, sân bóng rổ
    CONG_VIEN()               công viên: hồ có lá súng, cầu gỗ, ghế, đồi xanh, cây thông
    LOP_HOC(), THU_VIEN(), PHONG_NGU(), TIEM_BANH()   trong nhà (dùng Lighting("indoor"), ground=None)
    BIEN()                    bãi biển: dừa, dù, khăn tắm, lâu đài cát, chòi cứu hộ, thuyền, đảo xa (ground="Sand", anh_sang("bien"))
    RUNG()                    rừng xanh có đường mòn, nấm đỏ, khúc gỗ (ground="LeafyGrass", anh_sang("rung"))
    PHO_DEM()                 phố đêm: biển neon, dây đèn, vũng nước sau mưa (ground="Grass", anh_sang("dem"))
Mỗi hàm nhận tham số để đổi chữ, màu. Vị trí nhân vật gợi ý ghi trong docstring từng hàm.
Đạo cụ lẻ: duong, vach_qua_duong, den_long, cay_thu, cay_thong, bui_cay, nha_ong, cua_hang, toa_nha, thap_dong_ho, oto, xe_buyt,
hop_thu, ghe_cong_vien, thung_rac, tru_cuu_hoa, hang_rao_trang, doi, ho_nuoc, cau_go, ro_bong_ro, bang_chu, phong, ke_sach,
ban_hoc, ghe, giuong, tu_do, bang_trang, tranh, tham, chau_cay, dong_ho_tuong, dai_phun_nuoc,
cay_dua, du_bien, khan_tam, lau_dai_cat, choi_cuu_ho, thuyen, da_bien, cay_rung, nam, khuc_go, duong_mon, bien_neon, day_den, vung_nuoc."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rbx3d import Part, rot_x, rot_y, rot_z, rad, BC, coin

FD = "/usr/share/fonts/opentype/inter/"; EMOF = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
_DC = {}
UP = rot_x(-math.pi / 2)            # xoay một tấm để mặt +z (mặt có decal) hướng lên trời
# Tỉ lệ nhà theo người: Minh cao ~5,4 stud (đầu trọc, không mũ). Nhà luôn to hơn người: một tầng 8,5 stud, cửa 7,4 stud.
TANG = 8.5
CUA_CAO = 7.4
THU = [(232, 120, 35), (214, 70, 40), (240, 182, 52), (200, 96, 38), (178, 52, 40), (126, 150, 60)]
XANH = [(76, 150, 66), (58, 128, 58), (96, 165, 72), (70, 140, 80)]


def _rgb(c): return tuple(BC[c]) if isinstance(c, str) else tuple(int(v) for v in c)
def _sh(c, k): c = _rgb(c); return tuple(int(np.clip(v * k, 0, 255)) for v in c)
def _Q(x, z, yaw=0.0, y=0.0):
    R = rot_y(rad(yaw)); c0 = np.array([x, y, z], float)
    return R, (lambda l: c0 + R @ np.array(l, float))


# ====================================================================== chữ, biển hiệu
def bang_chu(text, w=1000, h=220, bg=(22, 52, 120), fg=(255, 255, 255), emo=(), vien=(255, 255, 255), font="InterDisplay-Black", size=None):
    """Ảnh RGBA cho biển hiệu (dùng làm decal)."""
    key = (text, w, h, bg, fg, tuple(emo), vien, font, size)
    if key in _DC: return _DC[key]
    im = Image.new("RGBA", (w, h), _rgb(bg) + (255,) if bg else (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if vien: d.rectangle((0, 0, w - 1, h - 1), outline=_rgb(vien) + (255,), width=max(4, h // 18))
    lines = text.split("\n"); fs = size or int(h * 0.42 / max(1, len(lines)) * 1.6)
    while True:
        f = ImageFont.truetype(FD + font + ".otf", fs)
        ew = sum(int(fs * 1.1) for _ in emo)
        if max(f.getlength(l) for l in lines) + ew < w * 0.9 or fs < 12: break
        fs -= 2
    lh = fs * 1.15; y0 = h / 2 - lh * (len(lines) - 1) / 2
    for i, l in enumerate(lines):
        tw = f.getlength(l) + ew; x = w / 2 - tw / 2
        d.text((x, y0 + i * lh), l, font=f, fill=_rgb(fg) + (255,), anchor="lm")
        if i == 0 and emo:
            x += f.getlength(l) + fs * 0.15; ef = ImageFont.truetype(EMOF, 109)
            for e in emo:
                ei = Image.new("RGBA", (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(ei).text((10, 10), e, font=ef, embedded_color=True)
                ei = ei.crop(ei.getbbox()); ei = ei.resize((int(ei.width * fs / ei.height), fs))
                im.alpha_composite(ei, (int(x), int(y0 - fs / 2))); x += fs * 1.1
    a = np.array(im); _DC[key] = a
    import kiem_hinh; kiem_hinh.dang_ky_chu(a, text)          # nhớ chữ (kiểm cỡ chữ, vùng phụ đề) + chặn tên thương hiệu thật
    return a

def bien(x, y, z, yaw, w, h, text, bg=(22, 52, 120), fg=(255, 255, 255), emo=(), vien=(255, 255, 255), day=0.25):
    """Biển chữ (tấm dày `day`) đặt ở (x,y,z), mặt chữ hướng theo yaw (0 = hướng +z)."""
    R = rot_y(rad(yaw)); img = bang_chu(text, int(200 * w), int(200 * h), bg, fg, emo, vien)
    return [Part((x, y, z), (w, h, day), bg or (30, 30, 30), R, decal=img)]


# ====================================================================== đường phố
def _road_lines(width, length, px=12):
    key = ("road", width, length)
    if key in _DC: return _DC[key]
    W, H = int(width * px), int(length * px); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y = 0
    while y < H:                                    # vạch giữa vàng nét đứt
        d.rectangle((W / 2 - 0.18 * px, y, W / 2 + 0.18 * px, y + 4 * px), fill=(236, 186, 40, 255)); y += 8 * px
    for x in (0.6 * px, W - 0.6 * px):              # vạch trắng mép đường
        d.rectangle((x - 0.12 * px, 0, x + 0.12 * px, H), fill=(235, 235, 230, 255))
    a = np.array(im); _DC[key] = a; return a

def _joints(width, length, step=4.0, px=12):
    key = ("joint", width, length, step)
    if key in _DC: return _DC[key]
    W, H = int(width * px), int(length * px); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    y = 0.0
    while y < H: d.line((0, y, W, y), fill=(120, 120, 118, 200), width=2); y += step * px
    a = np.array(im); _DC[key] = a; return a

def duong(x, z, length=220, width=16, yaw=90, vach=True):
    """Đường nhựa (mặt y = 0,2) có vạch giữa vàng, vạch mép trắng, bó vỉa và vỉa hè bê tông (mặt y = 0,6, rộng 5).
    yaw=90: đường chạy theo trục x (như road() cũ, nhân vật đứng z≈-17 trên đường hoặc z≈-21 trên vỉa hè sau)."""
    R, Q = _Q(x, z, yaw)
    out = [Part(Q([0, 0.1, 0]), (width, length, 0.2), (64, 66, 72), R @ UP, mat="Asphalt", shadow=False,
                decal=_road_lines(width, length) if vach else None)]
    for s in (-1, 1):
        out.append(Part(Q([s * (width / 2 + 2.75), 0.3, 0]), (5.0, length, 0.6), (196, 194, 188), R @ UP, mat="Concrete", shadow=False,
                        decal=_joints(5.0, length)))
        out.append(Part(Q([s * (width / 2 + 0.2), 0.33, 0]), (0.45, 0.66, length), (214, 212, 206), R, mat="Concrete", shadow=False))
    return out

def vach_qua_duong(x, z, width=16, yaw=90, n=7):
    R, Q = _Q(x, z, yaw)
    return [Part(Q([-width / 2 + 1.2 + i * (width - 2.4) / (n - 1), 0.205, 0]), (1.1, 0.02, 4.0), (240, 240, 236), R, shadow=False)
            for i in range(n)]


# ====================================================================== cây, đèn, đồ ngoài trời
def cay_thu(x, z, s=1.0, mau=None, seed=None, y=0.0):
    """Cây tán tròn nhiều cụm (mặc định màu mùa thu; mau=XANH cho cây xanh)."""
    rng = np.random.default_rng(seed if seed is not None else int(abs(x * 7 + z * 13)) % 10007); pal = mau or THU
    out = [Part((x, y + 3.6 * s, z), (1.3 * s, 7.2 * s, 1.3 * s), (96, 62, 40), shape="cylinder", mat="Wood")]
    for sg in (-1, 1):
        a = rad(35 * sg); out.append(Part((x + 0.9 * s * sg, y + 6.2 * s, z), (0.5 * s, 2.4 * s, 0.5 * s), (96, 62, 40), rot_z(-a), shape="cylinder", mat="Wood"))
    base = pal[rng.integers(len(pal))]
    for i in range(8):
        r = rng.uniform(2.6, 3.8) * s; o = rng.normal(0, 1, 3) * np.array([1.6, 0.9, 1.6]) * s
        c = pal[rng.integers(len(pal))] if rng.random() < 0.5 else base
        c = tuple(int(np.clip(v * rng.uniform(0.92, 1.08), 0, 255)) for v in c)
        out.append(Part((x + o[0], y + 9.0 * s + o[1], z + o[2]), (r, r * 0.92, r), c, shape="ball", mat="Grass"))
    return out

def cay_thong(x, z, s=1.0, y=0.0, mau=(44, 102, 60)):
    out = [Part((x, y + 1.2 * s, z), (0.8 * s, 2.4 * s, 0.8 * s), (96, 62, 40), shape="cylinder", mat="Wood")]
    for i, (r, h) in enumerate(((2.6, 4.2), (2.1, 3.6), (1.5, 3.0))):
        out.append(Part((x, y + (2.2 + i * 1.9 + h / 2) * s, z), (2 * r * s, h * s, 2 * r * s), _sh(mau, 1 + 0.06 * i), shape="spike",
                        rad=0.08 * s, mat="Grass"))
    return out

def bui_cay(x, z, s=1.0, y=0.0, mau=(70, 140, 70)):
    return [Part((x + dx * s, y + 0.9 * s, z + dz * s), (r * s,) * 3, _sh(mau, k), shape="ball", mat="Grass")
            for dx, dz, r, k in ((0, 0, 2.0, 1), (1.1, 0.3, 1.5, 0.92), (-1.0, 0.2, 1.6, 1.06))]

def den_long(x, z, on=False, yaw=0.0, h=9.0, y=0.0):
    """Cột đèn đen có lồng đèn kính."""
    R, Q = _Q(x, z, yaw, y); blk = (28, 28, 32); glow = (255, 214, 150)
    return [Part(Q([0, 0.4, 0]), (1.1, 0.8, 1.1), blk, R, shape="cylinder", mat="Metal"),
            Part(Q([0, h / 2, 0]), (0.4, h, 0.4), blk, R, shape="cylinder", mat="Metal"),
            Part(Q([0, h + 0.1, 0]), (1.0, 0.2, 1.0), blk, R, mat="Metal"),
            Part(Q([0, h + 0.9, 0]), (0.85, 1.3, 0.85), glow if on else (230, 228, 214), R, mat="Neon" if on else "Glass",
                 emissive=1.4 if on else 0.0, light=(glow, 24, 2.0) if on else None, shadow=False),
            Part(Q([0, h + 1.7, 0]), (1.25, 0.35, 1.25), blk, R, mat="Metal"),
            Part(Q([0, h + 2.05, 0]), (0.3, 0.3, 0.3), blk, R, shape="ball", mat="Metal")]

def hop_thu(x, z, yaw=0.0, mau=(40, 70, 150), y=0.0):
    R, Q = _Q(x, z, yaw, y)
    return [Part(Q([0, 1.4, 0]), (0.25, 2.8, 0.25), (60, 50, 45), R, mat="Wood"),
            Part(Q([0, 3.0, 0]), (0.9, 0.8, 1.5), mau, R, shape="rbox", rad=0.3, mat="Metal"),
            Part(Q([0.5, 3.3, 0.2]), (0.06, 0.6, 0.15), (200, 40, 40), R, mat="Metal")]

def ghe_cong_vien(x, z, yaw=0.0, y=0.0):
    R, Q = _Q(x, z, yaw, y); wd = (130, 80, 45); mt = (30, 30, 34)
    out = [Part(Q([sx, 0.9, 0]), (0.25, 1.8, 1.5), mt, R, mat="Metal") for sx in (-2.2, 2.2)]
    out += [Part(Q([0, 1.7, -0.45 + i * 0.45]), (5.0, 0.18, 0.38), wd, R, mat="WoodPlanks") for i in range(3)]
    out += [Part(Q([0, 2.4 + i * 0.5, -0.8]), (5.0, 0.38, 0.15), wd, R, mat="WoodPlanks") for i in range(2)]
    return out

def thung_rac(x, z, mau=(50, 120, 70), y=0.0):
    return [Part((x, y + 1.2, z), (1.4, 2.4, 1.4), mau, shape="cylinder", mat="Metal"),
            Part((x, y + 2.5, z), (1.55, 0.2, 1.55), _sh(mau, 0.8), shape="cylinder", mat="Metal")]

def tru_cuu_hoa(x, z, y=0.0):
    r = (200, 40, 35)
    return [Part((x, y + 1.0, z), (0.8, 2.0, 0.8), r, shape="cylinder", mat="Metal"),
            Part((x, y + 2.15, z), (0.9, 0.5, 0.9), r, shape="ball", mat="Metal"),
            Part((x, y + 1.3, z), (1.4, 0.35, 0.35), r, shape="cylinder" if False else "rbox", rad=0.1, mat="Metal")]

def hang_rao_trang(x0, z0, x1, z1, h=2.6, y=0.0, mau=(245, 245, 240)):
    L = math.hypot(x1 - x0, z1 - z0); n = max(2, int(L / 0.8)); R = rot_y(math.atan2(x1 - x0, z1 - z0) - math.pi / 2); out = []
    for i in range(n + 1):
        f = i / n; out.append(Part((x0 + (x1 - x0) * f, y + h / 2, z0 + (z1 - z0) * f), (0.42, h, 0.14), mau, R, shape="rbox", rad=0.06, mat="WoodPlanks"))
    for yy in (0.35, 0.75):
        out.append(Part(((x0 + x1) / 2, y + h * yy, (z0 + z1) / 2), (L, 0.25, 0.12), _sh(mau, 0.95), R, mat="WoodPlanks"))
    return out

def doi(x, z, r=40, h=14, mau=(98, 150, 70)):
    return [Part((x, -h * 0.45, z), (2 * r, 2 * h, 2 * r), mau, shape="ball", mat="Grass")]


# ====================================================================== nhà, cửa hàng, công trình
def _window(Q, R, x, y, z, w=2.6, h=3.0, glass=(130, 170, 200), lit=False, trim=(245, 245, 240), shutter=None, box=None):
    g = (255, 214, 150) if lit else glass
    out = [Part(Q([x, y, z + 0.06]), (w + 0.5, h + 0.5, 0.15), trim, R),
           Part(Q([x, y, z + 0.14]), (w, h, 0.08), g, R, mat="Glass", emissive=0.9 if lit else 0.0),
           Part(Q([x, y, z + 0.2]), (0.14, h, 0.06), trim, R), Part(Q([x, y, z + 0.2]), (w, 0.14, 0.06), trim, R),
           Part(Q([x, y - h / 2 - 0.3, z + 0.3]), (w + 0.8, 0.22, 0.6), trim, R)]
    if shutter:
        for s in (-1, 1): out.append(Part(Q([x + s * (w / 2 + 0.75), y, z + 0.12]), (0.9, h + 0.3, 0.12), shutter, R, mat="WoodPlanks"))
    if box:
        out.append(Part(Q([x, y - h / 2 - 0.75, z + 0.45]), (w + 0.4, 0.55, 0.7), (110, 70, 40), R, mat="WoodPlanks"))
        for i in range(6):
            out.append(Part(Q([x - w / 2 + 0.3 + i * (w - 0.6) / 5, y - h / 2 - 0.35, z + 0.5]), (0.45,) * 3, box[i % len(box)], R, shape="ball", mat="Fabric"))
    return out

def nha_ong(x, z, yaw=0.0, w=14, d=10, tang=2, tuong=(206, 170, 110), mat="WoodPlanks", mai=(70, 60, 60), cua=(190, 50, 40),
            chop=(40, 60, 110), garage=False, hien=True, ong_khoi=True, hoa=True, lit=False):
    """Nhà ván ốp 1–2 tầng, cửa sổ có chớp, bồn hoa, mái hiên, ống khói, gara. Mặt trước hướng +z (trước khi xoay yaw).
    Tỉ lệ theo người: mỗi tầng TANG stud, cửa CUA_CAO stud -> nhân vật (cao ~5,4; có mũ cao ~6,3) luôn thấp hơn cửa."""
    R, Q = _Q(x, z, yaw); h = tang * TANG; trim = (245, 245, 240); fz = d / 2; ch = CUA_CAO
    out = [Part(Q([0, 0.4, 0]), (w + 0.8, 0.8, d + 0.8), (150, 150, 146), R, mat="Concrete"),
           Part(Q([0, h / 2 + 0.8, 0]), (w, h, d), tuong, R, mat=mat)]
    for sg in (1, -1):
        out.append(Part(Q([0, h + 0.8 + 2.4, sg * (d / 4 + 0.3)]), (w + 1.2, 4.8, d / 2 + 0.6), mai, R @ rot_y(0 if sg > 0 else math.pi), shape="wedge", mat="Slate"))
    out.append(Part(Q([0, h + 0.95, 0]), (w + 1.3, 0.3, d + 1.3), trim, R))
    if ong_khoi: out.append(Part(Q([w * 0.28, h + 5.0, -d * 0.15]), (1.6, 5.2, 1.6), (150, 70, 55), R, mat="Brick"))
    # cửa + bậc + mái hiên
    out += [Part(Q([0, 0.8 + ch / 2 + 0.1, fz + 0.08]), (3.6, ch + 0.4, 0.2), trim, R),
            Part(Q([0, 0.8 + ch / 2, fz + 0.16]), (3.0, ch, 0.15), cua, R, mat="WoodPlanks"),
            Part(Q([0.95, 0.8 + ch * 0.47, fz + 0.3]), (0.26, 0.26, 0.26), (220, 180, 60), R, shape="ball", mat="Metal"),
            Part(Q([0, 0.55, fz + 1.0]), (4.2, 0.5, 1.8), (170, 168, 162), R, mat="Concrete")]
    if hien:
        out.append(Part(Q([0, 0.8 + ch + 0.9, fz + 1.0]), (5.2, 0.8, 2.0), mai, R, shape="wedge", mat="Slate"))
    xs = (-w / 2 + 2.9, w / 2 - 2.9)
    for fl in range(tang):
        yy = 5.0 + fl * TANG
        for wx in xs:
            if garage and fl == 0 and wx > 0: continue
            out += _window(Q, R, wx, yy, fz, w=2.8, h=3.6, lit=lit, shutter=chop, box=((220, 60, 70), (240, 150, 60), (245, 210, 80)) if (hoa and fl == 0) else None)
        if fl > 0: out += _window(Q, R, 0, yy, fz, w=2.2, h=3.6, lit=lit, shutter=None)
    if garage:
        gx = w / 2 + 3.8
        out += [Part(Q([gx, 4.0, -0.5]), (7.6, 8.0, d - 1), tuong, R, mat=mat),
                Part(Q([gx, 8.3, -0.5]), (8.2, 0.6, d), mai, R, mat="Slate"),
                Part(Q([gx, 3.6, fz - 0.9]), (6.2, 7.0, 0.2), (235, 235, 230), R, mat="WoodPlanks")]
    return out

def cua_hang(x, z, yaw=0.0, w=14, d=10, h=14, tuong=(196, 170, 130), mat="WoodPlanks", ten="TIỆM BÁNH", mai_hien=((200, 50, 50), (245, 245, 240)),
             cua=(150, 40, 40), emo=(), lit=False):
    """Cửa hàng 2 tầng: tủ kính lớn, mái hiên sọc, biển tên. Cửa cao CUA_CAO, mái hiên ở trên đầu người."""
    R, Q = _Q(x, z, yaw); fz = d / 2; trim = (245, 245, 240); ch = CUA_CAO
    out = [Part(Q([0, h / 2, 0]), (w, h, d), tuong, R, mat=mat), Part(Q([0, h + 0.3, 0]), (w + 0.8, 0.6, d + 0.8), trim, R)]
    out += [Part(Q([-w * 0.18, 3.7, fz + 0.06]), (w * 0.5, 5.6, 0.15), trim, R),
            Part(Q([-w * 0.18, 3.7, fz + 0.12]), (w * 0.46, 5.2, 0.08), (255, 220, 160) if lit else (150, 190, 210), R, mat="Glass", emissive=0.9 if lit else 0),
            Part(Q([w * 0.28, 0.2 + ch / 2 + 0.2, fz + 0.06]), (3.4, ch + 0.4, 0.15), trim, R),
            Part(Q([w * 0.28, 0.2 + ch / 2, fz + 0.14]), (2.9, ch, 0.1), cua, R, mat="WoodPlanks")]
    # mái hiên sọc (decal trên mặt dốc của wedge)
    sw = int(w * 40); im = Image.new("RGBA", (sw, 120), (0, 0, 0, 0)); dd = ImageDraw.Draw(im); n = max(4, int(w))
    for i in range(n): dd.rectangle((i * sw / n, 0, (i + 1) * sw / n, 120), fill=_rgb(mai_hien[i % 2]) + (255,))
    out.append(Part(Q([0, 8.6, fz + 1.2]), (w - 0.6, 1.4, 2.4), mai_hien[0], R, shape="wedge", mat="Fabric", decal=np.array(im)))
    out += bien(*Q([0, 10.6, fz + 0.2]), yaw, min(w - 2, 9), 1.6, ten, bg=(30, 30, 36), emo=emo)
    out += _window(Q, R, -w * 0.25, 12.4, fz, w=2.2, h=2.0, lit=lit, shutter=None, box=((220, 60, 70), (245, 210, 80)))[:4] if w > 15 else []
    return out

def thap_dong_ho(x, z, yaw=0.0, h=22, y0=0.0, tuong=(170, 90, 70)):
    R, Q = _Q(x, z, yaw, y0); out = [Part(Q([0, h / 2, 0]), (5, h, 5), tuong, R, mat="Brick"),
                                    Part(Q([0, h + 0.3, 0]), (5.8, 0.6, 5.8), (235, 230, 220), R, mat="Concrete")]
    face = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(face)
    d.ellipse((10, 10, 390, 390), fill=(250, 248, 240, 255), outline=(40, 40, 40, 255), width=18)
    for i in range(12):
        a = i * math.pi / 6; d.line((200 + 150 * math.sin(a), 200 - 150 * math.cos(a), 200 + 175 * math.sin(a), 200 - 175 * math.cos(a)), fill=(30, 30, 30, 255), width=10)
    d.line((200, 200, 200, 80), fill=(30, 30, 30, 255), width=14); d.line((200, 200, 290, 200), fill=(30, 30, 30, 255), width=12)
    out.append(Part(Q([0, h - 3, 2.56]), (3.6, 3.6, 0.1), (235, 230, 220), R, decal=np.array(face)))
    for sg in (1, -1):
        out.append(Part(Q([0, h + 2.4, sg * 1.45]), (5.6, 3.6, 2.9), (60, 80, 110), R @ rot_y(0 if sg > 0 else math.pi), shape="wedge", mat="Slate"))
    return out

def toa_nha(x, z, yaw=0.0, w=30, d=14, h=17, tuong=(170, 80, 62), mat="Brick", ten="ỦY BAN THỊ TRẤN", cot=True, thap=False, emo=(),
            trim=(238, 232, 220), bac=(190, 188, 182)):
    """Tòa nhà công cộng: cột, bậc thềm, cửa đôi, biển tên; thap=True thêm tháp đồng hồ ở giữa."""
    R, Q = _Q(x, z, yaw); fz = d / 2
    out = [Part(Q([0, h / 2, 0]), (w, h, d), tuong, R, mat=mat), Part(Q([0, h + 0.4, 0]), (w + 1, 0.8, d + 1), trim, R, mat="Concrete"),
           Part(Q([0, 0.35, fz + 2.2]), (12, 0.7, 4.4), bac, R, mat="Concrete"),
           Part(Q([0, 0.9, fz + 1.4]), (11, 0.5, 2.6), _sh(bac, 1.05), R, mat="Concrete")]
    out += [Part(Q([sx, 1.15 + CUA_CAO / 2, fz + 0.1]), (2.6, CUA_CAO + 0.4, 0.2), (40, 50, 60), R, mat="Glass") for sx in (-1.4, 1.4)]
    out.append(Part(Q([0, 1.15 + CUA_CAO + 0.8, fz + 0.15]), (6.4, 0.6, 0.3), trim, R))
    if cot:
        out += [Part(Q([sx, h / 2 - 1.2, fz + 1.4]), (1.1, h - 2.4, 1.1), trim, R, shape="cylinder", mat="Concrete") for sx in (-5, -2.6, 2.6, 5)]
        out.append(Part(Q([0, h - 0.8, fz + 1.4]), (12, 1.0, 1.8), trim, R, mat="Concrete"))
    for sx in (-w / 2 + 3.5, -w / 2 + 7.5, w / 2 - 7.5, w / 2 - 3.5):
        for yy in (5.0, 5.0 + TANG):
            out += _window(Q, R, sx, yy, fz, w=2.6, h=3.6, shutter=None)
    out += bien(*Q([0, h - 2.6 if not cot else h + 1.6, fz + (0.2 if not cot else 1.0)]), yaw, 12, 1.6, ten, bg=(30, 32, 40), emo=emo)
    if thap: out += thap_dong_ho(*Q([0, 0, -1])[[0, 2]], yaw, h=h + 12, tuong=tuong)
    return out


# ====================================================================== xe cộ
def oto(x, z, yaw=0.0, mau=(196, 40, 28), y=0.2, R=None):
    R = rot_y(rad(yaw)) if R is None else R; c = np.array([x, y, z], float); Q = lambda l: c + R @ np.array(l, float)
    out = [Part(Q([0, 1.4, 0]), (4.2, 1.5, 8.2), mau, R, shape="rbox", rad=0.4, mat="SmoothPlastic"),
           Part(Q([0, 2.65, -0.6]), (3.7, 1.2, 4.2), (110, 140, 165), R, shape="rbox", rad=0.35, mat="Glass"),
           Part(Q([0, 3.3, -0.6]), (3.75, 0.16, 3.7), mau, R, shape="rbox", rad=0.08),
           Part(Q([0, 2.2, -0.6]), (3.8, 0.12, 4.3), mau, R, shape="rbox", rad=0.05)]
    Rw = R @ rot_z(math.pi / 2)
    for x_ in (-2.0, 2.0):
        for z_ in (-2.7, 2.7):
            out += [Part(Q([x_, 0.78, z_]), (1.56, 0.7, 1.56), (28, 28, 32), Rw, shape="cylinder", mat="Rubber"),
                    Part(Q([x_ * 1.03, 0.78, z_]), (0.8, 0.72, 0.8), (190, 190, 195), Rw, shape="cylinder", mat="Metal")]
    out += [Part(Q([s * 1.4, 1.55, 4.1]), (0.9, 0.45, 0.1), (255, 250, 230), R, mat="Neon", emissive=0.5) for s in (-1, 1)]
    out += [Part(Q([s * 1.5, 1.6, -4.1]), (0.8, 0.4, 0.1), (220, 40, 40), R, mat="Neon", emissive=0.4) for s in (-1, 1)]
    out.append(Part(Q([0, 0.95, 4.15]), (4.0, 0.35, 0.2), (200, 200, 205), R, mat="Metal"))
    return out

def xe_buyt(x, z, yaw=0.0, mau=(245, 190, 30), ten="TRƯỜNG HỌC", y=0.2):
    R, Q = _Q(x, z, yaw, y); L = 18
    win = Image.new("RGBA", (1800, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(win)
    for i in range(7): d.rounded_rectangle((60 + i * 240, 30, 260 + i * 240, 160), 14, fill=(90, 120, 150, 255))
    d.rectangle((0, 200, 1800, 225), fill=(30, 30, 30, 255))
    d.text((900, 262), ten, font=ImageFont.truetype(FD + "InterDisplay-Black.otf", 52), fill=(30, 30, 30, 255), anchor="mm")
    out = [Part(Q([0, 3.0, 0]), (4.6, 4.6, L), mau, R, shape="rbox", rad=0.4, mat="SmoothPlastic"),
           Part(Q([2.32, 3.4, 0]), (L - 2, 3.2, 0.05), mau, R @ rot_y(math.pi / 2), decal=np.array(win)),
           Part(Q([-2.32, 3.4, 0]), (L - 2, 3.2, 0.05), mau, R @ rot_y(-math.pi / 2), decal=np.array(win)),
           Part(Q([0, 3.9, L / 2 + 0.02]), (3.8, 1.6, 0.1), (100, 130, 160), R, mat="Glass")]
    Rw = R @ rot_z(math.pi / 2)
    for z_ in (-L / 2 + 3, L / 2 - 3.5):
        for x_ in (-2.2, 2.2): out.append(Part(Q([x_, 0.9, z_]), (1.8, 0.8, 1.8), (28, 28, 32), Rw, shape="cylinder", mat="Rubber"))
    return out


# ====================================================================== nước, công viên, thể thao
def ho_nuoc(x, z, r=14, y=0.05, la_sung=True, da=True):
    out = [Part((x, y, z), (2 * r, 0.12, 2 * r), (60, 125, 175), shape="cylinder", mat="Water", shadow=False),
           Part((x, y - 0.4, z), (2 * r + 1.5, 0.6, 2 * r + 1.5), (110, 96, 70), shape="cylinder", mat="Sand", shadow=False)]
    rng = np.random.default_rng(abs(int(x * 3 + z * 7)))
    if da:
        for i in range(int(r * 2.6)):
            a = 2 * math.pi * i / int(r * 2.6); s = rng.uniform(1.1, 1.9)
            out.append(Part((x + (r + 0.4) * math.cos(a), y + 0.1, z + (r + 0.4) * math.sin(a)), (s, s * 0.6, s), _sh((140, 140, 136), rng.uniform(0.85, 1.1)),
                            shape="ball", mat="Slate"))
    if la_sung:
        for i in range(9):
            a = rng.uniform(0, 6.28); rr = rng.uniform(2, r - 2)
            out.append(Part((x + rr * math.cos(a), y + 0.08, z + rr * math.sin(a)), (1.4, 0.04, 1.4), (80, 150, 60), shape="cylinder", shadow=False))
            if i % 3 == 0: out.append(Part((x + rr * math.cos(a) + 0.2, y + 0.2, z + rr * math.sin(a)), (0.35,) * 3, (250, 170, 200), shape="ball"))
    return out

def cau_go(x, z, yaw=0.0, L=10, w=4, y=0.6):
    R, Q = _Q(x, z, yaw)
    out = [Part(Q([0, y, 0]), (w, 0.3, L), (140, 95, 60), R, mat="WoodPlanks")]
    for sx in (-w / 2 + 0.3, w / 2 - 0.3):
        for zz in (-L / 2 + 0.4, 0, L / 2 - 0.4): out.append(Part(Q([sx, y - 0.6, zz]), (0.4, 2.0, 0.4), (100, 68, 45), R, shape="cylinder", mat="Wood"))
    return out

def ro_bong_ro(x, z, yaw=0.0):
    R, Q = _Q(x, z, yaw); out = [Part(Q([0, 4.5, -0.8]), (0.4, 9, 0.4), (40, 40, 44), R, shape="cylinder", mat="Metal"),
                                Part(Q([0, 9.2, 0]), (4.0, 2.8, 0.2), (245, 245, 245), R, mat="SmoothPlastic"),
                                Part(Q([0, 8.9, 0.11]), (1.6, 1.2, 0.02), (245, 245, 245), R)]
    for i in range(12):
        a = 2 * math.pi * i / 12; out.append(Part(Q([0.75 * math.cos(a), 8.3, 0.95 + 0.75 * math.sin(a)]), (0.4, 0.08, 0.12), (230, 90, 30), R @ rot_y(-a), mat="Metal"))
    return out

def dai_phun_nuoc(x, z, r=4.0):
    return [Part((x, 0.6, z), (2 * r + 1, 1.2, 2 * r + 1), (200, 198, 190), shape="cylinder", mat="Concrete"),
            Part((x, 1.15, z), (2 * r, 0.1, 2 * r), (80, 150, 200), shape="cylinder", mat="Water", shadow=False),
            Part((x, 2.6, z), (1.2, 3.0, 1.2), (200, 198, 190), shape="cylinder", mat="Concrete"),
            Part((x, 4.2, z), (3.2, 0.5, 3.2), (200, 198, 190), shape="cylinder", mat="Concrete"),
            Part((x, 4.9, z), (0.5, 1.6, 0.5), (190, 225, 250), shape="cylinder", mat="Glass", emissive=0.2)]

def bang_ron(x, y, z, yaw, text, w=14, h=2.2, bg=(200, 60, 40), emo=()):
    """Băng rôn căng giữa hai cột."""
    R, Q = _Q(x, z, yaw)
    return bien(x, y, z, yaw, w, h, text, bg=bg, emo=emo, vien=(245, 220, 160), day=0.12) + \
           [Part(Q([s * (w / 2 + 0.4), y / 2 + 0.6, 0]), (0.4, y + 1.2, 0.4), (90, 60, 40), R, shape="cylinder", mat="Wood") for s in (-1, 1)]


# ====================================================================== trong nhà
def phong(w=30, d=24, h=11, tuong=(210, 200, 180), tuong2=None, san="WoodPlanks", mau_san=(150, 105, 70), tran=True, den=True,
          chan_tuong=(120, 90, 60)):
    """Căn phòng mở về phía +z (máy quay đặt trong khoảng z = 0..d/2). Sàn mặt trên y = 0, tường sau ở z = -d/2.
    Dùng render(..., ground=None) và Lighting("indoor")."""
    t2 = tuong2 or _sh(tuong, 0.94)
    out = [Part((0, -0.25, 0), (w + 2, 0.5, d + 30), mau_san, mat=san, shadow=True),
           Part((0, h / 2, -d / 2 - 0.25), (w + 2, h, 0.5), tuong, mat="SmoothPlastic"),
           Part((-w / 2 - 0.25, h / 2, 0), (0.5, h, d + 30), t2, mat="SmoothPlastic"),
           Part((w / 2 + 0.25, h / 2, 0), (0.5, h, d + 30), t2, mat="SmoothPlastic")]
    out += [Part((0, 0.45, -d / 2 + 0.05), (w, 0.9, 0.12), chan_tuong, mat="Wood"),
            Part((-w / 2 + 0.05, 0.45, 0), (0.12, 0.9, d + 30), chan_tuong, mat="Wood"), Part((w / 2 - 0.05, 0.45, 0), (0.12, 0.9, d + 30), chan_tuong, mat="Wood")]
    if tran: out.append(Part((0, h + 0.25, 0), (w + 2, 0.5, d + 30), (235, 232, 225), shadow=False))
    if den:
        for x in (-w / 4, w / 4):
            for z in (-d / 4, d / 6):
                out.append(Part((x, h - 0.1, z), (3.0, 0.15, 1.2), (255, 248, 230), mat="Neon", emissive=1.2, shadow=False, light=((255, 236, 210), 22, 1.4)))
    return out

def cua_so_tuong(x, y, z, yaw=0.0, w=5, h=4, troi=(170, 210, 240)):
    R, Q = _Q(x, z, yaw, y)
    return [Part(Q([0, 0, 0]), (w + 0.6, h + 0.6, 0.2), (245, 245, 240), R), Part(Q([0, 0, 0.12]), (w, h, 0.06), troi, R, mat="Neon", emissive=0.8),
            Part(Q([0, 0, 0.18]), (0.15, h, 0.08), (245, 245, 240), R), Part(Q([0, 0, 0.18]), (w, 0.15, 0.08), (245, 245, 240), R)]

def ke_sach(x, z, yaw=0.0, w=6, h=7, y=0.0, seed=1):
    R, Q = _Q(x, z, yaw, y); wd = (110, 72, 45); rng = np.random.default_rng(seed)
    out = [Part(Q([0, h / 2, -0.6]), (w, h, 0.2), _sh(wd, 0.8), R, mat="Wood")]
    out += [Part(Q([s * (w / 2 - 0.1), h / 2, 0]), (0.2, h, 1.4), wd, R, mat="Wood") for s in (-1, 1)]
    nsh = int(h / 1.7)
    for i in range(nsh + 1):
        out.append(Part(Q([0, 0.1 + i * h / nsh, 0]), (w, 0.2, 1.4), wd, R, mat="Wood"))
        if i == nsh: break
        xx = -w / 2 + 0.35
        cols = [(200, 60, 50), (50, 100, 180), (60, 150, 80), (230, 180, 50), (140, 70, 160), (230, 120, 50), (60, 160, 170)]
        while xx < w / 2 - 0.5:
            bw = rng.uniform(0.25, 0.45); bh = rng.uniform(0.9, 1.35)
            out.append(Part(Q([xx + bw / 2, 0.2 + i * h / nsh + bh / 2, 0.05]), (bw, bh, 1.0), cols[rng.integers(len(cols))], R, mat="SmoothPlastic"))
            xx += bw + 0.03
    return out

def ban_hoc(x, z, yaw=0.0, w=4.0, d=2.6, h=2.8, mau=(170, 120, 75), chan=(60, 60, 64)):
    R, Q = _Q(x, z, yaw)
    out = [Part(Q([0, h, 0]), (w, 0.2, d), mau, R, mat="WoodPlanks")]
    out += [Part(Q([sx * (w / 2 - 0.25), h / 2, sz * (d / 2 - 0.25)]), (0.2, h, 0.2), chan, R, mat="Metal") for sx in (-1, 1) for sz in (-1, 1)]
    return out

def ghe(x, z, yaw=0.0, h=1.9, mau=(170, 120, 75), chan=(60, 60, 64)):
    R, Q = _Q(x, z, yaw)
    out = [Part(Q([0, h, 0]), (1.8, 0.18, 1.8), mau, R, mat="WoodPlanks"), Part(Q([0, h + 1.2, -0.85]), (1.8, 1.6, 0.15), mau, R, mat="WoodPlanks")]
    out += [Part(Q([sx * 0.75, h / 2, sz * 0.75]), (0.15, h, 0.15), chan, R, mat="Metal") for sx in (-1, 1) for sz in (-1, 1)]
    return out

def giuong(x, z, yaw=0.0, mau=(60, 100, 180), go=(130, 85, 55)):
    R, Q = _Q(x, z, yaw)
    return [Part(Q([0, 0.8, 0]), (5.2, 1.0, 9.0), go, R, mat="WoodPlanks"), Part(Q([0, 1.6, 0.4]), (5.0, 0.7, 8.0), (245, 245, 245), R, shape="rbox", rad=0.2, mat="Cotton"),
            Part(Q([0, 2.0, 1.4]), (5.1, 0.35, 6.0), mau, R, shape="rbox", rad=0.15, mat="Cotton"),
            Part(Q([0, 2.2, -2.9]), (3.6, 0.7, 1.4), (250, 250, 250), R, shape="rbox", rad=0.3, mat="Cotton"),
            Part(Q([0, 2.6, -4.4]), (5.2, 3.6, 0.4), go, R, mat="WoodPlanks")]

def tu_do(x, z, yaw=0.0, n=6, mau=((200, 50, 50), (40, 90, 190), (230, 190, 40), (60, 150, 70), (130, 60, 170))):
    """Dãy tủ đồ học sinh (locker)."""
    R, Q = _Q(x, z, yaw); out = []
    for i in range(n):
        c = mau[i % len(mau)]; xx = (i - (n - 1) / 2) * 1.9
        out += [Part(Q([xx, 3.5, 0]), (1.8, 7.0, 1.8), c, R, mat="Metal"),
                Part(Q([xx, 5.8, 0.92]), (1.0, 0.6, 0.05), _sh(c, 0.6), R), Part(Q([xx + 0.55, 3.6, 0.95]), (0.15, 0.6, 0.1), (210, 210, 215), R, mat="Metal")]
    return out

def bang_trang(x, y, z, yaw=0.0, chu="HÔM NAY HỌC GÌ?", w=10, h=5, mau_chu=(30, 60, 160)):
    img = bang_chu(chu, int(w * 120), int(h * 120), bg=(250, 250, 248), fg=mau_chu, vien=(170, 170, 175), font="Inter-Bold")
    R = rot_y(rad(yaw)); return [Part((x, y, z), (w, h, 0.2), (250, 250, 248), R, decal=img)]

def tranh(x, y, z, yaw=0.0, chu="CỐ LÊN!", w=3, h=4, bg=(40, 40, 60), fg=(250, 200, 60), emo=()):
    return bien(x, y, z, yaw, w, h, chu, bg=bg, fg=fg, emo=emo, vien=(20, 20, 20), day=0.1)

def tham(x, z, w=10, d=7, mau=(170, 50, 50), y=0.02):
    return [Part((x, y, z), (w, 0.05, d), mau, mat="Fabric", shadow=False), Part((x, y + 0.01, z), (w - 1, 0.05, d - 1), _sh(mau, 1.2), mat="Fabric", shadow=False)]

def chau_cay(x, z, y=0.0, s=1.0):
    return [Part((x, y + 0.8 * s, z), (1.4 * s, 1.6 * s, 1.4 * s), (190, 100, 60), shape="cylinder", mat="Concrete"),
            Part((x, y + 2.3 * s, z), (2.0 * s,) * 3, (70, 140, 70), shape="ball", mat="Grass"), Part((x + 0.5 * s, y + 2.9 * s, z), (1.3 * s,) * 3, (80, 155, 75), shape="ball", mat="Grass")]

def dong_ho_tuong(x, y, z, yaw=0.0, r=1.4):
    face = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(face)
    d.ellipse((6, 6, 294, 294), fill=(250, 250, 248, 255), outline=(40, 40, 40, 255), width=14)
    d.line((150, 150, 150, 60), fill=(30, 30, 30, 255), width=10); d.line((150, 150, 215, 150), fill=(30, 30, 30, 255), width=8)
    return [Part((x, y, z), (2 * r, 0.2, 2 * r), (240, 240, 240), rot_y(rad(yaw)) @ rot_x(math.pi / 2), shape="cylinder"),
            Part((x, y, z + 0.11), (2 * r * 0.98, 2 * r * 0.98, 0.02), (250, 250, 248), rot_y(rad(yaw)), decal=np.array(face))]


# ====================================================================== bối cảnh dựng sẵn
def PHO(dem=False, ten_cua_hang=("TIỆM BÁNH", "TẠP HÓA"), seed=0):
    """Phố chính theo trục x. Nhân vật: trên đường z≈-14..-18 (y=0,2) hoặc vỉa hè sau z≈-21 (y=0,6).
    Máy quay đặt z>0 nhìn về -z. Nắng từ trước-phải nên đặt máy phía x dương."""
    P = duong(0, -10, length=260, width=16, yaw=90)
    P += nha_ong(-30, -33, tuong=(206, 170, 110), chop=(40, 60, 110), lit=dem)
    P += cua_hang(-12, -32, ten=ten_cua_hang[0], tuong=(214, 190, 150), mai_hien=((200, 50, 50), (245, 245, 240)), emo=("🥐",), lit=dem)
    P += nha_ong(6, -33, w=12, tuong=(120, 160, 205), cua=(200, 60, 50), chop=(245, 245, 240), garage=False, lit=dem)
    P += cua_hang(23, -32, w=14, ten=ten_cua_hang[1], tuong=(150, 190, 160), mai_hien=((40, 120, 80), (245, 245, 240)), lit=dem)
    P += nha_ong(42, -33, tuong=(235, 225, 205), mai=(150, 60, 45), cua=(40, 80, 150), chop=(150, 60, 45), lit=dem)
    P += nha_ong(-50, -33, tuong=(190, 120, 110), mat="Brick", mai=(60, 60, 66), lit=dem)
    for x in (-40, -21, -3, 15, 33, 52): P += cay_thu(x, -22.5, 0.95)
    for x in (-30, -8, 13, 30): P += den_long(x, -20.2, on=dem)
    P += hop_thu(-25, -20.5, yaw=0) + ghe_cong_vien(1.5, -23.2) + thung_rac(-5.5, -21) + tru_cuu_hoa(20, -20.3)
    P += oto(-18, -3.5, yaw=90, mau=(40, 90, 170)) + oto(26, -3.5, yaw=90, mau=(60, 140, 80))
    # dãy nhà phía bên kia đường (z dương, quay mặt về -z) cho cảnh nhìn dọc phố
    for i, (x, c) in enumerate(((-44, (150, 190, 220)), (-24, (230, 210, 170)), (-4, (200, 120, 100)), (16, (170, 200, 160)), (36, (220, 220, 230)))):
        P += nha_ong(x, 14, yaw=180, w=13, tuong=c, chop=(60, 60, 70) if i % 2 else (245, 245, 240), hoa=i % 2 == 0, lit=dem)
    for x in (-34, -14, 6, 26, 46): P += cay_thu(x, 3.5, 0.9) + (den_long(x + 6, 1.8, on=dem) if x < 40 else [])
    P += doi(-80, -140, 70, 22) + doi(60, -160, 80, 26) + doi(160, -120, 60, 18)
    return P

def QUANG_TRUONG(dem=False, ten="ỦY BAN THỊ TRẤN", bang="LỄ HỘI MÙA THU"):
    """Quảng trường lát đá, ủy ban có tháp đồng hồ ở z≈-40. Nhân vật: quanh (0, 0.6, -12), mặt đất y = 0,6 (sàn lát)."""
    P = [Part((0, 0.3, -12), (70, 0.6, 46), (176, 170, 160), mat="Cobblestone", shadow=False)]
    P += [q for q in toa_nha(0, -42, w=34, ten=ten, thap=True)]
    P += bang_ron(0, 9.0, -26, 0, bang, w=16, emo=("🍁",))
    P += dai_phun_nuoc(0, -12)
    for x in (-14, 14): P += ghe_cong_vien(x, -20, yaw=0, y=0.6)
    for x in (-28, 28): P += cay_thu(x, -24, 1.0, y=0.6) + den_long(x * 0.75, -22, on=dem, y=0.6)
    P += cua_hang(-36, -38, yaw=30, ten="QUÁN TRÀ", tuong=(200, 120, 100), lit=dem) + cua_hang(36, -38, yaw=-30, ten="NHÀ SÁCH", tuong=(120, 150, 200), lit=dem)
    P += doi(-70, -150, 70, 22) + doi(80, -150, 80, 26)
    return P

def TRUONG_HOC(ten="TRƯỜNG TIỂU HỌC HOA SEN"):
    """Trường gạch đỏ ở z≈-40, sân trước. Nhân vật quanh (0, 0, -16)."""
    P = [Part((0, 0.05, -16), (60, 0.1, 28), (90, 92, 100), mat="Asphalt", shadow=False)]
    # học sinh áo trắng: cột vàng, bậc và sân sẫm để không hòa vào nền
    P += toa_nha(0, -40, w=40, h=18, ten=ten, cot=True, emo=("🏫",), trim=(232, 190, 96), bac=(120, 118, 116))
    co = Image.new("RGBA", (300, 200), (218, 37, 29, 255)); dc = ImageDraw.Draw(co)
    dc.polygon([(150 + 60 * math.cos(math.pi / 2 + i * math.pi * 4 / 5) * (1 if True else 0), 100 - 60 * math.sin(math.pi / 2 + i * math.pi * 4 / 5)) for i in range(5)], fill=(255, 221, 0, 255))
    P += [Part((-24, 7, -28), (0.35, 14, 0.35), (200, 200, 205), shape="cylinder", mat="Metal"),
          Part((-22.4, 12.6, -28), (3.0, 2.0, 0.08), (218, 37, 29), mat="Fabric", decal=np.array(co))]
    P += xe_buyt(24, -18, yaw=-10, ten="TRƯỜNG HOA SEN") + ro_bong_ro(-20, -6, yaw=90)
    P += hang_rao_trang(-30, -2, 30, -2) + cay_thu(-34, -30, 1.1, mau=XANH) + cay_thu(34, -30, 1.0)
    P += doi(-80, -150, 70, 22) + doi(70, -160, 80, 26)
    return P

def CONG_VIEN():
    """Công viên: hồ ở (0,-24), cầu gỗ, ghế, cây thông, đồi. Nhân vật đứng trên cỏ quanh (6, 0, -8)."""
    P = ho_nuoc(0, -26, r=13) + cau_go(0, -12.5, L=8, w=3.6)
    P += [Part((14, 0.05, -6), (6, 0.1, 40), (200, 180, 140), mat="Sand", shadow=False)]
    P += ghe_cong_vien(14, -18, yaw=-90) + ghe_cong_vien(-16, -8, yaw=60)
    for x, z in ((-22, -30), (24, -34), (-30, -14)): P += cay_thu(x, z, 1.1)
    for x, z in ((-12, -44), (8, -46), (30, -42), (-34, -40)): P += cay_thong(x, z, 1.2)
    P += den_long(18, -2) + den_long(18, -26) + bui_cay(-8, -5) + bui_cay(26, -12)
    P += doi(-60, -110, 60, 20) + doi(50, -120, 70, 24)
    return P

def LOP_HOC(chu_bang="HÔM NAY: CÂY CẦN GÌ?\nánh sáng · nước · đất", ten_co="Cô Hạnh"):
    """Lớp học. Bảng ở tường sau. Nhân vật: cô giáo (0,0,-7), học sinh ngồi/đứng hàng z≈-2..6. Dùng Lighting('indoor'), ground=None."""
    P = phong(w=30, d=24, h=11, tuong=(214, 206, 186), san="WoodPlanks", mau_san=(160, 112, 72))
    P += bang_trang(0, 6.0, -11.85, chu=chu_bang + ("\n" + ten_co if ten_co else ""), w=13, h=5.5)
    P += cua_so_tuong(-14.8, 6.0, -4, yaw=90, w=6, h=4) + cua_so_tuong(-14.8, 6.0, 5, yaw=90, w=6, h=4)
    P += dong_ho_tuong(0, 9.8, -11.85) + tranh(10.5, 6.5, -11.85, chu="HỆ MẶT TRỜI", emo=("🪐",), bg=(30, 40, 90)) + tranh(-10.5, 6.5, -11.85, chu="CỐ LÊN!", bg=(200, 60, 60), fg=(255, 255, 255))
    P += ban_hoc(0, -8.5, w=5, d=2.4, mau=(120, 80, 50))
    for x in (-8, 0, 8):
        for z in (-2, 4):
            P += ban_hoc(x, z) + ghe(x, z + 2.2, yaw=180)
    P += chau_cay(12.5, -9.5) + ke_sach(-11.5, -10.2, w=5, h=6)
    return P

def THU_VIEN(chu="THƯ VIỆN · GIỮ IM LẶNG"):
    """Thư viện: kệ sách dọc tường sau và hai bên, bàn đọc giữa phòng. Nhân vật quanh (0,0,-2)."""
    P = phong(w=34, d=26, h=12, tuong=(120, 70, 55), tuong2=(140, 90, 70), san="WoodPlanks", mau_san=(110, 75, 50))
    for i, x in enumerate((-12, -4, 4, 12)): P += ke_sach(x, -12.2, w=7, h=8.5, seed=i)
    for i, z in enumerate((-4, 4)): P += ke_sach(-16.2, z, yaw=90, w=7, h=8.5, seed=5 + i) + ke_sach(16.2, z, yaw=-90, w=7, h=8.5, seed=9 + i)
    P += tranh(0, 10.2, -12.6, chu=chu, w=10, h=1.4, bg=(30, 30, 34), fg=(255, 255, 255))
    P += ban_hoc(0, -2, w=8, d=4, mau=(120, 80, 50), chan=(90, 60, 40)) + ghe(-2.5, 1, yaw=180) + ghe(2.5, 1, yaw=180) + tham(0, -2, 16, 10, (120, 40, 50))
    return P

def PHONG_NGU(poster="TIN VÀO TRỰC GIÁC!", mau_chan=(200, 60, 50)):
    """Phòng ngủ: giường bên trái, bàn học, cửa sổ, poster. Nhân vật quanh (3,0,-3)."""
    P = phong(w=26, d=22, h=10, tuong=(90, 130, 190), tuong2=(80, 118, 175), san="WoodPlanks", mau_san=(150, 100, 65))
    P += giuong(-8, -5, yaw=0, mau=mau_chan) + tham(1, -2, 9, 6, (200, 70, 60))
    P += cua_so_tuong(4, 6, -10.85, w=6, h=4) + tranh(-8, 6.5, -10.9, chu=poster, w=4.5, h=4, bg=(30, 30, 40), fg=(250, 200, 60))
    P += ban_hoc(9, -8, w=5, d=2.6) + ghe(9, -5.6, yaw=180) + chau_cay(11.5, -9.5, y=0)
    return P

def TIEM_BANH(ten="TIỆM BÁNH NHÀ LÁ"):
    """Trong tiệm bánh: quầy kính, bánh, bảng giá. Nhân vật sau quầy (0,0,-8) hoặc trước quầy (2,0,0)."""
    # tường gạch nung + mặt quầy đá sẫm: đầu bếp áo trắng, mũ trắng tách hẳn khỏi nền (luật không trùng màu)
    P = phong(w=28, d=22, h=10, tuong=(146, 94, 76), tuong2=(132, 84, 68), san="CeramicTiles", mau_san=(200, 196, 188))
    P += [Part((0, 1.3, -5), (16, 2.6, 3), (150, 95, 60), mat="WoodPlanks"), Part((0, 2.75, -5), (16.4, 0.3, 3.4), (64, 60, 58), mat="Marble"),
          Part((0, 3.55, -5.2), (14, 1.3, 2.4), (96, 136, 146), mat="Glass"),
          Part((0, 4.26, -5.2), (14.3, 0.14, 2.6), (84, 56, 38), mat="WoodPlanks")]        # nắp gỗ sẫm: vai áo trắng không dính vào mặt kính sáng      # quầy ngang hông: người sau quầy vẫn thấy rõ
    rng = np.random.default_rng(4)
    for i in range(10):
        x = -6 + i * 1.35; c = [(220, 160, 90), (240, 200, 150), (200, 110, 70), (250, 220, 230)][i % 4]
        P.append(Part((x, 3.25, -5.2), (1.0, 0.6, 1.0), c, shape="cylinder" if i % 2 else "ball", mat="Fabric"))
    P += tranh(0, 7.0, -10.9, chu=ten + "\nbánh mì 15k · bánh ngọt 20k", w=12, h=3, bg=(40, 30, 25), fg=(255, 240, 220))
    for x in (-10, 10): P += [Part((x, 8.6, -6), (1.6, 0.8, 1.6), (220, 80, 50), shape="ball", mat="Plastic", light=((255, 220, 170), 16, 1.2))]
    return P


# ====================================================================== BIỂN
CAT = (222, 196, 148); CAT_UOT = (188, 160, 116)

def cay_dua(x, z, s=1.0, nghieng=12.0, huong=0.0, y=0.0, seed=None):
    """Cây dừa: thân cong nghiêng `nghieng` độ về hướng `huong` (độ, 0 = về +z), tàu lá rủ, chùm trái."""
    rng = np.random.default_rng(seed if seed is not None else int(abs(x * 11 + z * 5)) % 9973)
    hd = rot_y(rad(huong)); p = np.array([x, y, z], float); out = []
    for i in range(7):                                  # 7 khúc thân, càng lên càng cong và nhỏ
        a = rad(nghieng) * (0.3 + 0.7 * i / 6); L = 1.7 * s
        Ri = hd @ rot_x(a); d = Ri @ np.array([0, L, 0])
        r = (0.95 - 0.06 * i) * s
        out.append(Part(p + d / 2, (r, L * 1.04, r), _sh((134, 100, 66), 1.0 - 0.04 * (i % 2)), Ri, shape="cylinder", mat="Wood"))
        p = p + d
    top = p + np.array([0, 0.25 * s, 0])
    for k in range(3): out.append(Part(top + rot_y(k * 2.1) @ np.array([0.45 * s, -0.55 * s, 0]), (0.62 * s,) * 3, (96, 70, 36), shape="ball", mat="Wood"))
    for k in range(8):                                  # tàu lá: 4 đoạn rủ dần xuống
        yaw = k * 45 + rng.uniform(-12, 12); q = top.copy(); pitch = rng.uniform(-18, 2)
        c = XANH[k % len(XANH)]
        for j in range(4):
            L = 1.45 * s; w = (1.25 - 0.22 * j) * s
            Rj = rot_y(rad(yaw)) @ rot_z(rad(-(pitch + 17 * j)))
            d = Rj @ np.array([L, 0, 0])
            out.append(Part(q + d / 2, (L * 1.05, 0.12 * s, w), _sh(c, 1 - 0.05 * j), Rj, mat="Plastic"))
            q = q + d
    return out

def du_bien(x, z, mau=(214, 52, 48), mau2=(250, 250, 245), y=0.0, nghieng=8.0):
    """Dù đi biển cắm cát (tán hai màu)."""
    R = rot_z(rad(nghieng)); c = np.array([x, y, z], float); Q = lambda l: c + R @ np.array(l, float)
    return [Part(Q([0, 3.0, 0]), (0.2, 6.0, 0.2), (240, 240, 240), R, shape="cylinder", mat="Metal"),
            Part(Q([0, 5.7, 0]), (6.4, 0.3, 6.4), mau, R, shape="cylinder", mat="Fabric"),       # tán bậc thang 4 vòng 2 màu
            Part(Q([0, 6.0, 0]), (4.8, 0.3, 4.8), mau2, R, shape="cylinder", mat="Fabric"),
            Part(Q([0, 6.3, 0]), (3.2, 0.3, 3.2), mau, R, shape="cylinder", mat="Fabric"),
            Part(Q([0, 6.6, 0]), (1.6, 0.3, 1.6), mau2, R, shape="cylinder", mat="Fabric"),
            Part(Q([0, 6.9, 0]), (0.35,) * 3, (240, 240, 240), R, shape="ball")]

def khan_tam(x, z, yaw=0.0, mau=((40, 120, 200), (250, 250, 245)), y=0.0):
    """Khăn tắm sọc trải trên cát."""
    R, Q = _Q(x, z, yaw, y)
    return [Part(Q([0, 0.04, -1.8 + 0.6 * i]), (2.4, 0.06, 0.62), mau[i % 2], R, mat="Fabric", shadow=False) for i in range(7)]

def lau_dai_cat(x, z, s=1.0, y=0.0):
    """Lâu đài cát nhỏ: đế, 4 tháp góc, tháp giữa có cờ."""
    c = CAT; out = [Part((x, y + 0.5 * s, z), (3.2 * s, 1.0 * s, 3.2 * s), _sh(c, 0.97), shape="rbox", rad=0.25 * s, mat="Sand")]
    for dx in (-1.4, 1.4):
        for dz in (-1.4, 1.4):
            out += [Part((x + dx * s, y + 1.1 * s, z + dz * s), (0.9 * s, 2.2 * s, 0.9 * s), c, shape="cylinder", mat="Sand"),
                    Part((x + dx * s, y + 2.45 * s, z + dz * s), (1.1 * s, 0.5 * s, 1.1 * s), _sh(c, 1.04), shape="cylinder", mat="Sand")]
    out += [Part((x, y + 1.9 * s, z), (1.4 * s, 2.0 * s, 1.4 * s), c, shape="cylinder", mat="Sand"),
            Part((x, y + 3.4 * s, z), (0.06 * s, 1.4 * s, 0.06 * s), (90, 70, 50), shape="cylinder"),
            Part((x + 0.35 * s, y + 3.85 * s, z), (0.7 * s, 0.45 * s, 0.03 * s), (220, 40, 40), mat="Fabric")]
    return out

def choi_cuu_ho(x, z, yaw=0.0, y=0.0):
    """Chòi cứu hộ gỗ trắng, mái đỏ, có thang và cờ."""
    R, Q = _Q(x, z, yaw, y); tr = (240, 240, 236); do = (205, 50, 40); out = []
    for dx in (-1.6, 1.6):
        for dz in (-1.6, 1.6): out.append(Part(Q([dx, 2.5, dz]), (0.35, 5.0, 0.35), tr, R, mat="WoodPlanks"))
    out += [Part(Q([0, 5.1, 0]), (4.0, 0.3, 4.0), tr, R, mat="WoodPlanks"),
            Part(Q([0, 5.9, -1.9]), (4.0, 1.3, 0.2), tr, R, mat="WoodPlanks"),
            Part(Q([-1.9, 5.9, 0]), (0.2, 1.3, 4.0), tr, R, mat="WoodPlanks"), Part(Q([1.9, 5.9, 0]), (0.2, 1.3, 4.0), tr, R, mat="WoodPlanks"),
            Part(Q([0, 5.9, 1.95]), (4.0, 1.3, 0.2), do, R, mat="WoodPlanks")]
    for dx in (-1.8, 1.8):
        for dz in (-1.8, 1.8): out.append(Part(Q([dx, 7.2, dz]), (0.18, 2.4, 0.18), tr, R))
    out += [Part(Q([0, 8.5, 0]), (4.8, 0.35, 4.8), do, R, shape="rbox", rad=0.1),
            Part(Q([0, 9.0, 0]), (3.6, 0.6, 3.6), _sh(do, 0.9), R, shape="rbox", rad=0.1)]
    for i in range(6): out.append(Part(Q([0, 0.6 + i * 0.8, 3.2 - i * 0.25]), (1.4, 0.15, 0.4), tr, R, mat="WoodPlanks"))
    out += [Part(Q([1.9, 10.6, 1.9]), (0.08, 3.0, 0.08), (200, 200, 200), R, shape="cylinder", mat="Metal"),
            Part(Q([2.5, 11.6, 1.9]), (1.2, 0.8, 0.03), (220, 40, 40), R, mat="Fabric")]
    return out

def thuyen(x, z, yaw=0.0, mau=(230, 230, 225), mau2=(40, 90, 170), y=0.1):
    """Thuyền nhỏ có buồm."""
    R, Q = _Q(x, z, yaw, y)
    return [Part(Q([0, 0.6, 0]), (3.0, 1.2, 8.0), mau2, R, shape="rbox", rad=0.5),
            Part(Q([0, 1.25, 0]), (3.2, 0.25, 8.2), mau, R, shape="rbox", rad=0.1),
            Part(Q([0, 4.6, 0.6]), (0.22, 7.0, 0.22), (120, 90, 60), R, shape="cylinder", mat="Wood"),
            Part(Q([0, 4.6, -1.0]), (0.08, 5.6, 3.0), (250, 248, 240), R, mat="Fabric")]

def da_bien(x, z, s=1.0, y=0.0, seed=None):
    rng = np.random.default_rng(seed if seed is not None else int(abs(x * 3 + z * 17)) % 7919); out = []
    for i in range(4):
        r = rng.uniform(1.2, 2.4) * s; o = rng.normal(0, 1, 2) * 1.2 * s
        out.append(Part((x + o[0], y + r * 0.3, z + o[1]), (r * 1.3, r * 0.8, r), _sh((128, 120, 112), rng.uniform(0.85, 1.1)), shape="ball", mat="Slate"))
    return out

def BIEN(thuyen_xa=True, chu_du=((214, 52, 48), (250, 250, 245))):
    """Bãi biển. Dùng ground="Sand", Lighting("day") hoặc ANH_SANG["bien"]. Biển từ z≈-16 trở ra xa (mép sóng z≈-16).
    Nhân vật: trên cát quanh (0, 0, -6) (khoảng trống x -6..6, z -12..0). Máy đặt z>0 nhìn về -z để thấy biển phía sau."""
    P = [Part((0, 0.04, -316), (900, 0.12, 600), (46, 128, 170), mat="Water", shadow=False),          # mặt biển
         Part((0, 0.03, -13.5), (900, 0.06, 5.5), CAT_UOT, mat="Sand", shadow=False)]                 # cát ướt mép nước
    rng = np.random.default_rng(4)
    for i in range(40):                                                                             # bọt sóng
        x0 = -200 + i * 10 + rng.uniform(-2, 2)
        P.append(Part((x0, 0.12, -16.2 + rng.uniform(-0.5, 0.5)), (rng.uniform(6, 11), 0.08, rng.uniform(0.6, 1.1)),
                      (246, 248, 248), shape="rbox", rad=0.03, mat="Snow", shadow=False))
        P.append(Part((x0 + 4, 0.1, -24 + rng.uniform(-1.5, 1.5)), (rng.uniform(4, 8), 0.06, 0.4), (220, 236, 240), shape="rbox", rad=0.02, shadow=False))
    P += cay_dua(-8.5, -10, 1.2, nghieng=14, huong=50) + cay_dua(9.5, -12, 1.3, nghieng=12, huong=-60)
    P += cay_dua(-14, -2, 1.05, nghieng=18, huong=70) + cay_dua(16, -5, 1.15, nghieng=10, huong=-90) + cay_dua(-26, -8, 1.3, nghieng=8, huong=30)
    P += du_bien(6.8, -1.5, *chu_du) + khan_tam(6.5, 1.0, yaw=8) + khan_tam(-6.5, 3.0, yaw=-12, mau=((240, 180, 40), (230, 70, 90)))
    P += lau_dai_cat(-4.6, -0.5, 0.7) + choi_cuu_ho(-17, -13, yaw=25) + da_bien(13, -17.5, 1.1) + da_bien(-12, -18, 0.8)
    P += [Part((3.4, 0.75, 1.5), (1.5,) * 3, (240, 70, 60), shape="ball", mat="Plastic"),                 # bóng bãi biển
          Part((3.4, 0.75, 1.5), (1.52, 0.5, 1.52), (250, 250, 245), shape="ball", mat="Plastic")]
    for i, xb in enumerate((-22, -7, 8, 24)): P.append(Part((xb, 0.35, -42), (0.9,) * 3, (230, 60, 40) if i % 2 else (250, 250, 245), shape="ball"))
    if thuyen_xa: P += thuyen(16, -70, yaw=70) + thuyen(-24, -120, yaw=-40, mau2=(200, 60, 50))
    P += [Part((-150, -14, -420), (140, 44, 90), (70, 120, 70), shape="ball", mat="Grass", shadow=False),        # đảo xa
          Part((160, -10, -480), (110, 32, 70), (80, 128, 78), shape="ball", mat="Grass", shadow=False)]
    return P


# ====================================================================== RỪNG
def cay_rung(x, z, s=1.0, y=0.0, mau=None, seed=None):
    """Cây rừng to: thân cao có rễ bạnh, tán xanh nhiều cụm ở trên cao."""
    rng = np.random.default_rng(seed if seed is not None else int(abs(x * 13 + z * 7)) % 10007); pal = mau or XANH
    th = (86, 62, 44); H = 13 * s
    out = [Part((x, y + H / 2, z), (1.7 * s, H, 1.7 * s), th, shape="cylinder", mat="Wood")]
    for k in range(4):                                   # rễ bạnh
        a = k * math.pi / 2 + rng.uniform(-0.3, 0.3); R = rot_y(a) @ rot_z(rad(32))
        out.append(Part((x + 0.9 * s * math.cos(a), y + 0.5 * s, z - 0.9 * s * math.sin(a)), (0.6 * s, 1.8 * s, 0.6 * s), _sh(th, 0.92), R, shape="cylinder", mat="Wood"))
    for sg in (-1, 1):
        out.append(Part((x + 1.4 * s * sg, y + H * 0.78, z), (0.55 * s, 3.2 * s, 0.55 * s), th, rot_z(rad(-40 * sg)), shape="cylinder", mat="Wood"))
    base = pal[rng.integers(len(pal))]
    for i in range(10):
        r = rng.uniform(3.2, 4.8) * s; o = rng.normal(0, 1, 3) * np.array([2.3, 1.0, 2.3]) * s
        c = tuple(int(np.clip(v * rng.uniform(0.85, 1.05), 0, 255)) for v in (pal[rng.integers(len(pal))] if rng.random() < 0.4 else base))
        out.append(Part((x + o[0], y + H + 1.5 * s + o[1], z + o[2]), (r, r * 0.85, r), c, shape="ball", mat="Grass"))
    return out

def nam(x, z, s=1.0, y=0.0, mau=(210, 40, 36)):
    """Cây nấm mũ đỏ chấm trắng."""
    out = [Part((x, y + 0.45 * s, z), (0.45 * s, 0.9 * s, 0.45 * s), (240, 232, 214), shape="cylinder"),
           Part((x, y + 0.95 * s, z), (1.3 * s, 0.7 * s, 1.3 * s), mau, shape="ball")]
    for k in range(5):
        a = k * 1.26; out.append(Part((x + 0.4 * s * math.cos(a), y + 1.15 * s, z + 0.4 * s * math.sin(a)), (0.2 * s, 0.1 * s, 0.2 * s), (250, 250, 245), shape="ball"))
    return out

def khuc_go(x, z, yaw=0.0, L=6.0, r=0.8, y=0.0):
    """Khúc gỗ đổ nằm ngang (có rêu)."""
    R = rot_y(rad(yaw)) @ rot_z(math.pi / 2)
    return [Part((x, y + r, z), (2 * r, L, 2 * r), (110, 78, 52), R, shape="cylinder", mat="Wood"),
            Part((x, y + 1.75 * r, z), (L * 0.7, 0.25, 1.1 * r), (84, 130, 60), rot_y(rad(yaw)), shape="rbox", rad=0.1, mat="Grass")]

def duong_mon(diem, rong=4.2, mau=(132, 102, 72), y=0.03):
    """Đường mòn đất qua các điểm (x, z): chuỗi đĩa đất chồng lên nhau."""
    out = []
    for (x0, z0), (x1, z1) in zip(diem[:-1], diem[1:]):
        n = max(2, int(math.hypot(x1 - x0, z1 - z0) / (rong * 0.45)))
        for i in range(n):
            u = i / n; out.append(Part((x0 + (x1 - x0) * u, y, z0 + (z1 - z0) * u), (rong, 0.06, rong), mau, shape="cylinder", mat="Sand", shadow=False))
    return out

MON_RUNG = [(0, 12), (0, 0), (-2, -10), (2, -22), (-3, -36), (1, -52), (-4, -75), (0, -100)]

def RUNG(nam_do=True, seed=7):
    """Rừng xanh có đường mòn đất chạy vào sâu. Dùng ground="LeafyGrass", ANH_SANG["rung"] (sương xanh, nắng xuyên tán).
    Nhân vật: trên đường mòn quanh (0, 0, -6) (khoảng trống bán kính ~6). Máy z>0 nhìn về -z dọc đường mòn."""
    P = duong_mon(MON_RUNG)
    rng = np.random.default_rng(seed)
    def xa_mon(x, z):
        return min(abs(x - np.interp(-z, [-p[1] for p in MON_RUNG], [p[0] for p in MON_RUNG])), 99)
    dat = []
    tries = 0
    while len(dat) < 46 and tries < 2000:
        tries += 1
        x = rng.uniform(-60, 60); z = rng.uniform(-120, 8)
        if xa_mon(x, z) < 7 or math.hypot(x, z + 6) < 9: continue
        if any(math.hypot(x - a, z - b) < 7.5 for a, b, _ in dat): continue
        dat.append((x, z, rng.random()))
    for x, z, r in dat:
        if r < 0.55: P += cay_rung(x, z, rng.uniform(0.9, 1.3))
        elif r < 0.8: P += cay_thong(x, z, rng.uniform(1.6, 2.4), mau=(40, 92, 56))
        else: P += cay_thu(x, z, rng.uniform(1.0, 1.3), mau=XANH)
    for i in range(26):                                   # bụi cây, đá rêu, hoa dọc đường
        z = rng.uniform(-60, 6); x = np.interp(-z, [-p[1] for p in MON_RUNG], [p[0] for p in MON_RUNG]) + rng.choice([-1, 1]) * rng.uniform(4, 9)
        if math.hypot(x, z + 6) < 6: continue
        k = i % 3
        if k == 0: P += bui_cay(x, z, rng.uniform(0.7, 1.1), mau=(60, 120, 58))
        elif k == 1: P.append(Part((x, 0.4, z), (rng.uniform(1.4, 2.4), 1.1, rng.uniform(1.2, 2.0)), (118, 124, 108), shape="ball", mat="Slate"))
        else:
            for j in range(4):
                P.append(Part((x + rng.uniform(-1, 1), 0.35, z + rng.uniform(-1, 1)), (0.35,) * 3, [(250, 230, 90), (240, 120, 160), (250, 250, 250)][j % 3], shape="ball"))
    P += khuc_go(-7.5, -12, yaw=20) + khuc_go(8, -26, yaw=-30, L=8, r=1.0)
    if nam_do: P += nam(-4.8, -4.0, 0.9) + nam(-5.6, -3.2, 0.6) + nam(6.5, -9.5, 1.1) + nam(5.6, -2.0, 0.7, mau=(230, 150, 40))
    P += doi(-90, -180, 80, 30, mau=(52, 100, 60)) + doi(80, -200, 90, 34, mau=(46, 92, 56))
    return P


# ====================================================================== PHỐ ĐÊM
def bien_neon(x, y, z, yaw, text, mau=(255, 70, 160), w=6.0, h=1.6):
    """Biển hiệu neon phát sáng (chữ neon trên nền tối, viền ống neon, có đèn chiếu ra xung quanh)."""
    R = rot_y(rad(yaw)); c = np.array([x, y, z], float); Q = lambda l: c + R @ np.array(l, float)
    img = bang_chu(text, int(200 * w), int(200 * h), (18, 14, 26), _sh(mau, 1.15), (), _rgb(mau))
    out = [Part(Q([0, 0, 0]), (w, h, 0.2), (18, 14, 26), R, decal=img, emissive=0.9)]
    for dy in (-h / 2 - 0.1, h / 2 + 0.1): out.append(Part(Q([0, dy, 0.12]), (w + 0.3, 0.12, 0.12), mau, R, mat="Neon", shadow=False))
    for dx in (-w / 2 - 0.1, w / 2 + 0.1): out.append(Part(Q([dx, 0, 0.12]), (0.12, h + 0.3, 0.12), mau, R, mat="Neon", shadow=False))
    out.append(Part(Q([0, 0, 1.2]), (0.1, 0.1, 0.1), mau, R, mat="Neon", shadow=False, light=(mau, 14, 1.6)))
    return out

def day_den(x0, x1, z, y=9.8, vong=1.6, n=18, mau=((255, 210, 120), (255, 120, 120), (140, 200, 255), (160, 255, 160))):
    """Dây đèn bóng nhỏ căng ngang phố từ x0 tới x1 ở độ sâu z (võng xuống ở giữa)."""
    out = [Part(((x0 + x1) / 2, y - vong * 0.55, z), (abs(x1 - x0), 0.05, 0.05), (30, 30, 30), shadow=False)]
    for i in range(n + 1):
        u = i / n; x = x0 + (x1 - x0) * u; yy = y - vong * 4 * u * (1 - u)
        out.append(Part((x, yy, z), (0.32,) * 3, mau[i % len(mau)], shape="ball", mat="Neon", emissive=2.0, shadow=False))
    return out

def vung_nuoc(x, z, w=4.0, d=2.5, y=0.21):
    """Vũng nước sau mưa trên mặt đường (phản chiếu trời)."""
    return [Part((x, y, z), (w, 0.02, d), (30, 36, 48), shape="cylinder", mat="Water", shadow=False)]

def PHO_DEM(ten_cua_hang=("TIỆM BÁNH", "TẠP HÓA"), mua=True):
    """Phố chính ban đêm: cửa sổ sáng, đèn lồng bật, biển neon, dây đèn, vũng nước. Dùng Lighting("night") hoặc ANH_SANG["dem"].
    Nhân vật như PHO: trên đường z≈-14..-18 (y = 0,2). Nên đặt nhân vật gần một đèn (x≈-8 hoặc 13) để mặt sáng."""
    P = PHO(dem=True, ten_cua_hang=ten_cua_hang)
    P += bien_neon(-12, 12.6, -26.6, 0, "MỞ CỬA", (255, 70, 160), w=5.0, h=1.3) + bien_neon(23, 12.6, -26.6, 0, "24/7", (70, 220, 255), w=3.4, h=1.3)
    P += bien_neon(-24, 10.8, 8.6, 180, "KARAOKE", (180, 90, 255), w=5.4, h=1.3)
    P += day_den(-30, -8, -19.5) + day_den(13, 30, -19.5)
    if mua:
        for x, z, w, d in ((-6, -12, 5, 2.6), (4, -16.5, 3.4, 2.0), (16, -11, 6, 2.8), (-20, -15, 4, 2.2), (9, -6.5, 3.0, 1.8)): P += vung_nuoc(x, z, w, d)
    return P


# ====================================================================== BACKROOMS LEVEL 0 (mô hình .glb của kênh)
BACKROOMS_GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "boi_canh", "backrooms_level0.glb")


def _chop(ten, t, nhanh=1.0):
    """Đèn hỏng chập chờn: phần lớn thời gian sáng, thỉnh thoảng tắt vụt vài nhịp. Trả hệ số sáng 0..1."""
    h = (sum(map(ord, ten)) * 0.6180339) % 1.0
    tt = t * nhanh + h * 17.0
    cyc = (tt % 2.3) / 2.3
    if cyc < 0.10: return 0.0 if (int(tt * 30) % 3) else 0.65                  # chớp tắt nhanh
    if 0.47 < cyc < 0.52: return 0.15
    return 0.92 + 0.08 * math.sin(tt * 61.0)


def BACKROOMS(t=0.0, chap_chon=True, tat=(), sang=1.0, mo_tran=False, nang_texture=0.42):
    """Backrooms Level 0: phòng vàng 96 x 72 stud, trần 11,6 stud, tâm sàn ở gốc tọa độ, 2 cột giữa sảnh (x≈-9 và 8, z≈2),
    vách so le tạo đường chạy vòng; 37 cụm đèn huỳnh quang (6 tắt sẵn, 8 đèn hỏng chập chờn theo t, 3 đèn mờ).
    Mặt bằng: assets/boi_canh/backrooms_plan.jpg. Nhân vật đứng trên sàn y = 0. Ánh sáng: anh_sang("backrooms"); tắt hết đèn: anh_sang("backrooms_toi").
      t           giây (đèn hỏng chập chờn theo t; chap_chon=False để đứng yên)
      tat         tên đèn cần tắt, vd {"Light_12", "Light_13"} (tắt dần từng đèn: tăng dần tập này theo t), hoặc "het" = tắt hết
      sang        nhân độ sáng mọi đèn (0,3 = mờ, rợn)
      mo_tran     True = bỏ trần (chỉ để nhìn từ trên cao)
    Danh sách đèn và vị trí: den_backrooms()."""
    import mo_hinh as MH

    def bo(b):
        if mo_tran and (b["duong"][1:2] == ["05_Ceiling"] or "Ceiling" in "/".join(b["duong"])): return True
        return False

    def vl(b):
        v = b["vl"]
        if b["tex"] is not None:                       # texture đã nướng sẵn ánh sáng: tự sáng một phần để giữ màu gốc
            toi = 0.1 if tat == "het" else 1.0                      # tắt hết đèn: tường, thảm chìm vào tối (chỉ còn mắt quái vật sáng)
            return dict(mat={"carpet": "Fabric", "tile": "Concrete"}.get(v, "Plastic"), emissive=nang_texture * sang ** 0.5 * toi)
        if v.startswith("Diffuser"):
            k = {"Diffuser": 1.0, "Diffuser_Dim": 0.55, "Diffuser_Failing": 0.9}[v] * sang
            if v == "Diffuser_Failing" and chap_chon: k *= _chop(b["ten"], t)
            if tat == "het" or b["ten"] in tat: k = 0.0
            if k <= 0.02: return dict(mat="SmoothPlastic", emissive=0.0, col=(120, 112, 86))
            return dict(mat="Neon", emissive=1.7 * k, light=((255, 236, 190), 24, 1.05 * k), shadow=False)
        if v == "Unlit": return dict(mat="SmoothPlastic", emissive=0.0)
        if v in ("Brass", "Socket"): return dict(mat="Metal")
        return dict(mat="SmoothPlastic", emissive=0.08 * sang * (0.1 if tat == "het" else 1.0))
    return MH.canh(BACKROOMS_GLB, bo=bo, vat_lieu=vl)


def den_backrooms():
    """[(tên, (x, y, z), loại)] của 37 đèn: loại Diffuser / Diffuser_Dim / Diffuser_Failing / Unlit (tắt sẵn)."""
    import mo_hinh as MH
    return [(b["ten"], tuple(np.round(b["T"] + b["R"] @ b["tam"], 2)), b["vl"]) for b in MH.nap(BACKROOMS_GLB)
            if b["vl"].startswith("Diffuser") or b["vl"] == "Unlit"]


# ====================================================================== ánh sáng gợi ý cho bối cảnh mới
def anh_sang(ten):
    """Lighting hợp với bối cảnh: "bien" (nắng biển trong, trời xanh), "rung" (nắng xuyên tán, sương xanh), "dem" (đêm phố),
    "backrooms" (phòng vàng kín, chỉ có đèn huỳnh quang), "backrooms_toi" (Backrooms tắt hết đèn, đi cùng BACKROOMS(tat="het"))."""
    from rbx3d import Lighting
    if ten == "bien":
        return Lighting("day", sun_dir=(0.35, 0.8, 0.5), hor=(196, 224, 246), zen=(40, 120, 215), haze=0.0025, haze_start=60, sat=1.12, clouds=0.45, exposure=0.88)
    if ten == "rung":
        return Lighting("day", sun_dir=(0.42, 0.82, 0.38), sun_k=2.8, sky_amb=(140, 185, 150), sky_k=0.6, gnd_amb=(90, 110, 70),
                        hor=(178, 210, 186), zen=(70, 130, 170), haze=0.016, haze_start=14, sat=1.05, clouds=0.5)
    if ten == "dem":
        return Lighting("night", exposure=1.45)
    if ten == "backrooms":                              # trong nhà kín, đèn huỳnh quang vàng, không nắng
        return Lighting("indoor", sun_k=0.05, sky_amb=(255, 232, 170), sky_k=0.16, gnd_amb=(190, 160, 90), gnd_k=0.18,
                        zen=(120, 108, 70), hor=(150, 136, 88), sky_k2=1.0, clouds=0.0, stars=0.0,
                        haze=0.008, haze_start=14, exposure=1.0, sat=1.05)
    if ten == "backrooms_toi":                          # Backrooms tắt hết đèn: dùng với BACKROOMS(tat="het"); chỉ mắt, răng quái vật sáng
        return Lighting("indoor", sun_k=0.0, sky_amb=(150, 135, 100), sky_k=0.03, gnd_amb=(110, 95, 60), gnd_k=0.03,
                        zen=(20, 18, 12), hor=(26, 23, 15), sky_k2=0.2, clouds=0.0, stars=0.0,
                        haze=0.02, haze_start=6, exposure=1.0, sat=1.0)
    raise ValueError(ten)
