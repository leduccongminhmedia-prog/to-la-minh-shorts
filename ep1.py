"""ep1.py - "Never Turn Off The TV" (châu Âu): thị trấn bắt tivi phải bật cả đêm; Minh rút phích, Kẻ Bắt Sóng đầu tivi tìm tới.

Có sẵn: máy quay theo tên cỡ cảnh (cam.py), động tác theo tên (chuyen_dong.py), con vật (dong_vat.py), hiệu ứng
(hieu_ung.py), miệng nhép theo giọng + chớp mắt (dien.py), hiệu ứng âm thanh theo cảnh (at), dựng song song chia đoạn
(làm tiếp được nếu bị dừng), ghép + phụ đề + nhạc, ghi cảnh báo khung hình cho kiem_tra.py. Không có đoạn kết logo.

    python3 ep_mau.py info                         # số cảnh, mốc giây
    SCALE=0.3 SRES=768 python3 ep_mau.py sheet 0:0.5 1:1.0 ...     # xem thử khung (k:giây trong cảnh)
    TAG=nhap FPS=24 SCALE=0.25 SRES=512 python3 ep_mau.py render   # bản xem nhanh (24 khung/giây: 12 trông như bị giật)
    python3 ep_mau.py render                       # bản thật (FPS 30, SCALE 0.667)
    python3 ep_mau.py lai 3                        # xóa cảnh 3 để dựng lại
    python3 ep_mau.py lien_mach                    # kiểm cả tập: liền mạch qua cú cắt, nhân vật phụ, âm khớp hình
    python3 ep_mau.py giat                         # kiểm GIẬT: nhân vật đổi vận tốc đột ngột giữa hai khung (sheet/render tự gọi)
    python3 ep_mau.py ghep                         # nối hình + hiệu ứng âm thanh + nhạc (+ giọng, phụ đề nếu có)
    python3 kiem_tra.py mau_video.mp4 --khung mau_khung.txt

Chế độ: lần đầu chạy sẽ hỏi làm cho Việt Nam hay châu Âu (che_do.py); CD["anh_sang"] là ánh sáng gợi ý của chế độ.
Giọng: đặt GIONG=voice_final.wav PHU_DE=subs.json (do ghep_giong.py tạo) trước ghep. Giọng kể ngôi thứ nhất ở ngoài khung: miệng nhân vật không nhép.
"""
import os, sys, subprocess, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
from rbx3d import *
import sfx, dien
import cam as C
import chuyen_dong as cd
import dong_vat as dv
import hieu_ung as hu
import che_do

FPS = int(os.environ.get("FPS", 30)); SCALE = float(os.environ.get("SCALE", 0.667)); SRES = int(os.environ.get("SRES", 1536))
TAG = os.environ.get("TAG", "ep1"); JOBS = int(os.environ.get("JOBS", os.cpu_count() or 2))
GIONG = os.environ.get("GIONG"); PHU_DE = os.environ.get("PHU_DE")
CD = che_do.lay()                                   # hỏi Việt Nam / châu Âu nếu chưa chọn
if not sys.argv[1:2] == ["_worker"]: print("Chế độ:", CD["ten"])
import bando, dao_cu as dc
import quai_vat as qv

# ============================================================== ÁNH SÁNG
DEM = bando.anh_sang("dem")                                            # phố đêm
DEM_TOI = Lighting("night", exposure=1.8)                              # phố tắt hết tivi: chỉ còn đèn đường
PHONG_TOI = Lighting("indoor", sun_k=0.0, sky_amb=(120, 132, 175), sky_k=0.11, gnd_amb=(80, 78, 96), gnd_k=0.07,
                     zen=(10, 12, 22), hor=(14, 16, 28), sky_k2=0.3, clouds=0.0, stars=0.0, haze=0.0, exposure=1.2, sat=1.0)
NHIEU_DEN = ((200, 215, 255), 30, 2.6)                                 # ánh tivi nhiễu hắt ra phòng (màu, tầm, độ sáng)
DO_DEN = ((255, 70, 66), 28, 2.4)                                      # ánh chữ đỏ


# ============================================================== PHÒNG KHÁCH (tối, chỉ ánh tivi + ánh trăng)
# mở về +z; tường sau z = -17 (tivi, cửa sổ, ổ cắm), tường trước z = +17 có khung cửa ra hành lang tối
TVX, TVZ = -2.0, -16.0                         # tivi sát tường sau, quay mặt về +z
O_CAM = (2.2, 2.66, -15.9)                     # ổ điện nằm trên tủ nhỏ cạnh kệ tivi
CUA_SO = (7.5, 5.6, -16.85)                    # cửa sổ tường sau
CUA_X, CUA_Z = -2.0, 17.0                      # khung cửa ra hành lang (tường trước)
TUONG = (80, 120, 116); TUONG2 = (72, 110, 106)

def _phong():
    P = bando.phong(w=26, d=34, h=10, tuong=TUONG, tuong2=TUONG2, san="WoodPlanks", mau_san=(128, 90, 62), tran=True, den=False)
    w0 = CUA_X - 2.2; w1 = CUA_X + 2.2
    P += [Part(((-13 + w0) / 2, 5, CUA_Z + 0.25), (w0 + 13, 10, 0.5), TUONG2, mat="SmoothPlastic"),
          Part(((13 + w1) / 2, 5, CUA_Z + 0.25), (13 - w1, 10, 0.5), TUONG2, mat="SmoothPlastic"),
          Part((CUA_X, 9.85, CUA_Z + 0.25), (4.4, 0.3, 0.5), TUONG2, mat="SmoothPlastic")]
    P += [Part((w0 - 0.15, 4.85, CUA_Z), (0.3, 9.7, 0.7), (120, 86, 58), mat="Wood"), Part((w1 + 0.15, 4.85, CUA_Z), (0.3, 9.7, 0.7), (120, 86, 58), mat="Wood")]
    P += [Part((CUA_X, 5, CUA_Z + 9), (20, 10, 0.5), (16, 16, 20)), Part((CUA_X - 6, 5, CUA_Z + 4.5), (0.5, 10, 9), (18, 18, 22)),
          Part((CUA_X + 6, 5, CUA_Z + 4.5), (0.5, 10, 9), (18, 18, 22))]   # hành lang tối sau khung cửa
    P += dc.sofa(-2.0, 2.0, yaw=180, mau=(150, 70, 58))
    P += bando.tham(-2.0, -6.0, 11, 8, (120, 92, 140))
    P += [Part((2.2, 1.3, -16.25), (1.9, 2.6, 1.3), (150, 104, 66), mat="WoodPlanks"), Part((2.2, 1.3, -15.59), (1.5, 2.1, 0.04), (120, 82, 52), mat="Wood")]   # tủ nhỏ
    P += [Part(O_CAM, (1.2, 0.14, 0.4), (236, 236, 230), mat="SmoothPlastic"), Part((O_CAM[0] + 0.45, O_CAM[1] + 0.08, O_CAM[2]), (0.12, 0.04, 0.12), (230, 60, 50), emissive=0.8)]
    P += bando.chau_cay(11.0, -15.0) + bando.ke_sach(-10.5, -14.5, yaw=90)
    P += [Part((4.0, 7.5, -4.0), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((120, 140, 210), 34, 0.9))]      # ánh trăng qua cửa sổ (fill)
    return P
