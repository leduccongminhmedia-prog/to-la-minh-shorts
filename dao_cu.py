"""dao_cu.py - thư viện đạo cụ dựng sẵn cho phim người hộp: gọi tên là có, đúng tỉ lệ với Minh (cao ~5,4 stud; 1 m ≈ 3,1 stud).

    import dao_cu as DC
    P += DC.sofa(0, -6, yaw=0)                       # mọi hàm: (x, z, yaw=0, y=0, s=1, ...) -> list Part, mặt trước hướng +z
    P += DC.lay("tu_lanh", 4, -7, yaw=-20)           # gọi theo tên (DC.DANH_SACH: tên -> nhóm, mô tả)
    P += cd.minh_dong(M0, "dung_tho", t, holdR=cd.do_vat("tra_sua"))   # đồ cầm tay mới: xem CAM_TAY

Nhóm (xem assets/bang_dao_cu.jpg):
  trong nhà   sofa, tivi, tu_lanh, bep, ban_an, den_ban, quat, laptop, tu_quan_ao, cua_ra_vao, bon_cau, dong_ho_bao_thuc, cay_noel
  đường phố   xe_may, xe_dap, den_giao_thong, bien_bao, tram_xe_buyt, atm, cot_dien, xe_day_hang, xe_banh_mi
  tiền, cửa hàng  quay_thu_ngan, ke_hang, tien_giay, bao_tien, ruong_bau, ket_sat, hop_qua
  đồ ăn       tra_sua, bat_pho, banh_kem, pizza, ga_ran, banh_mi
  trường, thể thao  cap_sach, chong_sach, bong_da, cup_vang
  kỳ ảo, cú lật  cong_dich_chuyen, ufo, robot, den_than, qua_cau_pha_le, ten_lua
Đồ cầm tay mới (CAM_TAY, dùng qua cd.do_vat(tên)): tra_sua, tien, chia_khoa, cup, banh_mi, dui_ga, den_pin, o, micro, the.
Mọi đạo cụ dùng được với hu_hong.lam_hong() (bản hỏng), va_cham (chặn người đi xuyên) và tuong_phan (báo trùng màu).
Đồ ăn, tiền, cúp to hơn đời thật một chút để đọc được trên màn hình điện thoại (kiểu Roblox)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rbx3d import Part, rot_x, rot_y, rot_z, rad, _look

I3 = np.eye(3)
X90 = rot_x(math.pi / 2)            # trục y của khối -> nằm theo z
Z90 = rot_z(math.pi / 2)            # trục y của khối -> nằm theo x (bánh xe, trục ngang)
FD = "/usr/share/fonts/opentype/inter/"
GO = (150, 100, 62); GO_SAM = (96, 64, 42); KIM_LOAI = (150, 154, 162); DEN = (32, 32, 36); TRANG = (236, 236, 232)
VANG = (255, 200, 48)
_DC = {}


class _K:
    """Bộ gom Part theo khung của đạo cụ (gốc ở chân, +z = mặt trước, đơn vị stud trước khi nhân s)."""
    def __init__(self, x, z, yaw=0.0, y=0.0, s=1.0):
        self.R = rot_y(rad(yaw)); self.c = np.array([x, y, z], float); self.k = float(s); self.out = []

    def __call__(self, c, size, col, R=None, **kw):
        k = self.k
        for a in ("rad", "bevel"):
            if a in kw: kw[a] = kw[a] * k
        if "light" in kw and kw["light"]:
            cl, rg, br = kw["light"]; kw["light"] = (cl, rg * k, br)
        self.out.append(Part(self.c + self.R @ (np.asarray(c, float) * k), np.asarray(size, float) * k, col,
                             self.R @ (I3 if R is None else R), **kw))
        return self

    def ong(self, a, b, d, col, **kw):
        """Thanh tròn nối điểm a -> b (đường kính d)."""
        a = np.asarray(a, float); b = np.asarray(b, float); v = b - a; L = float(np.linalg.norm(v))
        return self((a + b) / 2, (d, L, d), col, _look(v), shape="cylinder", **kw)


def _anh_chu(text, w=600, h=300, bg=(30, 30, 34), fg=(255, 255, 255), font="InterDisplay-Black", vien=None, tron=False):
    key = (text, w, h, bg, fg, font, vien, tron)
    if key in _DC: return _DC[key]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if tron: d.ellipse((4, 4, w - 4, h - 4), fill=bg + (255,), outline=(vien or bg) + (255,), width=max(6, w // 18))
    elif bg: d.rectangle((0, 0, w, h), fill=bg + (255,), outline=(vien + (255,)) if vien else None, width=max(6, h // 14))
    lines = text.split("\n"); fs = int(h * 0.62 / len(lines))
    while fs > 10:
        f = ImageFont.truetype(FD + font + ".otf", fs)
        if max(f.getlength(l) for l in lines) < w * 0.84: break
        fs -= 2
    for i, l in enumerate(lines):
        d.text((w / 2, h / 2 + (i - (len(lines) - 1) / 2) * fs * 1.1), l, font=f, fill=fg + (255,), anchor="mm")
    a = np.array(im); _DC[key] = a
    import kiem_hinh; kiem_hinh.dang_ky_chu(a, text)
    return a


def _man_hinh(kieu="troi", w=480, h=270, chu=None, seed=0):
    """Ảnh màn hình (tivi, laptop, ATM): troi | tin_tuc | xanh | game | nhieu (nhiễu sóng, seed đổi hạt) | chu_do (nền đen, chữ đỏ to)."""
    key = ("mh", kieu, w, h, chu, seed)
    if key in _DC: return _DC[key]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    if kieu == "troi":
        for y in range(h): d.line((0, y, w, y), fill=(int(70 + 90 * y / h), int(140 + 60 * y / h), 230, 255))
        d.ellipse((w * 0.68, h * 0.12, w * 0.86, h * 0.44), fill=(255, 230, 120, 255))
        d.polygon([(0, h), (w * 0.35, h * 0.55), (w * 0.7, h)], fill=(80, 150, 80, 255))
    elif kieu == "tin_tuc":
        d.rectangle((0, 0, w, h), fill=(20, 40, 90, 255)); d.rectangle((0, h * 0.72, w, h), fill=(200, 30, 40, 255))
        d.ellipse((w * 0.36, h * 0.12, w * 0.64, h * 0.62), fill=(234, 190, 150, 255))
    elif kieu == "nhieu":                                     # nhiễu sóng trắng đen kiểu tivi mất tín hiệu
        rng = np.random.default_rng(seed)
        n = rng.integers(40, 235, (h // 3 + 1, w // 3 + 1)).astype(np.uint8)
        n = (n.astype(np.int16) + rng.integers(-30, 30, (h // 3 + 1, 1))).clip(0, 255).astype(np.uint8)   # vệt ngang
        g = np.repeat(np.repeat(n, 3, 0), 3, 1)[:h, :w]
        im = Image.fromarray(np.dstack([g, g, (g * 1.04).clip(0, 255).astype(np.uint8), np.full_like(g, 255)]), "RGBA"); d = ImageDraw.Draw(im)
    elif kieu == "chu_do":                                    # nền đen, chữ đỏ (tin nhắn rùng rợn trên màn hình)
        d.rectangle((0, 0, w, h), fill=(6, 4, 6, 255))
        if chu:
            lines = chu.split("\n"); fs = int(h * 0.7 / len(lines))
            while fs > 10:
                f = ImageFont.truetype(FD + "InterDisplay-Black.otf", fs)
                if max(f.getlength(l) for l in lines) < w * 0.86: break
                fs -= 2
            for i, l in enumerate(lines):
                d.text((w / 2, h / 2 + (i - (len(lines) - 1) / 2) * fs * 1.1), l, font=f, fill=(235, 30, 36, 255), anchor="mm")
        a = np.array(im); _DC[key] = a
        import kiem_hinh; kiem_hinh.dang_ky_chu(a, chu or "")
        return a
    elif kieu == "game":
        d.rectangle((0, 0, w, h), fill=(30, 20, 60, 255))
        for i in range(8): d.rectangle((i * w / 8 + 6, h * 0.7, i * w / 8 + w / 8 - 6, h), fill=(80 + 20 * i, 200, 120, 255))
        d.rectangle((w * 0.45, h * 0.45, w * 0.55, h * 0.7), fill=(255, 210, 60, 255))
    else:
        d.rectangle((0, 0, w, h), fill=(40, 110, 200, 255))
    if chu:
        f = ImageFont.truetype(FD + "InterDisplay-Black.otf", int(h * 0.2))
        d.text((w / 2, h * 0.86 if kieu == "tin_tuc" else h / 2), chu, font=f, fill=(255, 255, 255, 255), anchor="mm")
    a = np.array(im); _DC[key] = a
    if chu:
        import kiem_hinh; kiem_hinh.dang_ky_chu(a, chu)
    return a


# ============================================================================ TRONG NHÀ
def sofa(x, z, yaw=0.0, y=0.0, s=1.0, mau=(70, 92, 140)):
    K = _K(x, z, yaw, y, s); m2 = tuple(int(v * 0.85) for v in mau)
    K((0, 0.75, 0), (6.4, 1.0, 2.6), m2, mat="Fabric", bevel=0.08)
    for sx in (-1.5, 1.5): K((sx, 1.5, 0.15), (2.95, 0.55, 2.25), mau, shape="rbox", rad=0.22, mat="Fabric")
    K((0, 2.2, -1.0), (6.4, 2.2, 0.7), mau, shape="rbox", rad=0.25, mat="Fabric")
    for sx in (-3.0, 3.0): K((sx, 1.45, 0), (0.75, 1.9, 2.6), m2, shape="rbox", rad=0.25, mat="Fabric")
    for sx in (-2.9, 2.9):
        for sz in (-1.0, 1.0): K((sx, 0.12, sz), (0.3, 0.25, 0.3), GO_SAM, mat="Wood")
    return K.out


def tivi(x, z, yaw=0.0, y=0.0, s=1.0, bat=True, man="troi", chu=None, ke=True, seed=0, sang=0.75, den=None):
    """Tivi trên kệ. bat: bật (màn sáng). man: troi | tin_tuc | game | xanh | nhieu | chu_do; chu: chữ trên màn; seed: hạt nhiễu.
    sang: độ phát sáng màn; den=(màu, tầm, độ sáng): màn hắt ánh sáng ra phòng (cảnh đêm)."""
    K = _K(x, z, yaw, y, s); y0 = 0.0
    if ke:
        K((0, 0.8, 0), (5.6, 1.6, 1.6), GO, mat="WoodPlanks", bevel=0.04)
        for sx in (-1.4, 1.4): K((sx, 0.8, 0.81), (2.6, 1.3, 0.04), GO_SAM, mat="Wood")
        y0 = 1.6
    K((0, y0 + 0.08, 0), (1.4, 0.16, 0.8), DEN, mat="Metal")
    K((0, y0 + 0.45, -0.1), (0.3, 0.7, 0.2), DEN, mat="Metal")
    K((0, y0 + 2.2, 0), (4.9, 2.9, 0.25), (20, 20, 24), shape="rbox", rad=0.06, mat="Plastic")
    if bat: K((0, y0 + 2.2, 0.13), (4.6, 2.6, 0.03), (255, 255, 255), mat="SmoothPlastic", decal=_man_hinh(man, chu=chu, seed=seed), emissive=sang,
              **({"light": den} if den else {}))
    else: K((0, y0 + 2.2, 0.13), (4.6, 2.6, 0.03), (12, 14, 18), mat="Glass")
    return K.out


def tu_lanh(x, z, yaw=0.0, y=0.0, s=1.0, mau=(214, 218, 222)):
    K = _K(x, z, yaw, y, s)
    K((0, 3.0, 0), (2.5, 6.0, 2.3), mau, shape="rbox", rad=0.15, mat="Metal")
    K((0, 4.15, 1.16), (2.4, 0.05, 0.04), (90, 94, 100), mat="Metal")
    for yy, h in ((5.0, 1.1), (2.8, 1.8)): K((0.95, yy, 1.24), (0.16, h, 0.16), (170, 174, 180), shape="cylinder", mat="Metal")
    K((-0.6, 5.3, 1.17), (0.5, 0.35, 0.02), (60, 140, 220), emissive=0.5)
    return K.out


def bep(x, z, yaw=0.0, y=0.0, s=1.0, mau=(236, 232, 224), noi=True):
    """Tủ bếp + mặt đá + bếp ga 2 họng (+ nồi)."""
    K = _K(x, z, yaw, y, s)
    K((0, 1.4, 0), (6.4, 2.8, 2.2), mau, mat="WoodPlanks", bevel=0.04)
    for sx in (-2.1, 0.0, 2.1):
        K((sx, 1.3, 1.11), (1.9, 2.2, 0.05), tuple(int(v * 0.94) for v in mau), mat="Wood")
        K((sx + 0.65, 1.9, 1.15), (0.1, 0.6, 0.08), KIM_LOAI, mat="Metal")
    K((0, 2.9, 0), (6.6, 0.2, 2.4), (58, 56, 60), mat="Marble")
    K((1.4, 3.05, 0), (2.8, 0.12, 1.6), DEN, mat="Metal")
    for sx in (0.75, 2.05):
        K((sx, 3.13, 0), (0.9, 0.05, 0.9), (60, 60, 64), shape="cylinder", mat="Metal")
        K((sx, 3.15, 0), (0.6, 0.03, 0.6), (70, 130, 255), shape="cylinder", mat="Neon", emissive=0.8)
    if noi:
        K((0.75, 3.75, 0), (1.3, 1.1, 1.3), (180, 184, 190), shape="cylinder", mat="Metal")
        for sx in (-0.75, 0.75): K((0.75 + sx, 4.05, 0), (0.3, 0.12, 0.2), DEN, mat="Plastic")
    K((-1.6, 3.2, 0), (1.6, 0.25, 1.1), (190, 194, 200), mat="Metal")
    return K.out


def ban_an(x, z, yaw=0.0, y=0.0, s=1.0, mau=GO, w=6.0, d=3.4, khan=True):
    K = _K(x, z, yaw, y, s)
    K((0, 2.6, 0), (w, 0.25, d), mau, mat="WoodPlanks", bevel=0.04)
    for sx in (-1, 1):
        for sz in (-1, 1): K((sx * (w / 2 - 0.35), 1.25, sz * (d / 2 - 0.35)), (0.3, 2.5, 0.3), GO_SAM, mat="Wood")
    if khan: K((0, 2.74, 0), (w * 0.4, 0.02, d + 0.1), (200, 60, 60), mat="Fabric")
    return K.out


def den_ban(x, z, yaw=0.0, y=0.0, s=1.0, mau=(40, 120, 90), bat=True):
    """Đèn bàn (đặt lên bàn: y = mặt bàn)."""
    K = _K(x, z, yaw, y, s)
    K((0, 0.06, 0), (0.9, 0.12, 0.9), mau, shape="cylinder", mat="Metal")
    K.ong((0, 0.1, 0), (0, 1.3, 0.3), 0.1, KIM_LOAI, mat="Metal")
    K.ong((0, 1.3, 0.3), (0, 1.5, 0.9), 0.1, KIM_LOAI, mat="Metal")
    K((0, 1.35, 1.0), (0.9, 0.5, 0.9), mau, shape="cylinder", mat="Metal")
    K((0, 1.12, 1.0), (0.5, 0.15, 0.5), (255, 240, 200) if bat else (200, 200, 190), shape="ball", mat="Neon" if bat else "Glass",
      light=((255, 220, 170), 10, 1.4) if bat else None, shadow=False)
    return K.out


def quat(x, z, yaw=0.0, y=0.0, s=1.0, mau=(60, 150, 210), quay=0.0):
    """Quạt cây. quay: góc cánh (độ), tăng theo t để cánh quay (vd. quay=900*t)."""
    K = _K(x, z, yaw, y, s)
    K((0, 0.1, 0), (1.6, 0.2, 1.6), (230, 230, 230), shape="cylinder", mat="Plastic")
    K((0, 2.0, 0), (0.18, 3.8, 0.18), (230, 230, 230), shape="cylinder", mat="Plastic")
    K((0, 4.0, -0.25), (0.7, 0.7, 0.9), (230, 230, 230), shape="rbox", rad=0.25, mat="Plastic")
    K((0, 4.0, 0.3), (2.6, 0.08, 2.6), (220, 224, 230), X90, shape="cylinder", mat="Metal")      # lồng quạt
    for i in range(3):
        a = math.radians(quay + i * 120)
        K((0.6 * math.cos(a), 4.0 + 0.6 * math.sin(a), 0.36), (1.1, 0.5, 0.05), mau, rot_z(a), shape="rbox", rad=0.2, mat="Plastic")
    K((0, 4.0, 0.4), (0.35, 0.1, 0.35), mau, X90, shape="cylinder", mat="Plastic")
    return K.out


def laptop(x, z, yaw=0.0, y=0.0, s=1.0, mau=(70, 72, 80), mo=105.0, man="xanh", chu=None):
    """Laptop đặt trên bàn (y = mặt bàn). mo: góc mở màn (độ)."""
    K = _K(x, z, yaw, y, s)
    K((0, 0.06, 0), (2.0, 0.12, 1.4), mau, shape="rbox", rad=0.04, mat="Metal")
    K((0, 0.125, 0.1), (1.7, 0.01, 0.8), (40, 40, 44))
    Rm = rot_x(-math.radians(mo - 90)); hinge = np.array([0, 0.12, -0.7])
    K(hinge + Rm @ np.array([0, 0.65, 0]), (2.0, 1.3, 0.08), mau, Rm, shape="rbox", rad=0.04, mat="Metal")
    K(hinge + Rm @ np.array([0, 0.65, 0.05]), (1.8, 1.1, 0.02), (255, 255, 255), Rm, decal=_man_hinh(man, chu=chu), emissive=0.7)
    return K.out


def tu_quan_ao(x, z, yaw=0.0, y=0.0, s=1.0, mau=(176, 130, 86), mo=0.0):
    """Tủ quần áo 2 cánh. mo: góc mở cánh phải (độ)."""
    K = _K(x, z, yaw, y, s)
    K((0, 3.6, 0), (4.4, 7.2, 2.2), mau, mat="WoodPlanks", bevel=0.05)
    K((0, 7.3, 0), (4.7, 0.25, 2.4), GO_SAM, mat="Wood")
    K((-1.1, 3.7, 1.11), (2.1, 6.6, 0.06), tuple(int(v * 1.05) for v in mau), mat="Wood")
    K((-0.25, 3.7, 1.17), (0.1, 0.9, 0.1), VANG, shape="cylinder", mat="Metal")
    Rd = rot_y(math.radians(mo)); h = np.array([2.15, 3.7, 1.11])
    K(h + Rd @ np.array([-1.05, 0, 0]), (2.1, 6.6, 0.06), tuple(int(v * 1.05) for v in mau), Rd, mat="Wood")
    K(h + Rd @ np.array([-1.9, 0, 0.06]), (0.1, 0.9, 0.1), VANG, Rd, shape="cylinder", mat="Metal")
    if mo > 5:
        for i, c in enumerate(((200, 60, 60), (60, 110, 200), (240, 200, 60))): K((0.4 + i * 0.55, 4.6, 0.2), (0.45, 2.4, 1.4), c, mat="Fabric")
    return K.out


def cua_ra_vao(x, z, yaw=0.0, y=0.0, s=1.0, mau=(150, 60, 45), mo=0.0, tuong=None):
    """Khung cửa đứng riêng (cửa 7,4 stud). mo: góc mở (độ, bản lề bên trái). tuong=(màu) thêm hai mảng tường hai bên."""
    K = _K(x, z, yaw, y, s); H = 7.4
    for sx in (-1.75, 1.75): K((sx, H / 2 + 0.1, 0), (0.4, H + 0.2, 0.6), TRANG, mat="Wood")
    K((0, H + 0.4, 0), (3.9, 0.4, 0.6), TRANG, mat="Wood")
    Rd = rot_y(-math.radians(mo)); h = np.array([-1.5, H / 2 + 0.1, 0])
    K(h + Rd @ np.array([1.5, 0, 0]), (3.0, H, 0.22), mau, Rd, mat="WoodPlanks")
    K(h + Rd @ np.array([2.6, -0.2, 0.18]), (0.25, 0.25, 0.25), VANG, Rd, shape="ball", mat="Metal")
    if tuong:
        for sx in (-6.0, 6.0): K((sx, (H + 2) / 2, 0), (8.1, H + 2, 0.5), tuong, mat="Concrete")
        K((0, H + 1.3, 0), (3.9, 1.4, 0.5), tuong, mat="Concrete")
    return K.out


def bon_cau(x, z, yaw=0.0, y=0.0, s=1.0):
    K = _K(x, z, yaw, y, s); W = (244, 244, 246)
    K((0, 0.6, 0.2), (1.2, 1.2, 1.4), W, shape="rbox", rad=0.35, mat="Ceramic")
    K((0, 1.28, 0.25), (1.5, 0.18, 1.9), W, shape="rbox", rad=0.3, mat="Ceramic")
    K((0, 2.1, -0.85), (1.7, 1.5, 0.6), W, shape="rbox", rad=0.15, mat="Ceramic")
    K((0.55, 2.7, -0.52), (0.3, 0.1, 0.15), KIM_LOAI, mat="Metal")
    return K.out


def dong_ho_bao_thuc(x, z, yaw=0.0, y=0.0, s=1.0, mau=(210, 50, 50), reng=0.0):
    """Đồng hồ báo thức (y = mặt bàn). reng: 0..1 lắc khi reo (dùng sin(t*40))."""
    K = _K(x, z, yaw, y, s); Rr = rot_z(0.15 * reng)
    face = _anh_chu("", 300, 300, bg=(250, 248, 240), vien=(40, 40, 40), tron=True)
    if ("dh_mat",) not in _DC:
        im = Image.fromarray(face.copy()); d = ImageDraw.Draw(im)
        for i in range(12):
            a = i * math.pi / 6; d.line((150 + 105 * math.sin(a), 150 - 105 * math.cos(a), 150 + 125 * math.sin(a), 150 - 125 * math.cos(a)), fill=(30, 30, 30, 255), width=8)
        d.line((150, 150, 150, 70), fill=(30, 30, 30, 255), width=12); d.line((150, 150, 215, 150), fill=(30, 30, 30, 255), width=10)
        _DC[("dh_mat",)] = np.array(im)
    K((0, 0.75, 0), (1.3, 0.5, 1.3), mau, Rr @ X90, shape="cylinder", mat="Metal")
    K((0, 0.75, 0.26), (1.1, 1.1, 0.02), (255, 255, 255), Rr, decal=_DC[("dh_mat",)])
    for sx in (-0.42, 0.42): K((sx, 1.4, 0), (0.45, 0.25, 0.45), VANG, Rr @ rot_z(-sx), shape="ball", mat="Metal")
    for sx in (-0.4, 0.4): K((sx, 0.08, 0), (0.12, 0.3, 0.12), DEN, rot_z(sx), shape="cylinder", mat="Metal")
    return K.out


def cay_noel(x, z, yaw=0.0, y=0.0, s=1.0, sang=True, seed=2):
    K = _K(x, z, yaw, y, s); rng = np.random.default_rng(seed)
    K((0, 0.6, 0), (1.6, 1.2, 1.6), (170, 40, 40), mat="Fabric", bevel=0.05)
    K((0, 1.6, 0), (0.6, 1.2, 0.6), GO_SAM, shape="cylinder", mat="Wood")
    for i, (yy, r) in enumerate(((2.6, 5.0), (3.8, 4.2), (4.9, 3.3), (5.9, 2.4), (6.8, 1.5))):
        K((0, yy, 0), (r, 1.2, r), (40, 110, 60), shape="cylinder", mat="Grass")
        for j in range(5 + 2 * (4 - i)):
            a = rng.uniform(0, 2 * math.pi); c = [(230, 50, 50), (250, 200, 50), (60, 120, 230), (240, 240, 240)][j % 4]
            K((r / 2 * 0.95 * math.sin(a), yy - 0.35, r / 2 * 0.95 * math.cos(a)), (0.32, 0.32, 0.32), c, shape="ball",
              mat="Neon" if sang and j % 3 == 0 else "Metal", emissive=0.9 if sang and j % 3 == 0 else None, shadow=False)
    K((0, 7.75, 0), (0.8, 0.8, 0.8), VANG, shape="ball", mat="Neon" if sang else "Gold", light=((255, 220, 140), 12, 1.0) if sang else None)
    return K.out


# ============================================================================ ĐƯỜNG PHỐ
def _banh(K, c, r, w, col=DEN, vanh=(180, 182, 188)):
    K(c, (2 * r, w, 2 * r), col, Z90, shape="cylinder", mat="Rubber")
    K(np.asarray(c) + np.array([0.01, 0, 0]), (1.2 * r, w * 1.04, 1.2 * r), vanh, Z90, shape="cylinder", mat="Metal")


def xe_may(x, z, yaw=0.0, y=0.0, s=1.0, mau=(200, 40, 50)):
    """Xe tay ga (mặt trước +z). Người ngồi: base ở (x, y, z - 0.6), tư thế ngoi_ghe, lift ~+0.6."""
    K = _K(x, z, yaw, y, s)
    _banh(K, (0, 0.85, 2.1), 0.85, 0.5); _banh(K, (0, 0.85, -2.0), 0.85, 0.55)
    K((0, 1.05, 0.0), (1.2, 0.3, 2.4), (40, 40, 44), mat="Rubber")
    K((0, 1.75, -1.5), (1.5, 1.4, 2.6), mau, shape="rbox", rad=0.45, mat="SmoothPlastic")
    K((0, 2.55, -1.05), (1.25, 0.38, 2.5), (30, 28, 30), shape="rbox", rad=0.18, mat="Leather")
    K((0, 2.0, 1.35), (1.35, 2.3, 0.55), mau, rot_x(-0.25), shape="rbox", rad=0.3, mat="SmoothPlastic")
    K.ong((0, 1.0, 2.1), (0, 3.3, 1.55), 0.22, (60, 60, 64), mat="Metal")
    K((0, 3.45, 1.55), (2.4, 0.2, 0.2), (40, 40, 44), Z90, shape="cylinder", mat="Rubber")
    K((0, 3.35, 1.75), (1.0, 0.55, 0.6), mau, shape="rbox", rad=0.2, mat="SmoothPlastic")
    K((0, 3.35, 2.06), (0.5, 0.3, 0.05), (255, 250, 220), mat="Glass", emissive=0.6)
    for sx in (-1, 1):
        K.ong((sx * 0.9, 3.5, 1.5), (sx * 1.0, 4.2, 1.45), 0.07, DEN, mat="Metal")
        K((sx * 1.0, 4.3, 1.45), (0.4, 0.3, 0.08), DEN, shape="rbox", rad=0.08, mat="Glass")
    K((0, 2.2, -2.85), (0.6, 0.25, 0.08), (230, 40, 40), mat="Glass", emissive=0.4)
    return K.out


def xe_dap(x, z, yaw=0.0, y=0.0, s=1.0, mau=(40, 150, 120)):
    K = _K(x, z, yaw, y, s)
    for zz in (1.75, -1.75):
        K((0, 1.1, zz), (2.2, 0.16, 2.2), DEN, Z90, shape="cylinder", mat="Rubber")
        K((0, 1.1, zz), (1.8, 0.18, 1.8), (200, 202, 206), Z90, shape="cylinder", mat="Metal")
        K((0, 1.1, zz), (0.3, 0.3, 0.3), KIM_LOAI, Z90, shape="cylinder", mat="Metal")
    p = dict(mat="Metal")
    K.ong((0, 1.1, -1.75), (0, 1.15, 0.0), 0.16, mau, **p); K.ong((0, 1.15, 0.0), (0, 2.6, -0.55), 0.16, mau, **p)
    K.ong((0, 2.4, 1.2), (0, 2.6, -0.55), 0.16, mau, **p); K.ong((0, 1.15, 0.0), (0, 2.4, 1.2), 0.16, mau, **p)
    K.ong((0, 1.1, 1.75), (0, 3.0, 1.3), 0.14, mau, **p); K.ong((0, 1.1, -1.75), (0, 2.6, -0.55), 0.12, mau, **p)
    K((0, 3.05, 1.3), (1.8, 0.14, 0.14), DEN, Z90, shape="cylinder", mat="Rubber")
    K((0, 2.85, -0.6), (0.55, 0.22, 0.95), DEN, shape="rbox", rad=0.1, mat="Leather")
    K((0, 1.15, 0.0), (0.7, 0.08, 0.7), KIM_LOAI, Z90, shape="cylinder", mat="Metal")
    return K.out


def den_giao_thong(x, z, yaw=0.0, y=0.0, s=1.0, den="do"):
    """Cột đèn giao thông. den: do | vang | xanh | tat."""
    K = _K(x, z, yaw, y, s)
    K((0, 0.2, 0), (1.0, 0.4, 1.0), (70, 72, 78), shape="cylinder", mat="Metal")
    K((0, 5.0, 0), (0.4, 9.6, 0.4), (70, 72, 78), shape="cylinder", mat="Metal")
    K((0, 10.6, 0.3), (1.4, 3.8, 1.0), (28, 30, 34), shape="rbox", rad=0.15, mat="Metal")
    for yy, ten, c in ((11.8, "do", (240, 50, 40)), (10.6, "vang", (250, 190, 40)), (9.4, "xanh", (60, 220, 110))):
        on = den == ten
        K((0, yy, 0.8), (0.85, 0.85, 0.3), c if on else tuple(int(v * 0.22) for v in c), X90, shape="cylinder",
          mat="Neon" if on else "Glass", emissive=1.4 if on else 0.0, light=(c, 10, 1.6) if on else None, shadow=False)
        K((0, yy + 0.45, 0.95), (1.0, 0.08, 0.5), (28, 30, 34), mat="Metal")
    return K.out


def bien_bao(x, z, yaw=0.0, y=0.0, s=1.0, chu="STOP", hinh="tron", mau=(210, 40, 40), mau_chu=(255, 255, 255), h=7.0):
    """Biển báo: hinh tron | vuong | tam_giac (tam_giac: viền đỏ nền vàng)."""
    K = _K(x, z, yaw, y, s)
    K((0, h / 2, 0), (0.25, h, 0.25), (150, 154, 160), shape="cylinder", mat="Metal")
    if hinh == "tron":
        K((0, h + 0.9, 0.16), (2.4, 0.08, 2.4), (255, 255, 255), X90, shape="cylinder", mat="Metal")
        K((0, h + 0.9, 0.22), (2.3, 2.3, 0.02), (255, 255, 255), decal=_anh_chu(chu, 400, 400, bg=mau, fg=mau_chu, vien=(250, 250, 250), tron=True))
    elif hinh == "tam_giac":
        im = Image.new("RGBA", (400, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.polygon([(200, 6), (394, 354), (6, 354)], fill=(220, 40, 40, 255)); d.polygon([(200, 70), (340, 320), (60, 320)], fill=(250, 200, 40, 255))
        f = ImageFont.truetype(FD + "InterDisplay-Black.otf", 110); d.text((200, 250), chu[:2], font=f, fill=(20, 20, 20, 255), anchor="mm")
        K((0, h + 0.9, 0.2), (2.6, 2.34, 0.02), (255, 255, 255), decal=np.array(im))
    else:
        K((0, h + 0.9, 0.16), (2.8, 1.8, 0.1), mau, mat="Metal")
        K((0, h + 0.9, 0.22), (2.7, 1.7, 0.02), (255, 255, 255), decal=_anh_chu(chu, 540, 340, bg=mau, fg=mau_chu, vien=(250, 250, 250)))
    return K.out


def tram_xe_buyt(x, z, yaw=0.0, y=0.0, s=1.0, ten="TRẠM XE BUÝT", mau=(40, 110, 190)):
    K = _K(x, z, yaw, y, s)
    for sx in (-3.8, 3.8): K((sx, 4.2, -1.2), (0.3, 8.4, 0.3), (160, 164, 170), mat="Metal")
    K((0, 8.5, 0), (8.6, 0.3, 3.4), mau, mat="Metal")
    K((0, 4.6, -1.3), (7.4, 6.4, 0.1), (170, 200, 215), mat="Glass")
    K((0, 1.8, -0.7), (6.0, 0.25, 1.0), GO, mat="WoodPlanks")
    for sx in (-2.5, 2.5): K((sx, 0.9, -0.7), (0.2, 1.8, 0.8), KIM_LOAI, mat="Metal")
    K((0, 7.7, 1.65), (5.0, 1.0, 0.05), (255, 255, 255), decal=_anh_chu(ten, 900, 180, bg=mau))
    return K.out


def atm(x, z, yaw=0.0, y=0.0, s=1.0, mau=(40, 90, 170), chu="ATM"):
    K = _K(x, z, yaw, y, s)
    K((0, 2.8, 0), (2.6, 5.6, 2.0), (200, 204, 210), shape="rbox", rad=0.12, mat="Metal")
    K((0, 5.0, 1.01), (2.4, 0.9, 0.05), (255, 255, 255), decal=_anh_chu(chu, 400, 150, bg=mau))
    K((0, 3.6, 0.95), (1.5, 1.1, 0.15), (255, 255, 255), rot_x(0.2), decal=_man_hinh("xanh", 300, 220, "XIN CHÀO"), emissive=0.6)
    K((0, 2.6, 1.1), (1.6, 0.15, 0.6), (60, 62, 66), mat="Metal")
    for i in range(3):
        for j in range(3): K((-0.35 + 0.35 * i, 2.71, 0.95 + 0.15 * j), (0.22, 0.06, 0.1), (220, 220, 224), mat="Plastic")
    K((0.55, 2.2, 1.02), (0.6, 0.08, 0.06), DEN, mat="Plastic")
    K((0, 1.65, 1.02), (1.2, 0.12, 0.06), DEN, mat="Plastic")
    return K.out


def cot_dien(x, z, yaw=0.0, y=0.0, s=1.0, day=12.0):
    """Cột điện gỗ + xà ngang + sứ + dây (dài `day` stud mỗi bên theo trục x)."""
    K = _K(x, z, yaw, y, s)
    K((0, 8.5, 0), (0.7, 17, 0.7), (110, 84, 60), shape="cylinder", mat="Wood")
    K((0, 15.5, 0), (5.0, 0.35, 0.35), (100, 76, 54), mat="Wood")
    for sx in (-2.2, -0.9, 0.9, 2.2):
        K((sx, 15.85, 0), (0.25, 0.4, 0.25), (240, 240, 235), shape="cylinder", mat="Ceramic")
        K((sx, 15.95, 0), (day * 2, 0.06, 0.06), DEN, Z90, shape="cylinder", shadow=False)
    K((0.5, 12.0, 0), (1.0, 1.4, 1.0), (120, 124, 130), shape="cylinder", mat="Metal")
    return K.out


def xe_day_hang(x, z, yaw=0.0, y=0.0, s=1.0, mau=(200, 40, 40), hang=True, seed=1):
    K = _K(x, z, yaw, y, s); m = (190, 194, 200); w, d, y0, y1 = 2.4, 3.4, 1.4, 3.2
    for (xx, zz) in ((-w / 2, -d / 2), (w / 2, -d / 2), (-w / 2, d / 2), (w / 2, d / 2)):
        K.ong((xx, y0, zz), (xx, y1, zz), 0.1, m, mat="Metal"); K((xx * 0.9, 0.3, zz * 0.9), (0.5, 0.15, 0.5), DEN, Z90, shape="cylinder", mat="Rubber")
        K.ong((xx * 0.9, 0.45, zz * 0.9), (xx, y0, zz), 0.1, m, mat="Metal")
    for yy in (y0, (y0 + y1) / 2, y1):
        for sx in (-1, 1): K.ong((sx * w / 2, yy, -d / 2), (sx * w / 2, yy, d / 2), 0.07, m, mat="Metal")
        for sz in (-1, 1): K.ong((-w / 2, yy, sz * d / 2), (w / 2, yy, sz * d / 2), 0.07, m, mat="Metal")
    for i in range(1, 6): K.ong((-w / 2, y0, -d / 2 + i * d / 6), (w / 2, y0, -d / 2 + i * d / 6), 0.06, m, mat="Metal")
    K((0, y1 + 0.6, -d / 2 - 0.4), (w + 0.2, 0.22, 0.22), mau, Z90, shape="cylinder", mat="Plastic")
    K.ong((-w / 2, y1, -d / 2), (-w / 2, y1 + 0.6, -d / 2 - 0.4), 0.1, m, mat="Metal"); K.ong((w / 2, y1, -d / 2), (w / 2, y1 + 0.6, -d / 2 - 0.4), 0.1, m, mat="Metal")
    if hang:
        rng = np.random.default_rng(seed)
        for i in range(6):
            c = [(240, 180, 40), (60, 160, 80), (220, 60, 60), (70, 120, 220)][i % 4]
            K((rng.uniform(-0.6, 0.6), y0 + 0.45 + 0.3 * (i // 3), rng.uniform(-1.2, 1.2)), (0.7, 0.9, 0.7), c, rot_y(rng.uniform(0, 1)), mat="Cardboard" if False else "Plastic")
    return K.out


def xe_banh_mi(x, z, yaw=0.0, y=0.0, s=1.0, ten="BÁNH MÌ", mau=(220, 70, 50)):
    """Xe đẩy bán đồ ăn vỉa hè: tủ kính, bánh, biển chữ, dù che."""
    K = _K(x, z, yaw, y, s)
    for sx in (-1.6, 1.6): K((sx, 0.8, -0.3), (1.6, 0.25, 1.6), DEN, Z90, shape="cylinder", mat="Rubber")
    K((0, 2.0, 0), (4.4, 2.2, 2.2), mau, mat="Metal", bevel=0.05)
    K((0, 2.0, 1.12), (3.8, 1.0, 0.04), (255, 255, 255), decal=_anh_chu(ten, 760, 200, bg=(250, 240, 220), fg=mau))
    K((0, 3.95, 0), (4.2, 1.7, 2.0), (190, 215, 225), mat="Glass")
    K((0, 4.85, 0), (4.4, 0.12, 2.2), (240, 240, 240), mat="Metal")
    for i in range(6): K((-1.5 + 0.6 * i, 3.4, 0.1), (0.4, 0.4, 1.4), (220, 160, 80), rot_y(0.1 * i), shape="rbox", rad=0.18, mat="Fabric")
    K((2.1, 4.8, -0.8), (0.12, 6.5, 0.12), KIM_LOAI, shape="cylinder", mat="Metal")
    for i in range(4): K((2.1, 8.0 - i * 0.18, -0.8), (5.5 - i * 1.2, 0.2, 5.5 - i * 1.2), [(240, 240, 240), mau][i % 2], shape="cylinder", mat="Fabric")
    return K.out


# ============================================================================ TIỀN, CỬA HÀNG
def quay_thu_ngan(x, z, yaw=0.0, y=0.0, s=1.0, mau=(70, 90, 120)):
    K = _K(x, z, yaw, y, s)
    K((0, 1.6, 0), (5.4, 3.2, 2.2), mau, mat="WoodPlanks", bevel=0.05)
    K((0, 3.3, 0), (5.6, 0.2, 2.4), (56, 54, 58), mat="Marble")
    K((1.4, 3.75, -0.2), (1.6, 0.7, 1.3), (40, 40, 44), shape="rbox", rad=0.1, mat="Plastic")
    K((1.4, 4.6, -0.5), (1.3, 0.9, 0.1), (255, 255, 255), rot_x(-0.2), decal=_man_hinh("xanh", 300, 200, "150.000đ"), emissive=0.6)
    K((1.4, 3.55, 0.55), (1.4, 0.3, 0.4), (60, 60, 64), mat="Metal")
    K((-1.2, 3.45, 0.2), (0.8, 0.08, 0.6), (60, 60, 64), mat="Metal")
    return K.out


def ke_hang(x, z, yaw=0.0, y=0.0, s=1.0, mau=(220, 222, 226), seed=3, w=6.0):
    K = _K(x, z, yaw, y, s); rng = np.random.default_rng(seed)
    K((0, 3.4, -0.7), (w, 6.8, 0.15), mau, mat="Metal")
    for sx in (-1, 1): K((sx * w / 2, 3.4, 0), (0.15, 6.8, 1.6), mau, mat="Metal")
    cols = [(220, 60, 60), (240, 190, 50), (60, 150, 80), (60, 110, 210), (240, 130, 40), (150, 80, 190), (245, 245, 245)]
    for i, yy in enumerate((0.3, 2.0, 3.7, 5.4)):
        K((0, yy, 0), (w, 0.15, 1.6), mau, mat="Metal")
        xx = -w / 2 + 0.4
        while xx < w / 2 - 0.5:
            bw = rng.uniform(0.45, 0.8); bh = rng.uniform(0.6, 1.3); c = cols[int(rng.integers(len(cols)))]
            K((xx + bw / 2, yy + 0.08 + bh / 2, rng.uniform(-0.2, 0.25)), (bw, bh, 0.9), c, shape="rbox" if rng.uniform() < 0.3 else "block",
              rad=0.15, mat="Plastic")
            xx += bw + 0.08
    return K.out


def tien_giay(x, z, yaw=0.0, y=0.0, s=1.0, kieu="xap", n=6, seed=1, mau=(70, 150, 110)):
    """Tiền giấy (y = mặt đặt). kieu: xap (vài xấp) | dong (núi tiền) | rai (tờ rơi lả tả trên đất)."""
    K = _K(x, z, yaw, y, s); rng = np.random.default_rng(seed); band = (245, 236, 210)
    def xap(c, a, h=0.28):
        R = rot_y(a); K(c, (1.3, h, 0.62), mau, R, mat="Fabric")
        K(np.asarray(c) + np.array([0, 0.004, 0]), (0.25, h + 0.01, 0.64), band, R, mat="Fabric")
    if kieu == "rai":
        for i in range(n * 3):
            K((rng.uniform(-2, 2), 0.02, rng.uniform(-2, 2)), (1.3, 0.02, 0.62), mau, rot_y(rng.uniform(0, 6.3)) @ rot_x(rng.uniform(-0.1, 0.1)), mat="Fabric")
    elif kieu == "dong":
        lv = 0
        for r in (4, 3, 2, 1):
            for i in range(r * r):
                xap(((i % r - (r - 1) / 2) * 1.35, 0.14 + lv * 0.29, (i // r - (r - 1) / 2) * 0.66), rng.uniform(-0.08, 0.08))
            lv += 1
    else:
        for i in range(n):
            xap((rng.uniform(-0.9, 0.9), 0.14 + 0.29 * (i % 3), rng.uniform(-0.6, 0.6)), rng.uniform(-0.5, 0.5))
    return K.out


def bao_tien(x, z, yaw=0.0, y=0.0, s=1.0, ky="đ", mau=(190, 160, 110)):
    K = _K(x, z, yaw, y, s)
    K((0, 1.25, 0), (2.5, 2.5, 2.5), mau, shape="ball", mat="Fabric")
    K((0, 2.7, 0), (0.9, 0.7, 0.9), mau, shape="cylinder", mat="Fabric")
    K((0, 2.6, 0), (1.0, 0.18, 1.0), (120, 70, 40), shape="cylinder", mat="Fabric")
    for a in (-0.5, 0.5): K((a * 0.6, 3.2, 0), (0.5, 0.5, 0.5), mau, rot_z(a), shape="rbox", rad=0.2, mat="Fabric")
    K((0, 1.3, 1.27), (1.2, 1.2, 0.02), (255, 255, 255), decal=_anh_chu(ky, 300, 300, bg=None, fg=(40, 110, 60)))
    return K.out


def ruong_bau(x, z, yaw=0.0, y=0.0, s=1.0, mo=70.0, vang=True):
    """Rương báu. mo: góc mở nắp (0 = đóng). vang: vàng + ngọc bên trong (sáng lấp lánh khi mở)."""
    K = _K(x, z, yaw, y, s); W, D, H = 3.2, 2.0, 1.6
    K((0, H / 2, 0), (W, H, D), (130, 80, 45), mat="WoodPlanks", bevel=0.05)
    for sx in (-1.1, 1.1): K((sx, H / 2, 0), (0.25, H + 0.04, D + 0.04), (210, 170, 60), mat="Gold")
    K((0, H * 0.8, D / 2 + 0.05), (0.5, 0.6, 0.1), (210, 170, 60), mat="Gold")
    if vang and mo > 10:
        rng = np.random.default_rng(4)
        for i in range(26):
            K((rng.uniform(-1.3, 1.3), H - 0.05 + rng.uniform(0, 0.35), rng.uniform(-0.7, 0.7)), (0.36,) * 3,
              VANG if i % 6 else [(220, 40, 60), (60, 200, 120), (60, 120, 240)][i % 3], shape="ball", mat="Gold" if i % 6 else "Glass")
        K((0, H + 0.6, 0), (0.2, 0.2, 0.2), (255, 220, 120), mat="Neon", light=((255, 210, 120), 8, 1.6), shadow=False, emissive=0.0)
    Rl = rot_x(-math.radians(mo)); hinge = np.array([0, H, -D / 2])
    K(hinge + Rl @ np.array([0, 0.35, D / 2]), (W, 0.7, D), (140, 88, 50), Rl, shape="rbox", rad=0.3, mat="WoodPlanks")
    for sx in (-1.1, 1.1): K(hinge + Rl @ np.array([sx, 0.36, D / 2]), (0.25, 0.74, D + 0.04), (210, 170, 60), Rl, mat="Gold")
    return K.out


def ket_sat(x, z, yaw=0.0, y=0.0, s=1.0, mau=(60, 64, 70), mo=0.0):
    K = _K(x, z, yaw, y, s)
    K((0, 1.6, -0.1), (2.8, 3.2, 2.4), mau, shape="rbox", rad=0.12, mat="Metal")
    Rd = rot_y(-math.radians(mo)); h = np.array([-1.3, 1.6, 1.12])
    K(h + Rd @ np.array([1.3, 0, 0]), (2.5, 2.9, 0.2), tuple(int(v * 1.15) for v in mau), Rd, mat="Metal")
    K(h + Rd @ np.array([1.6, 0.3, 0.15]), (0.9, 0.15, 0.9), (200, 200, 205), Rd @ X90, shape="cylinder", mat="Metal")
    K(h + Rd @ np.array([1.6, -0.7, 0.15]), (0.7, 0.15, 0.15), (200, 200, 205), Rd, mat="Metal")
    if mo > 10: K((0, 1.3, 0.2), (1.4, 0.6, 1.0), (70, 150, 110), mat="Fabric")
    return K.out


def hop_qua(x, z, yaw=0.0, y=0.0, s=1.0, mau=(220, 50, 70), no=(250, 210, 60), co=1.6):
    K = _K(x, z, yaw, y, s); c = co
    K((0, c * 0.45, 0), (c, c * 0.9, c), mau, mat="Fabric", bevel=0.03)
    K((0, c * 0.92, 0), (c * 1.06, c * 0.18, c * 1.06), mau, mat="Fabric", bevel=0.03)
    K((0, c * 0.5, 0), (c * 0.2, c * 1.02, c * 1.08), no, mat="Fabric"); K((0, c * 0.5, 0), (c * 1.08, c * 1.02, c * 0.2), no, mat="Fabric")
    for a in (-0.6, 0.6): K((a * c * 0.32, c * 1.12, 0), (c * 0.42, c * 0.26, c * 0.2), no, rot_z(-a), shape="rbox", rad=0.08 * c, mat="Fabric")
    return K.out


# ============================================================================ ĐỒ ĂN (đặt lên bàn: y = mặt bàn)
def tra_sua(x, z, yaw=0.0, y=0.0, s=1.0, tra=(196, 150, 110), ong=(240, 90, 120)):
    K = _K(x, z, yaw, y, s)
    K((0, 0.6, 0), (0.75, 1.2, 0.75), (230, 238, 240), shape="cylinder", mat="Glass")
    K((0, 0.55, 0), (0.68, 1.05, 0.68), tra, shape="cylinder", mat="SmoothPlastic")
    rng = np.random.default_rng(5)
    for i in range(10): K((rng.uniform(-0.22, 0.22), 0.14 + 0.06 * (i // 5), rng.uniform(-0.22, 0.22)), (0.15,) * 3, (40, 26, 22), shape="ball", mat="SmoothPlastic")
    K((0, 1.24, 0), (0.8, 0.08, 0.8), (240, 240, 240), shape="cylinder", mat="Plastic")
    K.ong((0.08, 0.6, 0), (0.22, 2.05, 0.05), 0.13, ong, mat="Plastic")
    K((0, 0.75, 0.38), (0.45, 0.45, 0.02), (255, 255, 255), decal=_anh_chu("Trà\nsữa", 200, 200, bg=(250, 240, 230), fg=(140, 80, 50), tron=True))
    return K.out


def bat_pho(x, z, yaw=0.0, y=0.0, s=1.0):
    K = _K(x, z, yaw, y, s)
    K((0, 0.3, 0), (1.5, 0.6, 1.5), (245, 245, 242), shape="cylinder", mat="Ceramic")
    K((0, 0.06, 0), (0.8, 0.12, 0.8), (245, 245, 242), shape="cylinder", mat="Ceramic")
    K((0, 0.56, 0), (1.36, 0.04, 1.36), (196, 140, 80), shape="cylinder", mat="Water")
    rng = np.random.default_rng(2)
    for i in range(5): K((rng.uniform(-0.35, 0.35), 0.6, rng.uniform(-0.35, 0.35)), (0.42, 0.05, 0.3), (160, 90, 70), rot_y(rng.uniform(0, 3)), mat="SmoothPlastic")
    for i in range(7): K((rng.uniform(-0.45, 0.45), 0.61, rng.uniform(-0.45, 0.45)), (0.12, 0.04, 0.12), (70, 160, 60), shape="ball", mat="Grass")
    K((0.3, 0.63, 0.1), (0.5, 0.06, 0.4), (245, 240, 225), mat="SmoothPlastic")
    for sx in (0.75, 0.9): K.ong((sx, 0.62, -0.7), (sx - 0.15, 0.68, 0.9), 0.06, (180, 130, 80), mat="Wood")
    return K.out


def banh_kem(x, z, yaw=0.0, y=0.0, s=1.0, nen=3, chay=True, mau=(250, 236, 240), kem=(240, 130, 170)):
    K = _K(x, z, yaw, y, s)
    K((0, 0.05, 0), (2.4, 0.1, 2.4), (240, 240, 240), shape="cylinder", mat="Ceramic")
    K((0, 0.5, 0), (2.0, 0.8, 2.0), mau, shape="cylinder", mat="SmoothPlastic")
    K((0, 0.82, 0), (2.06, 0.18, 2.06), kem, shape="cylinder", mat="SmoothPlastic")
    K((0, 1.25, 0), (1.4, 0.7, 1.4), mau, shape="cylinder", mat="SmoothPlastic")
    K((0, 1.55, 0), (1.46, 0.14, 1.46), kem, shape="cylinder", mat="SmoothPlastic")
    for i in range(8):
        a = i * math.pi / 4; K((0.88 * math.sin(a), 0.98, 0.88 * math.cos(a)), (0.22,) * 3, (220, 40, 60), shape="ball", mat="SmoothPlastic")
    for i in range(nen):
        a = 2 * math.pi * i / max(1, nen) + 0.3; cx, cz = 0.38 * math.sin(a), 0.38 * math.cos(a)
        K((cx, 1.9, cz), (0.12, 0.6, 0.12), [(80, 160, 240), (250, 200, 60), (120, 210, 120)][i % 3], shape="cylinder", mat="SmoothPlastic")
        if chay: K((cx, 2.3, cz), (0.14, 0.22, 0.14), (255, 200, 80), shape="ball", mat="Neon", emissive=1.6,
                   light=((255, 180, 90), 5, 0.6) if i == 0 else None, shadow=False)
    return K.out


def pizza(x, z, yaw=0.0, y=0.0, s=1.0, hop=True):
    K = _K(x, z, yaw, y, s)
    if hop: K((0, 0.05, 0), (2.8, 0.1, 2.8), (200, 160, 110), mat="Wood")
    K((0, 0.16, 0), (2.4, 0.14, 2.4), (210, 150, 80), shape="cylinder", mat="SmoothPlastic")
    K((0, 0.2, 0), (2.1, 0.1, 2.1), (245, 200, 90), shape="cylinder", mat="SmoothPlastic")
    rng = np.random.default_rng(1)
    for i in range(9):
        a = rng.uniform(0, 6.3); r = rng.uniform(0.1, 0.8)
        K((r * math.sin(a), 0.26, r * math.cos(a)), (0.4, 0.04, 0.4), (180, 40, 40), shape="cylinder", mat="SmoothPlastic")
    for i in range(4): K((0, 0.27, 0), (2.1, 0.02, 0.04), (190, 130, 60), rot_y(i * math.pi / 4))
    return K.out


def ga_ran(x, z, yaw=0.0, y=0.0, s=1.0):
    K = _K(x, z, yaw, y, s)
    im = Image.new("RGBA", (400, 200), (250, 250, 250, 255)); d = ImageDraw.Draw(im)
    for i in range(0, 400, 80): d.rectangle((i, 0, i + 40, 200), fill=(210, 40, 40, 255))
    K((0, 0.9, 0), (1.8, 1.8, 1.8), (250, 250, 250), shape="cylinder", mat="Fabric")
    K((0, 0.9, 0.91), (1.4, 1.7, 0.02), (255, 255, 255), decal=np.array(im))
    rng = np.random.default_rng(3)
    for i in range(5):
        a = i * 1.25; c = np.array([0.45 * math.sin(a), 1.95, 0.45 * math.cos(a)])
        K(c, (0.7, 0.55, 0.55), (190, 120, 50), rot_y(a) @ rot_z(0.5), shape="ball", mat="Fabric")
        K(c + np.array([0, 0.35, 0]), (0.12, 0.4, 0.12), (245, 235, 220), rot_z(0.5), shape="cylinder")
    return K.out


def banh_mi(x, z, yaw=0.0, y=0.0, s=1.0):
    K = _K(x, z, yaw, y, s)
    K((0, 0.28, 0), (2.0, 0.55, 0.65), (214, 150, 70), shape="rbox", rad=0.26, mat="Fabric")
    K((0, 0.46, 0.1), (1.7, 0.12, 0.4), (90, 170, 70), mat="Grass")
    K((0, 0.42, 0.12), (1.6, 0.1, 0.38), (200, 80, 70), mat="SmoothPlastic")
    for i in range(3): K((-0.6 + 0.6 * i, 0.56, 0), (0.08, 0.06, 0.5), (240, 200, 140), rot_y(0.5))
    return K.out


# ============================================================================ TRƯỜNG HỌC, THỂ THAO
def cap_sach(x, z, yaw=0.0, y=0.0, s=1.0, mau=(60, 110, 200)):
    K = _K(x, z, yaw, y, s); m2 = tuple(int(v * 0.8) for v in mau)
    K((0, 1.1, 0), (1.8, 2.2, 0.9), mau, shape="rbox", rad=0.3, mat="Fabric")
    K((0, 0.8, 0.5), (1.4, 1.0, 0.35), m2, shape="rbox", rad=0.15, mat="Fabric")
    K((0, 2.2, 0), (0.6, 0.25, 0.2), DEN, shape="rbox", rad=0.08, mat="Fabric")
    for sx in (-0.45, 0.45): K((sx, 1.2, -0.5), (0.22, 1.8, 0.1), DEN, mat="Fabric")
    return K.out


def chong_sach(x, z, yaw=0.0, y=0.0, s=1.0, n=6, seed=1):
    K = _K(x, z, yaw, y, s); rng = np.random.default_rng(seed); yy = 0.0
    cols = [(200, 50, 50), (50, 100, 190), (240, 190, 50), (60, 150, 80), (130, 70, 170), (230, 120, 40)]
    for i in range(n):
        h = rng.uniform(0.25, 0.45); a = rng.uniform(-0.2, 0.2)
        K((rng.uniform(-0.1, 0.1), yy + h / 2, 0), (1.6, h, 1.15), cols[i % 6], rot_y(a), mat="Fabric")
        K((rng.uniform(-0.1, 0.1), yy + h / 2, 0.02), (1.5, h * 0.8, 1.17), (245, 240, 225), rot_y(a))
        yy += h
    return K.out


def bong_da(x, z, yaw=0.0, y=0.0, s=1.0, lan=0.0):
    """Quả bóng (đặt trên đất). lan: góc lăn (độ)."""
    K = _K(x, z, yaw, y, s); R = rot_x(math.radians(lan)); r = 0.55
    K((0, r, 0), (2 * r,) * 3, (245, 245, 245), R, shape="ball", mat="Leather")
    for v in ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0.6, 0.6, 0.5), (-0.6, -0.5, 0.6)):
        v = np.asarray(v, float); v /= np.linalg.norm(v)
        K(np.array([0, r, 0]) + R @ (v * r * 0.93), (0.36, 0.1, 0.36), (30, 30, 34), R @ _look(v), shape="cylinder", mat="Leather")
    return K.out


def cup_vang(x, z, yaw=0.0, y=0.0, s=1.0, chu="#1"):
    K = _K(x, z, yaw, y, s)
    K((0, 0.3, 0), (1.4, 0.6, 1.4), (40, 30, 30), mat="Wood", bevel=0.04)
    K((0, 0.3, 0.71), (0.9, 0.35, 0.02), (255, 255, 255), decal=_anh_chu(chu, 300, 120, bg=(40, 30, 30), fg=(255, 210, 80)))
    K((0, 0.75, 0), (0.9, 0.3, 0.9), VANG, shape="cylinder", mat="Gold")
    K((0, 1.3, 0), (0.25, 0.9, 0.25), VANG, shape="cylinder", mat="Gold")
    for i, (yy, r) in enumerate(((1.85, 0.6), (2.15, 1.0), (2.5, 1.3), (2.85, 1.5))): K((0, yy, 0), (r, 0.36, r), VANG, shape="cylinder", mat="Gold")
    for sx in (-1, 1): K((sx * 0.85, 2.45, 0), (0.18, 0.8, 0.5), VANG, rot_z(sx * 0.3), shape="rbox", rad=0.08, mat="Gold")
    return K.out


# ============================================================================ KỲ ẢO, CÚ LẬT
def cong_dich_chuyen(x, z, yaw=0.0, y=0.0, s=1.0, mau=(140, 80, 255), r=3.6, quay=0.0):
    """Cổng dịch chuyển: vòng đá + lõi phát sáng. quay: xoáy lõi theo t."""
    K = _K(x, z, yaw, y, s); n = 28; cy = r + 0.3
    for i in range(n):
        a = 2 * math.pi * i / n
        K((r * math.sin(a), cy + r * math.cos(a), 0), (0.95, 2 * math.pi * r / n * 1.08, 0.9), (110, 104, 112), rot_z(-a), mat="Slate", bevel=0.05)
    K((0, cy, 0), (2 * r - 0.5, 0.2, 2 * r - 0.5), mau, X90, shape="cylinder", mat="Neon", emissive=1.2, light=(mau, 16, 1.8), shadow=False)
    for i in range(5):
        a = math.radians(quay) + i * 1.26
        K((0, cy, 0.12), (2 * r * 0.9 * (1 - i / 6), 0.04, 0.3), (240, 220, 255), rot_z(a), mat="Neon", emissive=0.9, shadow=False)
    for sx in (-1, 1): K((sx * (r + 0.4), 0.5, 0), (1.6, 1.0, 1.6), (100, 96, 104), mat="Slate", bevel=0.08)
    return K.out


def ufo(x, z, yaw=0.0, y=8.0, s=1.0, quay=0.0, tia=False):
    """Đĩa bay (y = độ cao). tia=True: cột sáng hút xuống đất."""
    K = _K(x, z, yaw, y, s)
    K((0, 0, 0), (10, 0.5, 10), (180, 186, 196), shape="cylinder", mat="Metal")
    K((0, 0.4, 0), (7.5, 0.5, 7.5), (160, 166, 176), shape="cylinder", mat="Metal")
    K((0, -0.4, 0), (6, 0.4, 6), (120, 126, 136), shape="cylinder", mat="Metal")
    K((0, 1.1, 0), (3.8, 3.8, 3.8), (150, 220, 240), shape="ball", mat="Glass")
    for i in range(12):
        a = math.radians(quay) + i * math.pi / 6
        K((4.6 * math.sin(a), 0.05, 4.6 * math.cos(a)), (0.35, 0.35, 0.35), [(120, 255, 160), (255, 220, 90)][i % 2], shape="ball",
          mat="Neon", emissive=1.4, shadow=False)
    if tia:
        K((0, -y / 2 - 0.4, 0), (4.5, y - 0.8, 4.5), (170, 255, 190), shape="cylinder", mat="Glass", emissive=0.5,
          light=((150, 255, 180), 14, 1.5), shadow=False)
    return K.out


def robot(x, z, yaw=0.0, y=0.0, s=1.0, mau=(170, 176, 186), mat_mau=(80, 220, 255), vay=0.0):
    """Rô bốt khối, cao ~ người. vay: góc giơ tay phải (độ)."""
    K = _K(x, z, yaw, y, s)
    for sx in (-0.55, 0.55):
        K((sx, 1.0, 0), (0.85, 2.0, 0.9), mau, mat="Metal", bevel=0.05); K((sx, 0.15, 0.15), (1.0, 0.3, 1.2), (70, 72, 80), mat="Metal")
    K((0, 3.0, 0), (2.4, 2.0, 1.4), mau, mat="Metal", bevel=0.06)
    K((0, 3.1, 0.71), (1.2, 0.8, 0.05), (40, 44, 52), mat="Metal")
    for i, c in enumerate(((240, 60, 60), (60, 220, 120), (250, 200, 60))): K((-0.35 + 0.35 * i, 3.1, 0.75), (0.2, 0.2, 0.05), c, mat="Neon", emissive=1.0)
    K((0, 4.15, 0), (0.6, 0.3, 0.6), (90, 92, 100), shape="cylinder", mat="Metal")
    K((0, 4.9, 0), (1.6, 1.2, 1.3), mau, mat="Metal", bevel=0.08)
    K((0, 4.95, 0.66), (1.1, 0.3, 0.05), mat_mau, mat="Neon", emissive=1.3)
    K((0, 5.75, 0), (0.08, 0.6, 0.08), (90, 92, 100), shape="cylinder", mat="Metal"); K((0, 6.1, 0), (0.25,) * 3, (240, 60, 60), shape="ball", mat="Neon", emissive=1.2)
    for sx, a in ((-1, 0.0), (1, vay)):
        Ra = rot_x(-math.radians(a)); sh = np.array([sx * 1.55, 3.8, 0])
        K(sh + Ra @ np.array([0, -1.0, 0]), (0.7, 2.0, 0.7), mau, Ra, mat="Metal", bevel=0.05)
        K(sh + Ra @ np.array([0, -2.2, 0]), (0.85, 0.5, 0.85), (70, 72, 80), Ra, mat="Metal")
    return K.out


def den_than(x, z, yaw=0.0, y=0.0, s=1.0, khoi=False):
    """Đèn thần (đặt trên bàn / đất). khoi=True: làn khói tím bay lên."""
    K = _K(x, z, yaw, y, s)
    K((0, 0.1, 0), (0.7, 0.2, 0.7), VANG, shape="cylinder", mat="Gold")
    K((0, 0.45, 0), (1.4, 0.55, 1.0), VANG, shape="cylinder", mat="Gold")
    K((0, 0.8, 0), (0.9, 0.25, 0.7), VANG, shape="cylinder", mat="Gold")
    K((0, 1.0, 0), (0.25, 0.25, 0.25), VANG, shape="ball", mat="Gold")
    K.ong((0.6, 0.5, 0), (1.5, 0.85, 0), 0.22, VANG, mat="Gold")
    K((-0.85, 0.6, 0), (0.12, 0.6, 0.4), VANG, shape="rbox", rad=0.05, mat="Gold")
    if khoi:
        for i in range(6): K((1.6 + 0.15 * math.sin(i), 1.2 + i * 0.55, 0), (0.5 + 0.18 * i,) * 3, (170, 120, 230), shape="ball", mat="Neon", emissive=0.5, shadow=False)
    return K.out


def qua_cau_pha_le(x, z, yaw=0.0, y=0.0, s=1.0, mau=(170, 110, 255)):
    K = _K(x, z, yaw, y, s)
    K((0, 0.2, 0), (1.2, 0.4, 1.2), GO_SAM, shape="cylinder", mat="Wood")
    for i in range(3): K((0.42 * math.sin(i * 2.1), 0.55, 0.42 * math.cos(i * 2.1)), (0.18, 0.6, 0.18), VANG, rot_z(0.3 * math.sin(i * 2.1)), shape="cylinder", mat="Gold")
    K((0, 1.3, 0), (1.5, 1.5, 1.5), mau, shape="ball", mat="Glass", emissive=0.6, light=(mau, 8, 1.2))
    K((0.1, 1.35, 0.1), (0.5, 0.5, 0.5), (255, 240, 255), shape="ball", mat="Neon", emissive=1.0, shadow=False)
    return K.out


def ten_lua(x, z, yaw=0.0, y=0.0, s=1.0, mau=(240, 240, 244), soc=(220, 50, 50), lua=False):
    """Tên lửa cao ~11 stud. lua=True: lửa ở đuôi (đang bay)."""
    K = _K(x, z, yaw, y, s)
    K((0, 5.0, 0), (2.0, 7.0, 2.0), mau, shape="cylinder", mat="Metal")
    for i, (yy, r) in enumerate(((8.8, 1.8), (9.4, 1.4), (9.95, 1.0), (10.4, 0.6), (10.75, 0.25))): K((0, yy, 0), (r, 0.6, r), soc, shape="cylinder", mat="Metal")
    K((0, 6.5, 1.0), (0.8, 0.8, 0.1), (120, 190, 240), X90 @ rot_x(0), shape="cylinder", mat="Glass")
    K((0, 6.5, 0.98), (0.95, 0.95, 0.08), (60, 60, 66), X90, shape="cylinder", mat="Metal")
    for i in range(3):
        a = i * 2 * math.pi / 3; R = rot_y(a)
        K(R @ np.array([0, 1.9, 1.4]), (0.15, 2.6, 1.4), soc, R, mat="Metal", bevel=0.03)
    K((0, 1.2, 0), (1.4, 0.6, 1.4), (70, 72, 80), shape="cylinder", mat="Metal")
    if lua:
        for i, (yy, r, c) in enumerate(((0.4, 1.3, (255, 220, 120)), (-0.6, 1.0, (255, 150, 50)), (-1.6, 0.6, (240, 80, 30)))):
            K((0, yy, 0), (r, 1.2, r), c, shape="ball", mat="Neon", emissive=1.6, light=((255, 170, 80), 14, 2.0) if i == 0 else None, shadow=False)
    return K.out


# ============================================================================ danh mục
DANH_SACH = {
    "sofa": ("trong nhà", "ghế sofa 3 chỗ"), "tivi": ("trong nhà", "tivi trên kệ, bật/tắt, màn hình đổi được"),
    "tu_lanh": ("trong nhà", "tủ lạnh 2 cánh"), "bep": ("trong nhà", "tủ bếp + bếp ga + nồi"), "ban_an": ("trong nhà", "bàn ăn"),
    "den_ban": ("trong nhà", "đèn bàn (sáng thật)"), "quat": ("trong nhà", "quạt cây, cánh quay theo t"),
    "laptop": ("trong nhà", "laptop mở, màn sáng"), "tu_quan_ao": ("trong nhà", "tủ quần áo, mở cánh được"),
    "cua_ra_vao": ("trong nhà", "khung cửa đứng riêng, mở được"), "bon_cau": ("trong nhà", "bồn cầu"),
    "dong_ho_bao_thuc": ("trong nhà", "đồng hồ báo thức, lắc khi reo"), "cay_noel": ("trong nhà", "cây thông Noel có đèn"),
    "xe_may": ("đường phố", "xe tay ga"), "xe_dap": ("đường phố", "xe đạp"), "den_giao_thong": ("đường phố", "đèn giao thông đỏ/vàng/xanh"),
    "bien_bao": ("đường phố", "biển báo tròn/vuông/tam giác, chữ tùy ý"), "tram_xe_buyt": ("đường phố", "trạm chờ xe buýt"),
    "atm": ("đường phố", "cây ATM"), "cot_dien": ("đường phố", "cột điện + dây"), "xe_day_hang": ("đường phố", "xe đẩy siêu thị"),
    "xe_banh_mi": ("đường phố", "xe đẩy bánh mì vỉa hè"),
    "quay_thu_ngan": ("tiền, cửa hàng", "quầy thu ngân + máy tính tiền"), "ke_hang": ("tiền, cửa hàng", "kệ hàng đầy đồ"),
    "tien_giay": ("tiền, cửa hàng", "xấp tiền / núi tiền / tiền rơi"), "bao_tien": ("tiền, cửa hàng", "bao tiền"),
    "ruong_bau": ("tiền, cửa hàng", "rương báu mở nắp, vàng ngọc"), "ket_sat": ("tiền, cửa hàng", "két sắt, mở cửa được"),
    "hop_qua": ("tiền, cửa hàng", "hộp quà có nơ"),
    "tra_sua": ("đồ ăn", "ly trà sữa trân châu"), "bat_pho": ("đồ ăn", "bát phở + đũa"), "banh_kem": ("đồ ăn", "bánh kem có nến cháy"),
    "pizza": ("đồ ăn", "pizza"), "ga_ran": ("đồ ăn", "xô gà rán"), "banh_mi": ("đồ ăn", "ổ bánh mì"),
    "cap_sach": ("trường, thể thao", "cặp sách"), "chong_sach": ("trường, thể thao", "chồng sách"), "bong_da": ("trường, thể thao", "quả bóng đá"),
    "cup_vang": ("trường, thể thao", "cúp vàng"),
    "cong_dich_chuyen": ("kỳ ảo", "cổng dịch chuyển phát sáng"), "ufo": ("kỳ ảo", "đĩa bay (+ tia hút)"), "robot": ("kỳ ảo", "rô bốt"),
    "den_than": ("kỳ ảo", "đèn thần (+ khói)"), "qua_cau_pha_le": ("kỳ ảo", "quả cầu pha lê"), "ten_lua": ("kỳ ảo", "tên lửa (+ lửa đuôi)"),
}


def lay(ten, *a, **kw):
    """Gọi đạo cụ theo tên: lay("tu_lanh", x, z, yaw=..)."""
    if ten not in DANH_SACH: raise KeyError(f"không có đạo cụ '{ten}'. Có: {', '.join(DANH_SACH)}")
    return globals()[ten](*a, **kw)


# ============================================================================ đồ cầm tay (khung bàn tay của character: gốc ở lòng bàn tay,
# -y = hướng ngón tay, +z = phía trước). Dùng: holdR=cd.do_vat("tra_sua").
def cam_tay(ten, mau=None):
    """Đồ cầm tay. Dựng trong khung "đứng": y = lên trên (khi tay cầm đưa ra trước), z = phía trước, gốc ở lòng bàn tay;
    rồi xoay sang khung bàn tay của character (X90)."""
    out = []
    def U(c, size, col, R=I3, **kw): out.append(Part(X90 @ np.asarray(c, float), size, col, X90 @ R, **kw))
    if ten == "tra_sua":
        U((0, 0.75, 0.25), (0.62, 1.0, 0.62), (230, 238, 240), shape="cylinder", mat="Glass")
        U((0, 0.72, 0.25), (0.56, 0.9, 0.56), mau or (196, 150, 110), shape="cylinder")
        U((0, 1.27, 0.25), (0.66, 0.06, 0.66), (240, 240, 240), shape="cylinder", mat="Plastic")
        U((0.08, 1.75, 0.27), (0.1, 1.0, 0.1), (240, 90, 120), rot_z(-0.15), shape="cylinder", mat="Plastic")
        for i in range(6): U((-0.18 + 0.07 * i, 0.38, 0.12 + 0.05 * (i % 3)), (0.13,) * 3, (40, 26, 22), shape="ball")
    elif ten == "tien":
        for i in range(5): U((0.05 * (i - 2), 0.75, 0.2 + 0.03 * i), (0.62, 1.25, 0.03), mau or (70, 150, 110), rot_z(0.14 * (i - 2)), mat="Fabric")
    elif ten == "chia_khoa":
        U((0, 0.5, 0.2), (0.55, 0.08, 0.55), mau or VANG, X90, shape="cylinder", mat="Gold")
        U((0, 1.1, 0.2), (0.12, 0.9, 0.08), mau or VANG, mat="Gold")
        U((0.12, 1.4, 0.2), (0.2, 0.12, 0.08), mau or VANG, mat="Gold"); U((0.12, 1.2, 0.2), (0.16, 0.1, 0.08), mau or VANG, mat="Gold")
    elif ten == "cup":
        U((0, 0.35, 0.25), (0.55, 0.3, 0.55), VANG, shape="cylinder", mat="Gold")
        U((0, 0.75, 0.25), (0.18, 0.5, 0.18), VANG, shape="cylinder", mat="Gold")
        for yy, r in ((1.1, 0.6), (1.35, 0.9), (1.6, 1.05)): U((0, yy, 0.25), (r, 0.28, r), VANG, shape="cylinder", mat="Gold")
        for sx in (-1, 1): U((sx * 0.6, 1.3, 0.25), (0.14, 0.55, 0.3), VANG, rot_z(sx * 0.3), shape="rbox", rad=0.06, mat="Gold")
    elif ten == "banh_mi":
        U((0, 0.35, 0.3), (1.8, 0.5, 0.55), (214, 150, 70), shape="rbox", rad=0.24, mat="Fabric")
        U((0, 0.58, 0.35), (1.5, 0.1, 0.35), (90, 170, 70), mat="Grass")
    elif ten == "dui_ga":
        U((0, 0.45, 0.2), (0.16, 0.8, 0.16), (245, 235, 220), shape="cylinder")
        U((0, 1.05, 0.25), (0.7, 0.75, 0.6), mau or (190, 120, 50), shape="ball", mat="Fabric")
    elif ten == "den_pin":                                   # chĩa ra trước
        U((0, 0.25, 0.6), (0.32, 1.3, 0.32), mau or (50, 50, 56), X90, shape="cylinder", mat="Metal")
        U((0, 0.25, 1.3), (0.46, 0.3, 0.46), (60, 60, 66), X90, shape="cylinder", mat="Metal")
        U((0, 0.25, 1.46), (0.38, 0.04, 0.38), (255, 250, 220), X90, shape="cylinder", mat="Neon", emissive=1.5,
          light=((255, 240, 200), 14, 1.6), shadow=False)
    elif ten == "o":
        c = mau or (60, 110, 200)
        U((0, 2.2, 0.0), (0.1, 4.6, 0.1), (60, 60, 64), shape="cylinder", mat="Metal")
        for i, r in enumerate((3.6, 2.8, 1.8, 0.8)): U((0, 4.2 + 0.18 * i, 0.0), (r, 0.16, r), c, shape="cylinder", mat="Fabric")
    elif ten == "micro":
        U((0, 0.45, 0.15), (0.22, 0.9, 0.22), (40, 40, 44), shape="cylinder", mat="Plastic")
        U((0, 1.0, 0.15), (0.42, 0.42, 0.42), (170, 172, 178), shape="ball", mat="Metal")
    elif ten == "the":
        U((0, 0.6, 0.2), (0.95, 0.62, 0.03), mau or (40, 90, 180), shape="rbox", rad=0.06, mat="Plastic")
        U((-0.2, 0.62, 0.22), (0.18, 0.14, 0.01), (220, 190, 80), mat="Gold")
    else:
        raise KeyError(ten)
    return out


CAM_TAY = ["tra_sua", "tien", "chia_khoa", "cup", "banh_mi", "dui_ga", "den_pin", "o", "micro", "the"]
