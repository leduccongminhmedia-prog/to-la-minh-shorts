"""va_cham.py - chống xuyên: người và con vật không lồng vào nhau, luôn có khoảng hở; không đi xuyên tường nhà, cây,
cột đèn, ô tô, kệ sách... render() của rbx3d tự gọi sua(parts) trước khi vẽ, nên cảnh cũ cũng được sửa mà không phải đổi code.

Cách làm (mỗi khung):
  - Mỗi nhân vật / con vật là một nhóm Part có nhãn p.nv (character() và dong_vat.con_vat() tự gắn).
  - Vết chân của nhóm = hình chữ nhật theo hướng nhân vật bao trọn tay, chân, đồ cầm (lấy từ hình thật của khung đó).
  - Hai nhóm chạm nhau (kể cả khe < KHE) -> đẩy ra theo hướng ngắn nhất; bên nhẹ hơn (nang) đi nhiều hơn.
    Đẩy "mềm" (MEM): mới chạm thì đẩy rất ít rồi tăng dần -> nhân vật đi tới chỗ chạm dừng êm, không bật lùi theo khung.
    Minh nang=5, người khác 1, con vật 0.5 -> Minh gần như đứng yên, máy quay vẫn đúng khung.
  - Vật cố định (Part không có nhãn) cao ngang người, dày >= 0.2 stud -> nhân vật bị đẩy ra ngoài, không bao giờ đẩy vật.
    Mặt đất, vỉa hè, sàn, mặt ghế, mặt bàn, tấm mỏng không tính (nhân vật vẫn đứng/ngồi lên được).
  - Phải đẩy quá DAY_TOI_DA stud thì không đẩy (thường là cố ý: đứng trong nhà, trên đồi) mà ghi cảnh báo.
  - anchors (đầu, tay...) dời theo, nên dấu "!", nước mắt, máy bám đầu vẫn đúng chỗ.

Tắt / chỉnh:
  VA_CHAM=0             tắt toàn bộ (biến môi trường)
  KHE=0.35              khe hở tối thiểu giữa hai thân (stud)
  character(..., va_cham=False) / con_vat(..., va_cham=False): cho phép chạm (ôm, bế, cõng, bắt tay, đi vào cửa nhà)
  canh_bao()            danh sách cảnh báo đã gom (sheet in ra; sửa vị trí gốc cho khỏi bị đẩy)."""
import os, math
import numpy as np

BAT = os.environ.get("VA_CHAM", "1") != "0"
KHE = float(os.environ.get("KHE", 0.35))
DAY_TOI_DA = 2.5
LAN_TOI_DA = 1.2                                      # hai người lấn vào nhau sâu hơn mức này: không đẩy (tránh nhảy cóc), báo sửa
MEM = KHE * 0.4                                       # độ mềm của cú đẩy (stud): vẫn nhỏ hơn khe hở nên thân không lồng nhau
_CB = {}

_C8 = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])


def _corners(p):
    return (_C8 * p.s) @ p.R.T + p.c


def canh_bao(xoa=False):
    out = list(_CB.values())
    if xoa: _CB.clear()
    return out


def _ghi(key, msg):
    if key not in _CB: _CB[key] = msg


class _Nhom:
    def __init__(self, tag, parts):
        self.tag, self.parts = tag, parts
        a = math.radians(tag.get("yaw", 0.0))
        self.ax = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])   # 2 trục (x, z) theo hướng nhân vật
        ps = [p for p in parts if p.shape != "spike" and p.s.min() > 0.06] or parts
        C = np.stack([_corners(p) for p in ps])                                          # (n, 8, 3)
        # co mỗi khối vào 0,06 stud (góc bo tròn, viền mờ) để chỉ tính chạm thật
        cen = C.mean(1, keepdims=True); C = cen + (C - cen) * 0.97
        self.py0, self.py1 = C[:, :, 1].min(1), C[:, :, 1].max(1)
        self.pts = C[:, :, [0, 2]]                                                       # (n, 8, 2)
        self.y0, self.y1 = float(self.py0.min()), float(self.py1.max())
        self.w = max(float(tag.get("nang", 1.0)), 1e-3)
        self.d = np.zeros(2)
        self.c = self.pts.reshape(-1, 2).mean(0)
        h = tag.get("hong")                                                              # tâm ổn định (hông) để chọn hướng đẩy
        self.goc = np.array([float(h[0]), float(h[2])]) if h is not None else self.c.copy()

    def bbox(self):
        p = self.pts.reshape(-1, 2) + self.d
        return p.min(0), p.max(0)

    def dich(self):
        if not self.d.any(): return
        v = np.array([self.d[0], 0.0, self.d[1]])
        for p in self.parts: p.c = p.c + v
        if self.tag.get("hong") is not None: self.tag["hong"] = np.asarray(self.tag["hong"], float) + v
        an = self.tag.get("anchors")
        if an:
            for k_, val in list(an.items()):
                if not k_.startswith("R_") and isinstance(val, np.ndarray) and val.shape == (3,): an[k_] = val + v