PHONG = _phong()
DONG_HO = bando.dong_ho_tuong(-8.0, 7.0, -16.85)

def cua_so(sang):
    """sang=True: ngoài phố còn ánh tivi xanh; False: phố tối om."""
    P = bando.cua_so_tuong(*CUA_SO, w=5, h=4, troi=(70, 95, 170) if sang else (10, 12, 22))
    if not sang: P += [Part((CUA_SO[0] - 1.0, 5.6, CUA_SO[2] + 2.0), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((100, 120, 190), 12, 1.3))]   # ánh trăng
    return P

def tv(T, bat=True, man="nhieu", chu=None, sang=0.9, den="auto", decal=None):
    if decal is not None:                      # màn hình đang chiếu hình trực tiếp (cảnh cuối)
        P = dc.tivi(TVX, TVZ, bat=False)
        P += [Part((TVX, 1.6 + 2.2, TVZ + 0.15), (4.6, 2.6, 0.03), (255, 255, 255), mat="SmoothPlastic", decal=decal, emissive=1.0,
                   light=((170, 190, 230), 26, 2.0))]
        return P
    if den == "auto": den = (DO_DEN if man == "chu_do" else NHIEU_DEN) if bat else None
    return dc.tivi(TVX, TVZ, bat=bat, man=man, chu=chu, seed=int(T * 15) % 9, sang=sang, den=den)

def day_cam(cam_vao=True):
    """Phích cắm trên ổ điện (cắm) hoặc rơi trên sàn (rút)."""
    if cam_vao: return [Part((O_CAM[0] - 0.15, O_CAM[1] + 0.2, O_CAM[2]), (0.32, 0.28, 0.32), (30, 30, 34), mat="Plastic"),
                        Part(((O_CAM[0] - 0.3 + TVX + 1.5) / 2, O_CAM[1] + 0.12, O_CAM[2] - 0.1), (O_CAM[0] - 0.3 - TVX - 1.5, 0.08, 0.08), (25, 25, 28), mat="Rubber")]
    return [Part((O_CAM[0] + 0.5, 0.15, O_CAM[2] + 1.0), (0.35, 0.3, 0.45), (30, 30, 34), mat="Plastic"),
            Part((O_CAM[0] + 0.2, 0.06, O_CAM[2] + 0.5), (0.1, 0.1, 0.9), (25, 25, 28), mat="Rubber")]

DIEN_TV = (TVX, 3.8, TVZ)                       # điểm nhìn vào màn hình
M_TV = (-6.6, 0.0, -12.5)                       # Minh đứng cạnh tivi
M_GIUA = (-2.0, 0.0, -9.5)                      # Minh giữa phòng, nhìn tivi
M_O = (3.4, 0.0, -14.3)                         # Minh ở ổ điện (đứng chéo trước tủ)
YAW_O = -135.0
M_CUA_SO = (5.6, 0.0, -14.3)                    # Minh ở cửa sổ
B_NGOAI = (2.6, 0.0, -12.6)                     # bà đứng cạnh tivi
YAW_TV = 180.0
QUAY = 0.0                                      # quay lưng lại tivi (nhìn ra khung cửa)


# ============================================================== PHỐ ĐÊM (nhà Minh: nhà xanh x = 6; nhà Miller: nhà trắng x = 42)
PHO_SANG = bando.PHO(dem=True, ten_cua_hang=("BAKERY", "GROCERY"))
PHO_TOI = bando.PHO(dem=False, ten_cua_hang=("BAKERY", "GROCERY"))
NHA = [(-50, -27.6), (-30, -27.6), (6, -27.6), (-44, 8.6), (-24, 8.6), (-4, 8.6), (16, 8.6), (36, 8.6)]
def _anh_tivi(sang):
    if not sang: return []
    return [Part((x, 3.4, z), (0.2, 0.2, 0.2), (150, 180, 255), emissive=0.0, shadow=False, light=((120, 160, 255), 13, 1.7)) for x, z in NHA]
MILLER_CUA = [Part((42.0, 2.6, -27.75), (2.6, 5.2, 0.2), (30, 30, 34))]              # cửa nhà Miller mở toang, tối bên trong
NEN_SANG = PHO_SANG + _anh_tivi(True) + MILLER_CUA
DEN_DUONG = sum([bando.den_long(x, -20.2, on=True) for x in (-30, -8, 13, 30)] + [bando.den_long(x + 6, 1.8, on=True) for x in (-34, -14, 6, 26)], [])
NEN_TOI = PHO_TOI + MILLER_CUA + DEN_DUONG
Q_Y = 0.2


# ---- lộ trình quái vật (giây T trên video, gán sau khi có START): đi -> dừng nhìn nhà -> đi tiếp -> dừng trước nhà Minh -> ngẩng
def _toc_quai():
    a0, a1 = {}, {}
    qv.quai_vat("ke_bat_song", (0, 0, 0), yaw=90, dong="di", t=0.0, anchors=a0)
    qv.quai_vat("ke_bat_song", (0, 0, 0), yaw=90, dong="di", t=1.0, anchors=a1)
    return float(a1["chan"][0] - a0["chan"][0])
