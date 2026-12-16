"""xem_thu.py - vẽ nhanh bảng xem thử (contact sheet).
    python3 xem_thu.py nhan_vat      -> bang_nhan_vat.jpg  (mọi nhân vật trong nhanvat.CAST)
    python3 xem_thu.py ban_do        -> bang_ban_do.jpg    (mọi bối cảnh trong bando.py, kèm thời gian dựng mỗi khung)
    python3 xem_thu.py mat           -> bang_bieu_cam_d.jpg (24 biểu cảm kiểu mặt "d" + vài chi tiết thêm)
    python3 xem_thu.py mat_minh      -> bang_bieu_cam_minh.jpg (46 biểu cảm trên đầu Minh, tên Anh / Việt)
    python3 xem_thu.py dong_tac      -> bang_chuyen_dong.jpg (mọi động tác + tư thế của chuyen_dong.py)
    python3 xem_thu.py dong_vat      -> bang_dong_vat.jpg (15 con vật cạnh Minh + 12 động tác của chó)
    python3 xem_thu.py hieu_ung      -> bang_hieu_ung.jpg (mọi hiệu ứng của hieu_ung.py)
    python3 xem_thu.py co_canh       -> bang_co_canh.jpg (6 cỡ cảnh của cam.py, vạch mắt 40% + vùng phụ đề)
    python3 xem_thu.py tuoi          -> bang_tuoi.jpg (cỡ người theo tuổi đứng trước cửa nhà: em bé ... người lớn to)
    python3 xem_thu.py dao_cu        -> bang_dao_cu.jpg (mọi đạo cụ của dao_cu.py cạnh Minh)
    python3 xem_thu.py cam_tay       -> bang_cam_tay.jpg (Minh cầm từng đồ cầm tay)
    python3 xem_thu.py hong          -> bang_hong.jpg (đạo cụ LÀNH và HỎNG mức 0,3 / 0,6 / 1,0 + cảnh đang sập của hu_hong.py)"""
import sys, time, numpy as np
from PIL import Image, ImageDraw
from rbx3d import *
import bando as B
from nhanvat import npc, CAST


