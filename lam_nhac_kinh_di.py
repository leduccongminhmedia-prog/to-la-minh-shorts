"""lam_nhac_kinh_di.py - tự tổng hợp nhạc nền rùng rợn cho chế độ châu Âu (không dùng nhạc của ai, không dính bản quyền).

    python3 lam_nhac_kinh_di.py [--ra assets/nhac_kinh_di.flac] [--dai 48] [--seed 7] [--tong A]

Gồm: tiếng trầm ù ù (drone) có nhịp phách nghịch tai, gió rít, tiếng "dộng" trầm như tim đập chậm,
vài nốt hộp nhạc lạc giọng, tất cả qua tiếng vang. Mọi lớp tuần hoàn đúng --dai giây nên lặp vòng không có vết nối
(hoan_thien.py lặp nhạc bằng -stream_loop). Đổi --seed để có bản khác cho từng series; --tong đổi cao độ gốc (A, C, D, E...).
"""
import argparse, os, subprocess
import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
NOT = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def tan_so_vong(f, L):
    """làm tròn tần số để có số chu kỳ nguyên trong L giây (lặp vòng không vết nối)"""
    return max(1, round(f * L)) / L


def lam(L=48.0, seed=7, tong="A"):
    rng = np.random.default_rng(seed)
    n = int(L * SR); t = np.arange(n) / SR
    g = 55.0 * 2 ** (NOT.get(tong.upper(), 0) / 12)        # nốt gốc ở quãng trầm (A1 = 55 Hz)
    out = np.zeros((n, 2), np.float32)

    def lfo(chu_ky, pha=0.0):                                # dao động chậm, tuần hoàn theo L
        return 0.5 + 0.5 * np.sin(2 * np.pi * tan_so_vong(1 / chu_ky, L) * t + pha)

    # 1) drone: gốc + quãng năm + quãng hai thứ (nghịch tai), mỗi nốt hai dây lệch nhẹ tạo phách
    for he_so, am in ((1.0, 0.30), (1.5, 0.14), (2.0, 0.10), (2 ** (1 / 12) * 2, 0.045), (3.0, 0.03)):
        for lech, kenh in ((-0.12, 0), (0.12, 1)):
            f = tan_so_vong(g * he_so + lech * he_so, L)
            song = np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) + 0.3 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)  # bồi âm để loa điện thoại vẫn nghe thấy
            out[:, kenh] += (am * song * (0.55 + 0.45 * lfo(L / rng.integers(2, 5), rng.uniform(0, 6.28)))).astype(np.float32)

    # 2) gió: nhiễu tô màu trong miền tần số (tự tuần hoàn), băng 150–1200 Hz, to nhỏ chậm
    for kenh in (0, 1):
        F = np.fft.rfftfreq(n, 1 / SR)
        bien = np.exp(-((np.log(F + 1) - np.log(420)) ** 2) / (2 * 0.55 ** 2)) / np.sqrt(F + 30)
        X = bien * np.exp(1j * rng.uniform(0, 2 * np.pi, len(F)))
        gio = np.fft.irfft(X, n); gio /= np.abs(gio).max() + 1e-9
        out[:, kenh] += (0.15 * gio * (0.25 + 0.75 * lfo(L / 3, kenh * 1.7) ** 2)).astype(np.float32)

    # 3) tiếng dộng trầm như tim đập chậm (đôi "thịch-thịch"), 4 cụm mỗi vòng
    def dong(t0, am):
        m = int(1.6 * SR); tt = np.arange(m) / SR
        f = 46 * (1 + 0.6 * np.exp(-tt * 18))               # tụt cao độ nhanh như trống trầm
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3.2) * am
        i = int(t0 * SR) % n; idx = (i + np.arange(m)) % n
        out[idx, 0] += s.astype(np.float32); out[idx, 1] += s.astype(np.float32)
    for k in range(4):
        t0 = k * L / 4 + 2.0
        dong(t0, 0.55); dong(t0 + 0.42, 0.38)

    # 4) hộp nhạc lạc giọng: vài nốt cao thưa, thang thứ có nốt nghịch, partial không hòa âm
    thang = [0, 1, 3, 7, 8, 12, 13, 15]                       # bán cung tính từ gốc, có quãng hai thứ
    so_not = int(L / 3.2)
    for k in range(so_not):
        t0 = (k + rng.uniform(0.1, 0.6)) * L / so_not
        f0 = g * 16 * 2 ** (rng.choice(thang) / 12) * 2 ** (rng.uniform(-0.25, 0.25) / 12)
        m = int(2.4 * SR); tt = np.arange(m) / SR
        s = sum(a * np.sin(2 * np.pi * f0 * r * tt) * np.exp(-tt * d) for r, a, d in ((1, 1, 2.2), (2.76, 0.35, 5), (5.4, 0.15, 9)))
        s *= 0.13 * (1 - np.exp(-tt * 400)); pan = rng.uniform(0.2, 0.8)
        idx = (int(t0 * SR) + np.arange(m)) % n
        out[idx, 0] += (s * (1 - pan)).astype(np.float32); out[idx, 1] += (s * pan).astype(np.float32)

    # 5) tiếng vang: tích chập vòng (FFT) với đuôi vang 3,5 giây -> vẫn tuần hoàn
    m = int(3.5 * SR); tt = np.arange(m) / SR
    for kenh in (0, 1):
        ir = np.zeros(n, np.float32)
        ir[:m] = (rng.standard_normal(m) * np.exp(-tt * 1.9)).astype(np.float32); ir[0] = 0
        ir /= np.sqrt((ir ** 2).sum())
        uot = np.fft.irfft(np.fft.rfft(out[:, kenh]) * np.fft.rfft(ir), n)
        out[:, kenh] = 0.62 * out[:, kenh] + 0.55 * uot.astype(np.float32)

    # cắt bớt siêu trầm dưới ~30 Hz (FFT, giữ tuần hoàn), rồi chuẩn hóa
    F = np.fft.rfftfreq(n, 1 / SR); hp = 1 / (1 + (30 / (F + 1e-6)) ** 4)
    for kenh in (0, 1): out[:, kenh] = np.fft.irfft(np.fft.rfft(out[:, kenh]) * hp, n)
    rms = np.sqrt((out ** 2).mean()); out *= 10 ** (-17 / 20) / (rms + 1e-9)
    pk = np.abs(out).max()
    if pk > 0.89: out *= 0.89 / pk
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ra", default=os.path.join(HERE, "assets", "nhac_kinh_di.flac"))
    ap.add_argument("--dai", type=float, default=48.0); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--tong", default="A")
    a = ap.parse_args()
    x = lam(a.dai, a.seed, a.tong)
    wav = a.ra.rsplit(".", 1)[0] + ".tmp.wav"
    wavfile.write(wav, SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
    if a.ra.lower().endswith(".wav"): os.replace(wav, a.ra)
    else:   # nên để .flac: mp3 tạo một tiếng tách nhỏ ở chỗ lặp vòng, flac thì không
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, a.ra], check=True); os.remove(wav)
    print("->", a.ra, f"({a.dai:.0f} giây, lặp vòng được)")


if __name__ == "__main__":
    main()