def _vat(p):
    """Vật cố định có chắn người không: (điểm xz (8,2), trục, y0, y1, x0, x1, z0, z1) hoặc None."""
    key = (p.c.tobytes(), p.s.tobytes(), p.R.tobytes())
    if getattr(p, "_vc", (None,))[0] == key: return p._vc[1]
    C = _corners(p); y0, y1 = C[:, 1].min(), C[:, 1].max(); res = None
    cols = [p.R[[0, 2], i] * p.s[i] for i in range(3)]
    ln = [float(np.hypot(*c)) for c in cols]
    big = sorted(l for l in ln if l > 1e-3)
    # thấp hơn 1 stud, tấm mỏng < 0,2 stud, chân bàn / cọc rào nhỏ: không chắn
    if y1 - y0 >= 1.0 and len(big) >= 2 and big[0] >= 0.2 and big[0] * big[1] >= 0.12:
        xz = C[:, [0, 2]]
        axes = [np.array([-c[1], c[0]]) / l for c, l in zip(cols, ln) if l > 1e-3]
        res = (xz, np.array(axes), float(y0), float(y1), float(xz[:, 0].min()), float(xz[:, 0].max()),
               float(xz[:, 1].min()), float(xz[:, 1].max()))
    p._vc = (key, res)
    return res


def _xuyen(A, Ay0, Ay1, B, By0, By1, axes, khe, huong=None):
    """A (nA,8,2), B (nB,8,2): các khối. Trả vector đẩy A ra theo cặp khối lún sâu nhất, hoặc None.
    huong: hướng đẩy cố định (từ B sang A, theo tâm hai nhân vật) -> lấn sâu bao nhiêu cũng đẩy cùng một phía,
    không lật sang phía bên kia giữa hai khung (nguyên nhân nhân vật bị "dịch chuyển tức thời")."""
    axes = np.asarray(axes, float); axes = axes / (np.linalg.norm(axes, axis=1, keepdims=True) + 1e-9)
    pa = A @ axes.T; pb = B @ axes.T                                   # (n, 8, m)
    amin, amax = pa.min(1), pa.max(1); bmin, bmax = pb.min(1), pb.max(1)  # (n, m)
    ov = np.minimum(amax[:, None], bmax[None]) - np.maximum(amin[:, None], bmin[None]) + khe   # (nA, nB, m)
    ym = (np.minimum(Ay1[:, None], By1[None]) - np.maximum(Ay0[:, None], By0[None])) > 0.02
    hit = (ov > 0).all(-1) & ym
    if not hit.any(): return None
    if huong is not None:
        u = np.asarray(huong, float); u = u / (np.linalg.norm(u) + 1e-9)
        qa = A @ u; qb = B @ u
        need = qb.max(1)[None, :] - qa.min(1)[:, None] + khe                 # dời A theo +u bao nhiêu thì tách cặp (i, j)
        return u * float(np.where(hit, need, 0.0).max())
    pen = np.where(hit, ov.min(-1), -1.0)
    i, j = np.unravel_index(int(pen.argmax()), pen.shape)
    m = int(ov[i, j].argmin()); n = axes[m]
    ca = (amin[i, m] + amax[i, m]) / 2; cb = (bmin[j, m] + bmax[j, m]) / 2
    sgn = 1.0 if ca >= cb else -1.0
    return n * sgn * float(pen[i, j])


