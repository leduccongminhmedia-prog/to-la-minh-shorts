"""dien.py - diễn xuất tự động: miệng nhép theo giọng, chớp mắt.

    import dien
    M = dien.Mieng("voice_final.wav")          # file giọng ĐÃ đặt đúng mốc trên video (ghep_giong.py tạo ra)
    P += minh(base, expr="smile", talk=M(t_video), blink=dien.chop(t_video))
    P += npc(base, look="ban_than", blink=dien.chop(t_video, seed=2))   # mỗi nhân vật một seed

t_video là giây tính từ đầu video (START[k] + t trong cảnh), không phải giây trong cảnh.
Chưa có giọng: dien.Mieng(None) luôn trả 0 (miệng khép); muốn thử thì dien.gia_lap(t) cho miệng mở giả.
"""
import subprocess, numpy as np


class Mieng:
    """Độ mở miệng 0..1 theo giọng. Mở nhanh (~35 ms), khép chậm (~90 ms) theo nhịp âm tiết;
    nghỉ ngắn trong câu (< giu giây) vẫn ở "chế độ nói" (trả 0.02: miệng khép thành khe), nghỉ dài trả 0 (về miệng biểu cảm)."""
    def __init__(self, wav, nguong=0.08, tre=0.04, giu=0.3, mo_max=0.85):
        self.env = None; self.hop = 0.01; self.tre = tre
        if wav is None: return
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        n = int(16000 * self.hop); m = len(x) // n
        rms = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
        ref = np.percentile(rms[rms > 1e-3], 95) if (rms > 1e-3).any() else 0.1
        lin = np.clip(rms / (ref + 1e-9), 0, 1.3)
        noi = lin > nguong
        e = np.where(noi, np.clip((lin - nguong) / (1 - nguong), 0, 1) ** 0.8, 0)
        ka, kr = 1 - np.exp(-self.hop / 0.035), 1 - np.exp(-self.hop / 0.09)
        out = np.zeros_like(e); a = 0.0
        for i, v in enumerate(e):
            a += (v - a) * (ka if v > a else kr); out[i] = a
        out = np.convolve(out, np.ones(5) / 5, mode="same")
        slow = np.convolve(out, np.ones(25) / 25, mode="same")           # nền ~0,25 giây
        out = np.clip(0.45 * out + 1.5 * (out - slow * 0.8), 0, 1) * mo_max   # nhấn nhịp âm tiết: khép rõ giữa các tiếng
        # giữ "chế độ nói" qua các khoảng nghỉ ngắn trong câu
        hold = int(giu / self.hop); last = -10 ** 9; mode = np.zeros(len(out), bool)
        for i in range(len(out)):
            if noi[i]: last = i
            mode[i] = i - last <= hold
        nxt = 10 ** 9; mode2 = np.zeros(len(out), bool)
        for i in range(len(out) - 1, -1, -1):
            if noi[i]: nxt = i
            mode2[i] = nxt - i <= 4          # hé miệng sớm ~0,04 giây trước tiếng
        self.env = np.where(mode | mode2, np.maximum(out, 0.02), 0.0)

    def __call__(self, t):
        if self.env is None: return 0.0
        i = int(round((t - self.tre) / self.hop))
        if i < 0 or i >= len(self.env): return 0.0
        return float(self.env[i])


def chop(t, seed=0, chu_ky=(2.2, 4.8), dai=0.14):
    """Chớp mắt tự nhiên: 0 (mở) / 0.5 / 1 (nhắm). Mỗi nhân vật dùng seed khác để không chớp cùng lúc."""
    rng = np.random.default_rng(1000 + seed)
    moc = np.cumsum(rng.uniform(*chu_ky, 64)) - rng.uniform(0, chu_ky[0])
    if rng.random() < 0.5: moc = np.sort(np.concatenate([moc, moc[::5] + 0.3]))   # thỉnh thoảng chớp đôi
    d = t - moc[np.searchsorted(moc, t) - 1] if np.searchsorted(moc, t) > 0 else 99
    if d < 0 or d > dai: return 0.0
    u = d / dai
    return 1.0 if 0.25 < u < 0.7 else 0.5


def gia_lap(t, toc=6.5):
    """Miệng mở giả (khi chưa có giọng) để xem thử."""
    v = 0.5 + 0.5 * np.sin(t * toc * 2 * np.pi / 2) * np.sin(t * 2.3)
    return float(np.clip(v, 0, 1))
