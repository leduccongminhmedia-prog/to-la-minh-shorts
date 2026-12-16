"""kiem_tra.py - tự kiểm tra video trước khi giao (đo bằng số, không cần nghe).

    python3 kiem_tra.py video.mp4 [--phu_de subs.json] [--giong voice_final.wav]

Kiểm: khung 1080x1920 dọc, fps, độ dài; âm lượng (trung bình, đỉnh); khung lặp; phụ đề (≤4 chữ, không dấu câu,
không cụm quá ngắn/chồng nhau; chế độ Việt Nam: còn dấu thanh, châu Âu: phụ đề là tiếng Anh); phụ đề khớp tiếng nói (cụm không có tiếng / tiếng nói không có chữ).
In "OK" hoặc "LỖI" từng mục; mã thoát 1 nếu có lỗi.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import subs as SB
import che_do

loi = []
def bao(ok, ten, chi_tiet=""):
    print(("  OK  " if ok else "  LỖI ") + ten + (f": {chi_tiet}" if chi_tiet else ""))
    if not ok: loi.append(ten)


def tieng_noi(wav, hop=0.02):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = int(16000 * hop); m = len(x) // n
    db = 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-6)
    return db > -38, hop


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--phu_de"); ap.add_argument("--giong")
    ap.add_argument("--dai", type=float, help="độ dài mong muốn (giây)")
    ap.add_argument("--khung", help="file cảnh báo khung hình do ep_mau.py ghi (cam.kiem_khung từng cảnh)")
    a = ap.parse_args()
    cd = che_do.lay()
    print("Kiểm tra", a.video, "| chế độ", cd["ten"])
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                                   "-of", "json", a.video], capture_output=True, text=True, check=True).stdout)
    v = [s for s in j["streams"] if s["codec_type"] == "video"][0]; aud = [s for s in j["streams"] if s["codec_type"] == "audio"]
    dur = float(j["format"]["duration"]); n_, d_ = v["r_frame_rate"].split("/"); fps = float(n_) / float(d_)
    bao(v["width"] == 1080 and v["height"] == 1920, "khung dọc 1080x1920", f"{v['width']}x{v['height']}")
    bao(fps >= 24, "fps", f"{fps:.2f}")
    bao(a.dai is None or abs(dur - a.dai) < 0.2, "độ dài", f"{dur:.2f} giây")
    bao(len(aud) > 0, "có âm thanh")
    if aud:
        r = subprocess.run(["ffmpeg", "-i", a.video, "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
        mean = float(re.search(r"mean_volume: ([-\d.]+)", r).group(1)); mx = float(re.search(r"max_volume: ([-\d.]+)", r).group(1))
        lo, hi = (-21.5, -16.5) if a.giong else (-26, -18)
        bao(lo <= mean <= hi, "âm lượng trung bình", f"{mean} dB (nên {lo}…{hi})")
        bao(mx <= -1.0, "đỉnh âm lượng", f"{mx} dB (≤ -1,0)")
    r = subprocess.run(["ffmpeg", "-i", a.video, "-vf", "mpdecimate=hi=64*4:lo=64*2:frac=0.2", "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"frame=\s*(\d+)", r); kept = int(m[-1]) if m else 0; total = int(round(dur * fps))
    bao(total - kept <= max(3, total * 0.03), "khung lặp (hình đứng im)", f"{total - kept}/{total} khung")
    if a.phu_de:
        S = json.load(open(a.phu_de)); P = set(SB.PUNCT)
        nhieu = [c[2] for c in S if len(c[2].split()) > 4]
        dau = [c[2] for c in S if any(ch in P for ch in c[2].replace("*", ""))]
        ngan = [f"{c[0]:.2f} {c[2]}" for c in S if c[1] - c[0] < 0.25]
        chong = [f"{S[i][0]:.2f}" for i in range(len(S) - 1) if S[i][1] > S[i + 1][0] + 0.01]
        sao = [c[2] for c in S if c[2].count("*") % 2]
        bao(not nhieu, "phụ đề ≤4 chữ", ", ".join(nhieu[:3]))
        bao(not dau, "phụ đề không dấu câu", ", ".join(dau[:3]))
        bao(not ngan, "cụm không quá ngắn (<0,25 giây)", ", ".join(ngan[:3]))
        bao(not chong, "cụm không chồng nhau", ", ".join(chong[:3]))
        bao(not sao, "dấu * từ khóa đủ cặp", ", ".join(sao[:3]))
        dau_viet = "áàảãạâấầẩẫậêếềểễệôốồổỗộơớờởỡợưứừửữựăắằẳẵặđéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ"
        if cd["ngon_ngu"] == "vi":
            bao(any(ch in dau_viet for c in S for ch in c[2].lower()), "còn dấu tiếng Việt")
        else:
            viet = [c[2] for c in S if any(ch in dau_viet for ch in c[2].lower())]
            bao(not viet, "phụ đề là tiếng Anh (không lẫn tiếng Việt)", ", ".join(viet[:3]))
        bao(all(c[1] <= dur + 0.05 for c in S), "phụ đề không quá cuối video")
        if a.giong:
            sp, hop = tieng_noi(a.giong)
            def cover(t0, t1):
                i0, i1 = int(t0 / hop), max(int(t1 / hop), int(t0 / hop) + 1); return sp[i0:i1].mean() if i0 < len(sp) else 0
            lech = [f"{c[0]:.2f} '{c[2]}'" for c in S if cover(c[0], c[1]) < 0.3]
            bao(not lech, "cụm phụ đề có tiếng nói đi kèm", "; ".join(lech[:4]))
            on = np.zeros(len(sp), bool)
            for c in S: on[int(c[0] / hop):int(c[1] / hop) + 1] = True
            run, mo = 0, []
            for i, (s_, o_) in enumerate(zip(sp, on[:len(sp)])):
                run = run + 1 if (s_ and not o_) else 0
                if run * hop == 0.6: mo.append(f"{(i * hop - 0.6):.2f}")
            bao(not mo, "tiếng nói nào cũng có phụ đề", ", ".join(mo[:4]) + (" (bỏ qua nếu câu cố ý không phụ đề)" if mo else ""))
    if a.khung and os.path.exists(a.khung):
        cb = sorted(set(l.strip() for l in open(a.khung, encoding="utf-8") if l.strip()))
        bao(not cb, "khung hình (đầu không sát mép, mặt không đè phụ đề)", "; ".join(cb[:5]) + (f" … (+{len(cb) - 5})" if len(cb) > 5 else ""))
    print("KẾT QUẢ:", "đạt" if not loi else f"{len(loi)} lỗi -> " + "; ".join(loi))
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
