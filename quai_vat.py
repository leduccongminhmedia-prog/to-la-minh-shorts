"""quai_vat.py - quái vật dựng từ mô hình 3D thật (.glb), có khung xương theo từng khúc và động tác gọi bằng tên.

    import quai_vat as qv
    P += qv.quai_vat("smiler", (0, 0, -12), yaw=180, dong="di", t=T)            # Smiler đi tới
    P += qv.quai_vat("ke_bat_song", (4, 0, -16), yaw=200, dong="gio_vuot", t=T)  # Kẻ Bắt Sóng giơ vuốt
    an = {}; P += qv.quai_vat("smiler", B, dong="nhin_trom", t=T, anchors=an)    # an["mat"]: điểm giữa hai mắt

Quái vật có sẵn (QUAI_VAT): ke_bat_song (Backrooms Signal: đầu tivi mắt đỏ, 4 tay vuốt), smiler (đầu hộp đen cười nhe răng),
  poppy (Poppy Creepy: búp bê sứ lên dây cót, mũ hoa anh túc, miệng răng cưa, móng vuốt; chìa cót sau lưng tự quay).
Mô hình ở assets/quai_vat/<tên>.glb: mỗi khúc (đầu, thân, tay, cẳng tay, bàn tay, đùi, cẳng chân, bàn chân) là một nút
có khớp riêng, nên xoay được như búp bê. Vẽ bằng shape="mesh" (luoi.py, cắt tia bằng C).

Động tác (DONG_TAC): dung, tho_manh, nghieng_dau, nhin_trom, di, chay, gio_vuot, lao_toi, ru_tay, cui_xuong,
  di_giat (đi kiểu búp bê: từng nhịp khựng), quay_dau (đầu xoay ngược ra sau), het_day_cot (hết dây cót: gục dần, đứng im).
  di / chay / di_giat tự tiến về phía trước theo t (tien=False để đứng tại chỗ).
Tham số: cao (stud, mặc định theo bảng), yaw (độ, 0 = nhìn +z như người), dong, t (giây), toc (tốc độ động tác),
  khop={"Head": (rx, ry, rz), ...} cộng thêm góc cho từng khớp, mat_sang (độ sáng mắt/màn hình, 1 = gốc),
  anchors={} nhận lại: dau, mat, hong, nguc, tayL, tayR (tay trên cùng), chan.
Quái vật cao hơn người (Minh ~5,4 stud): ke_bat_song 9 stud, smiler 8,6 stud, poppy 9,1 stud. Không có máu me.
"""
import json, math, os, struct, io
import numpy as np
from rbx3d import Part, rot_x, rot_y, rot_z, rad

HERE = os.path.dirname(os.path.abspath(__file__))
THU_MUC = os.path.join(HERE, "assets", "quai_vat")

# vật liệu glTF -> (vật liệu rbx3d, độ phát sáng)
VAT_LIEU = {
    "Bakelite": ("Plastic", 0), "Warm case": ("Plastic", 0), "Matted wires": ("Rubber", 0), "Dust": ("Fabric", 0),
    "Gunmetal": ("Metal", 0), "Vent": ("Plastic", 0), "Carry signal": ("Glass", 1.1), "Bronze": ("Metal", 0),
    "Black vinyl": ("Leather", 0), "Diode": ("Neon", 1.9), "Insulation": ("Rubber", 0), "Claret": ("Plastic", 0),
    "Pewter": ("Metal", 0), "Claws": ("SmoothPlastic", 0), "Copper wire": ("Metal", 0), "Amber": ("Neon", 1.0),
    "Pitch": ("SmoothPlastic", 0), "Black glass": ("Glass", 0), "Void": ("SmoothPlastic", 0), "Milk glass": ("Neon", 2.2),
    "Old ivory": ("SmoothPlastic", 0.5), "Ghost ivory": ("SmoothPlastic", 0.9), "Talons": ("SmoothPlastic", 0),
    "Oily ridges": ("Plastic", 0), "Graphite": ("Plastic", 0), "Creases": ("Plastic", 0),
    # Poppy Creepy
    "Carmine": ("Plastic", 0), "Oxblood": ("Plastic", 0), "Poppy velvet": ("Fabric", 0), "Scarlet satin": ("SmoothPlastic", 0),
    "Raven lacquer": ("SmoothPlastic", 0), "Mahogany": ("Plastic", 0), "Brass": ("Metal", 0), "Charcoal felt": ("Fabric", 0),
    "Crackle porcelain": ("SmoothPlastic", 0.06), "Gold trim": ("Metal", 0), "Rouge": ("SmoothPlastic", 0), "Antique lace": ("Fabric", 0),
    "Ink": ("SmoothPlastic", 0), "Obsidian glass": ("Glass", 0), "Red iris": ("Neon", 0.9), "Ember": ("Neon", 2.0),
    "Glint": ("Neon", 1.4), "Ivory teeth": ("SmoothPlastic", 0.35), "Hairline fracture": ("SmoothPlastic", 0),
    "Tarnish": ("Metal", 0), "Iron": ("Metal", 0), "Patent leather": ("Leather", 0),
}
SANG = {"Carry signal", "Diode", "Amber", "Milk glass", "Old ivory", "Ghost ivory",
        "Red iris", "Ember", "Glint", "Ivory teeth", "Crackle porcelain"}     # phần phát sáng (mắt, màn hình, răng)

