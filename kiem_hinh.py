"""kiem_hinh.py - các luật tự kiểm tra trên từng khung (chỉ BÁO, không sửa hình). render() tự gọi kiem(...) sau khi vẽ.

  1. CHE MẶT     mặt nhân vật (nhất là Minh) bị cây, cột, người khác, con vật... che giữa máy và mặt
  2. MẶT TỐI     vùng mặt quá tối (đêm, trong nhà, ngược nắng) -> mất biểu cảm
  3. CHÂN ĐẤT    chân lơ lửng / lún xuống đất, vỉa hè, sàn, bậc (bỏ qua khi đang nhảy, ngã, bay)
     NGỒI GHẾ    đang ngồi mà đùi không chạm mặt ghế (lơ lửng / lún vào ghế / không có ghế)
  4. TAY CHẠM    đẩy, kéo mà tay không chạm vật nào
  5. CHỮ         chữ trên hình (biển, màn hình) quá nhỏ để đọc trên điện thoại, hoặc nằm đè vùng phụ đề;
                 chữ có tên thương hiệu / nhân vật / người thật (báo ngay lúc tạo biển)

canh_bao(xoa=True) lấy cảnh báo (sheet của epN.py in cùng các cảnh báo khác). KIEM=0 tắt (ep_mau.py tự tắt khi dựng bản
thật vì lỗi đã sửa ở bước xem thử; luật chống xuyên va_cham.py vẫn chạy vì nó sửa vị trí chứ không chỉ báo)."""
import os, re, math
import numpy as np
import cv2

BAT = os.environ.get("KIEM", "1") != "0"
_CB = {}
CHU = {}                 # id(ảnh decal) -> chữ, do bando.bang_chu / dao_cu đăng ký

TAY_CAN_CHAM = {"day": "đẩy", "keo": "kéo"}
NGOI = {"ngoi_ghe", "ngoi_xuong"}
# tên thương hiệu, nhân vật có bản quyền, nền tảng: không đưa lên biển hiệu / màn hình (an toàn khi bật kiếm tiền)
THUONG_HIEU = ["coca", "cocacola", "pepsi", "kfc", "mcdonald", "lotteria", "jollibee", "starbucks", "highlands", "phúc long", "phuc long",
               "trung nguyên", "gong cha", "gongcha", "koi thé", "tocotoco", "dingtea", "mixue", "circle k", "7-eleven", "7 eleven",
               "family mart", "winmart", "vinmart", "bách hóa xanh", "big c", "go!", "aeon", "lotte", "shopee", "lazada", "tiki", "grab",
               "be group", "gojek", "momo", "zalo", "facebook", "tiktok", "youtube", "instagram", "google", "apple", "iphone", "samsung",
               "xiaomi", "oppo", "vivo", "nokia", "sony", "playstation", "nintendo", "xbox", "honda", "yamaha", "suzuki", "toyota",
               "vinfast", "hyundai", "kia", "ford", "mercedes", "bmw", "nike", "adidas", "puma", "gucci", "louis vuitton", "chanel",
               "roblox", "minecraft", "fortnite", "free fire", "liên quân", "pubg", "pokemon", "pikachu", "doraemon", "conan", "naruto",
               "one piece", "disney", "marvel", "spiderman", "spider-man", "batman", "superman", "mickey", "elsa", "hello kitty",
               "vietcombank", "techcombank", "mb bank", "bidv", "agribank", "vpbank", "visa", "mastercard", "viettel", "vinaphone",
               "mobifone", "fpt", "vingroup", "vinhomes", "netflix", "spotify"]


def canh_bao(xoa=False):
    out = list(_CB.values())
    if xoa: _CB.clear()
    return out


def _ghi(key, msg):
    if key not in _CB: _CB[key] = msg


def dang_ky_chu(arr, text):
    """Gọi khi tạo ảnh chữ (bando.bang_chu, dao_cu._anh_chu): nhớ chữ của decal + kiểm tên thương hiệu thật."""
    if text is None: return arr
    CHU[id(arr)] = str(text)
    kiem_chu(text)
    return arr


def kiem_chu(text):
    s = " " + re.sub(r"\s+", " ", str(text).lower()) + " "
    for th in THUONG_HIEU:
        if re.search(r"(?<![\wà-ỹ])" + re.escape(th) + r"(?![\wà-ỹ])", s):
            _ghi(("thuong_hieu", th), f"THƯƠNG HIỆU THẬT (phải sửa): chữ \"{str(text).strip()}\" có \"{th}\" -> đổi tên tự đặt "
                 f"(ví dụ TIỆM BÁNH NHÀ LÁ, TRÀ SỮA MÂY), không dùng logo, tên hãng, nhân vật có bản quyền, người thật")
            return False
    return True


def _trong_khoi(p, pt, le=0.05):
    loc = p.R.T @ (np.asarray(pt, float) - p.c)
    return bool(np.all(np.abs(loc) <= p.s / 2 + le))


