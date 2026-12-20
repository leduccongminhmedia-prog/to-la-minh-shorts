"""lien_mach.py - các luật kiểm tra CẢ TẬP (chạy một lần, không dựng hình, vài giây):

  LIỀN MẠCH     qua mỗi cú cắt: đồ đang cầm không tự mất/tự có, nhà/đồ đã hỏng không tự lành, ánh sáng (ngày/đêm/tuyết)
                không tự đổi, nhân vật không nhảy chỗ xa trong cùng bối cảnh
  NHÂN VẬT PHỤ  cùng một nhân vật (cùng tên CAST) giữ nguyên áo, tóc, mũ, cỡ từ đầu tới cuối tập
  ÂM KHỚP HÌNH  tiếng bước chân, tiếp đất, ngã, vỗ tay, búa đập... lệch khung va chạm quá 2 khung -> báo giây đúng;
                va chạm lớn (ngã, tiếp đất, búa) mà không có âm -> nhắc thêm (dùng cd.am_thanh() để đặt tự động)

    import lien_mach
    for w in lien_mach.kiem_tap(SHOTS, START, FPS, SFX): print(w)      # epN.py tự chạy ở lệnh sheet / render / lien_mach

SHOTS theo khuôn ep_mau.py: (dài, máy, build(t, T) -> (parts, light, kw, anchors), fx)."""
import numpy as np


def _tom_tat(parts, light):
    nv = {}; hong = 0
    for p in parts:
        t = getattr(p, "nv", None)
        if getattr(p, "hong", None): hong += 1
        if t is None or not t.get("ten"): continue
        if id(t) in [id(x["tag"]) for x in nv.values()]: continue
        ten = t["ten"]; k = ten
        i = 2
        while k in nv: k = f"{ten}#{i}"; i += 1
        pos = t.get("hong")
        if pos is None:
            ps = [q for q in parts if getattr(q, "nv", None) is t]; pos = np.mean([q.c for q in ps], 0)
        nv[k] = dict(tag=t, pos=np.asarray(pos, float), cam=t.get("cam"), sig=t.get("sig"), dong=t.get("dong"))
    lt = (getattr(light, "preset", None), round(float(getattr(light, "exposure", 1.0)), 2)) if light is not None else None
    return dict(nv=nv, hong=hong, lt=lt)


def _build(shot, t, T):
    r = shot[2](t, T)
    parts, light = r[0], r[1]
    return parts, light


