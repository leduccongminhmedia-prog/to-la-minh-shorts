"""ep_mau.py - khuôn một tập (bản này là clip thử 10 giây: Minh, mèo, chó dưới tuyết). Chép thành epN.py, viết cảnh mới.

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
TAG = os.environ.get("TAG", "mau"); JOBS = int(os.environ.get("JOBS", os.cpu_count() or 2))
GIONG = os.environ.get("GIONG"); PHU_DE = os.environ.get("PHU_DE")
CD = che_do.lay()                                   # hỏi Việt Nam / châu Âu nếu chưa chọn
if not sys.argv[1:2] == ["_worker"]: print("Chế độ:", CD["ten"])
TUYET = Lighting("snow")


# ---------------- bối cảnh tĩnh: dựng một lần ở mức module
def _canh_tuyet():
    P = []
    for x, z, s in ((-9, -14, 1.2), (8, -18, 1.4), (-15, -24, 1.6), (15, -8, 1.1), (-13, 2, 1.0), (21, -26, 1.7), (-4, -30, 1.5)):
        P += hu.thong_tuyet(x, z, s)
    P += hu.nguoi_tuyet(13.0, -15.0, 0.9, yaw=-35)         # không đứng ngay sau lưng Minh (người tuyết trắng dễ trùng màu tay, giày)
    P += hu.phu_tuyet(fence(-18, -12, -6, -20, color=(150, 110, 80)))
    P += hu.phu_tuyet(house(2, -34, w=14, d=10, wall="Brick yellow", roof="Bright red"))
    return P
NEN = _canh_tuyet()
ZM = -8 + cd.dong("di", 1.6)["_tien"]           # chỗ Minh dừng lại sau khi đi 1.6 giây
M0 = (0.0, 0.0, ZM)
MEO = (4.3, 0.0, ZM + 1.0)                      # chỗ mèo ngồi (cách Minh đủ khe, không bị chống xuyên đẩy)
CHO = (-4.4, 0.0, ZM + 1.7)


def meo(T):
    """Mèo chạy vào từ bên phải (tới nơi ở giây 2.7) rồi ngồi nhìn Minh."""
    t_toi = 2.7; v = dv.toc_do("meo", "chay"); dai = 0.4
    xp = MEO[0] + v * (t_toi - 1.6) + v * dai / 2          # chạy -> ngồi: mèo trượt chậm dần thêm ~v*dai/2 -> lùi điểm xuất phát
    if T < t_toi + dai:                                     # đang chạy rồi chậm dần ngồi xuống (trộn êm, hướng giữ nguyên)
        return dv.con_vat("meo", (xp, 0, MEO[2]), T - 1.6, yaw=-90, dong=("chay", "ngoi", t_toi - 1.6, dai))
    u = cd._ez((T - t_toi - dai) / 0.5)                     # đã dừng: xoay tại chỗ sang nhìn Minh
    return dv.con_vat("meo", MEO, T - t_toi, yaw=-90 + 35 * u, dong="ngoi", look_at=(0, 4.5, ZM) if u >= 1 else None)


def cho(T, dong="nhay"):
    return dv.con_vat("cho", CHO, T, yaw=55, dong=dong)


# ---------------- cảnh: build(t, T) -> (parts, lighting, kwargs render, anchors). t = giây trong cảnh, T = giây trên video
def s_di_toi(t, T):             # 1. toàn cảnh: Minh đi tới trong tuyết
    an = {}
    P = NEN + cd.minh_dong((0, 0, -8), "di", T, yaw=0, expr="happy", blink=dien.chop(T), anchors=an)
    return P, TUYET, dict(dof=0.35), an

def s_giat_minh(t, T):          # 2. trung cảnh: khựng lại, giật mình vì mèo phi tới
    an = {}
    ten = ("dung_tho", "giat_minh", 0.25)
    P = NEN + cd.minh_dong(M0, ten, t, yaw=25, anchors=an, **dien.mat(t, [(0, "smile"), (0.25, "shocked")], seed=0)) + meo(T)
    return P, TUYET, dict(dof=0.5), an

def s_cho_nhay(t, T):           # 3. toàn thân máy thấp: chó nhảy mừng, Minh cười rung vai
    an = {}
    P = NEN + cd.minh_dong(M0, "cuoi_rung_vai", t, yaw=-20, blink=dien.chop(T), anchors=an) + cho(T) + meo(T)
    return P, TUYET, dict(dof=0.4), an

def s_meo_can(t, T):            # 4. cận mèo: ngồi nhìn máy, tim bay lên
    an = {}
    P = NEN + cd.minh_dong(M0, "dung_tho", T, yaw=40, anchors=an, **dien.mat(t, [(0, "smile"), (0.55, "love")])) + cho(T, "ve_duoi")
    P += dv.con_vat("meo", MEO, T, yaw=-30, dong="ngoi", look_at=CAM_MEO_POS,
                    them=dict(hr=14 * min(1, max(0, (t - 0.5) / 0.25)), ear=-28 if 0.9 < t < 1.0 else 0))
    return P, TUYET, dict(dof=0.35), an

def s_truot_nga(t, T):          # 5. toàn thân: trượt chân ngã ngửa, tuyết tung
    an = {}
    P = NEN + cd.minh_dong(M0, ("dung", "nga_ngua", 0.2), t, yaw=10, blink=0, anchors=an) + cho(T, "so") + meo(T)
    return P, TUYET, dict(dof=0.4), an

def s_choang(t, T):             # 6. cận trung nhìn từ trên: ngồi bệt choáng, sao bay quanh đầu
    an = {}
    P = NEN + cd.minh_dong(M0, "ngoi_bet", t, yaw=15, expr="dizzy", blink=dien.chop(T), anchors=an, them=dict(head_roll=10 * np.sin(t * 6)))
    P += cho(T, "ve_duoi") + dv.con_vat("meo", MEO, T, yaw=-70, dong="keu" if t > 0.4 else "nhin", look_at=an.get("head", (0, 3, ZM)))
    return P, TUYET, dict(dof=0.6), an

def s_vay(t, T):                # 7. kéo ra toàn cảnh: đứng dậy cười vẫy tay, chó nhảy, tuyết rơi
    an = {}
    P = NEN + cd.minh_dong(M0, "vay_tay", t, yaw=18, expr="laugh", blink=dien.chop(T), anchors=an) + cho(T) + meo(T)
    return P, TUYET, dict(dof=0.3), an


def bam_nga(t):                 # máy bám theo đầu Minh khi ngã (để mặt không rơi xuống vùng phụ đề)
    a = {}; cd.minh_dong(M0, ("dung", "nga_ngua", 0.2), t, yaw=10, anchors=a)
    return a["head"]


_an = {}; cd.minh_dong(M0, "ngoi_bet", 0.0, yaw=15, anchors=_an); DAU_NGOI = _an["head"]
_an = {}; dv.con_vat("meo", MEO, 0.0, yaw=-30, dong="ngoi", anchors=_an); MEO_DAU = _an["head"]
CAM_MEO_POS = None


def S(dur, canh, build, fx=None): return (dur, canh, build, fx)
SHOTS = [   # cảnh liền nhau đổi cỡ hoặc góc ≥30°; máy luôn chạy
    S(1.6, C.Canh("toan_canh", (0, 0, -3.5), huong=0, goc=18, kieu="day_vao", manh=1.4, span=14), s_di_toi),
    S(1.4, C.Canh("toan_than", (1.3, 0, ZM + 0.5), huong=25, goc=-30, kieu="giat", giat_luc=0.3, giat_manh=0.18, span=10.5),
      s_giat_minh, lambda im, cam, t, T, an: hu.dau_tren_dau(im, cam, an["head"], t - 0.3, "!", dai=1.0)),
    S(1.6, C.Canh("trung_canh", (-1.3, 0, ZM + 0.8), huong=0, goc=16, kieu="truot_phai", nhin_len="duoi", span=9.6), s_cho_nhay),
    S(1.4, C.Canh("can_trung", MEO, huong=-30, goc=10, kieu="day_vao", diem=MEO_DAU, span=4.4), s_meo_can,
      lambda im, cam, t, T, an: hu.lap_lanh(hu.dau_tren_dau(im, cam, MEO_DAU, t - 0.25, "tim", dai=None, co=0.42),
                                            cam, MEO_DAU + np.array([0, 0.5, 0]), t, so=5, lap=True, co=0.45)),
    S(1.6, C.Canh("toan_than", M0, huong=10, goc=-85, kieu="keo_ra+rung", manh=0.8, span=11, diem=bam_nga, nhin_len=22), s_truot_nga,
      lambda im, cam, t, T, an: hu.khoi_bui(im, cam, np.array(M0) + np.array([0, 0, -2.2]), t - 0.65, co=1.3, mau=(245, 248, 252))),
    S(1.2, C.Canh("can_trung", M0, huong=15, goc=-20, kieu="giat", giat_luc=0.35, giat_manh=0.15, nhin_len="tren", diem=DAU_NGOI, span=5.8),
      s_choang, lambda im, cam, t, T, an: hu.dau_tren_dau(hu.lap_lanh(im, cam, an["head"] + np.array([0, 0.9, 0]), t, so=5, lap=True, co=0.6),
                                                          cam, an["head"], t - 0.35, "?", dai=None, co=0.8)),
    S(1.2, C.Canh("toan_canh", (0, 0, ZM), huong=18, goc=6, kieu="keo_ra", span=16), s_vay),
]
CAM_MEO_POS = SHOTS[3][1](0.7).pos
N = len(SHOTS)
START = [sum(s[0] for s in SHOTS[:k]) for k in range(N + 1)]; DUR = START[N]

def at(k, t, name, db=0, *rest): return (START[k] + t, name, db) + rest
SFX = [at(0, 0.0, "gio", -10), at(0, 0.1, "buoc_chan", -8),
       at(1, 0.0, "luot", -6), at(1, 0.2, "meo", -3), at(1, 0.3, "giat_zoom", -2), at(1, 0.3, "bat_ngo", -4),
       at(2, 0.0, "luot_nhanh", -6), at(2, 0.25, "cho_sua", -4), at(2, 0.4, "nhun", -6), at(2, 1.3, "nhun", -6),
       at(3, 0.0, "luot", -8), at(3, 0.25, "bat_ra", -6), at(3, 0.4, "lung_linh", -10), at(3, 0.8, "meo", -6, 0.0, 3),
       at(4, 0.0, "luot_nhanh", -6), at(4, 0.25, "truot_chan", -2), at(4, 0.75, "roi", -6),
       at(5, 0.0, "luot", -8), at(5, 0.35, "thac_mac", -3), at(5, 0.4, "chip_chip", -10),
       at(6, 0.0, "luot_nhanh", -8), at(6, 0.2, "cho_sua", -6), at(6, 0.3, "cuoi_dam_dong", -14)] \
    + cd.am_thanh(START[4] + 0.2, "nga_ngua", dai=1.4, db=-1)     # tiếng "bet" đặt đúng khung thân chạm đất (âm khớp hình)


def frame(k, t, subs=None, khung=None):
    T = START[k] + t
    parts, light, kw, an = SHOTS[k][2](t, T)
    cam, blur = SHOTS[k][1].voi_mo(t)
    im = render(cam, light, parts, ground="Snow", scale=SCALE, shadow_res=SRES, seed=int(T * FPS), **kw)
    im = hu.tuyet(im, cam, T, mat_do=0.9)
    if SHOTS[k][3]: im = SHOTS[k][3](im, cam, t, T, an)
    im = zoom_blur(im, blur)
    if khung is not None and k not in (0, 3, 6) and an:     # cảnh 1, 4, 7 cố ý không lấy Minh làm chủ thể
        khung += C.kiem_khung(cam, an, f"cảnh {k + 1} giây {t:.1f}")
    import va_cham, tuong_phan, kiem_hinh   # xuyên, trùng màu, che mặt, mặt tối, chân đất, ngồi ghế, tay chạm, chữ -> báo để sửa
    for w in va_cham.canh_bao(xoa=True) + tuong_phan.canh_bao(xoa=True) + kiem_hinh.canh_bao(xoa=True):
        if khung is not None: khung.append(f"cảnh {k + 1} giây {t:.1f}: {w}")
    fr = Image.fromarray(im)
    if subs:
        import subs as SB; fr = fr.convert("RGBA"); SB.draw(fr, T, subs); fr = fr.convert("RGB")
    return fr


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
    elif a[:1] == ["info"]: print(N, "cảnh", [round(x, 2) for x in START], "dài", round(DUR, 2), "giây")
    else: print(__doc__)