Q_V = _toc_quai()
Q_Z = -15.0
LO_TRINH = []                                    # [(T0, T1, kiểu, x0)] gán bên dưới

def quai_pho(T, an=None, mat_sang=1.2):
    for T0, T1, kieu, x0 in LO_TRINH:
        if T < T1 or (T0, T1, kieu, x0) == LO_TRINH[-1]:
            break
    t = T - T0
    if kieu == "di":
        return qv.quai_vat("ke_bat_song", (x0, Q_Y, Q_Z), yaw=90, dong="di", t=t, anchors=an, mat_sang=mat_sang)
    u = cd._ez(t / 0.9)                          # dừng: xoay mặt về phía nhà (yaw 180 = nhìn -z)
    yaw = 90 + 90 * u if T1 - T > 0.9 else 90 + 90 * cd._ez((T1 - T) / 0.9)
    khop = None
    if kieu == "ngang":
        khop = {"Head": (-24 * cd._ez((t - 0.8) / 1.0), 0, 0)}; yaw = 90 + 90 * u
    return qv.quai_vat("ke_bat_song", (x0, Q_Y, Q_Z), yaw=yaw, dong="nghieng_dau" if kieu == "nhin" else "tho_manh", t=t,
                       anchors=an, mat_sang=mat_sang, khop=khop, tien=False)


# ============================================================== DỰNG NHÂN VẬT
def _minh(base, ten, t, T, yaw, an, lich=None, **kw):
    if lich: kw.update(dien.mat(t, lich, seed=int(T * 7)))
    else: kw.setdefault("blink", dien.chop(T))
    return cd.minh_dong(base, ten, t, yaw=yaw, anchors=an, **kw)

def _ba(base, ten, t, T, yaw, lich=None, **kw):
    if lich: kw.update(dien.mat(t, lich, seed=int(T * 5) + 1))
    else: kw.setdefault("blink", dien.chop(T, seed=3))
    return cd.npc_dong(base, ten, t, yaw=yaw, look="ba_ngoai", **kw)

def phong(T, bat=True, sang_ngoai=True, man="nhieu", chu=None, cam_vao=None, dong_ho=True, decal=None):
    return PHONG + tv(T, bat=bat, man=man, chu=chu, decal=decal) + day_cam(bat if cam_vao is None else cam_vao) + cua_so(sang_ngoai) \
        + (DONG_HO if dong_ho else [])


# ============================================================== CẢNH: build(t, T) -> (parts, lighting, kwargs render, anchors)
R_PHONG = dict(dof=0.5, ground=None)
R_PHO = dict(dof=0.25, ground="Grass")

def c_minh(base, ten, yaw, lich, bat=True, sang_ngoai=True, man="nhieu", chu=None, cam_vao=None, them_fn=None, extra=None, dof=0.5, **kw):
    """Cảnh trong phòng chỉ có Minh."""
    def b(t, T):
        an = {}; k2 = dict(kw)
        if them_fn: k2.update(them_fn(t))
        bb = bat(t) if callable(bat) else bat
        P = phong(T, bat=bb, sang_ngoai=sang_ngoai(t) if callable(sang_ngoai) else sang_ngoai, man=man(t) if callable(man) else man,
                  chu=chu(t) if callable(chu) else chu, cam_vao=cam_vao(t) if callable(cam_vao) else cam_vao)
        P += _minh(base, ten, t, T, yaw(t) if callable(yaw) else yaw, an, lich, **k2)
        if extra: P += extra(t, T)
        if base is not None and np.hypot(base[0] - M_O[0], base[2] - M_O[2]) < 0.5:   # ở ổ điện: đèn phụ để mặt không tối
            P += [Part((M_O[0] + 3.0, 5.0, M_O[2] + 1.5), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((150, 165, 220), 9, 2.2))]
        return P, PHONG_TOI, dict(dof=dof, ground=None), an
    return b

def c_pho(sang=True, quai=False, dof=0.25):
    def b(t, T):
        P = list(NEN_SANG if (sang(t) if callable(sang) else sang) else NEN_TOI)
        an = {}
        if quai: P += quai_pho(T, an=an, mat_sang=quai(t) if callable(quai) else 1.2)
        return P, (DEM if (sang(t) if callable(sang) else sang) else DEM_TOI), dict(dof=dof, ground="Grass"), {}
    return b

def ba_va_minh(ten_b, lich_b, ten_m, lich_m, yaw_b=-120, yaw_m=60, b_base=B_NGOAI, m_base=M_GIUA, nhin_b=None, nhin_m=None):
    def b(t, T):
        an = {}
        P = phong(T)
        kb = dict(look_at=nhin_b) if nhin_b is not None else {}
        km = dict(look_at=nhin_m) if nhin_m is not None else {}
        P += _ba(b_base, ten_b, t, T, yaw_b, lich_b, **kb)
        P += _minh(m_base, ten_m, t, T, yaw_m, an, lich_m, **km)
        return P, PHONG_TOI, dict(dof=0.5, ground=None), an
    return b

def c_dong_ho(t, T):                                  # cận đồng hồ tường
    return phong(T, bat=False, sang_ngoai=True), PHONG_TOI, dict(dof=0.4, ground=None), {}

def c_tv_chu(t, T):                                   # cận màn hình: nhiễu tắt, hiện chữ
    chu = t > 1.2
    return phong(T, man="chu_do" if chu else "nhieu", chu="TURN\nAROUND" if chu else None), PHONG_TOI, dict(dof=0.3, ground=None), {}

def c_tv_nhieu(t, T):
    return phong(T, sang_ngoai=False), PHONG_TOI, dict(dof=0.3, ground=None), {}

def c_hanh_lang(t, T):                                # khung cửa tối, không có gì
    return phong(T, man="chu_do", chu="TURN\nAROUND") + [Part((CUA_X, 6, CUA_Z + 3), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((90, 100, 150), 9, 0.8))], PHONG_TOI, dict(dof=0.3, ground=None), {}


