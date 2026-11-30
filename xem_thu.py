"""xem_thu.py - vẽ nhanh bảng xem thử (contact sheet).
    python3 xem_thu.py nhan_vat      -> bang_nhan_vat.jpg  (mọi nhân vật trong nhanvat.CAST)
    python3 xem_thu.py ban_do        -> bang_ban_do.jpg    (mọi bối cảnh trong bando.py, kèm thời gian dựng mỗi khung)
    python3 xem_thu.py mat           -> bang_bieu_cam_d.jpg (24 biểu cảm kiểu mặt "d" + vài chi tiết thêm)"""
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
    ]
    tiles = []
    for name, build, lt, (cp, ct), g in jobs:
        P = build(); t0 = time.time()
        im = render(Camera(cp, ct), Lighting(lt), P, ground=g, scale=sc, shadow_res=768, dof=0.2 if g is None else 0.0); dt = time.time() - t0
        p = Image.fromarray(im).resize((270, 480)); ImageDraw.Draw(p).text((6, 6), f"{name} {len(P)} part {dt:.1f}s", fill=(255, 0, 0)); tiles.append(p)
    grid(tiles, 5, 270, 480, out)


def mat(out="bang_bieu_cam_d.jpg"):
    tiles = []; skin = (234, 188, 152)
    extra = ["d+kinh+mi", "d+ria", "d+kinh_den", "d+ma_hong+tan_nhang"]
    for i, e in enumerate(EXPRESSIONS + ["smile", "smug", "neutral", "happy"]):
        st = "d" if i < 24 else extra[i - 24]; f = face(e, st); bg = np.zeros((512, 512, 3), np.uint8); bg[:] = skin
        a = f[..., 3:4] / 255; p = Image.fromarray((bg * (1 - a) + f[..., :3] * a).astype(np.uint8)).resize((160, 160))
        ImageDraw.Draw(p).text((4, 145), f"{e} {st}", fill=(0, 0, 0)); tiles.append(p)
    grid(tiles, 7, 160, 160, out)


if __name__ == "__main__":
    {"nhan_vat": nhan_vat, "ban_do": ban_do, "mat": mat}[sys.argv[1] if len(sys.argv) > 1 else "ban_do"]()