QUAI_VAT = {
    "ke_bat_song": dict(file="ke_bat_song.glb", ten="Kẻ Bắt Sóng", cao=9.0, nang=6.0,
                        mat=("Head", (0.0, 0.25, 1.1))),           # tâm màn hình (tọa độ nút đầu, cỡ gốc)
    "smiler": dict(file="smiler.glb", ten="Smiler", cao=8.6, nang=6.0, mat=("Head", (0.08, 0.55, 1.0))),
    "poppy": dict(file="poppy.glb", ten="Poppy Creepy", cao=9.13, nang=5.0, mat=("Head", (-0.02, 1.33, 1.27)),
                  cot=True),                                       # cot: có chìa lên dây cót (nút Key) tự quay
}

_MO_HINH = {}


# ====================================================================== đọc .glb
def _doc_glb(path):
    b = open(path, "rb").read()
    cl = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + cl])
    off = 20 + cl; bl = struct.unpack("<I", b[off:off + 4])[0]; bin_ = b[off + 8: off + 8 + bl]
    CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
    NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(i):
        a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]
        dt = np.dtype(CT[a["componentType"]]); nc = NC[a["type"]]; n = a["count"]
        o = bv.get("byteOffset", 0) + a.get("byteOffset", 0); st = bv.get("byteStride", 0) or dt.itemsize * nc
        raw = np.frombuffer(bin_, np.uint8, count=st * (n - 1) + dt.itemsize * nc, offset=o)
        arr = np.lib.stride_tricks.as_strided(raw, (n, st), (st, 1))[:, :dt.itemsize * nc].copy().view(dt).reshape(n, nc)
        return arr if nc > 1 else arr[:, 0]
    anh = None
    if j.get("images"):
        from PIL import Image
        im = j["images"][0]; bv = j["bufferViews"][im["bufferView"]]; o = bv.get("byteOffset", 0)
        anh = np.asarray(Image.open(io.BytesIO(bin_[o:o + bv["byteLength"]])).convert("RGB"))
    return j, acc, anh


def _srgb(c):
    c = np.clip(np.asarray(c[:3], float), 0, 1)
    v = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return tuple(int(max(14, x * 255)) for x in v)                 # nâng đen sâu lên một chút để còn thấy khối


def _quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _decal_man_hinh(tri, uv, anh, size=384):
    """Ảnh dán cho màn hình: lấy theo UV, căn theo hộp bao x-y của phần màn hình (mặt trước +z)."""
    P = tri.reshape(-1, 3); U = uv.reshape(-1, 2)
    lo, hi = P.min(0), P.max(0)
    A = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]
    M, *_ = np.linalg.lstsq(A, U, rcond=None)                       # uv ≈ [x, y, 1] @ M (màn hình gần phẳng)
    sx, sy = hi[0] - lo[0], hi[1] - lo[1]; W = size; H = max(8, int(size * sy / max(sx, 1e-6)))
    xs = lo[0] + (np.arange(W) + 0.5) / W * sx; ys = hi[1] - (np.arange(H) + 0.5) / H * sy
    X, Y = np.meshgrid(xs, ys); uvv = np.c_[X.ravel(), Y.ravel(), np.ones(X.size)] @ M
    th, tw = anh.shape[:2]
    u = np.clip(uvv[:, 0] % 1.0 * (tw - 1), 0, tw - 1).astype(int); v = np.clip(uvv[:, 1] % 1.0 * (th - 1), 0, th - 1).astype(int)
    rgb = anh[v, u].reshape(H, W, 3)
    return np.dstack([rgb, np.full((H, W), 255, np.uint8)]), (lo, hi)