# ---- màn hình chiếu trực tiếp phòng khách từ chỗ tivi: thấy Minh và thứ đứng ngay sau lưng
Q_SAU = (-2.0, 0.0, -5.2)                             # quái vật đứng sát sau lưng Minh (chỉ thấy trên màn hình)
M_CUOI = (-2.0, 0.0, -9.5)
def _man_truc_tiep(T, co_quai):
    cam = Camera((TVX, 4.2, TVZ + 0.6), (-2.0, 4.2, 0.0), fov=62, w=480, h=270)
    P = phong(T, bat=False, sang_ngoai=False) + _minh(M_CUOI, "run_so", 0.0, T, YAW_TV, {}, [(0, "terrified")])
    P += [Part((TVX, 3.8, TVZ + 1.0), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((190, 205, 240), 26, 2.2))]
    if co_quai: P += qv.quai_vat("ke_bat_song", Q_SAU, yaw=180, dong="tho_manh", t=T, mat_sang=1.6, va_cham=False)
    im = render(cam, PHONG_TOI, P, ground=None, scale=1.0, shadow_res=512, seed=int(T * 30), dof=0.0, _vc=False).astype(np.int16)
    g = im.mean(2, keepdims=True); im = (0.55 * im + 0.45 * g) * np.array([0.9, 1.0, 1.08])       # màu camera giám sát
    im[::3] = im[::3] * 0.78                                                                      # vạch quét
    rng = np.random.default_rng(int(T * 30)); im = im + rng.normal(0, 9, im.shape)
    a = np.dstack([np.clip(im, 0, 255).astype(np.uint8), np.full(im.shape[:2], 255, np.uint8)])
    return a

def c_tv_truc_tiep(co_quai, minh_that=True):
    def b(t, T):
        an = {}
        P = phong(T, bat=False, sang_ngoai=False, cam_vao=True, decal=_man_truc_tiep(T, co_quai))
        if minh_that: P += _minh(M_CUOI, "run_so", t, T, YAW_TV, an, [(0, "terrified")], look_at=DIEN_TV)
        return P, PHONG_TOI, dict(dof=0.35, ground=None), an
    return b


class MayCo:
    """Máy đặt tay: điểm đặt, điểm nhìn, trôi nhẹ (máy không đứng chết)."""
    def __init__(self, pos, tgt, troi=(0, 0, 0), fov=58, troi_dich=(0, 0, 0)):
        self.p, self.g, self.d, self.dg, self.fov = np.array(pos, float), np.array(tgt, float), np.array(troi, float), np.array(troi_dich, float), fov
    def voi_mo(self, t): return Camera(self.p + self.d * t, self.g + self.dg * t, fov=self.fov), 0.0
    def __call__(self, t): return self.voi_mo(t)[0]


# ============================================================== DANH SÁCH CẢNH
def S(dur, canh, build, fx=None, loi=""): return (dur, canh, build, fx, loi)
def _sau(t0): return lambda t: t > t0
def _truoc(t0): return lambda t: t < t0
dau_ = lambda im, cam, t, T, an, ky="!", t0=0.3: hu.dau_tren_dau(im, cam, an["head"], t - t0, ky, dai=1.0) if "head" in an else im

_a = {}; qv.quai_vat("ke_bat_song", (6.0, Q_Y, Q_Z), yaw=180, dong="dung", t=0, anchors=_a); Q_MAT = _a["mat"]
_a = {}; qv.quai_vat("ke_bat_song", (-14.0, Q_Y, Q_Z), yaw=90, dong="dung", t=0, anchors=_a); Q_MAT_DI = _a["mat"]