def sua(parts):
    if not BAT or not parts: return parts
    groups = {}
    for p in parts:
        t = getattr(p, "nv", None)
        if t is not None: groups.setdefault(id(t), (t, []))[1].append(p)
    if not groups: return parts
    nh = [_Nhom(t, ps) for t, ps in groups.values() if not t.get("tat")]
    if not nh: return parts
    # vật cố định ở gần
    lo = np.min([n.bbox()[0] for n in nh], 0) - 6; hi = np.max([n.bbox()[1] for n in nh], 0) + 6
    vats = []
    for p in parts:
        if getattr(p, "nv", None) is not None: continue
        r = p.s.max()
        if p.c[0] + r < lo[0] or p.c[0] - r > hi[0] or p.c[2] + r < lo[1] or p.c[2] - r > hi[1]: continue
        v = _vat(p)
        if v is not None: vats.append(v)
    for _ in range(8):
        moved = False
        # người <-> người / con vật
        for i in range(len(nh)):
            for j in range(i + 1, len(nh)):
                a, b = nh[i], nh[j]
                if min(a.y1, b.y1) - max(a.y0, b.y0) < 0.05: continue
                (alo, ahi), (blo, bhi) = a.bbox(), b.bbox()
                if (alo > bhi + KHE).any() or (blo > ahi + KHE).any(): continue
                ha, hb = a.goc + a.d, b.goc + b.d; uv = ha - hb
                uv = uv if np.linalg.norm(uv) > 0.05 else None
                v = _xuyen(a.pts + a.d, a.py0, a.py1, b.pts + b.d, b.py0, b.py1, np.vstack([a.ax, b.ax]), KHE, huong=uv)
                if v is None: continue
                if np.linalg.norm(v) > LAN_TOI_DA:                       # đi xuyên hẳn qua người khác: đẩy là "dịch chuyển" -> không đẩy, báo sửa
                    _ghi(("xuyen_nguoi", a.tag.get("ten"), b.tag.get("ten")), f"XUYÊN NGƯỜI (phải sửa): {a.tag.get('ten') or 'nhân vật'} và "
                         f"{b.tag.get('ten') or 'nhân vật'} lấn vào nhau {np.linalg.norm(v):.1f} stud (thường do một người đi thẳng vào người kia) "
                         f"-> cho người đi dừng trước mặt: ('di', 'dung', giây_dừng) hoặc dời điểm đứng")
                    continue
                wa = b.w / (a.w + b.w)
                a.d += v * wa; b.d -= v * (1 - wa); moved = True
        # người -> vật cố định (vật không bao giờ bị đẩy)
        for a in nh:
            alo, ahi = a.bbox()
            for xz, axes, y0, y1, vx0, vx1, vz0, vz1 in vats:
                if vx1 < alo[0] - 0.3 or vx0 > ahi[0] + 0.3 or vz1 < alo[1] - 0.3 or vz0 > ahi[1] + 0.3: continue
                if y1 <= a.y0 + 0.8 or y0 >= a.y1 - 0.5: continue          # dưới chân (bậc, vỉa hè) hoặc trên đầu (mái hiên cao)
                v = _xuyen(a.pts + a.d, a.py0, a.py1, xz[None], np.array([y0]), np.array([y1]), np.vstack([a.ax, axes]), KHE * 0.5)
                if v is None: continue
                if np.linalg.norm(v) > DAY_TOI_DA:
                    _ghi(("trong", round(a.c[0]), round(a.c[1])), f"nhân vật ở (x={a.c[0]:.1f}, z={a.c[1]:.1f}) nằm sâu trong một vật "
                         f"({np.linalg.norm(v):.1f} stud) - không đẩy; dời vị trí hoặc va_cham=False nếu cố ý"); continue
                a.d += v; alo, ahi = a.bbox(); moved = True
        if not moved: break
    for a in nh:                                      # đẩy "mềm": chạm nhẹ thì đẩy rất ít, càng lấn sâu càng đẩy đủ
        m = float(np.linalg.norm(a.d))                # -> vận tốc đổi liên tục, không bật giật lúc bắt đầu chạm
        if m > 1e-9: a.d = a.d * ((m - MEM * (1 - math.exp(-m / MEM))) / m)
    for a in nh:
        n_ = float(np.linalg.norm(a.d))
        if n_ > 0.4:
            _ghi(("day", round(a.c[0]), round(a.c[1])), f"nhân vật ở (x={a.c[0]:.1f}, z={a.c[1]:.1f}) bị đẩy {n_:.1f} stud để khỏi xuyên - "
                 f"nên dời vị trí gốc ra (x={a.c[0] + a.d[0]:.1f}, z={a.c[1] + a.d[1]:.1f})")
        a.dich()
    # nhân vật cao gần bằng nhà bên cạnh -> báo
    for a in nh:
        if a.tag.get("loai") != "nguoi": continue
        cx, cz = a.c + a.d
        for xz, axes, y0, y1, vx0, vx1, vz0, vz1 in vats:
            if (vx1 - vx0) < 6 or (vz1 - vz0) < 4 or y1 - y0 < 4 or y0 > a.y0 + 1.0: continue   # chỉ khối nhà đứng trên đất
            if vx0 - 4 < cx < vx1 + 4 and vz0 - 4 < cz < vz1 + 4 and (a.y1 - a.y0) > 0.85 * (y1 - max(y0, a.y0)):
                _ghi(("cao", round(cx), round(cz)), f"nhân vật ở (x={cx:.1f}, z={cz:.1f}) cao {a.y1 - a.y0:.1f} stud, gần bằng khối nhà cao "
                     f"{y1 - max(y0, a.y0):.1f} -> dùng nhà của bando.py (tầng 8,5 stud) hoặc thu nhỏ nhân vật")
    return parts
