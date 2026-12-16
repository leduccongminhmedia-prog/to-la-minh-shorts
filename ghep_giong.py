"""ghep_giong.py - đưa file giọng + lời đọc vào, ra giọng đã đặt đúng cảnh + phụ đề.

    python3 ghep_giong.py --giong giong.mp3 --loi loi_doc.txt --ra thu_muc [--dai 55.5] [--toc 1.15]

Chế độ (che_do.py): Việt Nam = giọng 1.15x, đếm âm tiết mỗi chữ 1; Châu Âu = giọng giữ tốc độ gốc, đếm âm tiết tiếng Anh.
--toc ghi đè tốc độ của chế độ.

loi_doc.txt: mỗi câu một dòng, có giây bắt đầu trên video. Hai kiểu đều được:
    01 |   0.0 →   1.6 | Ở *thị* *trấn* này,
    12.8 | Bên *hè*, kem chưa kịp cầm đã *chảy*.
  *từ* = từ khóa đỏ mận; "/" = ngắt cụm phụ đề thủ công; dòng bắt đầu bằng # bị bỏ qua.
  Thêm "[-]" cuối câu nếu câu đó không cần phụ đề (đã có chữ trên màn hình).

Ra: thu_muc/voice_final.wav (giọng theo tốc độ của chế độ, cao giọng theo, đặt đúng mốc), thu_muc/subs.json, thu_muc/bao_cao.txt.
Cách khớp (mình không nghe được lời): tìm các đoạn nói bằng silencedetect, rồi chia đoạn cho câu theo số âm tiết
(tiếng Việt: mỗi chữ = 1 âm tiết; tiếng Anh: ước lượng theo nguyên âm) bằng quy hoạch động. Luôn đọc bao_cao.txt; câu nào lệch thì sửa MOC_TAY.
"""
import argparse, json, os, re, shutil, subprocess, sys
import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import subs as SB
import che_do

PUNCT_BREAK = ",.;:!?…"


def doc_loi(path):
    out = []
    for raw in open(path, encoding="utf-8"):
        s = raw.strip()
        if not s or s.startswith("#"): continue
        m = re.match(r"^(?:\d+\s*\|\s*)?([\d.]+)\s*(?:→\s*[\d.]+\s*)?\|\s*(.+)$", s)
        if not m: continue
        txt = re.sub(r"\(.*?\)\s*$", "", m.group(2)).strip()     # bỏ ghi chú trong ngoặc ở cuối
        no_sub = txt.endswith("[-]"); txt = txt.replace("[-]", "").strip()
        out.append(dict(moc=float(m.group(1)), text=txt, sub=not no_sub))
    return out


def am_tiet(text):
    return che_do.am_tiet(text)