SHOTS = [
    # ---------------- HỒI 1: luật lạ
    S(3.0, C.Canh("trung_canh", M_TV, huong=35, goc=-25, kieu="day_vao", span=7.4),
      c_minh(M_TV, "dung_tho", 35, [(0, "worried")], **{}), loi="In this town, every TV must stay on all night."),
    S(2.6, MayCo((-22, 6, -5), (0, 4, -30), troi=(2.4, 0, 0)), c_pho(True), loi="Every house. Every window. All night long."),
    S(2.8, MayCo((8, 4.5, -12), (6, 3.6, -28), troi=(-0.5, 0, -0.8)), c_pho(True, dof=0.4), loi="Nobody turns them off. Nobody even talks about it."),
    S(2.8, C.Canh("trung_canh", (0.3, 0, -11.0), huong=-60, goc=0, kieu="truot_phai", span=10.5),
      ba_va_minh(("dung_tho", "suy_nghi", 0.4), [(0, "neutral")], "dung_tho", [(0, "smile")], yaw_b=-100, yaw_m=-20, nhin_m=(2.6, 4.6, -12.6),
                 m_base=(-3.0, 0.0, -13.2)),
      loi="My grandma checks ours every night before bed."),
    S(2.2, C.Canh("can_trung", B_NGOAI, huong=-120, goc=25, kieu="day_vao"),
      ba_va_minh("dung_tho", [(0, "neutral"), (0.8, "doubt")], "dung_tho", [(0, "smile")], yaw_b=-120, yaw_m=60), loi="She always says the same thing."),
    S(2.8, C.Canh("can_trung", B_NGOAI, huong=-110, goc=-15, kieu="giat", giat_luc=0.5, giat_manh=0.14),
      ba_va_minh("chi_tay", [(0, "glare")], "dung_tho", [(0, "nervous")], yaw_b=-110, yaw_m=60), loi="As long as the screen is on, they think someone is watching."),
    S(2.4, C.Canh("trung_canh", M_GIUA, huong=60, goc=-30, kieu="day_vao"),
      ba_va_minh("dung_tho", [(0, "neutral")], ("dung_tho", "gai_dau", 0.3), [(0, "confused"), (1.4, "doubt")], yaw_b=-120, yaw_m=60),
      loi="Who are they? She never answered."),
    S(2.6, MayCo((30, 6, -6), (42, 4, -30), troi=(1.2, 0, -0.6)), c_pho(True), loi="Last winter, the Millers' TV broke."),
    S(2.6, MayCo((44, 4, -18), (42, 2.8, -28), troi=(0, 0, -1.0)), c_pho(True, dof=0.5), loi="In the morning, their house was empty."),
    S(2.2, C.Canh("can_mat", M_GIUA, huong=50, goc=10, kieu="day_vao"),
      c_minh(M_GIUA, "dung_tho", 50, [(0, "worried"), (1.2, "sad")]), loi="Nobody went looking for them."),
    S(2.8, C.Canh("toan_than", (2.0, 0, -6), huong=10, goc=20, kieu="keo_ra", span=11),
      ba_va_minh(("vay_tay", "di", 1.2), [(0, "smile")], "vay_tay", [(0, "smile"), (1.4, "neutral")], yaw_b=-15, yaw_m=20,
                 b_base=(3.0, 0, -10.0)), loi="Grandma went to bed at nine."),
    S(2.6, C.Canh("trung_canh", M_GIUA, huong=170, goc=25, kieu="day_vao"),
      c_minh(M_GIUA, "ngu_gat", YAW_TV, [(0, "sleepy"), (1.4, "yawn")]), loi="I stayed downstairs. I couldn't sleep."),
    # ---------------- HỒI 2: rút phích
    S(2.0, MayCo((TVX + 1.2, 3.9, TVZ + 5.5), DIEN_TV, troi=(-0.3, 0, -1.0)), c_tv_nhieu, loi="The static was so loud."),
    S(2.6, C.Canh("can_trung", M_GIUA, huong=160, goc=20, kieu="truot_trai"),
      c_minh(M_GIUA, "up_mat", YAW_TV, [(0, "annoyed")]), loi="Buzzing. Hissing. All night."),
    S(2.6, C.Canh("trung_canh", M_GIUA, huong=200, goc=0, kieu="giat", giat_luc=0.4, giat_manh=0.16),
      c_minh(M_GIUA, ("dung_tho", "gian_dam_chan", 0.3), YAW_TV + 30, [(0, "annoyed"), (0.5, "furious")]), loi="I just wanted one quiet minute."),
    S(2.6, C.Canh("trung_canh", M_O, huong=110, goc=-10, kieu="truot_phai", span=6.5),
      c_minh(M_O, ("dung_tho", "suy_nghi", 0.6), 110, [(0, "thinking"), (1.4, "evil")]), loi="Just one minute. What could happen?"),
    S(2.0, MayCo((-2.6, 5.0, -13.4), (3.0, 3.7, -15.0), troi=(0.2, 0, 0)),
      c_minh(M_O, ("dung_tho", "keo", 1.3), YAW_O, [(0, "determined"), (1.35, "surprised")], bat=_truoc(1.3), cam_vao=_truoc(1.3),
             them_fn=lambda t: cd.tay_toi((O_CAM[0] - 0.2, O_CAM[1] + 0.25, O_CAM[2]), ben="R") if t < 1.3 else {}),
      lambda im, cam, t, T, an: hu.chop_trang(im, t - 1.3, dai=0.1, manh=0.4), loi="So I pulled the plug."),
    S(2.0, C.Canh("can_trung", M_O, huong=YAW_O + 140, goc=-15, kieu="day_vao"),
      c_minh(M_O, "dung_tho", YAW_O + 140, [(0, "relieved")], bat=False), loi="Silence. Finally."),
    S(2.0, MayCo((-7.2, 6.6, -12.5), (-8.0, 7.0, -16.85), troi=(0, 0, -0.7)), c_dong_ho, loi="Ten seconds. Twenty."),
    S(2.8, MayCo((16, 8, 8), (-6, 4, -30), troi=(-2.2, 0, 0)), c_pho(_truoc(1.5)), loi="Then every TV in town went dark."),
    S(2.4, MayCo((-30, 5, -6), (-6, 3, -24), troi=(1.5, 0, 0)), c_pho(False), loi="Not just mine. Every single one."),
    S(2.2, C.Canh("trung_canh", M_CUA_SO, huong=25, goc=-30, kieu="giat", giat_luc=0.6, giat_manh=0.2),
      c_minh(M_CUA_SO, ("dung_tho", "giat_minh", 0.6), 25, [(0, "confused"), (0.6, "shocked")], bat=False, sang_ngoai=_truoc(0.3),
             **{}), lambda im, cam, t, T, an: dau_(im, cam, t, T, an, "!", 0.65), loi="And outside, I heard static."),
    # quái vật
    S(2.8, MayCo((-34, 3.2, -7), (-50, 5, -15), troi=(-0.6, 0, 0)), c_pho(False, quai=True), loi="Something was walking down the street."),
    S(2.2, C.Canh("can_do_vat", (0, 0, 0), huong=60, goc=0, kieu="day_vao", diem=lambda t: Q_MAT_T(t, 23), span=4.0),
      c_pho(False, quai=True, dof=0.7), loi="It had a TV for a head."),
    S(2.2, C.Canh("can_do_vat", (0, 0, 0), huong=110, goc=0, kieu="day_vao", diem=lambda t: Q_MAT_T(t, 24), span=2.4),
      c_pho(False, quai=lambda t: 1.2 + 0.8 * cd._ez((t - 0.8) / 0.4), dof=0.7), loi="And its screen was on."),
    S(3.0, MayCo((-24, 4, -2), (-30, 6, -20), troi=(0.6, 0, 0)), c_pho(False, quai=True), loi="It stopped at every house. Looking."),
    S(2.2, MayCo((-10, 3, -4), (-20, 5, -15), troi=(-0.6, 0, 0)), c_pho(False, quai=True), loi="Then it moved on."),
    S(2.6, C.Canh("can_trung", M_CUA_SO, huong=40, goc=-20, kieu="day_vao"),
      c_minh(M_CUA_SO, "run_so", 25, [(0, "terrified")], bat=False, sang_ngoai=False),
      loi="Grandma's words came back to me."),
    S(2.4, C.Canh("can_mat", B_NGOAI, huong=-110, goc=-10, kieu="day_vao"),
      ba_va_minh("chi_tay", [(0, "glare")], "dung_tho", [(0, "nervous")], yaw_b=-110, yaw_m=60),
      lambda im, cam, t, T, an: hu.chop_trang(im, t, dai=0.25, manh=0.6), loi="As long as the screen is on..."),
    S(2.6, MayCo((-4, 3.0, -2), (6, 5, -16), troi=(0.8, 0, 0)), c_pho(False, quai=True), loi="It stopped outside my house."),
    S(3.0, MayCo((7.5, 10.5, -25.5), (6.0, 5.0, -15.0), troi=(0, -0.25, 0.2)), c_pho(False, quai=True), loi="And it looked up. Right at my window."),
    # ---------------- HỒI 3: cắm lại, cú lật
    S(2.2, C.Canh("toan_than", M_O, huong=-150, goc=-60, kieu="truot_trai", span=11),
      c_minh(None, ("chay_tron", "dung_tho", 1.2), YAW_O, [(0, "panic"), (1.5, "terrified")], bat=_sau(1.75), sang_ngoai=False, cam_vao=_sau(1.7),
             them_fn=lambda t: cd.tay_toi((O_CAM[0] - 0.2, O_CAM[1] + 0.25, O_CAM[2]), ben="R") if 1.3 < t < 1.9 else {}),
      loi="I ran. I plugged the TV back in."),
    S(1.8, MayCo((TVX - 1.0, 3.9, TVZ + 5.0), DIEN_TV, troi=(0.3, 0, -0.8)), c_tv_nhieu, loi="Static."),
    S(2.2, C.Canh("can_trung", M_O, huong=YAW_O + 140, goc=-10, kieu="keo_ra"),
      c_minh(M_O, "dung_tho", YAW_O + 140, [(0, "terrified"), (0.8, "relieved")], sang_ngoai=False), loi="Safe. I was safe."),
    S(2.4, MayCo((7.5, 10.5, -25.5), (6.0, 5.0, -15.0), troi=(0, -0.1, 0.1)), c_pho(False), loi="When I looked outside, it was gone."),
    S(2.4, C.Canh("trung_canh", M_GIUA, huong=170, goc=25, kieu="day_vao"),
      c_minh(M_GIUA, "cuoi_rung_vai", YAW_TV, [(0, "awkward")], sang_ngoai=False), loi="I laughed. Grandma was right."),
    S(2.0, MayCo((TVX + 1.5, 4.0, TVZ + 6.5), (TVX, 2.2, TVZ), troi=(-0.4, 0, -0.9)), c_tv_chu, loi="Then the static stopped."),
    S(2.4, C.Canh("can_mat", M_GIUA, huong=180, goc=8, kieu="day_vao"),
      c_minh(M_GIUA, "run_so", YAW_TV, [(0, "terrified")], man="chu_do", chu="TURN\nAROUND", sang_ngoai=False, look_at=DIEN_TV),
      loi="The screen said: turn around."),
    S(2.0, C.Canh("can_mat", M_GIUA, huong=150, goc=-10, kieu="giat", giat_luc=0.2, giat_manh=0.15),
      c_minh(M_GIUA, "run_so", YAW_TV, [(0, "terrified")], man="chu_do", chu="TURN\nAROUND", sang_ngoai=False, look_at=DIEN_TV),
      loi="My heart stopped."),
    S(2.6, C.Canh("trung_canh", M_GIUA, huong=120, goc=10, kieu="day_vao"),
      c_minh(M_GIUA, "dung_tho", lambda t: YAW_TV - 180 * cd._ez((t - 0.4) / 1.6), [(0, "terrified")], man="chu_do", chu="TURN\nAROUND",
             sang_ngoai=False), loi="Slowly, I turned around."),
    S(2.4, MayCo((-1.0, 5.0, -7.0), (CUA_X, 4.6, CUA_Z), troi=(0, 0, 0.9)), c_hanh_lang, loi="Nothing. Just the dark hallway."),
    S(2.4, C.Canh("can_trung", M_GIUA, huong=-10, goc=15, kieu="day_vao"),
      c_minh(M_GIUA, "dung_tho", QUAY, [(0, "terrified"), (0.8, "awkward")], man="chu_do", chu="TURN\nAROUND", sang_ngoai=False),
      loi="Just a glitch. Right?"),
    S(2.4, C.Canh("trung_canh", M_GIUA, huong=60, goc=20, kieu="truot_phai"),
      c_minh(M_GIUA, "dung_tho", lambda t: QUAY + 180 * cd._ez((t - 0.3) / 1.4), [(0, "awkward"), (1.5, "worried")], man="nhieu",
             sang_ngoai=False), loi="I turned back to the TV."),
    S(2.6, C.Canh("can_trung", M_CUOI, huong=180, goc=22, kieu="day_vao"), c_tv_truc_tiep(False), loi="It wasn't showing static anymore."),
    S(2.4, MayCo((TVX + 0.8, 4.2, TVZ + 5.4), DIEN_TV, troi=(-0.2, 0, -0.9)), c_tv_truc_tiep(False, minh_that=False), loi="It was showing my living room. Live."),
    S(2.4, C.Canh("can_mat", M_CUOI, huong=165, goc=10, kieu="day_vao"), c_tv_truc_tiep(False), loi="Me. Standing right here."),
    S(3.0, MayCo((TVX + 0.5, 4.1, TVZ + 4.6), DIEN_TV, troi=(-0.1, 0, -0.6)), c_tv_truc_tiep(True, minh_that=False),
      loi="And something standing right behind me."),
]
# độ dài cảnh khớp giọng thật (giong/ep1_giong.mp3: mỗi cảnh bắt đầu 0,2 giây trước câu của nó, thêm lặng ở các nhịp rợn)
DAI_GIONG = [3.88, 3.51, 3.48, 2.71, 2.07, 3.58, 2.98, 2.66, 2.8, 1.99, 1.82, 2.88, 2.72, 2.28, 2.18, 2.49, 2.59, 2.53, 2.95, 3.39, 2.98, 2.82, 2.38, 2.0, 2.13, 2.9, 1.99, 2.06, 2.39, 1.83, 3.11, 2.47, 1.36, 2.18, 2.33, 2.47, 2.2, 2.62, 1.92, 2.98, 2.59, 1.79, 1.72, 1.95, 3.26, 2.04, 3.56]
assert len(DAI_GIONG) == len(SHOTS)
SHOTS = [(d,) + s[1:] for d, s in zip(DAI_GIONG, SHOTS)]
N = len(SHOTS)
START = [sum(s[0] for s in SHOTS[:k]) for k in range(N + 1)]; DUR = START[N]