def kiem_tap(SHOTS, START, FPS=30, SFX=None):
    import chuyen_dong as cd
    out = []; N = len(SHOTS); eps = 1.0 / max(FPS, 1)
    dau, cuoi, mau = [], [], []
    for k in range(N):
        d = SHOTS[k][0]
        a = _tom_tat(*_build(SHOTS[k], 0.0, START[k])); b = _tom_tat(*_build(SHOTS[k], max(0.0, d - eps), START[k] + d - eps))
        dau.append(a); cuoi.append(b)
        smp = [a, b] + [_tom_tat(*_build(SHOTS[k], d * f, START[k] + d * f)) for f in (0.33, 0.66)]
        mau.append(smp)
    # ---------------- liền mạch qua cú cắt
    for k in range(N - 1):
        A, B = cuoi[k], dau[k + 1]; c = f"cảnh {k + 1}→{k + 2}"
        if A["hong"] > 0 and B["hong"] == 0 and B["nv"].keys() & A["nv"].keys():
            out.append(f"LIỀN MẠCH (phải sửa) {c}: cảnh trước có đồ đã HỎNG, cảnh sau lại LÀNH -> dùng cùng bản hu_hong.lam_hong(..., seed) cho mọi cảnh sau biến cố")
        if A["lt"] and B["lt"] and A["lt"][0] != B["lt"][0] and B["nv"].keys() & A["nv"].keys():
            out.append(f"LIỀN MẠCH (nên xem lại) {c}: ánh sáng đổi {A['lt'][0]} → {B['lt'][0]} mà vẫn cùng nhân vật -> cố ý (chuyển ngày/đêm) thì bỏ qua")
        for ten_ in A["nv"].keys() & B["nv"].keys():
            x, y = A["nv"][ten_], B["nv"][ten_]; ten = "Minh" if ten_ == "minh" else ten_
            if x["cam"] and y["cam"] and x["cam"] != y["cam"]:
                tay = lambda cm: " + ".join(n for n, v in zip(("tay trái", "tay phải"), cm) if v) or "tay không"
                out.append(f"LIỀN MẠCH (phải sửa) {c}: {ten} đang cầm đồ ({tay(x['cam'])}) nhưng cảnh sau thành ({tay(y['cam'])}) -> giữ holdL/holdR như cảnh trước")
            dist = float(np.linalg.norm((x["pos"] - y["pos"])[[0, 2]]))
            if dist > 3.0 and A["lt"] == B["lt"] and x["dong"] not in ("chay", "chay_tron", "nhay_toi", "di") and y["dong"] not in ("chay", "chay_tron", "nhay_toi", "di"):
                out.append(f"LIỀN MẠCH (nên xem lại) {c}: {ten} nhảy chỗ {dist:.1f} stud qua cú cắt -> cùng bối cảnh thì giữ vị trí (máy đổi góc, người đứng yên)")
    # ---------------- nhân vật phụ nhất quán cả tập
    sigs = {}
    for k in range(N):
        for s in mau[k]:
            for ten, v in s["nv"].items():
                ten0 = ten.split("#")[0]
                if ten0 == "minh" or v["sig"] is None: continue
                sigs.setdefault(ten0, {}).setdefault(v["sig"], k + 1)
    for ten, d in sigs.items():
        if len(d) > 1:
            ks = ", ".join(f"cảnh {k}" for k in sorted(d.values()))
            out.append(f"NHÂN VẬT PHỤ (phải sửa): {ten} đổi áo/tóc/mũ/cỡ giữa {ks} -> cùng một người thì dùng cùng look (và cùng tuoi) cả tập; "
                       f"hai người khác nhau thì đặt look khác tên (dict(CAST[...], ten=...))")
    # ---------------- âm thanh khớp hình
    if SFX:
        su = []                                         # (giây trên video, loại, cảnh)
        for k in range(N):
            d = SHOTS[k][0]; seen = set()
            for f, s in zip((0.0, 1.0, 0.33, 0.66), mau[k]):
                tt = d * f if f < 1 else max(0.0, d - eps)
                for ten, v in s["nv"].items():
                    tg = v["tag"]; dn = tg.get("dong"); dt = tg.get("dong_t")
                    if dn is None or dt is None or tg.get("loai") != "nguoi": continue
                    bd = round(START[k] + tt - dt, 2)
                    if (ten, dn, bd) in seen: continue
                    seen.add((ten, dn, bd))
                    dai = START[k] + d - bd
                    if dai <= 0 or dai > 30: continue
                    try: ev = cd.su_kien(dn, min(dai, 6.0), tg.get("toc") or 1.0)
                    except Exception: continue
                    for te, lo in ev:
                        T = bd + te
                        if START[k] - 1e-6 <= T <= START[k] + d + 1e-6: su.append((T, lo, k))
        su = sorted(set((round(a, 3), b, c) for a, b, c in su))
        ten_am = {}
        for lo, nm in cd.AM_SU_KIEN.items(): ten_am.setdefault(nm, set()).add(lo)
        ten_am.setdefault("roi", set()).add("nga"); ten_am.setdefault("chay_bo", set()).add("buoc")
        ten_am.setdefault("nhun", set()).add("tiep_dat"); ten_am.setdefault("dam", set()).add("nga")
        for e in SFX:
            T, nm = (float(e["t"]), e["ten"]) if isinstance(e, dict) else (float(e[0]), e[1])     # dict = tiếng nền (sfx.mix)
            if nm not in ten_am: continue
            k = max(i for i in range(N) if START[i] <= T + 1e-6) if T >= 0 else 0
            cand = [(abs(T - a), a, lo) for a, lo, kk in su if lo in ten_am[nm] and abs(T - a) < 0.35]
            if not cand: continue
            dmin, a, lo = min(cand)
            if dmin > 2.0 / FPS + 1e-6:
                out.append(f"ÂM KHỚP HÌNH (phải sửa): \"{nm}\" ở giây {T:.2f} lệch {dmin * 1000:.0f} ms so với lúc {lo} (giây {a:.2f}) -> đặt ở {a:.2f} "
                           f"(hoặc cd.am_thanh(...))")
        for a, lo, k in su:
            if lo not in ("nga", "tiep_dat", "dap"): continue
            if not any(abs(float(e[0]) - a) <= 0.15 for e in SFX):
                out.append(f"ÂM KHỚP HÌNH (nên thêm): {lo} ở giây {a:.2f} (cảnh {k + 1}) chưa có âm -> thêm \"{cd.AM_SU_KIEN[lo]}\" ở {a:.2f}")
    return out
