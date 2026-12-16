"""mo_hinh.py - nạp mô hình .glb tĩnh (bối cảnh, đồ vật) thành Part lưới có texture theo UV.

    import mo_hinh as MH
    P += MH.canh("assets/boi_canh/backrooms_level0.glb")                    # cả cảnh, giữ tọa độ gốc
    P += MH.canh(path, goc=(10, 0, -5), yaw=90, k=1.0, bo=lambda ten: ten.startswith("Roof"))

Mỗi nút (node) x mỗi vật liệu -> một Part shape="mesh" (luoi.py). Vật liệu có ảnh (baseColorTexture) -> p.tex, màu lấy
theo UV từng điểm. Màu/texture đã "nướng" sẵn ánh sáng (lightmap) thì đặt sang= (độ tự sáng) để giữ đúng màu gốc.
Đơn vị: 1 đơn vị của file = 1 stud (nhân k nếu cần). Trục y hướng lên (chuẩn glTF).
"""
import io, json, os, struct
import numpy as np
from rbx3d import Part, rot_y, rad

_CACHE = {}


def _doc(path):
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

    def anh(i):
        from PIL import Image
        im = j["images"][i]; bv = j["bufferViews"][im["bufferView"]]; o = bv.get("byteOffset", 0)
        return np.ascontiguousarray(np.asarray(Image.open(io.BytesIO(bin_[o:o + bv["byteLength"]])).convert("RGB")))
    return j, acc, anh


def _quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _srgb(c):
    c = np.clip(np.asarray(c[:3], float), 0, 1)
    v = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return tuple(int(x * 255) for x in v)


def nap(path):
    """Đọc .glb một lần (có cache): list khối {ten, nhom (tên nút cha cấp 1), cha, mesh, tam, size, R, T, vl, col, tex}."""
    path = os.path.abspath(path)
    if path in _CACHE: return _CACHE[path]
    import luoi
    j, acc, anh = _doc(path)
    nodes = j["nodes"]; anh_cache = {}
    out = []

    def di(i, M, duong):
        n = nodes[i]
        T = np.array(n.get("translation", [0, 0, 0]), float)
        R = _quat(n["rotation"]) if "rotation" in n else np.eye(3)
        S = np.array(n.get("scale", [1, 1, 1]), float)
        if "matrix" in n:
            L = np.array(n["matrix"], float).reshape(4, 4).T
        else:
            L = np.eye(4); L[:3, :3] = R * S[None]; L[:3, 3] = T
        W = M @ L; ten = n.get("name", f"node{i}")
        if "mesh" in n:
            A = W[:3, :3]; sc = np.linalg.norm(A, axis=0); Rw = A / sc[None]
            for pr in j["meshes"][n["mesh"]]["primitives"]:
                pos = acc(pr["attributes"]["POSITION"]).astype(np.float64) * sc[None]      # tỉ lệ của nút đưa vào đỉnh
                idx = acc(pr["indices"]).astype(np.int64).reshape(-1, 3) if "indices" in pr else np.arange(len(pos)).reshape(-1, 3)
                tri = pos[idx]
                if "NORMAL" in pr["attributes"]:
                    nor = acc(pr["attributes"]["NORMAL"]).astype(np.float64) / sc[None]; nor /= np.linalg.norm(nor, axis=1, keepdims=True) + 1e-12
                    nrm = nor[idx]
                else:
                    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
                    nrm = np.repeat(fn[:, None], 3, 1)
                uv = acc(pr["attributes"]["TEXCOORD_0"]).astype(np.float64)[idx] if "TEXCOORD_0" in pr["attributes"] else None
                m = j["materials"][pr["material"]] if "material" in pr else {}
                pb = m.get("pbrMetallicRoughness", {}); tex = None
                if "baseColorTexture" in pb and uv is not None:
                    src = j["textures"][pb["baseColorTexture"]["index"]]["source"]
                    if src not in anh_cache: anh_cache[src] = anh(src)
                    tex = anh_cache[src]
                col = _srgb(pb.get("baseColorFactor", [0.6, 0.6, 0.6, 1])) if tex is None else tuple(int(x) for x in tex[::64, ::64].reshape(-1, 3).mean(0))
                lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0); tam = (lo + hi) / 2
                out.append(dict(ten=ten, duong=duong, mesh=luoi.Mesh(tri - tam, nrm, uv if tex is not None else None), tam=tam,
                                size=np.maximum(hi - lo, 0.02), R=Rw, T=W[:3, 3].copy(), vl=m.get("name", "?"), col=col, tex=tex,
                                n=len(tri)))
        for c in n.get("children", []): di(c, W, duong + [ten])

    for r in j["scenes"][j.get("scene", 0)]["nodes"]: di(r, np.eye(4), [])
    _CACHE[path] = out
    return out


def canh(path, goc=(0, 0, 0), yaw=0.0, k=1.0, bo=None, vat_lieu=None, sang=0.0, bong=True):
    """List Part của cả mô hình. bo(khối) -> True thì bỏ khối đó. vat_lieu(khối) -> dict ghi đè tham số Part
    (mat, emissive, light, col, shadow...) hoặc None. sang: độ tự sáng mặc định cho mọi khối (texture nướng sẵn ánh sáng)."""
    Ry = rot_y(rad(yaw)); G = np.array(goc, float); out = []
    for b in nap(path):
        if bo is not None and bo(b): continue
        o = dict(mat="SmoothPlastic", emissive=sang, col=b["col"], shadow=bong, light=None)
        if vat_lieu is not None: o.update(vat_lieu(b) or {})
        R = Ry @ b["R"]
        p = Part(G + Ry @ ((b["T"] + b["R"] @ b["tam"]) * k), b["size"] * k, o["col"], R, shape="mesh", mat=o["mat"],
                 emissive=o["emissive"], light=o["light"], shadow=o["shadow"])
        p.luoi = (b["mesh"], k); p.tex = b["tex"]; p.tex_k = o.get("tex_k", 1.0); p.khoi = b["ten"]
        out.append(p)
    return out