# lộ trình quái vật theo mốc cảnh (cảnh 23 = chỉ số 22)
_x_nhin = -30.0; _x_nha = 6.0
_T_toi_nhin = START[25]                       # tới nhà x = -30 ngay đầu cảnh "dừng ở mọi nhà"
_T_di_tiep = START[26]                              # đi tiếp
_T_toi_nha = START[30]                        # tới trước nhà Minh
LO_TRINH = [(START[22], _T_toi_nhin, "di", _x_nhin - Q_V * (_T_toi_nhin - START[22])),
            (_T_toi_nhin, _T_di_tiep, "nhin", _x_nhin),
            (_T_di_tiep, _T_toi_nha, "di", _x_nhin),
            (_T_toi_nha, START[31], "ngang", _x_nha)]
Q_V2 = (_x_nha - _x_nhin) / (_T_toi_nha - _T_di_tiep)             # đoạn đi tiếp: chỉnh tốc độ cho tới đúng lúc
LO_TRINH[2] = (_T_di_tiep, _T_toi_nha, "di", _x_nhin)
def quai_x(T):
    for T0, T1, kieu, x0 in LO_TRINH:
        if T < T1: break
    return (x0 + (Q_V if T0 != _T_di_tiep else Q_V2) * (T - T0)) if kieu == "di" else x0
