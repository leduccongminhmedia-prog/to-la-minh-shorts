"""giat.py - luật kiểm GIẬT: nhân vật / con vật / quái vật đổi vận tốc đột ngột giữa hai khung liền nhau.

    python3 epN.py giat            # kiểm cả tập ở đúng FPS dựng (sheet và render tự gọi bản nhanh)

Cách đo: dựng từng khung (không vẽ), chạy chống xuyên như lúc vẽ, lấy hông và đầu của mỗi nhân vật / con vật / quái vật;
gia tốc = |x[i+1] - 2 x[i] + x[i-1]| * FPS² (stud/giây²). Một khung vượt NGUONG mà cao gấp nhiều lần các khung quanh nó
-> "GIẬT (phải sửa)", kèm nguyên nhân đoán được:
  - đổi động tác cái rụp (tên động tác đổi giữa hai khung)  -> dùng (cũ, mới, giây) để trộn êm, hoặc cd.chuyen()
  - bị chống xuyên đẩy (va_cham báo cùng khung)               -> dời vị trí gốc / cho dừng trước khi chạm
  - tự nhảy trong code cảnh (base, yaw đổi bậc thang theo t)   -> nội suy vị trí theo t (cd._ez)
Bỏ qua: khung đầu/cuối mỗi cảnh (cú cắt), động tác cố ý giật (ĐỘT_NGỘT: nhảy, ngã, giật mình, dậm chân...).
"""
import numpy as np

NGUONG = 110.0          # stud/giây²: đi, chạy, trộn động tác êm đều dưới ~70; bật/khựng cái rụp thường 150-1500
TI_LE = 4.0             # phải cao gấp chừng này so với trung vị các khung xung quanh
DOT_NGOT = {"giat_minh", "nhay_tai_cho", "nhay_toi", "nhay_mung", "nga_sap", "nga_ngua", "lan", "gian_dam_chan", "dap_bua", "nem",
            "truot_chan", "dung_day", "lao_toi", "run_so", "an", "nhay", "so", "giat_tai",
            "di_giat"}   # (con vật: nhay, so, giat_tai; quái vật búp bê: di_giat khựng từng nhịp là cố ý)


def _diem(parts):
    """{tên: (hông, đầu, thấp nhất, động tác)} của mọi nhóm có nhãn nv."""
    g = {}
    for p in parts:
        t = getattr(p, "nv", None)
        if t is None: continue
        g.setdefault(id(t), (t, []))[1].append(p)
    out = {}
    for t, ps in g.values():
        ten = t.get("ten") or t.get("loai") or "nv"; k = ten; i = 2
        while k in out: k = f"{ten}#{i}"; i += 1
        cs = np.concatenate([p.corners() for p in ps if p.shape != "spike"] or [p.corners() for p in ps])
        hong = np.asarray(t.get("hong"), float) if t.get("hong") is not None else cs.mean(0)
        dp = t.get("dau"); an = t.get("anchors") or {}
        if dp is not None: dau = np.asarray(dp.c, float)
        elif t.get("dau_diem") is not None: dau = np.asarray(t["dau_diem"], float)
        elif an.get("dau") is not None or an.get("head") is not None: dau = np.asarray(an.get("dau", an.get("head")), float)
        else: dau = hong                                    # không có điểm đầu ổn định: không đo riêng đầu
        out[k] = (hong, dau, np.array([hong[0], cs[:, 1].min(), hong[2]]), t.get("dong"))
    return out


def kiem_canh(dung, dai, fps, nhan="", buoc=1):
    """dung(t) -> list Part của cảnh ở giây t (đã gồm mọi nhân vật). Trả list cảnh báo."""
    import va_cham
    n = int(round(dai * fps)); ts = [i / fps for i in range(0, n, buoc)]
    if len(ts) < 4: return []
    seq, vc = [], []
    for t in ts:
        ps = dung(t); truoc = {k: v[0].copy() for k, v in _diem(ps).items()}
        va_cham.sua(ps); va_cham.canh_bao(xoa=True); sau = _diem(ps); seq.append(sau)
        vc.append({k for k in sau if k in truoc and np.linalg.norm(sau[k][0] - truoc[k]) > 0.02})   # ai bị chống xuyên đẩy
    out = []; h = buoc / fps
    for ten in set().union(*[s.keys() for s in seq]):
        if not all(ten in s for s in seq): continue                 # nhân vật vào/ra giữa cảnh: bỏ
        da_bao = False
        for j, ten_diem in enumerate(("hông", "đầu")):            # (điểm thấp nhất đổi chân khi bước: không phải giật thật)
            if da_bao: break
            X = np.array([s[ten][j] for s in seq])
            A = np.linalg.norm(X[2:] - 2 * X[1:-1] + X[:-2], axis=1) / (h * h)
            for i in range(1, len(A) - 1):                          # bỏ khung sát cú cắt
                a = A[i]; lan = np.r_[A[max(0, i - 6):i - 1], A[i + 2:i + 7]]
                if a < NGUONG or a < TI_LE * (np.median(lan) + 5.0): continue
                t0 = ts[i + 1]; ds = [seq[q][ten][3] for q in (i, i + 1, i + 2)]
                if any(d in DOT_NGOT for d in ds): continue
                doi = [(x, y) for x, y in zip(ds, ds[1:]) if x != y]
                if doi: ly = (f"đổi động tác '{doi[0][0]}' -> '{doi[0][1]}': chưa trộn thì dùng ('{doi[0][0]}', '{doi[0][1]}', giây); "
                              f"đã trộn thì cho trộn lâu hơn ('{doi[0][0]}', '{doi[0][1]}', giây, 0.6)")
                elif any(ten in vc[q] for q in (i, i + 1, i + 2)): ly = "bị chống xuyên đẩy: dời vị trí gốc hoặc cho dừng trước khi chạm"
                else: ly = "vị trí/góc trong code cảnh đổi bậc thang theo t: nội suy êm (cd._ez)"
                out.append(f"GIẬT (phải sửa): {nhan}{ten} ({ten_diem}) giây {t0:.2f}: đổi vận tốc {a:.0f} stud/s² - {ly}")
                da_bao = True; break
    return out


def kiem_tap(SHOTS, START, FPS, buoc=1):
    """Kiểm mọi cảnh của tập (SHOTS như ep_mau.py). buoc=2: nhanh gấp đôi (sheet dùng)."""
    out = []
    for k, sh in enumerate(SHOTS):
        dung = lambda t, k=k, sh=sh: sh[2](t, START[k] + t)[0]
        out += kiem_canh(dung, sh[0], FPS, nhan=f"cảnh {k + 1}: ", buoc=buoc)
    seen = set(); res = []
    for w in out:
        key = w.split(" (")[0]
        if key not in seen: seen.add(key); res.append(w)
    return res