def grid(tiles, cols, w, h, out):
    rows = (len(tiles) + cols - 1) // cols; sh = Image.new("RGB", (w * cols, h * rows))
    for i, p in enumerate(tiles): sh.paste(p, ((i % cols) * w, (i // cols) * h))
    sh.save(out, quality=88); print("->", out)


def nhan_vat(out="bang_nhan_vat.jpg"):
    tiles = []
    for i, n in enumerate(CAST):
        P = [Part((0, -0.5, 0), (40, 1, 40), (170, 175, 170), mat="Concrete")] + npc((0, 0, 0), 14, n, ["smile", "happy", "laugh", "wink", "smug", "neutral"][i % 6])
        im = render(Camera((2.6, 3.8, 14), (0, 3.2, 0), fov=40), Lighting("day"), P, ground="Concrete", scale=0.35, shadow_res=768)
        p = Image.fromarray(im).crop((190, 330, 890, 1580)).resize((240, 428)); ImageDraw.Draw(p).text((6, 6), n, fill=(255, 255, 255)); tiles.append(p)
    grid(tiles, 6, 240, 428, out)


def ban_do(out="bang_ban_do.jpg", sc=0.3):
    jobs = [
        ("PHO", lambda: B.PHO() + minh((2, 0.2, -16), yaw=10, expr="happy") + npc((-2.5, 0.2, -17), 20, "ban_than", "laugh"), "day", ((9, 6, 4), (0, 4.5, -18)), "Grass"),
        ("PHO dem", lambda: B.PHO(dem=True) + minh((2, 0.2, -16), yaw=10, expr="smug"), "night", ((8, 5.5, 2), (0, 4.5, -18)), "Grass"),
        ("PHO doc", lambda: B.PHO(), "day", ((-60, 7, -10), (40, 4, -14)), "Grass"),
        ("QUANG_TRUONG", lambda: B.QUANG_TRUONG() + npc((-3, 0.6, -14), 15, "thi_truong", "happy"), "day", ((6, 7, 14), (0, 8, -30)), "Grass"),
        ("TRUONG_HOC", lambda: B.TRUONG_HOC() + npc((-3, 0.1, -16), 15, "hoc_sinh_nam", "happy") + npc((2, 0.1, -15), -10, "hoc_sinh_nu"), "day", ((8, 7, 10), (0, 7, -30)), "Grass"),
        ("CONG_VIEN", lambda: B.CONG_VIEN() + npc((8, 0, -6), -30, "be_gai", "laugh") + npc((11, 0, -7), -40, "ba_ngoai"), "day", ((22, 7, 10), (2, 2, -20)), "Grass"),
        ("LOP_HOC", lambda: B.LOP_HOC() + npc((0, 0, -7), 0, "co_giao", "smile", armR=70), "indoor", ((7, 7.5, 12), (0, 5, -8)), None),
        ("THU_VIEN", lambda: B.THU_VIEN() + npc((2, 0, -2), -20, "thay_giao", "thinking"), "indoor", ((6, 7, 12), (0, 5, -6)), None),
        ("PHONG_NGU", lambda: B.PHONG_NGU() + minh((2, 0, -3), yaw=-10, expr="sleepy"), "indoor", ((6, 6.5, 10), (-1, 4, -5)), None),
        ("TIEM_BANH", lambda: B.TIEM_BANH() + npc((0, 0, -8.5), 0, "dau_bep", "happy"), "indoor", ((5, 6.5, 12), (0, 4.5, -6)), None),
        ("BIEN", lambda: B.BIEN() + minh((0, 0, -6), yaw=15, expr="happy"), B.anh_sang("bien"), ((0.5, 5.8, 13), (0, 4.4, -12)), "Sand"),
        ("RUNG", lambda: B.RUNG() + minh((0, 0, -6), yaw=15, expr="happy"), B.anh_sang("rung"), ((0.5, 6, 12), (0, 4.5, -14)), "LeafyGrass"),
        ("PHO_DEM", lambda: B.PHO_DEM() + minh((-8, 0.2, -16), yaw=15, expr="happy"), B.anh_sang("dem"), ((-3, 6, 2), (-7, 4.5, -20)), "Grass"),
        ("BACKROOMS", lambda: B.BACKROOMS() + minh((0, 0, 8), yaw=15, expr="scared"), B.anh_sang("backrooms"), ((3, 5, 20), (0.5, 4.8, 0)), None),
    ]
    tiles = []
    for name, build, lt, (cp, ct), g in jobs:
        P = build(); t0 = time.time()
        im = render(Camera(cp, ct), Lighting(lt) if isinstance(lt, str) else lt, P, ground=g, scale=sc, shadow_res=768, dof=0.2 if g is None else 0.0); dt = time.time() - t0
        p = Image.fromarray(im).resize((270, 480)); ImageDraw.Draw(p).text((6, 6), f"{name} {len(P)} part {dt:.1f}s", fill=(255, 0, 0)); tiles.append(p)
    grid(tiles, 5, 270, 480, out)


def mat_minh(out="bang_bieu_cam_minh.jpg"):
    """Mọi biểu cảm trên đầu Minh (3D, cận mặt): tên tiếng Anh + tên tiếng Việt."""
    vi = {v: k for k, v in EXPR_ALIAS.items() if "_" in k or k in ("vui", "so", "lo", "buon", "khoc", "gian", "buc", "ghe", "ngai", "soc", "then", "doi", "met", "ngap", "them", "ngon", "luom", "hoang", "choang")}
    tiles = []; nen = [Part((0, -0.5, 0), (40, 1, 40), (200, 205, 200), mat="Concrete")]
    for e in EXPRESSIONS:
        P = nen + minh((0, 0, 0), yaw=12, expr=e)
        im = render(Camera((0.9, 4.75, 4.6), (0, 4.55, 0), fov=40, w=720, h=720), Lighting("day"), P, ground="Concrete", scale=0.35, shadow_res=512, grain=0)
        p = Image.fromarray(im).resize((200, 200)); d = ImageDraw.Draw(p)
        d.rectangle((0, 178, 200, 200), fill=(0, 0, 0)); d.text((4, 182), f"{e} / {vi.get(e, '')}", fill=(255, 255, 255)); tiles.append(p)
    grid(tiles, 8, 200, 200, out)


def mat(out="bang_bieu_cam_d.jpg"):
    tiles = []; skin = (234, 188, 152)
    extra = ["d+kinh+mi", "d+ria", "d+kinh_den", "d+ma_hong+tan_nhang"]
    for i, e in enumerate(EXPRESSIONS[:24] + ["smile", "smug", "neutral", "happy"]):
        st = "d" if i < 24 else extra[i - 24]; f = face(e, st); bg = np.zeros((512, 512, 3), np.uint8); bg[:] = skin
        a = f[..., 3:4] / 255; p = Image.fromarray((bg * (1 - a) + f[..., :3] * a).astype(np.uint8)).resize((160, 160))
        ImageDraw.Draw(p).text((4, 145), f"{e} {st}", fill=(0, 0, 0)); tiles.append(p)
    grid(tiles, 7, 160, 160, out)


def _o(im, ten, w=216, h=384):
    p = Image.fromarray(im).resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(p)
    d.rectangle((0, h - 22, w, h), fill=(0, 0, 0)); d.text((5, h - 18), ten, fill=(255, 255, 255)); return p


def dong_tac(out="bang_chuyen_dong.jpg"):
    import chuyen_dong as cd
    T = {"di": 0.2, "chay": 0.15, "ron_ren": 0.4, "chay_tron": 0.15, "nhay_tai_cho": 0.45, "nhay_mung": 0.38, "lan": 0.2, "vay_tay": 0.1,
         "dap_bua": 0.4, "gian_dam_chan": 0.3, "nhun_vai": 0.3, "vo_tay": 0.4, "ngu_gat": 2.4, "lac_dau": 0.15, "gat_dau": 0.2,
         "nhay_toi": 0.5, "cui_chao": 0.6}
    tiles = []; nen = [Part((0, -0.5, 0), (60, 1, 60), (190, 196, 190), mat="Concrete")]
    for n in list(cd.MOTIONS) + list(cd.POSE):
        t = T.get(n, cd.DAI.get(n, 0.6))
        P = nen + cd.minh_dong((0, 0, 0), n, t, them=dict(_tien=0.0) if n in ("di", "chay", "chay_tron", "ron_ren", "lan", "day", "keo", "nhay_toi", "be_do_di") else None)
        im = render(Camera((5.5, 5.2, 10.5), (0, 2.9, 0), fov=58), Lighting("day"), P, ground="Concrete", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, n))
    grid(tiles, 8, 216, 384, out)


def dong_vat(out="bang_dong_vat.jpg"):
    import dong_vat as dv
    tiles = []
    for l in dv.SPEC:
        P = dv.con_vat(l, (0, 0, 0), 0.3, yaw=30, dong="tho") + minh((-3.3, 0, -1.5), yaw=20)
        im = render(Camera((4.5, 4.2, 10.5), (-0.5, 2.6, 0), fov=58), Lighting("day"), P, ground="Grass", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, l))
    for d in dv.DONG:
        P = dv.con_vat("cho", (0, 0, 0), 0.35, yaw=-60, dong=d, them=dict(tien=0.0) if d in ("di", "chay") else None)
        im = render(Camera((2.4, 3.2, 7.5), (0, 1.5, 0), fov=58), Lighting("day"), P, ground="Grass", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, f"cho {d}"))
    for l, d in (("heo", "ngoi"), ("cuu", "ngoi"), ("bo", "ngoi"), ("ngua", "ngoi"), ("bo", "ngu"), ("cuu", "ngu"), ("meo", "ngoi"), ("tho", "ngoi"), ("gau", "ngoi")):
        h = {"bo": 3.0, "ngua": 3.6, "gau": 3.2}.get(l, 2.2)
        P = dv.con_vat(l, (0, 0, 0), 0.35, yaw=-60, dong=d)
        im = render(Camera((h * 1.1, h * 1.45, h * 3.4), (0, h * 0.62, 0), fov=58), Lighting("day"), P, ground="Grass", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, f"{l} {d}"))
    grid(tiles, 9, 216, 384, out)