def _nap(ten):
    if ten in _MO_HINH: return _MO_HINH[ten]
    import luoi
    cfg = QUAI_VAT[ten]; j, acc, anh = _doc_glb(os.path.join(THU_MUC, cfg["file"]))
    nodes = j["nodes"]; cha = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []): cha[c] = i
    goc = j["scenes"][0]["nodes"][0]
    khuc = {}
    for i, n in enumerate(nodes):
        nhom = []
        for pr in j["meshes"][n["mesh"]]["primitives"] if "mesh" in n else []:
            pos = acc(pr["attributes"]["POSITION"]).astype(np.float64)
            nor = acc(pr["attributes"]["NORMAL"]).astype(np.float64) if "NORMAL" in pr["attributes"] else None
            idx = acc(pr["indices"]).astype(np.int64) if "indices" in pr else np.arange(len(pos))
            tri = pos[idx.reshape(-1, 3)]
            if nor is None:
                fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
                nrm = np.repeat(fn[:, None], 3, 1)
            else:
                nrm = nor[idx.reshape(-1, 3)]
            m = j["materials"][pr["material"]]; mten = m.get("name", "?")
            col = m.get("pbrMetallicRoughness", {}).get("baseColorFactor")
            decal = None
            if col is None and anh is not None and "TEXCOORD_0" in pr["attributes"]:
                uv = acc(pr["attributes"]["TEXCOORD_0"]).astype(np.float64)[idx.reshape(-1, 3)]
                decal, _ = _decal_man_hinh(tri, uv, anh); col_s = tuple(int(x) for x in decal[..., :3].reshape(-1, 3).mean(0))
            else:
                col_s = _srgb(col or (0.5, 0.5, 0.5))
            lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0); tam = (lo + hi) / 2
            nhom.append(dict(mesh=luoi.Mesh(tri - tam, nrm), tam=tam, size=np.maximum(hi - lo, 0.02), vl=mten, col=col_s, decal=decal,
                             dinh=tri.reshape(-1, 3)[::7].copy()))
        T = np.array(n.get("translation", [0, 0, 0]), float)
        R0 = _quat(n["rotation"]) if "rotation" in n else np.eye(3)
        khuc[n["name"]] = dict(T=T, R0=R0, cha=nodes[cha[i]]["name"] if i in cha else None, nhom=nhom,
                               con=[nodes[c]["name"] for c in n.get("children", [])])
    # chiều cao gốc (tư thế đứng) để quy ra stud
    W = _bien_hinh(khuc, nodes[goc]["name"], {}, np.eye(3), np.zeros(3), 1.0)
    ys = np.concatenate([(W[k][0] @ g["dinh"].T).T[:, 1] + W[k][1][1] for k in khuc for g in khuc[k]["nhom"]])
    mo = dict(khuc=khuc, goc=nodes[goc]["name"], y0=float(ys.min()), cao0=float(ys.max() - ys.min()), cfg=cfg)
    _MO_HINH[ten] = mo
    return mo


def _bien_hinh(khuc, goc, pose, Rb, Tb, k):
    """Biến hình thế giới (R, T) của mọi khúc theo tư thế pose {tên: (rx, ry, rz) độ}."""
    W = {}
    def di(ten, Rp, Tp):
        n = khuc[ten]; a = pose.get(ten, (0, 0, 0))
        Rj = rot_y(rad(a[1])) @ rot_x(rad(a[0])) @ rot_z(rad(a[2]))
        R = Rp @ n["R0"] @ Rj; T = Tp + Rp @ (n["T"] * k)
        W[ten] = (R, T)
        for c in n["con"]: di(c, R, T)
    di(goc, Rb, Tb)
    return W


# ====================================================================== động tác
def _cap(ten_khuc, khuc):
    """Tách khúc theo bên và tầng tay: trả list tên có trong mô hình."""
    return [k for k in khuc if ten_khuc in k]