def _tren_mat(parts_tinh, x, z, y_tu, y_den):
    """Mặt trên cao nhất (trong khoảng y_tu..y_den) của vật cố định nằm dưới điểm (x, z)."""
    best = None
    for p in parts_tinh:
        r = float(np.max(p.s)) * 0.9
        if abs(p.c[0] - x) > r or abs(p.c[2] - z) > r: continue
        C = p.corners(); top = float(C[:, 1].max())
        if top < y_tu or top > y_den: continue
        if p.shape in ("ball", "head"): continue
        if _trong_khoi(p, (x, top - 0.02, z), 0.08):
            best = top if best is None else max(best, top)
    return best


def _kc_den_khoi(p, pt):
    loc = p.R.T @ (np.asarray(pt, float) - p.c)
    d = np.maximum(np.abs(loc) - p.s / 2, 0)
    return float(np.linalg.norm(d))


def kiem(img, ID, parts, cam, ground="Grass", ground_y=0.0):
    if not BAT or ID is None or img is None or cam is None: return []
    groups = {}
    for p in parts:
        t = getattr(p, "nv", None)
        if t is not None: groups.setdefault(id(t), (t, []))[1].append(p)
    tinh = [p for p in parts if getattr(p, "nv", None) is None]
    H, W = ID.shape
    idx = {id(p): i for i, p in enumerate(parts)}
    owner = np.full(len(parts) + 2, -1, np.int64)
    tags = list(groups.values())
    for g, (t, ps) in enumerate(tags):
        for p in ps: owner[idx[id(p)]] = g
    out = []
    for g, (t, ps) in enumerate(tags):
        ten = t.get("ten") or ("con vật" if t.get("loai") == "vat" else "nhân vật")
        la_minh = ten == "minh"; nhan = "Minh" if la_minh else ten
        # ---------------- 1 + 2: che mặt, mặt tối
        hp = t.get("dau")
        if hp is not None and id(hp) in idx:
            n_ = hp.R[:, 2]; to_cam = cam.pos - hp.c; dist = float(np.linalg.norm(to_cam))
            uv, z = cam.project(hp.corners()); hpx = float(uv[:, 1].max() - uv[:, 1].min())
            if float(n_ @ to_cam) / dist > 0.3 and hpx > 40 and z.min() > 0.1:
                pts = []
                for u in np.linspace(-0.32, 0.32, 5):
                    for v in np.linspace(-0.3, 0.25, 5): pts.append(hp.c + hp.R @ (np.array([u, v, 0.49]) * hp.s))
                uv, z = cam.project(np.array(pts)); xi = np.round(uv[:, 0]).astype(int); yi = np.round(uv[:, 1]).astype(int)
                ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H) & (z > 0.1)
                if ok.sum() >= 8:
                    ids = ID[yi[ok], xi[ok]]; own = np.where(ids >= 0, owner[np.clip(ids, 0, len(parts) - 1)], -2)
                    che = own != g; frac = float(che.mean())
                    if frac >= (0.35 if la_minh else 0.5):
                        vals, cnt = np.unique(ids[che], return_counts=True); v = int(vals[cnt.argmax()])
                        if v >= 0 and getattr(parts[v], "nv", None) is not None: vat = f"{parts[v].nv.get('ten') or 'nhân vật khác'}"
                        elif v >= 0: vat = f"đồ vật ({parts[v].shape}, {parts[v].mat})"
                        else: vat = "nền"
                        muc = "phải sửa" if la_minh else "nên xem lại"
                        _ghi(("che", ten, round(float(hp.c[0])), round(float(hp.c[2]))),
                             f"CHE MẶT ({muc}): mặt {nhan} bị {vat} che {frac * 100:.0f}% -> dời vật/người che sang bên, đổi góc máy hoặc nâng máy")
                # mặt tối: điểm ảnh của khối đầu
                hi = idx[id(hp)]
                y0, y1 = int(max(0, uv[:, 1].min() - 2)), int(min(H, uv[:, 1].max() + 2))
                x0, x1 = int(max(0, uv[:, 0].min() - 2)), int(min(W, uv[:, 0].max() + 2))
                if y1 > y0 and x1 > x0:
                    m = ID[y0:y1, x0:x1] == hi
                    if m.sum() >= 60:
                        L = cv2.cvtColor(np.ascontiguousarray(img[y0:y1, x0:x1]), cv2.COLOR_RGB2LAB)[..., 0][m].astype(np.float32) * 100 / 255
                        Lm = float(np.median(L))
                        if Lm < 30:
                            _ghi(("toi", ten, round(float(hp.c[0])), round(float(hp.c[2]))),
                                 f"MẶT TỐI ({'phải sửa' if Lm < 22 and la_minh else 'nên xem lại'}): mặt {nhan} chỉ sáng {Lm:.0f}/100 -> "
                                 f"đứng gần đèn, thêm đèn (Part light=), quay máy cùng phía nắng, hoặc tăng exposure của Lighting")
        # ---------------- 3: chân đất / ngồi ghế
        if not t.get("bay") and t.get("dong") not in ("nga_sap", "nga_ngua", "lan", "nhay_tai_cho", "nhay_toi", "nhay_mung", "truot_chan"):
            C = np.concatenate([p.corners() for p in ps if p.shape != "spike"])
            low_i = int(np.argmin(C[:, 1])); low = C[low_i]
            cx, cz = float(np.mean([p.c[0] for p in ps])), float(np.mean([p.c[2] for p in ps]))
            if t.get("dong") in NGOI and t.get("loai") == "nguoi" and t.get("hong") is not None:
                hip = t["hong"]; thigh = float(hip[1]) - 0.5 * t.get("k", 1.0)        # mặt dưới đùi
                ghe = _tren_mat(tinh, hip[0], hip[2], thigh - 1.5, thigh + 1.8)
                if ghe is None:
                    _ghi(("ngoi0", ten, round(float(hip[0])), round(float(hip[2]))),
                         f"NGỒI GHẾ (phải sửa): {nhan} ở (x={hip[0]:.1f}, z={hip[2]:.1f}) đang ngồi mà không có ghế bên dưới")
                elif abs(thigh - ghe) > 0.3:
                    _ghi(("ngoi", ten, round(float(hip[0])), round(float(hip[2]))),
                         f"NGỒI GHẾ (phải sửa): {nhan} {'lơ lửng trên' if thigh > ghe else 'lún vào'} mặt ghế {abs(thigh - ghe):.1f} stud "
                         f"-> them=cd.ngoi_len({ghe:.2f}) để đùi đặt đúng mặt ghế")
            else:
                mat = _tren_mat(tinh, low[0], low[2], low[1] - 1.5, low[1] + 0.7)
                if mat is None and ground is not None: mat = ground_y
                if mat is not None:
                    gap = float(low[1] - mat)
                    if abs(gap) > 0.3:
                        _ghi(("chan", ten, round(cx), round(cz)),
                             f"CHÂN ĐẤT (phải sửa): {nhan} ở (x={cx:.1f}, z={cz:.1f}) {'lơ lửng' if gap > 0 else 'lún'} {abs(gap):.1f} stud "
                             f"-> đặt y gốc = {float(mat):.2f} (mặt đang đứng: đường 0,2; vỉa hè 0,6; trong nhà 0) hoặc grounded=True")
        # ---------------- 4: tay chạm vật khi đẩy / kéo
        if t.get("dong") in TAY_CAN_CHAM and t.get("tay"):
            dmin = 1e9
            for h in t["tay"].values():
                for p in tinh:
                    if abs(p.c[0] - h[0]) > p.s.max() + 2 or abs(p.c[2] - h[2]) > p.s.max() + 2: continue
                    dmin = min(dmin, _kc_den_khoi(p, h))
            if dmin > 0.6:
                _ghi(("tay", ten, t.get("dong")), f"TAY CHẠM (phải sửa): {nhan} đang {TAY_CAN_CHAM[t['dong']]} mà tay cách vật gần nhất "
                     f"{'hơn 2' if dmin > 1e8 else f'{dmin:.1f}'} stud -> dời người sát vật hoặc dùng them=cd.tay_toi(điểm trên vật)")
    # ---------------- 5: chữ trên hình
    for i, p in enumerate(parts):
        d = getattr(p, "decal", None)
        if d is None or id(d) not in CHU: continue
        txt = CHU[id(d)]
        if not txt.strip(): continue
        uv, z = cam.project(p.corners())
        if z.min() < 0.2: continue
        x0, x1 = uv[:, 0].min(), uv[:, 0].max(); y0, y1 = uv[:, 1].min(), uv[:, 1].max()
        if x1 < 0 or x0 > W or y1 < 0 or y0 > H: continue
        X0, X1, Y0, Y1 = int(max(0, x0)), int(min(W, x1)), int(max(0, y0)), int(min(H, y1))
        if X1 <= X0 or Y1 <= Y0: continue
        vis = float((ID[Y0:Y1, X0:X1] == i).mean())
        if vis < 0.3: continue
        dong = max(1, txt.count("\n") + 1); cao_chu = (y1 - y0) / dong * 0.42 * 1920 / H     # chiều cao chữ quy về khung 1080x1920
        giua = 0.2 * W < (x0 + x1) / 2 < 0.8 * W
        if cao_chu >= 16 and (y1 > 0.55 * H and y0 < 0.74 * H) and (Y1 - Y0) * (X1 - X0) > 0.01 * W * H:
            _ghi(("chu_pd", txt), f"CHỮ TRÊN HÌNH (nên xem lại): \"{txt.splitlines()[0]}\" nằm trong vùng phụ đề (55–74% chiều cao) -> đổi góc máy, nâng biển hoặc dời biển")
        if giua and float(z.mean()) < 22 and 4 <= cao_chu < 14:
            _ghi(("chu_nho", txt), f"CHỮ TRÊN HÌNH (nên xem lại): \"{txt.splitlines()[0]}\" chỉ cao ~{cao_chu:.0f} px, khó đọc trên điện thoại "
                 f"-> cận hơn hoặc biển to hơn (chữ quan trọng nên cao ≥ 30 px)")
    return out