def doan_noi(wav, db=-35, d=0.25):
    r = subprocess.run(["ffmpeg", "-i", wav, "-af", f"silencedetect=noise={db}dB:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    total = float(re.findall(r"time=(\d+):(\d+):([\d.]+)", r)[-1][2]) + 60 * float(re.findall(r"time=(\d+):(\d+):([\d.]+)", r)[-1][1])
    segs, cur = [], 0.0
    for a, b in zip(st, en + [total]):
        if a - cur > 0.06: segs.append((cur, a))
        cur = b
    if total - cur > 0.06: segs.append((cur, total))
    return [(round(a, 3), round(b, 3)) for a, b in segs]


def chia_doan(segs, counts):
    """Quy hoạch động: chia M đoạn (theo thứ tự) cho N câu, sao cho thời lượng mỗi câu gần với số âm tiết."""
    M, N = len(segs), len(counts)
    if M < N: raise SystemExit(f"Chỉ tìm được {M} đoạn nói cho {N} câu: giảm d của silencedetect hoặc gộp câu.")
    speech = sum(b - a for a, b in segs); spr = speech / sum(counts)
    gap_before = [0.0] + [segs[j][0] - segs[j - 1][1] for j in range(1, M)]
    INF = 1e18; best = np.full((N + 1, M + 1), INF); arg = np.zeros((N + 1, M + 1), int); best[0, 0] = 0
    for i in range(1, N + 1):
        exp = counts[i - 1] * spr
        for k in range(i, M - (N - i) + 1):            # câu i kết thúc ở đoạn k-1
            for j in range(i - 1, k):                  # câu i bắt đầu ở đoạn j
                if best[i - 1, j] >= INF: continue
                dur = segs[k - 1][1] - segs[j][0]
                c = ((dur - exp) / (exp + 0.4)) ** 2 - 0.35 * min(gap_before[j], 1.2) * (j > 0)
                if best[i - 1, j] + c < best[i, k]: best[i, k] = best[i - 1, j] + c; arg[i, k] = j
    groups, k = [], M
    for i in range(N, 0, -1):
        j = arg[i, k]; groups.append(list(range(j, k))); k = j
    return groups[::-1]


def chia_chu(text, durs):
    """Chia chữ của một câu cho các đoạn nói theo tỉ lệ thời lượng, ưu tiên ngắt ở dấu câu."""
    words = text.split()
    if len(durs) == 1: return [text]
    tot = sum(durs); cuts, acc = [], 0
    for d in durs[:-1]:
        acc += d; target = acc / tot * len(words)
        cand = [i + 1 for i, w in enumerate(words) if w.rstrip("*")[-1:] in PUNCT_BREAK]
        near = [c for c in cand if abs(c - target) <= 1.6]
        c = min(near, key=lambda c: abs(c - target)) if near else int(round(target))
        c = min(max(c, (cuts[-1] if cuts else 0) + 1), len(words) - (len(durs) - len(cuts) - 1))
        cuts.append(c)
    parts, i0 = [], 0
    for c in cuts + [len(words)]: parts.append(" ".join(words[i0:c])); i0 = c
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--giong", required=True); ap.add_argument("--loi", required=True); ap.add_argument("--ra", required=True)
    ap.add_argument("--dai", type=float, default=None); ap.add_argument("--toc", type=float, default=None, help="mặc định theo chế độ (VN 1.15, châu Âu 1.0)")
    ap.add_argument("--db", type=float, default=-35); ap.add_argument("--lang", type=float, default=0.25)
    ap.add_argument("--khoang_cau", type=float, default=0.15, help="giây nghỉ tối thiểu giữa hai câu")
    ap.add_argument("--ngat_trong_cau", type=float, default=0.20, help="khoảng lặng tối đa trong một câu (giây, file gốc)")
    a = ap.parse_args()
    cd = che_do.lay()
    if a.toc is None: a.toc = cd["toc_giong"]
    print(f"Chế độ: {cd['ten']} | giọng {a.toc}x")
    os.makedirs(a.ra, exist_ok=True); K = 1 / a.toc; SB.K = K
    loi = doc_loi(a.loi)
    vo = os.path.join(a.ra, "vo.wav"); vo2 = os.path.join(a.ra, "vo_nhanh.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a.giong, "-vn", "-ac", "1", "-ar", "44100", vo], check=True)
    if abs(a.toc - 1) > 1e-6:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vo, "-af", f"asetrate=44100*{a.toc},aresample=44100", vo2], check=True)
    else:
        shutil.copyfile(vo, vo2)
    segs = doan_noi(vo, a.db, a.lang)
    groups = chia_doan(segs, [am_tiet(l["text"]) for l in loi])
    sr, v = wavfile.read(vo2); v = v.astype(np.float32) / 32768
    dai = a.dai or (loi[-1]["moc"] + 30)
    out = np.zeros(int((dai + 2) * sr), np.float32); lines = []; prev = 0.0; rep = []
    for n, (l, g) in enumerate(zip(loi, groups)):
        t0 = max(l["moc"] + 0.05, prev + a.khoang_cau) if n else max(l["moc"] + 0.05, 0.05)
        t = t0; srcs = []
        for j, si in enumerate(g):
            s0, s1 = segs[si]
            if j: t += min(s0 - segs[g[j - 1]][1], a.ngat_trong_cau) * K
            pa, pb = max(0, s0 - 0.04), s1 + 0.06
            seg = v[int(pa * K * sr): int(pb * K * sr)].copy()
            f = min(int(0.012 * sr), len(seg) // 2)
            if f: seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
            p0 = int((t - (s0 - pa) * K) * sr); out[p0:p0 + len(seg)] += seg[:max(0, len(out) - p0)]
            srcs.append((t, s0, s1)); t += (s1 - s0) * K
        if l["sub"]:
            parts = chia_chu(l["text"], [s1 - s0 for _, s0, s1 in srcs])
            for (tt, s0, s1), p in zip(srcs, parts):
                if p.strip(): lines.append((tt, [(s0, s1)], p))
        nxt = loi[n + 1]["moc"] if n + 1 < len(loi) else dai
        rep.append(f"{n + 1:02d} | mốc {l['moc']:6.2f} | nói {t0:6.2f} → {t:6.2f} | {len(g)} đoạn | "
                   + (f"TRÀN {t - nxt:+.2f}s | " if t > nxt + 0.05 else "") + l["text"][:48])
        prev = t
    wavfile.write(os.path.join(a.ra, "voice_final.wav"), sr, (np.clip(out[:int(dai * sr)], -1, 1) * 32767).astype(np.int16))
    S = SB.build(lines, [])
    json.dump(S, open(os.path.join(a.ra, "subs.json"), "w"), ensure_ascii=False)
    head = [f"Chế độ: {cd['ten']}, giọng {a.toc}x. Giọng: {len(segs)} đoạn nói, {len(loi)} câu. Phụ đề: {len(S)} cụm, nhiều nhất {max(len(c[2].split()) for c in S)} chữ."]
    open(os.path.join(a.ra, "bao_cao.txt"), "w").write("\n".join(head + rep) + "\n")
    print("\n".join(head + rep))


if __name__ == "__main__":
    main()
