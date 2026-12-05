"""tao_sheet.py - vẽ bảng model giang hồ. Mọi ảnh ghi vào assets/.
    python3 tao_sheet.py bang      -> bang_giangho.jpg (4 nhân vật x 4 góc: trước, chéo, ngang, sau)
    python3 tao_sheet.py bien_the  -> bang_bien_the.jpg (mọi biến thể trang phục, nhìn chéo)
    python3 tao_sheet.py mat       -> bang_bieu_cam.jpg (6 biểu cảm mỗi nhân vật)
    python3 tao_sheet.py anh       -> anh/<slug>_<bien_the>_<goc>.png (slug theo tiểu sử) (ảnh rời)
    python3 tao_sheet.py dong_tac  -> bang_dong_tac.jpg (6 động tác mỗi nhân vật)
    python3 tao_sheet.py dao_cu    -> bang_dao_cu_gh.jpg (xấp tiền, ghế da, bàn gỗ, xe tải)
    python3 tao_sheet.py xam       -> bang_xam.jpg (cận hai tay mỗi người từ 4 phía)
    python3 tao_sheet.py phu_kien  -> bang_phu_kien.jpg (vòng cổ đứng riêng + cận mặt)
    python3 tao_sheet.py demo      -> demo_4_nguoi.jpg (cả bốn đứng cạnh Minh, tỉ lệ thật)"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
ASSETS = os.path.join(HERE, "assets"); os.makedirs(ASSETS, exist_ok=True)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rbx3d import *
import giangho as G
SC = float(os.environ.get("SCALE", 0.6)); SR = int(os.environ.get("SRES", 1024))
GOC = {"truoc": 0, "cheo": 35, "ngang": 90, "sau": 180}


def chup(ma, bt, yaw, expr=None, w=340, h=450, **pose):
    P = [Part((0, -0.5, 0), (40, 1, 40), (150, 152, 150), mat="Concrete"), Part((0, 8, -9), (60, 22, 1), (118, 122, 130), mat="Concrete")] + G.nv(ma, (0, 0, 0), yaw, bt, expr, **pose)
    im = render(Camera((1.2, 4.2, 22), (0, 3.3, 0), fov=36), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR)
    H0, W0 = im.shape[:2]
    c = Image.fromarray(im).crop((int(W0 * .12), int(H0 * .25), int(W0 * .88), int(H0 * .815)))
    return c.resize((w, h))


def luoi(tiles, cols, w, h, out):
    rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (w * cols, h * rows), (30, 30, 34))
    for i, p in enumerate(tiles): sh.paste(p, ((i % cols) * w, (i // cols) * h))
    out = os.path.join(ASSETS, out); sh.save(out, quality=90); print("->", out)


try: _FT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 15)
except Exception: _FT = None


def ghi(im, s, y=6, col=(255, 255, 255)):
    d = ImageDraw.Draw(im); d.text((9, y + 1), s, fill=(0, 0, 0), font=_FT); d.text((8, y), s, fill=col, font=_FT); return im


def bang():
    tiles = []
    for ma in G.NHAN_VAT:
        for g, yw in GOC.items():
            t = chup(ma, None, yw); ghi(t, f"{G.NHAN_VAT[ma]['biet_danh']} · trước" if g == "truoc" else {"cheo": "chéo", "ngang": "ngang", "sau": "sau"}[g]); tiles.append(t)
    luoi(tiles, 4, 340, 450, "bang_giangho.jpg")


def bien_the():
    tiles = []
    for ma, v in G.NHAN_VAT.items():
        for bt in v["bien_the"]:
            t = chup(ma, bt, 30); ghi(t, f"{v['biet_danh']}"); ghi(t, bt, 20, (255, 220, 120)); tiles.append(t)
    luoi(tiles, 5, 340, 450, "bang_bien_the.jpg")


def mat():
    tiles = []
    for ma in G.NHAN_VAT:
        for e in ("smug", "happy", "angry", "surprised", "crying", "deadpan"):
            t = chup(ma, None, 12, e); ghi(t, f"{G.NHAN_VAT[ma]['slug']} {e}"); tiles.append(t)
    luoi(tiles, 6, 340, 450, "bang_bieu_cam.jpg")


def anh():
    OUT = os.environ.get("ANH", os.path.join(ASSETS, "anh")); os.makedirs(OUT, exist_ok=True)
    for ma, v in G.NHAN_VAT.items():
        for bt in v["bien_the"]:
            for g, yw in GOC.items():
                chup(ma, bt, yw, w=480, h=640).save(os.path.join(OUT, f"{v['slug']}_{bt}_{g}.png"))
    print("xong anh/")


DONG_TAC = ["dung_tho", "vay_tay", "khoanh_tay", "chong_nanh", "cuoi_rung_vai", "chi_tay"]


DONG_TAC = ["dung_tho", "vay_tay", "khoanh_tay", "chong_nanh", "cuoi_rung_vai", "chi_tay"]
NEN = lambda: [Part((0, -0.5, 0), (40, 1, 40), (150, 152, 150), mat="Concrete"), Part((0, 8, -9), (60, 22, 1), (118, 122, 130), mat="Concrete")]


def _cat(im, box=(.12, .25, .88, .815), sz=(340, 450)):
    H0, W0 = im.shape[:2]
    return Image.fromarray(im).crop((int(W0 * box[0]), int(H0 * box[1]), int(W0 * box[2]), int(H0 * box[3]))).resize(sz)


def dong_tac():
    tiles = []
    for ma in G.NHAN_VAT:
        for dt in DONG_TAC:
            P = NEN() + G.nv_dong(ma, (0, 0, 0), dt, 0.6, yaw=22)
            t = _cat(render(Camera((1.2, 4.2, 22), (0, 3.3, 0), fov=36), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR))
            ghi(t, f"{G.NHAN_VAT[ma]['biet_danh']}"); ghi(t, dt, 22, (255, 220, 120)); tiles.append(t)
    luoi(tiles, 6, 340, 450, "bang_dong_tac.jpg")


def xam():
    """Cận 2 cánh tay mỗi nhân vật từ 4 phía: thấy hình xăm quấn kín quanh tay."""
    tiles = []
    for ma in G.NHAN_VAT:
        for g, yw in (("trước", 0), ("bên trái", -90), ("sau", 180), ("bên phải", 90)):
            P = NEN() + G.nv(ma, (0, 0, 0), yw)
            im = render(Camera((0, 3.1, 12.5), (0, 3.0, 0), fov=30), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR)
            t = _cat(im, (.0, .33, 1.0, .64), (420, 300)); ghi(t, f"{G.NHAN_VAT[ma]['biet_danh']} · {g}"); tiles.append(t)
    luoi(tiles, 4, 420, 300, "bang_xam.jpg")


def phu_kien():
    """Vòng cổ đứng riêng (tách khỏi người) + cận mặt từng nhân vật (kính, khuyên, tóc, nón)."""
    tiles = []
    for ma in G.NHAN_VAT:
        P = [Part((0, 1.0, -3), (30, 20, 1), (60, 62, 68), mat="Concrete")] + G.vong_co(ma)
        im = render(Camera((0.6, 3.25, 7.4), (0, 3.15, 0), fov=34), Lighting("day"), P, ground=None, scale=SC, shadow_res=SR)
        t = _cat(im, (.08, .3, .92, .72), (340, 340)); ghi(t, f"{G.NHAN_VAT[ma]['biet_danh']} · vòng cổ"); tiles.append(t)
    for ma in G.NHAN_VAT:
        P = NEN() + G.nv(ma, (0, 0, 0), 25)
        im = render(Camera((1.8, 4.9, 7.4), (0, 4.25, 0), fov=32), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR)
        t = _cat(im, (.08, .3, .92, .72), (340, 340)); ghi(t, f"{G.NHAN_VAT[ma]['biet_danh']} · cận"); tiles.append(t)
    luoi(tiles, 4, 340, 340, "bang_phu_kien.jpg")


def dao_cu():
    import dao_cu_gh as D
    jobs = [("xap_tien", D.xap_tien(0, -6, 20), ((3, 5, 8), (0, 1, -6))), ("ghe_da", D.ghe_da(0, -6, 20), ((6, 6, 12), (0, 2.6, -6))),
            ("ban_go", D.ban_go(0, -6, 20), ((6, 6, 12), (0, 1.8, -6))), ("xe_tai", D.xe_tai(0, -8, 35), ((14, 8, 14), (0, 3.5, -8)))]
    tiles = []
    for n, P0, (cp, ct) in jobs:
        P = [Part((0, -0.5, 0), (60, 1, 60), (150, 152, 150), mat="Concrete")] + P0 + minh((-6, 0, -4), yaw=30)
        im = render(Camera(cp, ct, fov=46), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR)
        p = Image.fromarray(im).resize((270, 480)); ghi(p, n); tiles.append(p)
    luoi(tiles, 4, 270, 480, "bang_dao_cu_gh.jpg")


def demo():
    import chuyen_dong as cd, dao_cu_gh as D
    P = [Part((0, -0.5, 0), (80, 1, 80), (150, 152, 150), mat="Concrete"), Part((0, 9, -12), (80, 26, 1), (118, 122, 130), mat="Concrete")]
    P += minh((-12.5, 0, 0), yaw=25, expr="smile")
    P += G.nv("nhan_vat_02.md", (-7, 0, 0), yaw=15, armR=40)
    P += G.nv("nhan_vat_04.md", (7.5, 0, 0), yaw=-18)
    P += D.ban_go(0, -3.5, 0) + D.xap_tien(0.2, -3.5, 10, y=2.64)
    P += G.nv("nhan_vat_01.md", (0, 0, -6.2), yaw=0, bien_the="ao_hoa_van", expr="laugh")
    P += D.ghe_da(14, -4, -25)
    P += G.nv_dong("nhan_vat_03.md", (14, 0, -4), "ngoi_ghe", 0.8, yaw=-25, bien_the="tee_dai_bang", them=cd.ngoi_len(1.99))
    im = render(Camera((0.5, 5.2, 36), (0.5, 3.0, -2), fov=36, w=1920, h=1080), Lighting("day"), P, ground="Concrete", scale=SC, shadow_res=SR)
    Image.fromarray(im).save(os.path.join(ASSETS, "demo_4_nguoi.jpg"), quality=90); print("-> assets/demo_4_nguoi.jpg")


if __name__ == "__main__":
    {"bang": bang, "bien_the": bien_the, "mat": mat, "anh": anh, "demo": demo, "dong_tac": dong_tac, "dao_cu": dao_cu, "xam": xam, "phu_kien": phu_kien}[sys.argv[1]]()
