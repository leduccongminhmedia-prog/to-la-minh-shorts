"""tuong_phan.py - luật KHÔNG TRÙNG MÀU: nhân vật (và con vật) phải tách hẳn khỏi đồ vật, tường, nền và người đứng sát bên.

render() tự gọi kiem(img, LAST_ID, parts) sau mỗi khung (không phải gọi gì). Cách đo:
  - lấy viền trong của nhân vật trên ảnh và một vòng điểm ảnh ngay bên ngoài (đồ vật, tường, trời, người khác đứng sau/cạnh)
  - so màu hai bên theo độ chênh cảm nhận ΔE (Lab). Viền chỗ nào có ΔE < NGUONG là chỗ "hòa làm một"
  - phần viền hòa màu >= TI_LE (22%) thì báo "hơi trùng màu", >= NANG (33%) thì báo "TRÙNG MÀU (phải sửa)", kèm màu nhân vật,
    màu vật bị trùng và nên làm sáng hay tối vật đó. Mặt đất, sàn, vỉa hè dưới chân không tính (giày chạm đất là bình thường).
canh_bao(xoa=True) lấy cảnh báo (sheet của epN.py in ra cùng cảnh báo khung). TUONG_PHAN=0 để tắt.

Sửa khi bị báo (ưu tiên theo thứ tự):
  1. đổi màu ĐỒ VẬT / tường sau lưng (không đổi trang phục cố định của Minh): doi_mau(P, (cũ), (mới)) hoặc sửa màu trong bando
  2. đổi màu áo / tóc / mũ của nhân vật phụ (look=dict(CAST[...], shirt=...))
  3. đổi góc máy để sau lưng nhân vật là nền khác màu, hoặc dời nhân vật
Nguyên tắc màu: áo trắng/kem -> sau lưng gỗ, gạch, màu đậm; Minh áo đỏ gạch, đầu trọc -> sau lưng không đỏ/cam, sau đầu không màu da/kem, đêm thì có đèn gần nhân vật;
hai nhân vật đứng sát nhau không mặc cùng màu áo; đồ cầm tay khác màu áo."""
import os
import numpy as np
import cv2

BAT = os.environ.get("TUONG_PHAN", "1") != "0"
NGUONG = 13.0          # ΔE dưới mức này coi như cùng màu
TI_LE = 0.22           # phần viền hòa màu từ mức này trở lên thì báo
NANG = 0.33            # từ mức này: hòa làm một rõ rệt (thân người dính vào bàn, áo đen dính tường đen)
DEBUG = os.environ.get("TP_DEBUG") == "1"
_CB = {}


def canh_bao(xoa=False):
    out = list(_CB.values())
    if xoa: _CB.clear()
    return out