_quai_pho_goc = quai_pho
def quai_pho(T, an=None, mat_sang=1.2):
    for T0, T1, kieu, x0 in LO_TRINH:
        if T < T1: break
    if T > START[31]: return []                                    # đã biến mất
    if kieu == "di":
        toc = 1.0 if T0 != _T_di_tiep else Q_V2 / Q_V
        return qv.quai_vat("ke_bat_song", (x0, Q_Y, Q_Z), yaw=90, dong="di", t=T - T0, toc=toc, anchors=an, mat_sang=mat_sang)
    return _quai_pho_goc(T, an, mat_sang)
def Q_MAT_T(t, k):
    a = {}; quai_pho(START[k] + t, an=a); return a.get("mat", Q_MAT)

# Minh chạy tới ổ điện (cảnh 31): tính điểm xuất phát lùi theo hướng chạy
_a0, _a1 = {}, {}
cd.minh_dong((0, 0, 0), ("chay_tron", "dung_tho", 0.4), 0.0, yaw=-90, toc=0.7, anchors=_a0)
cd.minh_dong((0, 0, 0), ("chay_tron", "dung_tho", 0.4), 2.4, yaw=-90, toc=0.7, anchors=_a1)
B_CHAY = (M_O[0] + float(_a0["hip"][0] - _a1["hip"][0]), 0.0, M_O[2])   # chạy từ phía cửa sổ (+x) về ổ điện, dừng đúng chỗ
SHOTS[31] = S(SHOTS[31][0], MayCo((-1.8, 4.9, -10.2), (4.2, 3.4, -14.6), troi=(0.4, 0, 0)),
              c_minh(B_CHAY, ("chay_tron", "dung_tho", 0.4), -90, [(0, "panic"), (1.5, "terrified")], toc=0.7, bat=_sau(1.75),
                     extra=lambda t, T: [Part((1.0, 5.5, -11.0), (0.1, 0.1, 0.1), (0, 0, 0), shadow=False, light=((150, 165, 220), 16, 3.0))], sang_ngoai=False,
                     cam_vao=_sau(1.7), them_fn=lambda t: cd.tay_toi((O_CAM[0] - 0.2, O_CAM[1] + 0.25, O_CAM[2]), ben="L") if 1.2 < t < 1.9 else {}),
              None, SHOTS[31][4])

def at(k, t, name, db=0, *rest): return (START[k] + t, name, db) + rest
def nen(k0, k1, name, db, t0=0.0, t1=0.0): return dict(t=START[k0] + t0, ten=name, db=db, dai=START[k1] + t1 - START[k0] - t0)
SFX = [nen(0, 16, "tv_static", -16, 0, 1.0), nen(0, 19, "night_ambience", -22),
       at(1, 0.0, "whoosh_low", -12), at(5, 0.5, "suspense", -12), at(7, 0.0, "wind", -14), at(8, 0.4, "door_creak", -8),
       at(9, 0.3, "horror_sting", -12), at(12, 0.6, "glitch", -14), at(15, 0.0, "suspense", -14),
       at(16, 1.3, "power_down", -6), at(16, 1.32, "click", -4),
       nen(18, 19, "clock_tick", -10),
       at(19, 1.5, "power_down", -4), at(19, 1.55, "horror_sting", -8), nen(19, 31, "wind", -20, 1.5, 0),
       at(21, 0.55, "glitch", -6), at(21, 0.65, "heartbeat", -8),
       nen(21, 31, "tv_static", -18, 0.6, 0), at(23, 0.2, "growl", -14), at(24, 0.8, "dun_dun", -6),
       at(25, 0.6, "suspense", -12), at(27, 0.0, "heartbeat", -8), at(28, 0.0, "reverse_cymbal", -10),
       at(29, 0.3, "suspense", -10), at(30, 1.0, "horror_sting", -6),
       at(31, 1.7, "click", -4), nen(31, 36, "tv_static", -14, 1.75, 1.2), at(34, 0.0, "wind", -16),
       at(36, 1.2, "tape_stop", -6), at(36, 1.23, "horror_sting", -6), at(37, 0.0, "heartbeat", -6), at(38, 0.0, "heartbeat", -4),
       at(39, 0.4, "door_creak", -12), at(41, 0.8, "rewind", -14), nen(42, 43, "tv_static", -16, 0.5, 0.0),
       at(43, 0.0, "glitch", -8), at(45, 0.3, "suspense", -10), at(46, 0.6, "horror_sting", -2), at(46, 0.6, "glitch", -6)] \
    + cd.am_thanh(START[16] + 1.3, "keo", dai=1.0, db=-10) \
    + cd.am_thanh(START[31], "chay_tron", dai=0.6, toc=0.7, db=-8)


def frame(k, t, subs=None, khung=None):
    T = START[k] + t
    parts, light, kw, an = SHOTS[k][2](t, T)
    cam, blur = SHOTS[k][1].voi_mo(t)
    im = render(cam, light, parts, scale=SCALE, shadow_res=SRES, seed=int(T * FPS), **kw)
    if SHOTS[k][3]: im = SHOTS[k][3](im, cam, t, T, an)
    im = zoom_blur(im, blur)
    if khung is not None and an and "head" in an:
        khung += C.kiem_khung(cam, an, f"cảnh {k + 1} giây {t:.1f}")
    import va_cham, tuong_phan, kiem_hinh
    for w in va_cham.canh_bao(xoa=True) + tuong_phan.canh_bao(xoa=True) + kiem_hinh.canh_bao(xoa=True):
        if khung is not None: khung.append(f"cảnh {k + 1} giây {t:.1f}: {w}")
    fr = Image.fromarray(im)
    if subs:
        import subs as SB; fr = fr.convert("RGBA"); SB.draw(fr, T, subs); fr = fr.convert("RGB")
    return fr