def hieu_ung(out="bang_hieu_ung.jpg"):
    import hieu_ung as hu, dong_vat as dv
    an = {}
    P = hu.thong_tuyet(-7, -10) + hu.thong_tuyet(8, -14, 1.3) + hu.nguoi_tuyet(6, -6) + minh((0, 0, 0), yaw=10, anchors=an)
    P += dv.con_vat("meo", (2.4, 0, 1.0), 0.5, yaw=-40, dong="ngoi")
    cam = Camera((2.0, 4.6, 11.5), (0, 3.2, 0), fov=58); lt = Lighting("snow")
    base = render(cam, lt, P, ground="Snow", scale=0.4, shadow_res=1024, grain=0); hd = an["head"]
    jobs = [("tuyet", lambda: hu.tuyet(base, cam, 1.0)), ("mua", lambda: hu.mua(base, cam, 1.0)), ("la_roi", lambda: hu.la_roi(base, cam, 1.0)),
            ("nang_choi", lambda: hu.nang_choi(base, cam, Lighting("day"))), ("khoi_bui", lambda: hu.khoi_bui(base, cam, (0, 0, 0), 0.3)),
            ("no", lambda: hu.no(base, cam, (3, 0, -3), 0.25)), ("lap_lanh", lambda: hu.lap_lanh(base, cam, (2.4, 1.8, 1.0), 0.5)),
            ("mo_hoi", lambda: hu.mo_hoi(base, cam, hd, 0.3)), ("nuoc_mat suoi", lambda: hu.nuoc_mat(base, cam, hd, 0.4)),
            ("nuoc_mat chay", lambda: hu.nuoc_mat(base, cam, hd, 0.6, kieu="chay"))]
    for k in ["?", "!", "?!", "...", "tim", "zzz", "gian", "y_tuong"]:
        jobs.append((f"dau_tren_dau {k}", (lambda k=k: hu.dau_tren_dau(base, cam, hd, 0.5, k))))
    jobs += [("vach_toc_do tron", lambda: hu.vach_toc_do(base, 0.2)), ("vach_toc_do ngang", lambda: hu.vach_toc_do(base, 0.2, kieu="ngang")),
             ("chop_trang", lambda: hu.chop_trang(base, 0.05))]
    grid([_o(f(), n) for n, f in jobs], 7, 216, 384, out)