def _lab(rgb):
    lab = cv2.cvtColor(np.ascontiguousarray(rgb, np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)   # 8 bit: nhanh
    lab[..., 0] *= 100.0 / 255.0; lab[..., 1:] -= 128.0
    return lab


def doi_mau(parts, cu, moi, sai=18):
    """Đổi màu mọi Part có màu gần `cu` (sai lệch mỗi kênh <= sai) sang `moi`. Trả lại chính list đó."""
    from rbx3d import lin
    c0 = lin(cu); c1 = lin(moi)
    tol = (np.asarray(cu, float) + sai) / 255.0
    for p in parts:
        cs = np.clip(p.col, 0, None) ** (1 / 2.2)
        if np.all(np.abs(cs - np.asarray(cu, float) / 255.0) <= sai / 255.0): p.col = c1.copy()
    return parts


def _ten_mau(rgb):
    r, g, b = [int(v) for v in rgb]; L = (max(rgb) + min(rgb)) / 2
    if max(rgb) - min(rgb) < 28:
        return "trắng" if L > 200 else "xám nhạt" if L > 150 else "xám" if L > 90 else "đen"
    if r >= g and r >= b: return "đỏ/cam" if g < 0.75 * r else "vàng/kem" if b < 0.8 * g else "hồng"
    if g >= r and g >= b: return "xanh lá"
    return "xanh dương" if r < 0.8 * b else "tím"


def kiem(img, ID, parts, nhan=""):
    if not BAT or ID is None or img is None: return []
    groups = {}
    for i, p in enumerate(parts):
        t = getattr(p, "nv", None)
        if t is not None: groups.setdefault(id(t), (t, []))[1].append(i)
    if not groups: return []
    h, w = ID.shape
    f = max(1, int(round(h / 480)))                                  # làm ở độ phân giải ~270x480 cho nhanh
    ids = np.ascontiguousarray(ID[::f, ::f]); im = np.ascontiguousarray(img[::f, ::f])
    lab = _lab(im)
    owner = np.full(len(parts) + 2, -1, np.int64)                    # chỉ số Part -> số thứ tự nhóm
    tags = list(groups.values())
    for g, (t, idx) in enumerate(tags): owner[np.asarray(idx)] = g
    gid = np.where(ids >= 0, owner[np.clip(ids, 0, len(parts) - 1)], -1)
    k = np.ones((3, 3), np.uint8)
    out = []
    for g, (t, idx) in enumerate(tags):
        M = (gid == g).astype(np.uint8)
        n = int(M.sum())
        if n < 120: continue                                         # quá nhỏ / ở xa
        ring = (cv2.dilate(M, k, iterations=3) > 0) & (M == 0)
        # mặt đất / sàn / vỉa hè dưới chân không tính (giày chạm đất cùng màu là bình thường)
        y0 = min(float(parts[i].corners()[:, 1].min()) for i in idx)
        ring &= ids != -2
        rid = np.unique(ids[ring]); san = [int(r) for r in rid if r >= 0 and getattr(parts[r], "nv", None) is None
                                           and float(parts[r].corners()[:, 1].max()) <= y0 + 0.6]
        if san: ring &= ~np.isin(ids, san)
        band = (M > 0) & ~(cv2.erode(M, k, iterations=3) > 0)
        if ring.sum() < 40: continue
        # màu trung bình của viền nhân vật quanh mỗi điểm (để so đúng chỗ kề nhau)
        bw = cv2.GaussianBlur(band.astype(np.float32), (0, 0), 3) + 1e-6
        bl = np.stack([cv2.GaussianBlur(lab[..., c] * band, (0, 0), 3) for c in range(3)], -1) / bw[..., None]
        has = bw > 0.05
        rr = ring & has
        if rr.sum() < 40: continue
        dE = np.linalg.norm(lab[rr] - bl[rr], axis=-1)
        bad = dE < NGUONG
        frac = float(bad.mean())
        if DEBUG: print("tuong_phan", round(frac, 2), n)
        if frac < TI_LE: continue
        muc = "TRÙNG MÀU (phải sửa)" if frac >= NANG else "hơi trùng màu (nên xem lại)"
        # vật bị trùng màu nhiều nhất
        ys, xs = np.nonzero(rr); by, bx = ys[bad], xs[bad]
        vid = ids[by, bx]; vals, cnt = np.unique(vid, return_counts=True); v = int(vals[cnt.argmax()])
        mv = im[by, bx].mean(0)
        # màu nhân vật ở chỗ trùng: điểm viền gần nhất
        Mn = np.stack([cv2.GaussianBlur(im[..., c].astype(np.float32) * band, (0, 0), 3) for c in range(3)], -1) / bw[..., None]
        mn = Mn[by, bx].mean(0)
        if v == -1: vat = "trời"
        elif v == -2: vat = "mặt đất"
        elif getattr(parts[v], "nv", None) is not None: vat = "nhân vật/con vật khác"
        else: vat = f"đồ vật ({parts[v].shape}, {parts[v].mat})"
        L1, L2 = float(lab[by, bx][:, 0].mean()), float(bl[by, bx][:, 0].mean())
        goi_y = "làm TỐI vật/nền đó đi" if L2 >= 50 else "làm SÁNG vật/nền đó lên"
        if L2 > 75: goi_y += " (nhân vật sáng màu: sau lưng nên là gỗ, gạch, màu đậm)"
        elif L2 < 25: goi_y += " (nhân vật tối màu: sau lưng nên sáng; cảnh đêm thì thêm đèn gần nhân vật)"
        else: goi_y += " hoặc đổi sắc màu (ví dụ xanh <-> cam) cho chênh rõ"
        ct = np.round(np.mean([parts[i].c for i in idx], 0), 1)
        msg = (f"{nhan}{muc}: {'nhân vật' if t.get('loai') == 'nguoi' else 'con vật'} ở (x={ct[0]}, z={ct[2]}) màu "
               f"{_ten_mau(mn)} {tuple(int(c) for c in mn)} hòa với {vat} màu {_ten_mau(mv)} {tuple(int(c) for c in mv)} "
               f"ở {frac * 100:.0f}% viền -> {goi_y}")
        key = (round(float(ct[0])), round(float(ct[2])), vat, _ten_mau(mv))
        if key not in _CB: _CB[key] = msg
        out.append(msg)
    return out