def _nhip_giat(tt, f, snap=0.28):
    """Thời gian kiểu búp bê lên dây: mỗi nhịp 1/f giây, chuyển động dồn vào đầu nhịp (êm, không nhảy cóc) rồi khựng lại."""
    n = math.floor(tt * f); u = tt * f - n
    u = min(u / snap, 1.0); u = u * u * (3 - 2 * u)
    return (n + u) / f


def _tu_the(mo, dong, t, toc=1.0):
    """Tư thế theo tên động tác. Trả (pose, tien_moi_giay, t_tien): t_tien = thời gian dùng để tính quãng đã tiến."""
    K = mo["khuc"]; s = math.sin; w = 2 * math.pi
    pose = {}; tien = 0.0
    tay = [k for k in K if "Arm" in k and "Fore" not in k]          # Left Arm / Left Upper Arm / Left Lower Arm...
    def add(n, rx=0, ry=0, rz=0):
        if n in K:
            a = pose.get(n, (0, 0, 0)); pose[n] = (a[0] + rx, a[1] + ry, a[2] + rz)
    def ben(n): return 1 if n.startswith("Left") else -1
    def cang(n): return n.replace("Upper Arm", "Upper Forearm").replace("Lower Arm", "Lower Forearm").replace(" Arm", " Forearm")
    def ban_tay(n): return cang(n).replace("Forearm", "Hand")
    tt = t * toc; t_tien = t
    song = 1.0                                                      # độ "sống" (hết dây cót thì tắt dần)
    if dong == "het_day_cot": song = 1.0 - min(tt / 1.6, 1.0)
    tho = s(w * tt * 0.35) * song
    # lớp sống: thở, đầu hơi lắc, móng vuốt co giật nhẹ
    add("Torso", rx=1.5 * tho); add("Head", rx=-1.0 * tho, rz=1.2 * s(w * tt * 0.13))
    for a in tay:
        add(a, rz=ben(a) * 2.0 * tho); add(ban_tay(a), rx=-4 * song * (0.5 + 0.5 * s(w * tt * 1.7 + len(a))))
    if mo["cfg"].get("cot"):                                        # chìa cót quay đều (chậm dần rồi dừng khi hết dây)
        if dong == "het_day_cot":
            g = min(tt / 1.6, 1.0); goc = 80 * 1.6 * (g - g * g / 2)
        else:
            goc = (150 if dong in ("chay", "lao_toi") else 80) * tt
        add("Key", rz=goc)
    if dong in (None, "dung"):
        pass
    elif dong == "tho_manh":                                        # thở dốc, vai nhô
        add("Torso", rx=5 * s(w * tt * 0.9)); add("Head", rx=6 * s(w * tt * 0.9 + 0.5))
    elif dong == "nghieng_dau":                                     # nghiêng đầu chậm, rợn
        g = min(tt / 1.2, 1.0); add("Head", rz=32 * g * (1 - 0.15 * s(w * tt * 0.2)), rx=-6 * g)
    elif dong == "nhin_trom":                                       # ló người ra nhìn (sau cột, khung cửa)
        g = min(tt / 0.9, 1.0); add("Torso", rz=-18 * g, rx=-10 * g); add("Head", rz=-22 * g)
        for a in tay: add(a, rz=ben(a) * 6 * g)
    elif dong in ("di", "chay", "di_giat"):
        nhanh = dong == "chay"; f = (1.6 if nhanh else 0.85); bien = (38 if nhanh else 22)
        if dong == "di_giat":                                       # búp bê: mỗi nửa bước một nhịp khựng, đầu giật lệch
            tg = _nhip_giat(tt, 2 * f); ph = w * f * tg; t_tien = tg / toc
            add("Head", rz=9 * s(w * 0.37 * math.floor(tt * 2 * f) + 1.3), rx=4)
        else:
            ph = w * f * tt
        for n in ("Left Leg", "Right Leg"):
            sg = 1 if n.startswith("Left") else -1
            add(n, rx=-bien * s(ph) * sg)
            add(n.replace("Leg", "Shin"), rx=(bien * 1.2) * max(0, -s(ph) * sg + 0.2) + 5)
            add(n.replace("Leg", "Foot"), rx=bien * 0.3 * s(ph) * sg)
        for a in tay:
            sg = 1 if a.startswith("Left") else -1
            add(a, rx=bien * 0.8 * s(ph) * sg, rz=ben(a) * 6); add(cang(a), rx=-15 - (20 if nhanh else 8))
        add("Torso", rx=(14 if nhanh else 5)); add("Head", rx=-(10 if nhanh else 3))
        add("Skirt", rx=-3 * s(2 * ph), rz=2.5 * s(ph))              # váy lắc theo bước
        tien = (2.6 if nhanh else 1.3) * f
    elif dong == "gio_vuot":                                        # giơ tay vuốt, dọa
        g = min(tt / 0.6, 1.0); g = g * g * (3 - 2 * g); run = s(w * tt * 6) * 1.5 * g
        for a in tay:
            up = "Lower" not in a
            add(a, rx=-(120 if up else 70) * g, rz=ben(a) * (35 if up else 50) * g + run)
            add(cang(a), rx=-(35 if up else 25) * g); add(ban_tay(a), rx=-20 * g)
        add("Torso", rx=8 * g); add("Head", rx=-12 * g, rz=8 * g)
    elif dong == "lao_toi":                                         # lao tới vồ
        g = min(tt / 0.45, 1.0); g = g * g * (3 - 2 * g)
        add("Torso", rx=28 * g); add("Head", rx=-22 * g)
        add("Left Leg", rx=-35 * g); add("Left Shin", rx=30 * g); add("Right Leg", rx=25 * g); add("Right Shin", rx=20 * g)
        for a in tay: add(a, rx=-95 * g, rz=ben(a) * 20 * g); add(cang(a), rx=-10 * g); add(ban_tay(a), rx=-25 * g)
    elif dong == "ru_tay":                                          # buông thõng, tay đung đưa chậm (rùng rợn khi đứng yên)
        for a in tay: add(a, rx=10 * s(w * tt * 0.4 + (0 if a.startswith("Left") else 1.6)), rz=-ben(a) * 4)
        add("Head", rz=10, rx=8)
    elif dong == "cui_xuong":                                       # cúi xuống nhìn người thấp hơn
        g = min(tt / 0.8, 1.0); g = g * g * (3 - 2 * g); add("Torso", rx=32 * g); add("Head", rx=18 * g)
        for a in tay: add(a, rx=-25 * g)
    elif dong == "quay_dau":                                        # thân đứng yên, đầu từ từ xoay ngược ra sau
        g = min(tt / 1.4, 1.0); g = g * g * (3 - 2 * g); add("Head", ry=165 * g, rz=-8 * g)
    elif dong == "het_day_cot":                                     # hết dây cót: gục đầu, tay buông, đứng im
        g = min(tt / 1.6, 1.0); g = 1 - (1 - g) ** 3
        add("Torso", rx=14 * g, rz=4 * g); add("Head", rx=30 * g, rz=16 * g)
        for a in tay: add(a, rx=6 * g, rz=-ben(a) * 5 * g); add(cang(a), rx=-4 * g)
    else:
        raise KeyError(f"không có động tác '{dong}'. Có: {DONG_TAC}")
    return pose, tien, t_tien