def co_canh(out="bang_co_canh.jpg"):
    import cam as C
    an = {}; P = B.CONG_VIEN() + minh((0, 0, 0), yaw=15, anchors=an); tiles = []
    for co, nl in [("toan_canh", "ngang"), ("toan_than", "ngang"), ("trung_canh", "ngang"), ("trung_canh", "tren"), ("trung_canh", "duoi"),
                   ("can_trung", "ngang"), ("can_mat", "ngang")]:
        cam = C.Canh(co, (0, 0, 0), huong=15, goc=25, kieu="dung_yen", nhin_len=nl)(0)
        im = np.ascontiguousarray(render(cam, Lighting("day"), P, scale=0.25, shadow_res=768, grain=0))
        im[int(0.4 * 1920) - 2:int(0.4 * 1920) + 2] = (230, 40, 40)
        for y in (0.55, 0.74): im[int(y * 1920) - 2:int(y * 1920) + 2] = (250, 220, 40)
        tiles.append(_o(im, f"{co} {nl}"))
    grid(tiles, 7, 216, 384, out)


def tuoi(out="bang_tuoi.jpg"):
    """Mọi cỡ tuổi cạnh nhau, trước cửa nhà ống (cửa 7,4 stud): người luôn thấp hơn cửa, trẻ con nhỏ hẳn."""
    P = B.nha_ong(0, -7.5, w=26, tang=1, hoa=False)
    xs = [-8.5, -5.6, -2.6, 0.6, 4.0, 7.6]
    ds = [("em_be", "be_trai"), ("tre_nho", "be_gai"), ("tre_em", "hs_tieu_hoc_nam"), ("thieu_nien", "hoc_sinh_nam"), ("nguoi_lon", None), ("nguoi_lon_to", "thay_giao")]
    for x, (t, look) in zip(xs, ds):
        P += (minh((x, 0, 0.5), yaw=0, expr="smile") if look is None else npc((x, 0, 0.5), 0, look, "smile", tuoi=t))
    cam = Camera((0, 5.2, 21), (0, 4.2, -2), fov=50, w=1920, h=1080)
    im = render(cam, Lighting("day"), P, ground="Grass", scale=0.5, shadow_res=1024, grain=0)
    p = Image.fromarray(im); d = ImageDraw.Draw(p)
    for x, (t, look) in zip(xs, ds):
        u, _ = cam.project(np.array([x, 0, 0.5])); d.rectangle((u[0] - 70, 1010, u[0] + 70, 1040), fill=(0, 0, 0))
        d.text((u[0] - 62, 1016), f"{t} {TUOI[t][0]}", fill=(255, 255, 255))
    p.save(out, quality=88); print("->", out)


