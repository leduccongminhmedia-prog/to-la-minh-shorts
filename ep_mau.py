"""ep_mau.py - tập mẫu ngắn (~6,6 giây) dùng làm khuôn cho epN.py.
Bản xem nhanh:  TAG=nhap FPS=12 SCALE=0.35 SRES=768 python3 ep_mau.py 0 2 & TAG=nhap FPS=12 SCALE=0.35 SRES=768 python3 ep_mau.py 1 & wait
                TAG=nhap python3 ep_mau.py ghep
Bản thật:       python3 ep_mau.py 0 2 & python3 ep_mau.py 1 & wait ;  python3 ep_mau.py ghep
Cảnh đã render (shotK.mp4) sẽ được bỏ qua; muốn làm lại cảnh nào thì xóa đúng file đó."""
import os, sys, subprocess, numpy as np
from PIL import Image
from rbx3d import *
import subs as SB
import sfx

FPS = int(os.environ.get("FPS", 30)); SCALE = float(os.environ.get("SCALE", 0.667)); SRES = int(os.environ.get("SRES", 1536))
TAG = os.environ.get("TAG", "shot")
DAY, NIGHT = Lighting("day"), Lighting("night")


# ---------------- bối cảnh tĩnh: dựng một lần
def street(night=False):
    P = road(0, -10, length=260, width=18, yaw=90)
    P += house(-22, -34, lit=night) + house(0, -36, w=14, wall="Pastel Blue", wall_mat="WoodPlanks", roof="Dark stone grey", lit=night)
    P += house(22, -34, wall="Sand red", roof="Reddish brown", lit=night)
    P += tree(-11, -24, 0.9) + tree(12, -25, 1.0, leaves="Dark green") + fence(-30, -22, 30, -22)
    P += lamp_post(-6, -19, on=night) + lamp_post(9, -19, on=night)
    P += [Part((-14, 2.5, -19.5), (8, 5, 1), "Brick yellow", mat="Brick")]
    return P
STREET_DAY, STREET_NIGHT = street(), street(True)


# ---------------- hàm dựng từng cảnh: build(t) -> (parts, lighting, kwargs render)
def s_coins(t):
    P = list(STREET_DAY)
    P += minh((0, 0.2, -17), yaw=12, expr="happy", armR=25 + 20 * np.sin(t * 6), armL=-5)
    for i, (x, z) in enumerate(((-2.4, -14.8), (-1.5, -15.4), (2.2, -14.6))):
        P += coin((x, 0.32, z), flat=True, spin=i * 30)
    P += coin((2.6, 1.6 + 0.15 * np.sin(t * 4), -15.4), spin=t * 220, s=1.3)
    return P, DAY, dict(dof=0.45)

def s_close(t):
    P = list(STREET_DAY)
    P += minh((0, 0.2, -17), yaw=12, expr="surprised" if t < 0.9 else "laugh", head_tilt=-4 if t < 0.9 else 3)
    return P, DAY, dict(dof=0.7)

def s_night(t):
    P = list(STREET_NIGHT)
    P += minh((0, 0.2, -17), yaw=-8, expr="wink", armR=88)
    P += coin((-2.0, 0.32, -14.8), flat=True) + coin((1.8, 0.32, -15.0), flat=True, spin=40)
    return P, NIGHT, dict(dof=0.5)


SHOTS = [  # (giây, (cam_đầu, target_đầu), (cam_cuối, target_cuối), build)
    (2.2, ((5.5, 6.0, -1.0), (0, 3.4, -17)), ((3.2, 5.0, -8.5), (0, 3.6, -17)), s_coins),       # đẩy vào
    (2.0, ((1.8, 5.3, -11.0), (0, 4.55, -17)), ((0.8, 5.05, -11.8), (0, 4.55, -17)), s_close),  # cận mặt, giật zoom ở 0,9 s
    (2.4, ((-4.5, 5.0, -6.5), (0, 4.0, -17)), ((-1.5, 5.0, -7.5), (0, 4.0, -17)), s_night),    # trượt ngang, ban đêm
]
JOLT = {1: (0.9, 0.18, 0.2)}     # cảnh 1: giật zoom tại 0,9 s, dài 0,18 s, tiến 20% quãng tới target

SFX = [(0.0, "luot"), (0.15, "lap_lanh", -8), (1.2, "dong_xu"),
       (2.2 + 0.9, "giat_zoom"), (2.2 + 1.0, "nhun"),
       (4.2, "luot_nhanh"), (4.5, "phep_thuat", -4), (5.2, "ting", -6), (6.0, "chot_hai", -3)]
SUBS = []   # phụ đề chèn sau khi có giọng (mục B2 của SKILL.md)


def camera_at(k, t):
    dur, (p0, t0), (p1, t1), _ = SHOTS[k]; u = t / dur
    p = np.array(p0) + (np.array(p1) - np.array(p0)) * u; tg = np.array(t0) + (np.array(t1) - np.array(t0)) * u
    if k in JOLT:
        ts, d, amt = JOLT[k]; j = np.clip((t - ts) / d, 0, 1); j = 1 - (1 - j) ** 3
        p = p + (tg - p) * amt * j
    return Camera(p, tg, fov=58)


def frame(k, t):
    parts, light, kw = SHOTS[k][3](t)
    fr = Image.fromarray(render(camera_at(k, t), light, parts, scale=SCALE, shadow_res=SRES, seed=int(t * FPS), **kw)).convert("RGBA")
    if SUBS: SB.draw(fr, sum(s[0] for s in SHOTS[:k]) + t, SUBS)
    return fr.convert("RGB")


def render_shot(k):
    out = f"{TAG}{k}.mp4"
    if os.path.exists(out): return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", out + ".part.mp4"],
                         stdin=subprocess.PIPE)
    for i in range(int(round(SHOTS[k][0] * FPS))): p.stdin.write(frame(k, i / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.rename(out + ".part.mp4", out)


def ghep(music="assets/numbers.mp3"):
    """Ghép cảnh + hiệu ứng âm thanh + nhạc Numbers (1.15x). Khi đã có voice.wav thì dùng lệnh trộn đủ ở SKILL.md mục D."""
    dur = sum(s[0] for s in SHOTS)
    with open(f"{TAG}_list.txt", "w") as f:
        for k in range(len(SHOTS)): f.write(f"file '{TAG}{k}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{TAG}_list.txt", "-c", "copy", f"{TAG}_hinh.mp4"], check=True)
    sfx.mix(SFX, dur, f"{TAG}_sfx.wav")
    fc = (f"[1:a]atrim=0:{dur * 1.15:.3f},asetpts=N/SR/TB,asetrate=48000*1.15,aresample=44100,atrim=0:{dur:.3f},asetpts=N/SR/TB,"
          f"aformat=channel_layouts=stereo,volume=0.42,afade=t=in:st=0:d=0.3,afade=t=out:st={dur - 1.5:.3f}:d=1.5[m];"
          f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.9[s];"
          f"[m][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85:level=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{TAG}_hinh.mp4", "-stream_loop", "-1", "-i", music, "-i", f"{TAG}_sfx.wav",
                    "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{dur:.3f}", "-movflags", "+faststart", f"{TAG}_ep_mau.mp4"], check=True)
    print("->", f"{TAG}_ep_mau.mp4")


if __name__ == "__main__":
    if sys.argv[1:] == ["ghep"]: ghep()
    else:
        for k in map(int, sys.argv[1:]): render_shot(k)