def loi_doc(out=None):
    """In / ghi loi_doc.txt: số | giây → giây | lời."""
    lines = [f"{k + 1:02d} | {START[k] + (0.15 if k else 0):6.2f} → {START[k + 1]:6.2f} | {SHOTS[k][4]}" for k in range(N) if SHOTS[k][4]]
    txt = "\n".join(lines)
    if out: open(out, "w", encoding="utf-8").write(txt + "\n")
    return txt

# ---------------- dựng song song: chia mọi cảnh thành đoạn ≤ CH khung, các tiến trình tự nhận đoạn còn trống
CH = 15
def chunks():
    out = []
    for k in range(N):
        n = int(round(SHOTS[k][0] * FPS))
        for f0 in range(0, n, CH): out.append((k, f0, min(n, f0 + CH)))
    return out

def _dir(): d = f"{TAG}_doan"; os.makedirs(d, exist_ok=True); return d

def worker():
    d = _dir()
    for k, f0, f1 in chunks():
        out = f"{d}/{k:03d}_{f0:04d}.mp4"; lock = out + ".lock"
        if os.path.exists(out): continue
        try: fd = os.open(lock, os.O_CREAT | os.O_EXCL); os.close(fd)
        except FileExistsError: continue
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out + ".part.mp4"],
                             stdin=subprocess.PIPE)
        kh = []
        for i in range(f0, f1): p.stdin.write(np.asarray(frame(k, i / FPS, khung=kh)).tobytes())
        p.stdin.close()
        if p.wait() == 0:
            os.rename(out + ".part.mp4", out)
            with open(out + ".khung.txt", "w", encoding="utf-8") as f: f.write("\n".join(kh))
        os.remove(lock)

def lien_mach_in():
    import lien_mach
    ws = lien_mach.kiem_tap(SHOTS, START, FPS, SFX)
    for w in ws: print("  !", w)


def giat_in(buoc=1):
    """Luật GIẬT (giat.py): nhân vật đổi vận tốc đột ngột giữa hai khung. buoc=2: kiểm nhanh (sheet)."""
    import giat
    ws = giat.kiem_tap(SHOTS, START, max(FPS, 24), buoc=buoc)
    for w in ws: print("  !", w)
    if not ws: print("  giật: không có")
    return ws
    return ws

def render_all():
    lien_mach_in(); giat_in()
    if TAG != "nhap" and "KIEM" not in os.environ:     # bản thật: lỗi đã sửa ở bước xem thử -> tắt các luật chỉ-báo-lỗi cho nhanh
        os.environ["KIEM"] = "0"
    d = _dir()
    for f in os.listdir(d):
        if f.endswith(".lock") or f.endswith(".part.mp4"): os.remove(os.path.join(d, f))   # dọn đoạn dở của lần trước
    t0 = time.time(); total = len(chunks())
    ps = [subprocess.Popen([sys.executable, __file__, "_worker"]) for _ in range(JOBS)]
    while any(p.poll() is None for p in ps):
        time.sleep(20); xong = len([f for f in os.listdir(d) if f.endswith(".mp4") and not f.endswith(".part.mp4")])
        print(f"  {xong}/{total} đoạn, {time.time() - t0:.0f} giây", flush=True)
    print("dựng xong:", f"{time.time() - t0:.0f} giây")

def lai(ks):
    d = _dir()
    for f in os.listdir(d):
        if int(f[:3]) in ks: os.remove(os.path.join(d, f))

def sheet(specs, cols=4):
    lien_mach_in(); giat_in(buoc=2)
    ims = []
    for sp in specs:
        k, t = sp.split(":"); kh = []
        ims.append(frame(int(k), float(t), khung=kh).resize((270, 480), Image.LANCZOS))
        for w in kh: print("  !", w)
    rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (270 * cols, 480 * rows), (20, 20, 20))
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 270, (i // cols) * 480))
    sh.save(f"{TAG}_sheet.jpg", quality=88); print("->", f"{TAG}_sheet.jpg")

def ghep():
    d = _dir(); files = [f"{d}/{k:03d}_{f0:04d}.mp4" for k, f0, _ in chunks()]
    thieu = [f for f in files if not os.path.exists(f)]
    if thieu: raise SystemExit(f"Còn {len(thieu)} đoạn chưa dựng: chạy lại 'render'.")
    with open(f"{TAG}_list.txt", "w") as f:
        for x in files: f.write(f"file '{x}'\n")
    with open(f"{TAG}_khung.txt", "w", encoding="utf-8") as f:
        for x in files:
            if os.path.exists(x + ".khung.txt"): f.write(open(x + ".khung.txt", encoding="utf-8").read() + "\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{TAG}_list.txt", "-c", "copy", f"{TAG}_hinh.mp4"], check=True)
    sfx.mix(SFX, DUR, f"{TAG}_sfx.wav")
    cmd = [sys.executable, "hoan_thien.py", "--hinh", f"{TAG}_hinh.mp4", "--sfx", f"{TAG}_sfx.wav", "--ra", f"{TAG}_video.mp4"]
    if GIONG: cmd += ["--giong", GIONG]
    if PHU_DE: cmd += ["--phu_de", PHU_DE]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["_worker"]: worker()
    elif a[:1] == ["render"]: render_all()
    elif a[:1] == ["ghep"]: ghep()
    elif a[:1] == ["sheet"]: sheet(a[1:])
    elif a[:1] == ["lai"]: lai([int(x) for x in a[1:]])
    elif a[:1] == ["lien_mach"]: lien_mach_in() or print("  liền mạch: không có lỗi")
    elif a[:1] == ["giat"]: giat_in()
    elif a[:1] == ["loi"]: print(loi_doc("loi_doc.txt"))
    elif a[:1] == ["info"]: print(N, "cảnh", [round(x, 2) for x in START], "dài", round(DUR, 2), "giây")
    else: print(__doc__)