DONG_TAC = ["dung", "tho_manh", "nghieng_dau", "nhin_trom", "di", "chay", "gio_vuot", "lao_toi", "ru_tay", "cui_xuong",
            "di_giat", "quay_dau", "het_day_cot"]


# ====================================================================== dựng
def quai_vat(ten, base, yaw=0.0, dong="dung", t=0.0, toc=1.0, cao=None, khop=None, tien=True, mat_sang=1.0,
             anchors=None, va_cham=True, bong=True):
    """List Part của quái vật `ten` đứng trên base=(x, y, z), nhìn hướng yaw (0 = +z). Xem đầu file."""
    mo = _nap(ten); cfg = mo["cfg"]
    k = (cao or cfg["cao"]) / mo["cao0"]
    pose, v_tien, t_tien = _tu_the(mo, dong, t, toc)
    for n, a in (khop or {}).items():
        b = pose.get(n, (0, 0, 0)); pose[n] = (b[0] + a[0], b[1] + a[1], b[2] + a[2])
    Ry = rot_y(rad(yaw)); B = np.array(base, float)
    if tien and v_tien: B = B + Ry @ np.array([0, 0, v_tien * t_tien * toc * k * 3.2])
    W = _bien_hinh(mo["khuc"], mo["goc"], pose, Ry, np.zeros(3), k)
    # chạm đất: điểm thấp nhất của thân (đỉnh lưới thật, không phải hộp bao) đặt lên mặt đất
    from rbx3d import thap_nhat_em
    ys = np.concatenate([(W[n][0] @ g["dinh"].T).T[:, 1] * k + W[n][1][1] for n in mo["khuc"] for g in mo["khuc"][n]["nhom"]])
    lift = -thap_nhat_em(ys, 0.06 * k); B = B + np.array([0, lift, 0])      # đáy êm: hai chân thay nhau chạm đất không làm thân nảy
    out = []
    for n, kh in mo["khuc"].items():
        R, T = W[n]
        for g in kh["nhom"]:
            vl, em = VAT_LIEU.get(g["vl"], ("SmoothPlastic", 0))
            if g["vl"] in SANG: em = em * mat_sang
            p = Part(B + T + R @ (g["tam"] * k), g["size"] * k, g["col"], R, shape="mesh", mat=vl,
                     emissive=em, decal=g["decal"], shadow=bong)
            p.luoi = (g["mesh"], k)
            out.append(p)
    # điểm neo
    def W_(n, l): R, T = W[n]; return B + T + R @ (np.asarray(l, float) * k)
    an = anchors if anchors is not None else {}
    an["dau"] = W_("Head", (0, 0.4, 0)); an["mat"] = W_(cfg["mat"][0], cfg["mat"][1])
    an["hong"] = W_(mo["goc"], (0, 0, 0)); an["nguc"] = W_(mo["goc"], (0, 2.0, 0.3))
    for s_, nm in (("L", "Left"), ("R", "Right")):
        hs = [x for x in mo["khuc"] if x.startswith(nm) and "Hand" in x]
        hs.sort(key=lambda x: 0 if "Upper" in x or "Lower" not in x else 1)
        if hs: an["tay" + s_] = W_(hs[0], (0, -0.8, 0.1))
    an["chan"] = B.copy()
    tag = dict(loai="quai_vat", nang=float(cfg["nang"]), yaw=float(yaw), anchors=an, k=k, tat=not va_cham,
               cao=float(cao or cfg["cao"]), ten=ten, dong=dong, dong_t=float(t), toc=float(toc), dau=None,
               tay={}, cam=(False, False), hong=an["hong"], bay=False, sig=(ten, round(float(k), 3)),
               huong=Ry @ np.array([0.0, 0.0, 1.0]))
    for p in out: p.nv = tag
    return out


