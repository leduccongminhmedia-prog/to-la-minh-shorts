"""luoi.py - cho rbx3d vẽ được lưới tam giác (shape="mesh"): mô hình 3D nạp từ file .glb (quai_vat.py).

Cắt tia viết bằng C (luoi_c.c), tự biên dịch lần đầu ra _luoi.so cạnh file này (cần gcc; workspace có sẵn).
Mỗi Part lưới mang p.luoi = (Mesh, k): Mesh giữ BVH, k = hệ số phóng to (lưới lưu ở cỡ gốc, tâm = tâm hộp bao).
"""
import ctypes, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(HERE, "luoi_c.c"); _SO = os.path.join(HERE, "_luoi.so")
_lib = None


def _nap():
    global _lib
    if _lib is not None: return _lib
    if not os.path.exists(_SO) or os.path.getmtime(_SO) < os.path.getmtime(_SRC):
        r = subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", _SRC, "-o", _SO + ".tmp", "-lm"], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("Không biên dịch được luoi_c.c (cần gcc):\n" + r.stderr)
        os.replace(_SO + ".tmp", _SO)
    L = ctypes.CDLL(_SO)
    fp = ctypes.POINTER(ctypes.c_float)
    L.luoi_tao.restype = ctypes.c_void_p; L.luoi_tao.argtypes = [fp, fp, ctypes.c_int]
    L.luoi_xoa.argtypes = [ctypes.c_void_p]
    ip = ctypes.POINTER(ctypes.c_int)
    L.luoi_cat.argtypes = [ctypes.c_void_p, fp, ctypes.c_int, fp, ctypes.c_int, fp, fp, ip, fp]
    _lib = L
    return L


def _p(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


class Mesh:
    """Lưới tam giác đã dựng BVH. tri: (n,3,3), nrm: (n,3,3) pháp tuyến đỉnh (tọa độ cục bộ), uv: (n,3,2) hoặc None."""
    def __init__(self, tri, nrm, uv=None):
        L = _nap()
        self.uvs = None if uv is None else np.asarray(uv, np.float32).reshape(-1, 3, 2)
        self.tri = np.ascontiguousarray(tri, np.float32).reshape(-1, 9)
        self.nrm = np.ascontiguousarray(nrm, np.float32).reshape(-1, 9)
        self.n = len(self.tri)
        self.h = L.luoi_tao(_p(self.tri), _p(self.nrm), self.n)

    def __del__(self):
        try:
            if _lib is not None and getattr(self, "h", None): _lib.luoi_xoa(self.h)
        except Exception: pass

    def cat(self, O, D, need_n=True):
        """O, D (..., 3) hoặc (3,) (phát sóng được). Trả t (inf = trượt) và pháp tuyến cục bộ."""
        O = np.asarray(O, np.float32); D = np.asarray(D, np.float32)
        shape = np.broadcast_shapes(O.shape, D.shape)[:-1]
        nr = int(np.prod(shape)) if shape else 1
        Df = np.ascontiguousarray(np.broadcast_to(D, shape + (3,)).reshape(-1, 3))
        if O.ndim == 1:
            Of = np.ascontiguousarray(O); mot = 1
        else:
            Of = np.ascontiguousarray(np.broadcast_to(O, shape + (3,)).reshape(-1, 3)); mot = 0
        t = np.empty(nr, np.float32); n = np.empty((nr, 3), np.float32) if need_n else None
        _lib.luoi_cat(self.h, _p(Of), mot, _p(Df), nr, _p(t), _p(n) if need_n else None, None, None)
        t[t >= 3e38] = np.inf
        return t.reshape(shape), (n.reshape(shape + (3,)) if need_n else None)

    def uv(self, O, D):
        """Tọa độ texture (u, v) tại điểm tia chạm; trả (uv (n,2), trúng (n,) bool). O (3,) hoặc (n,3), D (n,3)."""
        O = np.asarray(O, np.float32); D = np.ascontiguousarray(np.asarray(D, np.float32).reshape(-1, 3)); nr = len(D)
        if O.ndim == 1: Of = np.ascontiguousarray(O); mot = 1
        else: Of = np.ascontiguousarray(np.broadcast_to(O, D.shape)); mot = 0
        t = np.empty(nr, np.float32); tg = np.empty(nr, np.int32); bc = np.empty((nr, 2), np.float32)
        _lib.luoi_cat(self.h, _p(Of), mot, _p(D), nr, _p(t), None, tg.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), _p(bc))
        ok = tg >= 0; tgi = np.maximum(tg, 0); U = self.uvs[tgi]
        w0 = (1 - bc[:, 0] - bc[:, 1])[:, None]
        return U[:, 0] * w0 + U[:, 1] * bc[:, :1] + U[:, 2] * bc[:, 1:2], ok


def mau_texture(p, O, D):
    """Màu (tuyến tính) lấy từ p.tex theo UV tại điểm chạm; O, D trong hệ của Part. Trả (rgb (n,3), trúng)."""
    m, k = p.luoi
    uv, ok = m.uv(np.asarray(O) / k, np.asarray(D) / k)
    T = p.tex; th, tw = T.shape[:2]
    u = (uv[:, 0] % 1.0) * tw - 0.5; v = (uv[:, 1] % 1.0) * th - 0.5          # glTF: v = 0 ở mép trên ảnh
    u0 = np.floor(u).astype(np.int64); v0 = np.floor(v).astype(np.int64); fu = (u - u0)[:, None]; fv = (v - v0)[:, None]
    u0 %= tw; v0 %= th; u1 = (u0 + 1) % tw; v1 = (v0 + 1) % th
    c = (T[v0, u0] * (1 - fu) + T[v0, u1] * fu) * (1 - fv) + (T[v1, u0] * (1 - fu) + T[v1, u1] * fu) * fv
    return (c.astype(np.float32) / 255.0) ** 2.2, ok


def cat(p, O, D, need_n=True):
    """Dùng trong rbx3d.intersect cho shape="mesh". O, D ở hệ tọa độ của Part (chưa chia k)."""
    m, k = p.luoi
    return m.cat(np.asarray(O) / k, np.asarray(D) / k, need_n)