def hong(out="bang_hong.jpg"):
    """Đạo cụ lành và hỏng (hu_hong.lam_hong) ở 3 mức, và cảnh nhà đang sập theo tien."""
    import hu_hong as HH
    jobs = [("nha_ong", lambda: B.nha_ong(0, -6), ((10, 8, 22), (1, 6, -3))),
            ("cua_hang", lambda: B.cua_hang(0, -6), ((10, 8, 21), (1, 6, -3))),
            ("oto", lambda: B.oto(0, 0, yaw=60), ((5, 4.5, 11), (0, 1.8, 0))),
            ("cay + den + ghe", lambda: B.cay_thu(-3, -3) + B.den_long(2.5, -1) + B.ghe_cong_vien(0, 1), ((4, 6, 16), (0, 4, -1)))]
    tiles = []
    for ten, f, (cp, ct) in jobs:
        P0 = f()
        for m in (0.0, 0.3, 0.6, 1.0):
            P = P0 if m == 0 else HH.lam_hong(P0, muc=m, seed=4)
            im = render(Camera(cp, ct), Lighting("day"), P, ground="Grass", scale=0.22, shadow_res=768, grain=0)
            tiles.append(_o(im, f"{ten} " + ("LANH" if m == 0 else f"hong {m}")))
    P0 = B.nha_ong(0, -6)
    for u in (0.15, 0.35, 0.6, 1.0):
        im = render(Camera((10, 8, 22), (1, 6, -3)), Lighting("day"), HH.lam_hong(P0, muc=1.0, seed=4, tien=u), ground="Grass", scale=0.22,
                    shadow_res=768, grain=0)
        tiles.append(_o(im, f"dang sap tien={u}"))
    grid(tiles, 8, 216, 384, out)


TREN_BAN = {"den_ban", "laptop", "dong_ho_bao_thuc", "tra_sua", "bat_pho", "banh_kem", "pizza", "ga_ran", "banh_mi", "cup_vang",
            "chong_sach", "den_than", "qua_cau_pha_le", "tien_giay"}


def dao_cu(out="bang_dao_cu.jpg", ten=None):
    """Mọi đạo cụ của dao_cu.py, mỗi ô có Minh đứng cạnh để thấy tỉ lệ; đồ nhỏ đặt trên bàn."""
    import dao_cu as DC
    tiles = []
    for n in (ten or list(DC.DANH_SACH)):
        P = []; yb = 0.0
        if n in TREN_BAN:
            P += DC.ban_an(0, 0, w=4.0, d=3.0, khan=False); yb = 2.73
        kw = dict(y=yb)
        if n == "ufo": kw = dict(y=7.5, tia=True)
        if n == "tivi": kw["chu"] = None
        P += DC.lay(n, 0, 0, **kw)
        C = np.concatenate([p.corners() for p in P]); lo, hi = C.min(0), C.max(0)
        mx = hi[0] + 2.6
        P += minh((mx, 0, 0.0), yaw=-15, expr="smile")
        top = max(hi[1], 6.4); cx = (lo[0] + mx + 2.0) / 2; w = (mx + 2.0) - lo[0]
        dist = max(top * 1.2 / 1.11, w * 1.05) + 5
        cam = Camera((cx + dist * 0.12, top * 0.55 + dist * 0.1, dist), (cx, top * 0.45, 0))
        im = render(cam, Lighting("day"), P, ground="Concrete", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, n))
    grid(tiles, 9, 216, 384, out)


def cam_tay(out="bang_cam_tay.jpg"):
    """Minh cầm từng đồ cầm tay (cũ + mới), tay gập khuỷu đưa ra trước."""
    import chuyen_dong as cd, dao_cu as DC
    ds = ["bua", "dien_thoai", "coc", "sach", "kiem", "hoa", "kem", "bong_bay", "tui", "co"] + DC.CAM_TAY
    tiles = []; nen = [Part((0, -0.5, 0), (60, 1, 60), (190, 196, 190), mat="Concrete")]
    for n in ds:
        P = nen + minh((0, 0, 0), yaw=25, expr="happy", armR=40, elbowR=60, holdR=cd.do_vat(n))
        im = render(Camera((4.0, 5.0, 10.5), (0, 3.2, 0), fov=58), Lighting("day"), P, ground="Concrete", scale=0.22, shadow_res=768, grain=0)
        tiles.append(_o(im, n))
    grid(tiles, 10, 216, 384, out)


if __name__ == "__main__":
    {"nhan_vat": nhan_vat, "ban_do": ban_do, "mat": mat, "dong_tac": dong_tac, "dong_vat": dong_vat, "hieu_ung": hieu_ung,
     "co_canh": co_canh, "mat_minh": mat_minh, "tuoi": tuoi, "hong": hong, "dao_cu": dao_cu, "cam_tay": cam_tay}[sys.argv[1] if len(sys.argv) > 1 else "ban_do"]()