def xem_thu(out="bang_quai_vat.jpg", sc=0.3):
    """Bảng xem thử: mỗi quái vật cạnh Minh (đúng tỉ lệ) + các động tác."""
    from PIL import Image, ImageDraw
    from rbx3d import render, Camera, Lighting, minh
    tiles = []
    for ten in QUAI_VAT:
        for d, tt in [("dung", 0.0)] + [(x, 0.9) for x in DONG_TAC if x != "dung"]:
            P = [Part((0, -0.5, 0), (60, 1, 60), (150, 152, 140), mat="Concrete")]
            P += quai_vat(ten, (1.8, 0, 0), yaw=-20, dong=d, t=tt, tien=False)
            if d == "dung": P += minh((-4.2, 0, 1.0), yaw=25, expr="scared")
            im = render(Camera((-1.5, 6.5, 22), (0, 4.6, 0), fov=40), Lighting("day"), P, ground="Concrete", scale=sc, shadow_res=768, grain=0)
            p = Image.fromarray(im).resize((270, 480)); ImageDraw.Draw(p).text((6, 6), f"{ten} / {d}", fill=(255, 255, 255)); tiles.append(p)
    cols = len(DONG_TAC); rows = len(QUAI_VAT)
    sh = Image.new("RGB", (270 * cols, 480 * rows))
    for i, p in enumerate(tiles): sh.paste(p, ((i % cols) * 270, (i // cols) * 480))
    sh.save(out, quality=86); print("->", out)


if __name__ == "__main__":
    import sys
    xem_thu(sys.argv[1] if len(sys.argv) > 1 else "bang_quai_vat.jpg")
