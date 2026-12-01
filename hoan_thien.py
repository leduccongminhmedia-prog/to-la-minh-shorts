"""hoan_thien.py - một lệnh ra video cuối: hình + phụ đề + giọng + hiệu ứng âm thanh + nhạc Numbers (1.15x).

    python3 hoan_thien.py --hinh hinh.mp4 --ra video.mp4 [--giong voice_final.wav] [--phu_de subs.json]
                          [--sfx sfx.wav] [--nhac assets/numbers.mp3] [--crf 20]

- Không có --giong: chỉ nhạc + hiệu ứng (bản chưa có giọng).
- Phụ đề vẽ bằng subs.py (1 dòng, ≤4 chữ, từ khóa đỏ mận, không dấu câu). Hình 3D không phải dựng lại.
- Âm thanh: nhạc ~-22 dB và tự nhỏ xuống khi có giọng (sidechain), giọng nén nhẹ, alimiter level=0 (đỉnh ≤ -1,9 dB).
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import subs as SB


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                        "-of", "json", path], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d), float(j["format"]["duration"])


def chen_phu_de(src, dst, subs, crf):
    w, h, fps, dur = probe(src)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps}",
                            "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", dst],
                           stdin=subprocess.PIPE)
    n, fs = 0, w * h * 3
    while True:
        buf = dec.stdout.read(fs)
        if len(buf) < fs: break
        t = n / fps; n += 1
        if any(a <= t < b for a, b, _ in subs):
            fr = Image.frombytes("RGB", (w, h), buf).convert("RGBA"); SB.draw(fr, t, subs); buf = fr.convert("RGB").tobytes()
        enc.stdin.write(buf)
    enc.stdin.close(); enc.wait(); dec.wait()
    return n


def tron_am(video, out, dur, giong=None, sfx=None, nhac=None):
    ins = ["-i", video]; fc = []; mix = []
    k = 1
    if nhac:
        ins += ["-stream_loop", "-1", "-i", nhac]
        fc.append(f"[{k}:a]atrim=0:{dur * 1.15:.3f},asetpts=N/SR/TB,asetrate=48000*1.15,aresample=44100,atrim=0:{dur:.3f},asetpts=N/SR/TB,"
                  f"aformat=sample_rates=44100:channel_layouts=stereo,volume=0.42,afade=t=in:st=0:d=0.3,afade=t=out:st={max(dur - 1.5, 0):.3f}:d=1.5[m]")
        k += 1
    if giong:
        ins += ["-i", giong]
        fc.append(f"[{k}:a]aformat=sample_rates=44100:channel_layouts=stereo,acompressor=threshold=0.08:ratio=4:attack=5:release=120:makeup=3,asplit[v1][v2]")
        if nhac:
            fc.append("[m][v1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=400[md]"); mix += ["[md]", "[v2]"]
        else:
            fc.append("[v1]anullsink"); mix += ["[v2]"]
        k += 1
    elif nhac:
        mix.append("[m]")
    if sfx:
        ins += ["-i", sfx]
        fc.append(f"[{k}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={0.8 if giong else 0.9}[s]"); mix.append("[s]"); k += 1
    if not mix:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-c", "copy", "-movflags", "+faststart", out], check=True); return
    fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=longest:normalize=0,apad,atrim=0:{dur:.3f},alimiter=limit=0.8:level=0[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", out], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hinh", required=True); ap.add_argument("--ra", required=True)
    ap.add_argument("--giong"); ap.add_argument("--phu_de"); ap.add_argument("--sfx")
    ap.add_argument("--nhac", default=os.path.join(HERE, "assets", "numbers.mp3")); ap.add_argument("--khong_nhac", action="store_true")
    ap.add_argument("--crf", type=int, default=20)
    a = ap.parse_args()
    dur = probe(a.hinh)[3]; src = a.hinh
    if a.phu_de:
        subs = [tuple(s) for s in json.load(open(a.phu_de))]
        tmp = a.ra + ".pd.mp4"; n = chen_phu_de(a.hinh, tmp, subs, a.crf); src = tmp
        print(f"phụ đề: {len(subs)} cụm trên {n} khung")
    tron_am(src, a.ra, dur, a.giong, a.sfx, None if a.khong_nhac else a.nhac)
    if src != a.hinh: os.remove(src)
    print("->", a.ra, f"({dur:.2f} giây)")


if __name__ == "__main__":
    main()
