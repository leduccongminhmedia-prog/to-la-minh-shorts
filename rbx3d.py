"""rbx3d.py - Roblox-Studio-look renderer (numpy + OpenCV, CPU only).
World: y up, unit = stud, ground plane y = 0. Camera looks along +forward.
Per-pixel ray casting with a z-buffer (no painter's-order errors), sun shadow map
(shadows fall on ground, walls AND characters), screen-space AO, Roblox materials
(Enum.Material names), sky with clouds, atmosphere haze, point lights, bloom,
sun rays, depth of field, ACES tonemap. Lighting is done in linear space."""
import math
import os
import numpy as np
import cv2

W, H = 1080, 1920
F = np.float32
INF = F(1e9)


def norm(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)
def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rad(d): return math.radians(d)


# ------------------------------------------------------------------ Roblox BrickColor palette (sRGB)
BC = {
    "White": (242, 243, 243), "Institutional white": (248, 248, 248), "Light stone grey": (229, 228, 223),
    "Medium stone grey": (163, 162, 165), "Dark stone grey": (99, 95, 98), "Smoky grey": (91, 93, 105),
    "Black": (27, 42, 53), "Really black": (17, 17, 17),
    "Bright red": (196, 40, 28), "Crimson": (151, 0, 0), "Bright orange": (218, 133, 65), "Neon orange": (213, 115, 61),
    "Bright yellow": (245, 205, 48), "Gold": (239, 184, 56), "Brick yellow": (215, 197, 154), "Cool yellow": (253, 234, 141),
    "Bright green": (75, 151, 75), "Dark green": (40, 127, 71), "Earth green": (39, 70, 45), "Camo": (58, 125, 21),
    "Grime": (127, 142, 100), "Br. yellowish green": (164, 189, 71), "Sea green": (52, 142, 64),
    "Bright blue": (13, 105, 172), "Navy blue": (0, 32, 96), "Pastel Blue": (128, 187, 219), "Medium blue": (110, 153, 202),
    "Cyan": (4, 175, 236), "Teal": (18, 238, 212), "Sand blue": (116, 134, 157),
    "Bright violet": (107, 50, 124), "Royal purple": (98, 37, 209), "Pink": (255, 102, 204), "Carnation pink": (255, 152, 220),
    "Reddish brown": (105, 64, 40), "Brown": (124, 92, 70), "Dark orange": (160, 95, 53), "Burnt Sienna": (106, 57, 9),
    "Nougat": (204, 142, 105), "Light orange": (234, 184, 146), "Pastel brown": (255, 204, 153), "Sand red": (149, 121, 119),
    "Sand green": (120, 144, 130), "Pine Cone": (108, 88, 75), "Linen": (236, 232, 222), "Flint": (105, 102, 92),
}
def lin(c):
    """BrickColor name or sRGB tuple -> linear RGB float32."""
    c = BC[c] if isinstance(c, str) else c
    return (np.asarray(c, F) / 255.0) ** 2.2


# ------------------------------------------------------------------ periodic fbm noise textures
def _fbm_tex(n=512, seed=3, octaves=(4, 8, 16, 32, 64, 128)):
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(n)[:, None] * n; fx = np.fft.fftfreq(n)[None, :] * n
    fr = np.sqrt(fx ** 2 + fy ** 2); out = np.zeros((n, n)); amp = 1.0
    for c in octaves:
        band = np.exp(-(fr / c) ** 2) - np.exp(-(fr / (c / 2)) ** 2)
        x = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * band))
        out += amp * x / (x.std() + 1e-9); amp *= 0.6
    out = (out - out.mean()) / out.std()
    return np.clip(0.5 + 0.2 * out, 0, 1).astype(F)
NZ = _fbm_tex(); NZ2 = _fbm_tex(seed=11)

def noise(u, v, T=NZ):
    """Bilinear periodic lookup, u/v in texels (one tile = 512)."""
    n = T.shape[0]
    u0 = np.floor(u); v0 = np.floor(v); fu = (u - u0).astype(F); fv = (v - v0).astype(F)
    i0 = u0.astype(np.int64) % n; j0 = v0.astype(np.int64) % n; i1 = (i0 + 1) % n; j1 = (j0 + 1) % n
    return (T[j0, i0] * (1 - fu) + T[j0, i1] * fu) * (1 - fv) + (T[j1, i0] * (1 - fu) + T[j1, i1] * fu) * fv

def hash2(i, j):
    x = np.sin(np.asarray(i, F) * 12.9898 + np.asarray(j, F) * 78.233) * 43758.5453
    return (x - np.floor(x)).astype(F)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ materials (Roblox Enum.Material names)
#            roughness, F0 (specular), metallic
MAT = {"SmoothPlastic": (0.38, 0.045, 0), "Plastic": (0.55, 0.04, 0), "Wood": (0.75, 0.03, 0),
       "WoodPlanks": (0.75, 0.03, 0), "Brick": (0.92, 0.02, 0), "Concrete": (0.9, 0.025, 0),
       "Cobblestone": (0.85, 0.025, 0), "Slate": (0.8, 0.03, 0), "Marble": (0.22, 0.05, 0),
       "Granite": (0.6, 0.04, 0), "Metal": (0.35, 0.6, 0.7), "Foil": (0.2, 0.9, 0.7), "DiamondPlate": (0.3, 0.6, 0.7),
       "Glass": (0.04, 0.09, 0), "Neon": (1.0, 0.0, 0), "Grass": (0.95, 0.02, 0), "LeafyGrass": (0.95, 0.02, 0),
       "Sand": (0.95, 0.02, 0), "Fabric": (0.95, 0.02, 0), "Asphalt": (0.88, 0.025, 0),
       "CeramicTiles": (0.3, 0.05, 0), "Ice": (0.1, 0.06, 0),
       # added: clothing, hair, paving, real gold
       "Pavers": (0.85, 0.03, 0), "Cotton": (0.95, 0.02, 0), "Knit": (0.97, 0.02, 0), "Hair": (0.42, 0.05, 0),
       "Rubber": (0.75, 0.03, 0), "Leather": (0.45, 0.045, 0), "Gold": (0.22, 0.95, 0.9),
       "Water": (0.05, 0.03, 0)}
MAT_ID = {m: i for i, m in enumerate(MAT)}

def mat_albedo(mat, alb, a, b, ph):
    """alb (n,3) linear; a,b surface coords in studs (n,); ph per-pixel part hash."""
    m = mat
    if m in ("SmoothPlastic", "Glass", "Neon", "Ice", "Water"):
        return alb
    if m == "Plastic":
        return alb * (0.95 + 0.1 * noise(a * 40, b * 40))[:, None]
    if m == "Fabric":
        return alb * (0.88 + 0.24 * noise(a * 160, b * 160) * noise(a * 12 + 50, b * 12))[:, None]
    if m == "Wood":
        g = noise(a * 3 + ph * 97, b * 70)
        return alb * (0.78 + 0.42 * g)[:, None]
    if m == "WoodPlanks":
        k = np.floor(b / 1.0); fb = b - k
        tone = 0.86 + 0.28 * hash2(k, ph + np.floor((a + hash2(k, 3) * 6) / 6))
        g = noise(a * 3 + k * 37, b * 70)
        gap = smooth(0.0, 0.06, fb) * smooth(0.0, 0.06, 1 - fb)
        return alb * (tone * (0.8 + 0.35 * g) * (0.45 + 0.55 * gap))[:, None]
    if m == "Brick":
        row = np.floor(b / 0.6); off = (row % 2) * 0.75
        col = np.floor((a + off) / 1.5)
        fb = b / 0.6 - row; fa = (a + off) / 1.5 - col
        mort = (1 - smooth(0.06, 0.13, fb)) + (1 - smooth(0.025, 0.06, fa))
        mort = np.clip(mort, 0, 1)
        tone = (0.8 + 0.35 * hash2(col, row + ph)) * (0.88 + 0.24 * noise(a * 30, b * 30))
        mortar = np.array([0.42, 0.4, 0.37], F)
        return alb * tone[:, None] * (1 - mort[:, None]) + mortar * mort[:, None]
    if m in ("Concrete", "Granite"):
        return alb * ((0.82 + 0.36 * noise(a * 10, b * 10)) * (0.93 + 0.14 * noise(a * 90, b * 90)))[:, None]
    if m == "Asphalt":
        return alb * ((0.9 + 0.2 * noise(a * 4, b * 4)) * (0.8 + 0.4 * noise(a * 220, b * 220, NZ2)))[:, None]
    if m == "Slate":
        return alb * (0.75 + 0.5 * noise(a * 8, b * 8) * noise(a * 2, b * 2, NZ2) * 1.6)[:, None]
    if m == "Marble":
        v = np.abs(np.sin((a + b) * 1.5 + noise(a * 12, b * 12) * 10))
        return alb * (0.8 + 0.2 * v)[:, None]
    if m == "Cobblestone":
        row = np.floor(b / 1.1); off = (row % 2) * 0.6
        col = np.floor((a + off) / 1.2)
        fb = b / 1.1 - row; fa = (a + off) / 1.2 - col
        d = np.minimum(np.minimum(fb, 1 - fb), np.minimum(fa, 1 - fa) * 0.92)
        gap = smooth(0.02, 0.12, d + 0.05 * noise(a * 40, b * 40))
        tone = 0.75 + 0.45 * hash2(col, row)
        return alb * (tone * (0.35 + 0.65 * gap) * (0.9 + 0.2 * noise(a * 50, b * 50)))[:, None]
    if m == "CeramicTiles":
        fa = a / 2 - np.floor(a / 2); fb = b / 2 - np.floor(b / 2)
        g = smooth(0.0, 0.03, fa) * smooth(0.0, 0.03, 1 - fa) * smooth(0.0, 0.03, fb) * smooth(0.0, 0.03, 1 - fb)
        return alb * (0.6 + 0.4 * g)[:, None] * (0.96 + 0.08 * noise(a * 20, b * 20))[:, None]
    if m in ("Grass", "LeafyGrass"):
        big = noise(a * 5, b * 5); mid = noise(a * 28, b * 28); fine = noise(a * 90, b * 90, NZ2)
        out = alb * ((0.72 + 0.56 * big) * (0.78 + 0.44 * mid) * (0.75 + 0.5 * fine))[:, None]
        dry = smooth(0.55, 0.8, noise(a * 2 + 100, b * 2))[:, None] * 0.35
        out = out * (1 - dry) + out * np.array([1.35, 1.1, 0.55], F) * dry
        tip = smooth(0.62, 0.8, fine)[:, None] * 0.35          # sunlit blade tips
        return out * (1 - tip) + out * np.array([1.25, 1.35, 0.7], F) * tip
    if m == "Pavers":
        e, _, row, col = _pavers(a, b)
        tone = 0.78 + 0.4 * hash2(col, row + ph)
        warm = hash2(row * 3.1, col)[:, None]
        tint = np.array([1.0, 1.0, 1.0], F) * (1 - warm * 0.5) + np.array([1.15, 0.9, 0.78], F) * warm * 0.5
        stone = alb * tint * (tone * (0.9 + 0.2 * noise(a * 40, b * 40)))[:, None]
        joint = (1 - smooth(0.01, 0.028, e))[:, None]
        return stone * (1 - joint) + np.array([0.2, 0.18, 0.14], F) * joint
    if m == "Cotton":
        return alb * ((0.93 + 0.14 * noise(a * 90, b * 90)) * (0.94 + 0.12 * noise(a * 3, b * 5, NZ2)))[:, None]
    if m == "Knit":
        return alb * (0.8 + 0.28 * np.abs(np.sin(a * 55)))[:, None]
    if m == "Hair":
        return alb * ((0.65 + 0.6 * noise(a * 60, b * 2.5)) * (0.9 + 0.2 * noise(a * 7, b * 7, NZ2)))[:, None]
    if m in ("Rubber", "Leather"):
        return alb * (0.95 + 0.08 * noise(a * 50, b * 50))[:, None]
    if m == "Gold":
        return alb * (0.92 + 0.16 * noise(a * 18, b * 18))[:, None]
    if m == "Sand":
        return alb * ((0.88 + 0.24 * noise(a * 8, b * 8)) * (0.9 + 0.2 * noise(a * 150, b * 150, NZ2)))[:, None]
    if m in ("Metal", "DiamondPlate"):
        return alb * (0.9 + 0.2 * noise(a * 2, b * 150))[:, None]
    if m == "Foil":
        return alb * (0.85 + 0.3 * noise(a * 25, b * 25))[:, None]
    return alb


def _pavers(a, b, L=0.72, Wd=0.36):
    """Running-bond paving bricks: distance to nearest joint (studs), unused, row, col."""
    row = np.floor(b / Wd); off = (row % 2) * (L / 2)
    col = np.floor((a + off) / L)
    fa = (a + off) / L - col; fb = b / Wd - row
    e = np.minimum(np.minimum(fa, 1 - fa) * L, np.minimum(fb, 1 - fb) * Wd)
    return e, None, row, col


def mat_height(m, a, b, ph):
    """Surface relief (studs) used as a bump map so bricks, pavers, grass, planks, fabric catch the light."""
    if m == "Brick":
        row = np.floor(b / 0.6); off = (row % 2) * 0.75
        fb = b / 0.6 - row; fa = (a + off) / 1.5 - np.floor((a + off) / 1.5)
        mort = np.clip((1 - smooth(0.05, 0.14, fb)) + (1 - smooth(0.02, 0.07, fa)), 0, 1)
        return -0.05 * mort + 0.006 * noise(a * 30, b * 30)
    if m == "Pavers":
        e, _, row, col = _pavers(a, b)
        return 0.035 * smooth(0.008, 0.05, e) + 0.004 * noise(a * 45, b * 45) + 0.006 * hash2(row, col)
    if m == "Cobblestone":
        row = np.floor(b / 1.1); off = (row % 2) * 0.6
        fb = b / 1.1 - row; fa = (a + off) / 1.2 - np.floor((a + off) / 1.2)
        d = np.minimum(np.minimum(fb, 1 - fb), np.minimum(fa, 1 - fa) * 0.92)
        return 0.09 * smooth(0.0, 0.2, d) + 0.01 * noise(a * 30, b * 30)
    if m == "WoodPlanks":
        fb = b - np.floor(b)
        return -0.025 * (1 - smooth(0.0, 0.05, fb) * smooth(0.0, 0.05, 1 - fb)) + 0.003 * noise(a * 3, b * 70)
    if m == "CeramicTiles":
        fa = a / 2 - np.floor(a / 2); fb = b / 2 - np.floor(b / 2)
        return -0.02 * (1 - smooth(0.0, 0.02, fa) * smooth(0.0, 0.02, 1 - fa) * smooth(0.0, 0.02, fb) * smooth(0.0, 0.02, 1 - fb))
    if m in ("Grass", "LeafyGrass"):
        return 0.02 * noise(a * 90, b * 90, NZ2) + 0.03 * noise(a * 18, b * 18)
    if m == "Asphalt":
        return 0.008 * noise(a * 90, b * 90, NZ2) + 0.01 * noise(a * 6, b * 6)
    if m in ("Concrete", "Granite", "Sand"):
        return 0.008 * noise(a * 25, b * 25) + 0.003 * noise(a * 90, b * 90, NZ2)
    if m == "Slate":
        fb = b / 0.55 - np.floor(b / 0.55)
        return 0.04 * fb + 0.006 * noise(a * 20, b * 20)
    if m == "Cotton":       # soft folds + fleece
        return 0.05 * noise(a * 2.2, b * 3.5, NZ2) + 0.002 * noise(a * 90, b * 90)
    if m == "Knit":
        return 0.012 * np.abs(np.sin(a * 55))
    if m == "Hair":
        return 0.02 * noise(a * 60, b * 2.5) + 0.02 * noise(a * 6, b * 6, NZ2)
    if m == "Fabric":
        return 0.004 * noise(a * 90, b * 90)
    if m == "Water":        # gợn sóng
        return 0.03 * noise(a * 1.5, b * 1.5) + 0.012 * noise(a * 6, b * 6, NZ2)
    return None

BUMP_K = {"Cotton": 0.6, "Hair": 0.7}      # per-material bump strength (default 1)
PATTERNED = {"Brick", "Pavers", "Cobblestone", "CeramicTiles", "WoodPlanks", "Grass", "LeafyGrass", "Asphalt", "Slate"}
FLAT_K = {"Brick": 0.82, "Pavers": 0.88, "Cobblestone": 0.75, "CeramicTiles": 0.95, "WoodPlanks": 0.9,
          "Grass": 0.78, "LeafyGrass": 0.78, "Asphalt": 0.9, "Slate": 0.85}
GROUND_COLORS = {"Grass": (106, 127, 63), "LeafyGrass": (96, 125, 58), "Pavers": (178, 150, 132), "Asphalt": (74, 76, 82),
                 "WoodPlanks": (150, 105, 70), "CeramicTiles": (222, 222, 216), "Concrete": (160, 160, 158),
                 "Sand": (215, 190, 140), "Cobblestone": (140, 135, 128), "Brick": (160, 90, 70)}


# ------------------------------------------------------------------ camera
class Camera:
    def __init__(self, pos, target, fov=58, w=W, h=H, roll=0.0):
        self.pos = np.asarray(pos, float); self.w, self.h = w, h; self.fov = fov
        tg = np.asarray(target, float)
        f = norm(tg - self.pos); r = norm(np.cross(f, [0, 1, 0])); u = np.cross(r, f)
        if roll:
            c, s = math.cos(rad(roll)), math.sin(rad(roll)); r, u = r * c + u * s, u * c - r * s
        self.R = np.stack([r, u, f])                      # world -> cam rows
        self.fy = (h / 2) / math.tan(rad(fov) / 2); self.fx = self.fy
        self.focus = float(np.dot(tg - self.pos, f))      # camera depth of the target (for DOF)
    def to_cam(self, P): return (np.asarray(P, float) - self.pos) @ self.R.T
    def project(self, P):
        C = self.to_cam(P); z = np.maximum(C[..., 2], 1e-3)
        return np.stack([self.w / 2 + self.fx * C[..., 0] / z, self.h / 2 - self.fy * C[..., 1] / z], -1), C[..., 2]
    _dc = {}
    def dirs(self):
        """World ray directions with camera-space z = 1, so ray t = view depth."""
        key = (self.w, self.h, round(self.fx, 3))
        if key not in Camera._dc:
            yy, xx = np.mgrid[0:self.h, 0:self.w].astype(F)
            Camera._dc = {key: np.stack([(xx + 0.5 - self.w / 2) / self.fx, -(yy + 0.5 - self.h / 2) / self.fy, np.ones_like(xx)], -1)}
        return Camera._dc[key] @ self.R.astype(F)
    def scaled(self, k):
        import copy
        c = copy.copy(self); c.w, c.h = int(round(self.w * k)), int(round(self.h * k)); c.fx = c.fy = self.fy * c.h / self.h
        return c


# ------------------------------------------------------------------ parts
class Part:
    """shape: block | wedge (slope faces +z, tall side at -z) | ball | cylinder (axis = local y)
              | head (rounded cylinder, Roblox head mesh).
    mat: Roblox material name. bevel: rounded-edge shading in studs (blocks).
    split=(y_local, color): pixels below local y get the second color (sleeves, shoes).
    decal: RGBA uint8 image on the front (+z) face. light=(color, range, brightness): PointLight.
    emissive: glow strength (Neon defaults to 1.6)."""
    def __init__(self, center, size, color, R=None, shape="block", mat="SmoothPlastic", bevel=0.0,
                 split=None, decal=None, light=None, emissive=None, shadow=True, reflect=None, rad=0.15):
        self.c = np.asarray(center, float); self.s = np.asarray(size, float)
        self.R = np.eye(3) if R is None else np.asarray(R, float)
        self.col = lin(color); self.shape = shape; self.mat = mat; self.bevel = bevel
        self.rad = float(min(rad, 0.499 * self.s.min()))          # corner radius for shape="rbox"
        self.split = None if split is None else (float(split[0]), lin(split[1]))
        self.decal = decal; self.light = light; self.shadow = shadow
        self.em = ({"Neon": 1.6, "Gold": 0.22}.get(mat, 0.0)) if emissive is None else emissive
        self.reflect = reflect
    def corners(self):
        C = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)])
        return (C * self.s) @ self.R.T + self.c

Box = Part


def _slab(O, D, h, want_axis=False):
    tn = []; tf = []
    for k in range(3):
        o = O[..., k]; d = D[..., k]
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = 1.0 / np.where(np.abs(d) < 1e-9, F(1e-9), d)
        a = (-h[k] - o) * inv; b = (h[k] - o) * inv
        tn.append(np.minimum(a, b)); tf.append(np.maximum(a, b))
    tnear = np.maximum(np.maximum(tn[0], tn[1]), tn[2]); tfar = np.minimum(np.minimum(tf[0], tf[1]), tf[2])
    ax = None
    if want_axis:
        ax = np.where(tn[0] >= tnear, 0, np.where(tn[1] >= tnear, 1, 2))
    return ax, tnear, tfar


def _sdf_trace(O, D, h, sdf, iters=18):
    """Sphere-trace an SDF inside the part's box. Returns t (inf = miss) and local normal."""
    _, tnear, tfar = _slab(O, D, h)
    ok = (tfar >= tnear) & (tfar > 1e-3)
    t = np.where(ok, np.maximum(tnear, 1e-3), INF).astype(F)
    shape = t.shape
    idx = np.nonzero(ok)
    Ok = np.broadcast_to(O, shape + (3,))[idx]; Dk = np.broadcast_to(D, shape + (3,))[idx]
    tk = t[idx]; tfk = tfar[idx]; dl = np.linalg.norm(Dk, axis=-1)
    d = np.ones_like(tk)
    for _ in range(iters):
        P = Ok + tk[:, None] * Dk; d = sdf(P)
        tk = tk + np.maximum(d, 0) / dl
    hitk = (d < 3e-3) & (tk <= tfk + 1e-3)
    tout = np.full(shape, INF, F); tout[idx] = np.where(hitk, tk, INF)
    P = Ok + tk[:, None] * Dk; e = 2e-3
    n = np.stack([sdf(P + [e, 0, 0]) - sdf(P - [e, 0, 0]), sdf(P + [0, e, 0]) - sdf(P - [0, e, 0]),
                  sdf(P + [0, 0, e]) - sdf(P - [0, 0, e])], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    nl = np.zeros(shape + (3,), F); nl[idx] = n
    return tout, nl


def intersect(p, O, D, need_n=True):
    """O, D in part-local space (broadcastable (...,3)). Returns t (inf = miss), local normal."""
    h = (p.s / 2).astype(F); shp = p.shape
    if shp == "rbox" and need_n:
        r = p.rad; hi = (h - r).astype(F)
        def sdf(P):
            q = np.abs(P) - hi
            return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
        ax, tnear, tfar = _slab(O, D, h, True)
        hit = (tfar >= tnear) & (tnear > 1e-3)
        P0 = O + tnear[..., None] * D
        flat = hit & ((np.abs(P0) <= hi + 1e-4).sum(-1) >= 2)      # entry point on the flat part of a face
        t = np.where(flat, tnear, INF).astype(F)
        nl = np.zeros(t.shape + (3,), F)
        for k_ in range(3):
            nl[..., k_] = np.where(flat & (ax == k_), -np.sign(D[..., k_]), 0)
        rest = hit & ~flat                                           # edges/corners: sphere-trace
        if rest.any():
            idx = np.nonzero(rest)
            Ob = np.broadcast_to(O, t.shape + (3,))[idx]; Db = np.broadcast_to(D, t.shape + (3,))[idx]
            tr, nr = _sdf_trace(Ob, Db, h, sdf, iters=16)
            t[idx] = tr; nl[idx] = nr
        return t, nl
    if shp == "spike":
        r1 = float(h[0]); r2 = max(p.rad, 0.01); hh = float(2 * h[1] - r1 - r2); zs = float(h[0] / h[2])
        bb = (r1 - r2) / hh; aa = math.sqrt(max(1 - bb * bb, 1e-6))
        def sdf(P):
            x = P[:, 0]; y = P[:, 1] + h[1] - r1; z = P[:, 2] * zs
            qx = np.sqrt(x * x + z * z); kq = -bb * qx + aa * y
            d0 = np.sqrt(qx * qx + y * y) - r1
            d1 = np.sqrt(qx * qx + (y - hh) ** 2) - r2
            d2 = qx * aa + y * bb - r1
            return np.where(kq < 0, d0, np.where(kq > aa * hh, d1, d2)) / max(zs, 1.0)
        if not need_n:
            t, _ = _sdf_trace(O, D, h, sdf, iters=14); return t, None
        return _sdf_trace(O, D, h, sdf, iters=20)
    if shp in ("block", "wedge", "rbox"):
        ax, tnear, tfar = _slab(O, D, h, need_n)
        if shp == "wedge":
            pn = np.array([0, h[2], h[1]], F)
            nd = D @ pn; no = O @ pn
            with np.errstate(divide="ignore", invalid="ignore"):
                tp = -no / np.where(np.abs(nd) < 1e-9, F(1e-9), nd)
            ent = nd < 0
            use = ent & (tp > tnear)
            tnear = np.where(use, tp, tnear); tfar = np.where(~ent & (tp < tfar), tp, tfar)
            tfar = np.where((np.abs(nd) < 1e-9) & (no > 0), -1, tfar)
        hit = (tfar >= tnear) & (tnear > 1e-3)
        t = np.where(hit, tnear, INF).astype(F)
        if not need_n: return t, None
        nl = np.zeros(t.shape + (3,), F)
        for k_ in range(3):
            nl[..., k_] = np.where(ax == k_, -np.sign(D[..., k_]), 0)
        if shp == "wedge":
            nl[use] = norm(pn).astype(F)
        return t, nl
    if shp == "ball":
        r = float(h.min())
        a = (D * D).sum(-1); b = 2 * (O * D).sum(-1); c = (O * O).sum(-1) - r * r
        disc = b * b - 4 * a * c
        t = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
        t = np.where((disc >= 0) & (t > 1e-3), t, INF).astype(F)
        if not need_n: return t, None
        return t, ((O + t[..., None] * D) / r).astype(F)
    if shp == "cylinder" or (shp == "head" and not need_n):
        r = float(min(h[0], h[2])); hy = float(h[1])
        Ox, Oy, Oz = O[..., 0], O[..., 1], O[..., 2]; Dx, Dy, Dz = D[..., 0], D[..., 1], D[..., 2]
        a = Dx * Dx + Dz * Dz + 1e-12; b = 2 * (Ox * Dx + Oz * Dz); c = Ox * Ox + Oz * Oz - r * r
        disc = b * b - 4 * a * c
        ts = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
        ys = Oy + ts * Dy
        ts = np.where((disc >= 0) & (np.abs(ys) <= hy) & (ts > 1e-3), ts, INF)
        sgn = np.where(Dy < 0, 1.0, -1.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            tc = (sgn * hy - Oy) / np.where(np.abs(Dy) < 1e-9, 1e-9, Dy)
        xc = Ox + tc * Dx; zc = Oz + tc * Dz
        tc = np.where((xc * xc + zc * zc <= r * r) & (tc > 1e-3), tc, INF)
        t = np.minimum(ts, tc).astype(F)
        if not need_n: return t, None
        P = O + t[..., None] * D
        side = np.stack([P[..., 0] / r, np.zeros_like(t), P[..., 2] / r], -1)
        cap = np.zeros_like(side); cap[..., 1] = sgn
        return t, np.where((ts <= tc)[..., None], side, cap).astype(F)
    if shp == "head":   # rounded cylinder via sphere tracing, bounded by its box
        r = float(min(h[0], h[2])); hy = float(h[1]); rb = 0.42 * min(r, hy); ra = r - rb; hh = hy - rb
        _, tnear, tfar = _slab(O, D, h)
        ok = (tfar >= tnear) & (tfar > 1e-3)
        t = np.where(ok, np.maximum(tnear, 1e-3), INF).astype(F)
        idx = np.nonzero(ok)
        Ok = np.broadcast_to(O, t.shape + (3,))[idx]; Dk = np.broadcast_to(D, t.shape + (3,))[idx]
        tk = t[idx]; tfk = tfar[idx]; dl = np.linalg.norm(Dk, axis=-1)
        def sdf(P):
            dx = np.sqrt(P[:, 0] ** 2 + P[:, 2] ** 2) - ra; dy = np.abs(P[:, 1]) - hh
            return np.minimum(np.maximum(dx, dy), 0) + np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) - rb
        d = np.ones_like(tk)
        for _ in range(26):
            P = Ok + tk[:, None] * Dk; d = sdf(P)
            tk = tk + np.maximum(d, 0) / dl
        hitk = (d < 2e-3) & (tk <= tfk + 1e-3)
        tout = np.full(t.shape, INF, F); tout[idx] = np.where(hitk, tk, INF)
        if not need_n: return tout, None
        P = Ok + tk[:, None] * Dk; e = 2e-3
        n = np.stack([sdf(P + [e, 0, 0]) - sdf(P - [e, 0, 0]), sdf(P + [0, e, 0]) - sdf(P - [0, e, 0]),
                      sdf(P + [0, 0, e]) - sdf(P - [0, 0, e])], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        nl = np.zeros(t.shape + (3,), F); nl[idx] = n
        return tout, nl
    raise ValueError(shp)


# ------------------------------------------------------------------ lighting
class Lighting:
    """preset: day | sunset | night | indoor | overcast. Every field can be overridden by keyword.
    points: list of (pos, color, range, brightness) extra PointLights (Parts with light= are added automatically)."""
    PRESETS = {
        "day": dict(sun_dir=(0.45, 0.78, 0.5), sun_col=(255, 244, 226), sun_k=3.1, sky_amb=(150, 180, 225), sky_k=0.55,
                    gnd_amb=(120, 110, 90), gnd_k=0.3, zen=(52, 118, 208), hor=(182, 210, 238), sky_k2=1.25, clouds=0.55,
                    haze=0.003, haze_start=40, exposure=1.0, stars=0.0, sat=1.1),
        "sunset": dict(sun_dir=(0.7, 0.2, 0.45), sun_col=(255, 170, 110), sun_k=2.6, sky_amb=(150, 140, 190), sky_k=0.45,
                       gnd_amb=(120, 90, 70), gnd_k=0.3, zen=(62, 84, 150), hor=(255, 168, 112), sky_k2=1.3, clouds=0.5,
                       haze=0.006, haze_start=30, exposure=1.05, stars=0.0, sat=1.1),
        "night": dict(sun_dir=(-0.35, 0.65, 0.45), sun_col=(140, 165, 255), sun_k=0.55, sky_amb=(70, 90, 150), sky_k=0.22,
                      gnd_amb=(40, 40, 50), gnd_k=0.12, zen=(6, 10, 28), hor=(28, 40, 78), sky_k2=1.0, clouds=0.2,
                      haze=0.006, haze_start=30, exposure=1.35, stars=1.0, sat=1.05),
        "indoor": dict(sun_dir=(0.45, 0.78, 0.5), sun_col=(255, 240, 220), sun_k=2.2, sky_amb=(210, 205, 195), sky_k=0.5,
                       gnd_amb=(150, 120, 95), gnd_k=0.35, zen=(52, 118, 208), hor=(182, 210, 238), sky_k2=1.2, clouds=0.4,
                       haze=0.0, haze_start=60, exposure=1.05, stars=0.0, sat=1.05),
        "overcast": dict(sun_dir=(0.3, 0.85, 0.4), sun_col=(235, 235, 240), sun_k=1.0, sky_amb=(190, 195, 205), sky_k=1.0,
                         gnd_amb=(110, 110, 105), gnd_k=0.35, zen=(140, 150, 165), hor=(200, 205, 212), sky_k2=1.1, clouds=0.9,
                         haze=0.008, haze_start=20, exposure=1.0, stars=0.0, sat=0.95),
    }
    def __init__(self, preset="day", points=None, **kw):
        cfg = dict(self.PRESETS[preset]); cfg.update(kw); self.preset = preset
        self.L = norm(cfg["sun_dir"]).astype(F)
        self.sun = lin(cfg["sun_col"]) * cfg["sun_k"]
        self.sky_amb = lin(cfg["sky_amb"]) * cfg["sky_k"]; self.gnd_amb = lin(cfg["gnd_amb"]) * cfg["gnd_k"]
        self.zen = lin(cfg["zen"]) * cfg["sky_k2"]; self.hor = lin(cfg["hor"]) * cfg["sky_k2"]
        self.clouds = cfg["clouds"]; self.haze = cfg["haze"]; self.haze_start = cfg["haze_start"]
        self.exposure = cfg["exposure"]; self.stars = cfg["stars"]; self.sat = cfg["sat"]
        self.points = list(points or [])

    def sky(self, d, clouds=True, sun=True):
        """d: (n,3) unit directions -> linear radiance."""
        y = d[:, 1]
        t = np.clip(y, 0, 1) ** 0.5
        col = self.hor * (1 - t)[:, None] + self.zen * t[:, None]
        col = np.where((y < 0)[:, None], self.hor * 0.8, col)
        mu = d @ self.L
        night = self.preset == "night"
        glow = np.exp((mu - 1) * 6) * 0.25 + np.exp((mu - 1) * 90) * 0.5
        col = col + (self.sun / max(self.sun.max(), 1e-3))[None, :] * glow[:, None] * (0.12 if night else 1.0)
        if clouds and self.clouds > 0:
            k = y > 0.01
            if k.any():
                dk = d[k]; s = 1.0 / (dk[:, 1] + 0.1)
                cu = dk[:, 0] * s * 90 + 300; cv = dk[:, 2] * s * 90
                n = 0.6 * noise(cu, cv) + 0.4 * noise(cu * 2.7, cv * 2.7, NZ2)
                cov = smooth(0.62 - 0.14 * self.clouds, 0.72, n) * smooth(0.01, 0.12, dk[:, 1])
                shade = 0.72 + 0.45 * noise(cu * 1.3 + 40, cv * 1.3)
                cc = (self.hor * 0.5 + self.sun * 0.35) * shade[:, None] * (1 + 0.5 * np.clip(mu[k], 0, 1))[:, None]
                if night: cc = self.hor * 0.6 * shade[:, None]
                col[k] = col[k] * (1 - cov[:, None] * 0.95) + cc * cov[:, None] * 0.95
        if sun:
            disk = smooth(0.99965, 0.99985, mu)
            col = col + (self.sun * (6.0 if night else 22.0))[None, :] * disk[:, None]
        if self.stars > 0:
            k = y > 0.05
            q = np.floor(d[k] * 700)
            hsh = hash2(q[:, 0] + q[:, 2] * 0.37, q[:, 1])
            st = (hsh > 0.9975).astype(F) * hash2(q[:, 1], q[:, 0]) * 1.5 * self.stars
            col[k] += st[:, None]
        return col


# ------------------------------------------------------------------ shadow map (orthographic from the sun)
def _shadow_map(parts, lt, pts, res=1536):
    L = lt.L.astype(float); ld = -L
    lx = norm(np.cross(ld, [0, 0, 1] if abs(ld[1]) > 0.99 else [0, 1, 0])); ly = np.cross(lx, ld)
    u = pts @ lx; v = pts @ ly
    if len(u) == 0: return None
    u0, u1 = u.min() - 2, u.max() + 2; v0, v1 = v.min() - 2, v.max() + 2
    ext = max(u1 - u0, v1 - v0); tex = ext / res
    nu = int(math.ceil((u1 - u0) / tex)) + 1; nv = int(math.ceil((v1 - v0) / tex)) + 1
    allc = np.concatenate([p.corners() for p in parts if p.shadow] + [pts[:1]])
    d0 = (allc @ ld).min() - 5
    base = u0 * lx + v0 * ly + d0 * ld
    SM = np.full((nv, nu), INF, F)
    Dw = ld.astype(F)
    for p in parts:
        if not p.shadow: continue
        C = p.corners(); cu = (C @ lx - u0) / tex; cv = (C @ ly - v0) / tex
        i0 = max(int(cu.min()) - 1, 0); i1 = min(int(cu.max()) + 2, nu)
        j0 = max(int(cv.min()) - 1, 0); j1 = min(int(cv.max()) + 2, nv)
        if i0 >= i1 or j0 >= j1: continue
        jj, ii = np.mgrid[j0:j1, i0:i1].astype(F)
        Ow = base[None, None] + ii[..., None] * tex * lx + jj[..., None] * tex * ly
        Ol = ((Ow - p.c) @ p.R).astype(F); Dl = (Dw @ p.R).astype(F)
        t, _ = intersect(p, Ol, Dl, need_n=False)
        SM[j0:j1, i0:i1] = np.minimum(SM[j0:j1, i0:i1], t)
    return dict(SM=SM, lx=lx, ly=ly, ld=ld, u0=u0, v0=v0, d0=d0, tex=tex, soft=max(1.0, 0.06 / tex))


def _shadow_lookup(sm, P, N):
    """Bilinear PCF (smooth edges) with 4 rotated taps."""
    if sm is None: return np.ones(len(P), F)
    tex = sm["tex"]
    Pq = P + N * (tex * 2.0 + 0.015)
    su = (Pq @ sm["lx"] - sm["u0"]) / tex - 0.5; sv = (Pq @ sm["ly"] - sm["v0"]) / tex - 0.5
    sd = (Pq @ sm["ld"] - sm["d0"]).astype(F) - (tex * 1.0 + 0.02)
    SM = sm["SM"]; nv, nu = SM.shape
    lit = np.zeros(len(P), F)
    taps = ((0.6, 0.2), (-0.2, 0.6), (-0.6, -0.2), (0.2, -0.6))
    for ox, oy in taps:
        u = su + ox * sm["soft"]; v = sv + oy * sm["soft"]
        u0 = np.floor(u); v0 = np.floor(v); fu = (u - u0).astype(F); fv = (v - v0).astype(F)
        i0 = np.clip(u0.astype(np.int64), 0, nu - 2); j0 = np.clip(v0.astype(np.int64), 0, nv - 2)
        c00 = SM[j0, i0] >= sd; c10 = SM[j0, i0 + 1] >= sd; c01 = SM[j0 + 1, i0] >= sd; c11 = SM[j0 + 1, i0 + 1] >= sd
        lit += (c00 * (1 - fu) + c10 * fu) * (1 - fv) + (c01 * (1 - fu) + c11 * fu) * fv
    lit /= len(taps)
    out = (su < 0) | (su >= nu - 1) | (sv < 0) | (sv >= nv - 1)
    lit[out] = 1.0
    return lit


# ------------------------------------------------------------------ main render
def _aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def render(cam, lt, parts, ground="Grass", ground_color=None, ground_y=0.0, dof=0.0, bloom=0.3,
           sunrays=0.35, ao=0.75, vignette=0.22, grain=0.008, seed=0, shadow_res=1536, hdr=False, scale=1.0, bump=1.0):
    """Returns uint8 RGB (cam.h, cam.w, 3). ground=None for no ground plane.
    dof: 0 = off, 0.4..1 = Roblox DepthOfField (focus = camera target).
    scale: internal resolution (video: 0.667 -> ~2.3x faster, upscaled with Lanczos + sharpen)."""
    if scale != 1.0 and not hdr:
        small = render(cam.scaled(scale), lt, parts, ground, ground_color, ground_y, dof, bloom, sunrays, ao,
                       vignette, 0, seed, shadow_res, False, 1.0, bump=bump)
        up = cv2.resize(small, (cam.w, cam.h), interpolation=cv2.INTER_LANCZOS4).astype(F)
        up = up + (up - cv2.GaussianBlur(up, (0, 0), 1.2)) * 0.45
        if grain: up += np.random.default_rng(seed).standard_normal((cam.h, cam.w)).astype(F)[..., None] * grain * 255
        return np.clip(up, 0, 255).astype(np.uint8)
    if ground_color is None: ground_color = GROUND_COLORS.get(ground, (106, 127, 63))
    w, h = cam.w, cam.h
    O = cam.pos.astype(F); D = cam.dirs()
    Z = np.full((h, w), INF, F); ID = np.full((h, w), -1, np.int32)
    N = np.zeros((h, w, 3), F); PL = np.zeros((h, w, 3), F); NL = np.zeros((h, w, 3), F)
    # ground plane
    if ground is not None and O[1] > ground_y:
        dy = D[..., 1]; m = dy < -1e-5
        tg = np.where(m, (ground_y - O[1]) / np.where(m, dy, -1), INF).astype(F)
        Z = tg; ID[m] = -2; N[m] = (0, 1, 0)
    # parts -> z-buffer
    slices = []
    for i, p in enumerate(parts):
        C = cam.to_cam(p.corners())
        if (C[:, 2] < 0.05).all(): continue
        if (C[:, 2] < 0.05).any():
            x0, y0, x1, y1 = 0, 0, w, h
        else:
            S, _ = cam.project(p.corners())
            x0 = max(int(S[:, 0].min()) - 2, 0); x1 = min(int(S[:, 0].max()) + 3, w)
            y0 = max(int(S[:, 1].min()) - 2, 0); y1 = min(int(S[:, 1].max()) + 3, h)
        if x0 >= x1 or y0 >= y1: continue
        Ds = D[y0:y1, x0:x1]
        Ol = ((O - p.c) @ p.R).astype(F); Dl = (Ds @ p.R.astype(F))
        t, nl = intersect(p, Ol, Dl)
        Zs = Z[y0:y1, x0:x1]; m = t < Zs
        if not m.any(): continue
        pl = Ol + t[..., None] * Dl
        if p.bevel > 0 and p.shape == "block":
            hs = (p.s / 2).astype(F); e = hs - np.abs(pl)
            wgt = np.clip(1 - e / p.bevel, 0, 1) ** 2 * (1 - np.abs(nl))
            nb = nl + np.sign(pl) * wgt * 0.9
            nb /= np.linalg.norm(nb, axis=-1, keepdims=True) + 1e-9
        else:
            nb = nl
        Zs[m] = t[m]; ID[y0:y1, x0:x1][m] = i
        N[y0:y1, x0:x1][m] = (nb @ p.R.T.astype(F))[m]
        PL[y0:y1, x0:x1][m] = pl[m]; NL[y0:y1, x0:x1][m] = nl[m]
        slices.append((i, y0, y1, x0, x1))
    geo = ID != -1
    P = O + Z[..., None] * D
    # -------- albedo
    nP = len(parts)
    cols = np.array([p.col for p in parts] + [lin(ground_color)], F).reshape(-1, 3)
    IDc = np.where(ID == -2, nP, ID); IDc = np.where(IDc < 0, nP, IDc)
    ALB = cols[IDc]
    for i, y0, y1, x0, x1 in slices:
        p = parts[i]
        if p.split is None: continue
        sl = (slice(y0, y1), slice(x0, x1))
        m = (ID[sl] == i) & (PL[sl][..., 1] < p.split[0])
        ALB[sl][m] = p.split[1]
    # materials
    matid = np.array([MAT_ID.get(p.mat, 0) for p in parts] + [MAT_ID.get(ground or "Grass", 0)], np.int32)
    offs = np.array([p.c for p in parts] + [(0, 0, 0)], F)
    RS = np.array([p.R for p in parts] + [np.eye(3)], F).reshape(-1, 3, 3)
    MID = np.where(geo, matid[IDc], -1)
    for mname, k in MAT_ID.items():
        sel = np.nonzero(MID == k)
        if len(sel[0]) == 0: continue
        if mname in ("SmoothPlastic", "Glass", "Neon", "Ice"): continue
        ids = IDc[sel]; gnd = ids == nP
        pl = PL[sel] + offs[ids]; nl = np.abs(NL[sel])
        ax = nl.argmax(-1)
        a = np.where(ax == 0, pl[:, 2], pl[:, 0]); b = np.where(ax == 1, pl[:, 2], pl[:, 1])
        Pw = P[sel]
        a = np.where(gnd, Pw[:, 0], a); b = np.where(gnd, Pw[:, 2], b)
        phv = (ids * 7.13 % 50).astype(F); a = a.astype(F); b = b.astype(F)
        alb0 = ALB[sel]
        det = mat_albedo(mname, alb0, a, b, phv)
        fp = Z[sel] / F(cam.fy)                       # pixel footprint (studs): fade fine pattern far away (no moire)
        fade = smooth(0.018, 0.07, fp)[:, None] if mname in PATTERNED else 0.0
        ALB[sel] = det * (1 - fade) + alb0 * F(FLAT_K.get(mname, 0.9)) * fade
        bump_s = bump * (1 - smooth(0.018, 0.07, fp)) if mname in PATTERNED else bump
        if bump > 0:
            hf = mat_height(mname, a, b, phv)
            if hf is not None:      # bump map: tilt the normal along the surface relief
                e = F(0.01)
                ga = (mat_height(mname, a + e, b, phv) - hf) / e; gb = (mat_height(mname, a, b + e, phv) - hf) / e
                ia = np.where(gnd, 0, np.where(ax == 0, 2, 0)); ib = np.where(gnd, 2, np.where(ax == 1, 2, 1))
                Rsel = RS[ids]; ar_ = np.arange(len(ids))
                Ta = Rsel[ar_, :, ia]; Tb = Rsel[ar_, :, ib]
                kb = (BUMP_K.get(mname, 1.0) * np.asarray(bump_s, F)).astype(F)
                kb = kb[:, None] if np.ndim(kb) else kb
                Nn = N[sel] - kb * (ga[:, None] * Ta + gb[:, None] * Tb)
                N[sel] = Nn / (np.linalg.norm(Nn, axis=-1, keepdims=True) + 1e-9)
    # decals (front +z face, planar)
    for i, y0, y1, x0, x1 in slices:
        p = parts[i]
        if p.decal is None: continue
        sl = (slice(y0, y1), slice(x0, x1))
        m = (ID[sl] == i) & (PL[sl][..., 2] > 0) & (NL[sl][..., 2] > -0.2)
        if not m.any(): continue
        pl = PL[sl][m]; th, tw = p.decal.shape[:2]
        u = (pl[:, 0] / p.s[0] + 0.5) * (tw - 1); v = (0.5 - pl[:, 1] / p.s[1]) * (th - 1)
        u0 = np.clip(np.floor(u).astype(int), 0, tw - 2); v0 = np.clip(np.floor(v).astype(int), 0, th - 2)
        fu = np.clip(u - u0, 0, 1)[:, None]; fv = np.clip(v - v0, 0, 1)[:, None]
        T = p.decal.astype(F) / 255
        s = (T[v0, u0] * (1 - fu) + T[v0, u0 + 1] * fu) * (1 - fv) + (T[v0 + 1, u0] * (1 - fu) + T[v0 + 1, u0 + 1] * fu) * fv
        a = s[:, 3:4]
        ALB[sl][m] = ALB[sl][m] * (1 - a) + (s[:, :3] ** 2.2) * a
    # -------- shading (geometry pixels, flattened)
    img = np.zeros((h, w, 3), F)
    gi = np.nonzero(geo)
    Pg = P[gi]; Ng = N[gi]; Ag = ALB[gi]; ids = IDc[gi]
    Vg = -D[gi]; Vg /= np.linalg.norm(Vg, axis=-1, keepdims=True)
    Lv = lt.L
    ndl = np.clip(Ng @ Lv, 0, 1)
    # shadows
    sh = np.ones(len(Pg), F)
    zg = Z[gi]; zsplit = max(14.0, cam.focus * 1.6)
    for zlo, zhi, res in ((0, zsplit, shadow_res), (zsplit, 200, shadow_res // 2)):   # two shadow cascades (far one coarser)
        k = np.nonzero((ndl > 0) & (zg >= zlo) & (zg < zhi))[0]
        if not len(k) or not parts: continue
        pts = Pg[k][::max(1, len(k) // 40000)].astype(float)
        sm = _shadow_map(parts, lt, pts, res)
        sh[k] = _shadow_lookup(sm, Pg[k].astype(float), Ng[k].astype(float))
    # ambient occlusion (depth unsharp mask, two scales)
    AO = np.ones((h, w), F)
    if ao > 0:
        zc = np.where(geo, np.minimum(Z, 400), 400).astype(F)
        zs = cv2.resize(zc, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        occ = np.zeros_like(zs)
        for sig, kk in ((5, 0.6), (16, 0.5)):
            zb = cv2.GaussianBlur(zs, (0, 0), sig)
            d = zs - zb; lim = 0.35 + 0.025 * zs
            occ += kk * np.clip(d / lim, 0, 1) * (1 - smooth(1.2 * lim, 2.2 * lim, d))
        occ = cv2.GaussianBlur(occ, (0, 0), 2)
        AO = 1 - ao * np.clip(cv2.resize(occ, (w, h)), 0, 1) * 0.75
    aog = AO[gi]
    hemi = 0.5 + 0.5 * Ng[:, 1]
    amb = lt.sky_amb * hemi[:, None] + lt.gnd_amb * (1 - hemi[:, None])
    rough = np.array([MAT.get(p.mat, MAT["SmoothPlastic"])[0] for p in parts] + [MAT.get(ground or "Grass", (0.9,))[0]], F)[ids]
    f0s = np.array([MAT.get(p.mat, MAT["SmoothPlastic"])[1] for p in parts] + [0.02], F)[ids]
    metal = np.array([MAT.get(p.mat, MAT["SmoothPlastic"])[2] for p in parts] + [0], F)[ids]
    em = np.array([p.em for p in parts] + [0], F)[ids]
    diffc = Ag * (1 - metal[:, None])
    F0 = f0s[:, None] * (1 - metal[:, None]) + Ag * metal[:, None]
    col = diffc * (lt.sun * (ndl * sh)[:, None] + amb * aog[:, None])
    # GGX specular from the sun
    Hh = Lv + Vg; Hh /= np.linalg.norm(Hh, axis=-1, keepdims=True) + 1e-9
    ndh = np.clip((Ng * Hh).sum(-1), 0, 1); ndv = np.clip((Ng * Vg).sum(-1), 1e-3, 1); vdh = np.clip((Vg * Hh).sum(-1), 0, 1)
    a2 = (rough ** 2) ** 2
    Dg = a2 / (math.pi * ((ndh ** 2) * (a2 - 1) + 1) ** 2 + 1e-6)
    kk = (rough + 1) ** 2 / 8
    G = (ndv / (ndv * (1 - kk) + kk)) * (ndl / (ndl * (1 - kk) + kk))
    Fr = F0 + (1 - F0) * ((1 - vdh) ** 5)[:, None]
    spec = Fr * (Dg * G / (4 * ndv * np.maximum(ndl, 1e-3) + 1e-4))[:, None]
    col += spec * (lt.sun * (ndl * sh)[:, None])
    # environment reflection (sky), Fresnel weighted
    Rv = 2 * (Ng * Vg).sum(-1, keepdims=True) * Ng - Vg
    Rv /= np.linalg.norm(Rv, axis=-1, keepdims=True) + 1e-9
    env = lt.sky(Rv, clouds=False, sun=False)
    mt = (metal * 0.85)[:, None]          # metals reflect a desaturated world, so gold stays gold
    env = env * (1 - mt) + (env @ np.array([0.2126, 0.7152, 0.0722], F))[:, None] * mt * 1.25
    Fe = F0 + (1 - F0) * ((1 - ndv) ** 5)[:, None]
    glossy = (1 - rough) ** 2
    col += env * Fe * glossy[:, None] * aog[:, None] * 0.9
    # point lights
    pls = list(lt.points) + [(p.c, p.light[0], p.light[1], p.light[2]) for p in parts if p.light]
    for pos, pc, rng_, br in pls:
        Lp = np.asarray(pos, F) - Pg; dist = np.linalg.norm(Lp, axis=-1) + 1e-6
        kk2 = np.nonzero(dist < rng_)[0]
        if not len(kk2): continue
        att = (1 - dist[kk2] / rng_) ** 2
        nd2 = np.clip((Ng[kk2] * Lp[kk2]).sum(-1) / dist[kk2], 0, 1)
        col[kk2] += diffc[kk2] * lin(pc) * (br * att * nd2)[:, None] * 2.0
    col += Ag * em[:, None] * 1.5
    # atmosphere haze
    dist = Z[gi] * np.linalg.norm(D[gi], axis=-1)
    if lt.haze > 0:
        fh = 1 - np.exp(-np.maximum(dist - lt.haze_start, 0) * lt.haze)
        dh = -Vg.copy(); dh[:, 1] = np.maximum(dh[:, 1], 0.0) * 0.3
        dh /= np.linalg.norm(dh, axis=-1, keepdims=True)
        hz = lt.sky(dh, clouds=False, sun=False)
        col = col * (1 - fh[:, None]) + hz * fh[:, None]
    img[gi] = col
    # sky
    si = np.nonzero(~geo)
    if len(si[0]):
        ds = D[si]; ds = ds / np.linalg.norm(ds, axis=-1, keepdims=True)
        img[si] = lt.sky(ds)
    img *= lt.exposure
    if hdr: return img, Z, ID
    return post(img, Z, ID, cam, lt, dof=dof, bloom=bloom, sunrays=sunrays, vignette=vignette, grain=grain, seed=seed)


def post(img, Z, ID, cam, lt, dof=0.0, bloom=0.3, sunrays=0.35, vignette=0.22, grain=0.008, seed=0):
    h, w = img.shape[:2]
    # anti-aliasing on geometry edges (id / depth discontinuities)
    e = np.zeros((h, w), bool)
    e[:, 1:] |= ID[:, 1:] != ID[:, :-1]; e[1:, :] |= ID[1:, :] != ID[:-1, :]
    zl = np.log(np.minimum(Z, 1e4) + 1)
    e[:, 1:] |= np.abs(zl[:, 1:] - zl[:, :-1]) > 0.05; e[1:, :] |= np.abs(zl[1:, :] - zl[:-1, :]) > 0.05
    e = cv2.dilate(e.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
    soft = cv2.GaussianBlur(img, (0, 0), 0.75)
    img = np.where(e[..., None], soft, img)
    # depth of field
    if dof > 0:
        zf = max(cam.focus, 0.5)
        coc = np.clip(dof * np.abs(Z - zf) / np.maximum(Z, 1e-3) * 1.6, 0, 1)
        coc = cv2.GaussianBlur(coc.astype(F), (0, 0), 3)
        sm_ = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        b1 = cv2.resize(cv2.GaussianBlur(sm_, (0, 0), 1.6), (w, h)); b2 = cv2.resize(cv2.GaussianBlur(sm_, (0, 0), 5.0), (w, h))
        c1 = np.clip(coc * 2, 0, 1)[..., None]; c2 = np.clip(coc * 2 - 1, 0, 1)[..., None]
        img = (img * (1 - c1) + b1 * c1) * (1 - c2) + b2 * c2
    # bloom
    if bloom > 0:
        hi = np.clip(img - 1.0, 0, 8)
        q = cv2.resize(hi, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        bl = cv2.GaussianBlur(q, (0, 0), 4) * 0.6 + cv2.GaussianBlur(q, (0, 0), 14) * 0.4
        img = img + cv2.resize(bl, (w, h)) * bloom
    # sun rays (Roblox SunRaysEffect)
    if sunrays > 0 and lt.preset != "night":
        sp, sz = cam.project(cam.pos + lt.L.astype(float) * 1000)
        if sz > 0:
            q = 4; sx, sy = sp[0] / q, sp[1] / q
            dn = cam.dirs(); dn = dn / np.linalg.norm(dn, axis=-1, keepdims=True)
            near = smooth(0.9, 0.995, dn @ lt.L.astype(F))[..., None]
            src = np.where((ID == -1)[..., None], np.clip(img - 0.8, 0, 10) * near, 0).astype(F)
            src = cv2.resize(src, (w // q, h // q), interpolation=cv2.INTER_AREA)
            acc = np.zeros_like(src); cur = src.copy(); wsum = 0
            for i in range(14):
                sc = 1 - 0.035 * (i + 1)
                M = np.array([[sc, 0, sx * (1 - sc)], [0, sc, sy * (1 - sc)]], np.float32)
                M2 = cv2.invertAffineTransform(M)
                acc += cv2.warpAffine(src, M2, (w // q, h // q)) * (0.9 ** i); wsum += 0.9 ** i
            img = img + cv2.resize(acc / wsum, (w, h)) * sunrays * 2.0
    # tonemap + grade
    out = _aces(img * 0.95)
    lum = (out @ np.array([0.2126, 0.7152, 0.0722], F))[..., None]
    out = np.clip(lum + (out - lum) * lt.sat, 0, 1)
    out = out ** (1 / 2.2)
    if vignette:
        yy, xx = np.mgrid[0:h, 0:w].astype(F)
        r = np.sqrt(((xx - w / 2) / w) ** 2 + ((yy - h / 2) / h) ** 2)
        out *= (1 - vignette * np.clip(r - 0.3, 0, 1) ** 1.5 * 2)[..., None]
    if grain:
        out += np.random.default_rng(seed).standard_normal((h, w)).astype(F)[..., None] * grain
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


# ------------------------------------------------------------------ Roblox avatar (R6) + props
def face_tex(expr="smile", size=512):
    """Classic Roblox decal faces: smile, grin, wow, scared, closed, flat, sad, angry, cry."""
    img = np.zeros((size, size, 4), np.uint8); s = size; K = (20, 20, 22, 255); lw = int(s * .035)
    def eye(cx, cy, closed=False, wide=False):
        if closed:
            cv2.ellipse(img, (cx, cy), (int(s * .07), int(s * .04)), 0, 200, 340, K, lw, cv2.LINE_AA)
        else:
            rx = int(s * (.06 if wide else .045)); ry = int(rx * (1.25 if wide else 1.6))
            cv2.ellipse(img, (cx, cy), (rx, ry), 0, 0, 360, K, -1, cv2.LINE_AA)
            if wide: cv2.circle(img, (cx - rx // 3, cy - ry // 2), max(2, rx // 3), (255, 255, 255, 255), -1, cv2.LINE_AA)
    closed = expr in ("closed", "sleep"); wide = expr in ("wow", "scared")
    ey = int(s * .4)
    eye(int(s * .36), ey, closed, wide); eye(int(s * .64), ey, closed, wide)
    if expr == "angry":
        cv2.line(img, (int(s * .27), int(s * .29)), (int(s * .43), int(s * .34)), K, lw, cv2.LINE_AA)
        cv2.line(img, (int(s * .73), int(s * .29)), (int(s * .57), int(s * .34)), K, lw, cv2.LINE_AA)
    if expr in ("sad", "cry", "scared"):
        cv2.line(img, (int(s * .28), int(s * .31)), (int(s * .42), int(s * .27)), K, lw, cv2.LINE_AA)
        cv2.line(img, (int(s * .72), int(s * .31)), (int(s * .58), int(s * .27)), K, lw, cv2.LINE_AA)
    my = int(s * .64)
    if expr in ("smile", "closed"):
        cv2.ellipse(img, (s // 2, my - int(s * .06)), (int(s * .15), int(s * .1)), 0, 25, 155, K, lw, cv2.LINE_AA)
    elif expr == "grin":
        cv2.ellipse(img, (s // 2, my - int(s * .04)), (int(s * .16), int(s * .12)), 0, 0, 180, (45, 18, 22, 255), -1, cv2.LINE_AA)
        cv2.rectangle(img, (int(s * .37), my - int(s * .04)), (int(s * .63), my - int(s * .005)), (250, 250, 250, 255), -1)
    elif expr in ("wow", "scared"):
        cv2.ellipse(img, (s // 2, my), (int(s * .05), int(s * .07)), 0, 0, 360, (45, 18, 22, 255), -1, cv2.LINE_AA)
    elif expr in ("sad", "cry", "angry"):
        cv2.ellipse(img, (s // 2, my + int(s * .04)), (int(s * .13), int(s * .07)), 0, 200, 340, K, lw, cv2.LINE_AA)
        if expr == "cry":
            for cx in (int(s * .36), int(s * .64)):
                cv2.ellipse(img, (cx, int(s * .5)), (int(s * .025), int(s * .05)), 0, 0, 360, (90, 170, 245, 255), -1, cv2.LINE_AA)
    else:
        cv2.line(img, (int(s * .42), my), (int(s * .58), my), K, lw, cv2.LINE_AA)
    return img

_FACES = {}
_HERE = os.path.dirname(os.path.abspath(__file__))
FACE_DIRS = [os.path.join(_HERE, "assets", "faces"), os.path.join(os.getcwd(), "assets", "faces"),
             os.path.join(os.getcwd(), "tlm", "assets", "faces")]
# 23 biểu cảm tách từ bảng biểu cảm (+ wink), mỗi cái 3 kiểu mắt: a = mắt đen to bóng, b = mắt chấm, c = mắt anime
EXPRESSIONS = ["neutral", "smile", "happy", "laugh", "smug", "surprised", "shocked", "awe", "scared", "nervous",
               "worried", "sad", "crying", "angry", "annoyed", "disgusted", "thinking", "idea", "doubt", "determined",
               "embarrassed", "disappointed", "sleepy", "wink"]
EXPR_ALIAS = {"grin": "laugh", "wow": "surprised", "closed": "sleepy", "sleep": "sleepy", "flat": "neutral",
              "cry": "crying", "binh_thuong": "neutral", "cuoi_mim": "smile", "vui": "happy", "cuoi_lon": "laugh",
              "tu_dac": "smug", "ngac_nhien": "surprised", "soc": "shocked", "tram_tro": "awe", "so": "scared",
              "lo_lang": "nervous", "lo": "worried", "buon": "sad", "khoc": "crying", "gian": "angry", "buc": "annoyed",
              "ghe": "disgusted", "suy_nghi": "thinking", "nay_ra_y": "idea", "nghi_ngo": "doubt",
              "quyet_tam": "determined", "ngai": "embarrassed", "that_vong": "disappointed", "buon_ngu": "sleepy",
              "nhay_mat": "wink"}


def face(expr="smile", style="a"):
    """Face decal (RGBA uint8). Loads assets/faces/<expr>_<style>.png; falls back to the drawn classic face.
    style "d" = mắt tròn to kiểu hoạt hình (vẽ bằng code). Thêm chi tiết bằng dấu +, vd. "d+mi+ria", "b+kinh":
    kinh (kính tròn), kinh_vuong, kinh_den, mi (lông mi), ria (ria mép), ma_hong (má hồng), tan_nhang, rau (râu cằm)."""
    expr = EXPR_ALIAS.get(expr, expr); key = (expr, style)
    if key not in _FACES:
        base, *extras = style.split("+")
        img = None
        if base == "d":
            img = face_d(expr)
        else:
            for d in FACE_DIRS:
                f = os.path.join(d, f"{expr}_{base}.png")
                if os.path.exists(f):
                    img = cv2.cvtColor(cv2.imread(f, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA); break
        if img is None:
            img = face_tex({"happy": "grin", "laugh": "grin", "surprised": "wow", "shocked": "wow",
                            "sleepy": "closed", "neutral": "flat", "crying": "cry"}.get(expr, expr))
        if extras:
            img = img.copy()
            for e in extras: _face_extra(img, e)
        _FACES[key] = img
    return _FACES[key]


def face_d(expr="smile", size=512):
    """Mặt kiểu hoạt hình: mắt tròn trắng viền đen, con ngươi có điểm sáng, lông mày theo cảm xúc."""
    s = size; img = np.zeros((s, s, 4), np.uint8); K = (22, 22, 26, 255); W_ = (252, 252, 250, 255)
    MO = (120, 28, 40, 255); TG = (236, 110, 120, 255); lw = int(s * .022)
    P = lambda x, y: (int(x * s), int(y * s))
    R = lambda r: max(1, int(r * s))
    ey, ex = .42, (.335, .665)
    def eye(cx, kind="open", big=1.0, look=(0.0, 0.01), pupil=1.0):
        c = P(cx, ey)
        if kind == "happy":       # ^
            cv2.ellipse(img, P(cx, ey + .03), (R(.07), R(.06)), 0, 200, 340, K, lw + 2, cv2.LINE_AA); return
        if kind == "closed":      # ‿ ngủ
            cv2.ellipse(img, P(cx, ey), (R(.065), R(.035)), 0, 20, 160, K, lw + 1, cv2.LINE_AA); return
        r = .085 * big
        cv2.circle(img, c, R(r), W_, -1, cv2.LINE_AA); cv2.circle(img, c, R(r), K, lw, cv2.LINE_AA)
        pr = .048 * big * pupil; pc = P(cx + look[0] * s / s, ey + look[1])
        cv2.circle(img, pc, R(pr), K, -1, cv2.LINE_AA)
        cv2.circle(img, P(cx + look[0] - pr * .35, ey + look[1] - pr * .4), R(pr * .32), W_, -1, cv2.LINE_AA)
        if kind == "half":        # mí trên phẳng (tự đắc, bực)
            cv2.rectangle(img, P(cx - r - .01, ey - r - .02), P(cx + r + .01, ey - .005), (0, 0, 0, 0), -1)
            cv2.line(img, P(cx - r - .005, ey - .005), P(cx + r + .005, ey - .005), K, lw + 2, cv2.LINE_AA)
    def brow(cx, tilt, y=ey - .14, L=.075):
        d = tilt * .03; sgn = -1 if cx < .5 else 1
        cv2.line(img, P(cx - L, y + d * sgn), P(cx + L, y - d * sgn), K, lw + 3, cv2.LINE_AA)
    my = .66
    e = expr
    k = {"laugh": "happy", "sleepy": "closed", "smug": "half", "annoyed": "half", "disappointed": "half"}.get(e, "open")
    big = {"surprised": 1.15, "shocked": 1.25, "scared": 1.15, "awe": 1.1}.get(e, 1.0)
    pup = {"shocked": .6, "scared": .65, "surprised": .8}.get(e, 1.0)
    look = {"thinking": (.025, -.02), "doubt": (-.02, .0), "embarrassed": (.0, .03), "nervous": (.02, .0)}.get(e, (0, .012))
    for i, cx in enumerate(ex):
        if e == "wink" and i == 1: eye(cx, "happy")
        elif e == "doubt" and i == 0: eye(cx, "half", big, look, pup)
        else: eye(cx, k, big, look, pup)
    tilt = {"angry": 1.0, "annoyed": .6, "determined": .7, "disgusted": .5, "sad": -1.0, "crying": -1.0, "worried": -1.0,
            "scared": -.8, "nervous": -.7, "disappointed": -.5, "surprised": 0, "shocked": 0, "awe": 0}.get(e)
    if tilt is not None:
        yb = ey - (.16 if e in ("surprised", "shocked", "awe") else .13)
        for cx in ex: brow(cx, tilt, yb)
    if e == "doubt":
        brow(ex[1], 0, ey - .17); brow(ex[0], .5, ey - .11)
    # miệng
    if e in ("smile", "idea"):
        cv2.ellipse(img, P(.5, my - .05), (R(.1), R(.07)), 0, 20, 160, K, lw + 2, cv2.LINE_AA)
    elif e in ("happy", "laugh", "wink", "awe"):
        w, h = {"laugh": (.15, .13), "happy": (.12, .1), "wink": (.12, .1), "awe": (.1, .1)}[e]
        cv2.ellipse(img, P(.5, my - .045), (R(w), R(h)), 0, 0, 180, MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my - .045 + h * .62), (R(w * .55), R(h * .38)), 0, 180, 360, TG, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my - .045), (R(w), R(h)), 0, 0, 180, K, lw, cv2.LINE_AA)
        cv2.line(img, P(.5 - w, my - .045), P(.5 + w, my - .045), K, lw, cv2.LINE_AA)
    elif e == "smug":
        pts = np.array([P(.42, my - .005), P(.5, my + .012), P(.6, my - .02), P(.64, my - .045)], np.int32)
        cv2.polylines(img, [pts], False, K, lw + 2, cv2.LINE_AA)
    elif e in ("surprised", "shocked", "scared"):
        rx, ry = {"surprised": (.045, .055), "shocked": (.07, .09), "scared": (.08, .06)}[e]
        cv2.ellipse(img, P(.5, my), (R(rx), R(ry)), 0, 0, 360, MO, -1, cv2.LINE_AA)
        if e == "scared":
            cv2.rectangle(img, P(.5 - rx * .8, my - ry * .7), P(.5 + rx * .8, my - ry * .2), W_, -1)
        cv2.ellipse(img, P(.5, my), (R(rx), R(ry)), 0, 0, 360, K, lw, cv2.LINE_AA)
    elif e in ("sad", "disappointed", "worried"):
        cv2.ellipse(img, P(.5, my + .05), (R(.09), R(.05)), 0, 200, 340, K, lw + 2, cv2.LINE_AA)
    elif e == "crying":
        cv2.ellipse(img, P(.5, my + .03), (R(.1), R(.07)), 0, 180, 360, MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .03), (R(.1), R(.07)), 0, 180, 360, K, lw, cv2.LINE_AA)
        for cx in ex:
            pts = np.array([P(cx - .02, ey + .08), P(cx + .02, ey + .08), P(cx + .03, .78), P(cx - .03, .78)], np.int32)
            cv2.fillPoly(img, [pts], (110, 180, 245, 230), cv2.LINE_AA)
    elif e in ("angry", "determined"):
        if e == "angry":
            cv2.rectangle(img, P(.42, my - .02), P(.58, my + .03), W_, -1); cv2.rectangle(img, P(.42, my - .02), P(.58, my + .03), K, lw)
            cv2.line(img, P(.42, my + .005), P(.58, my + .005), K, lw // 2 + 1)
        else:
            cv2.line(img, P(.43, my), P(.57, my), K, lw + 3, cv2.LINE_AA)
    elif e in ("annoyed", "neutral"):
        cv2.line(img, P(.44, my), P(.56, my), K, lw + 2, cv2.LINE_AA)
    elif e in ("nervous", "disgusted", "embarrassed"):
        xs = np.linspace(.42, .58, 9); amp = .012 if e != "embarrassed" else .008
        pts = np.array([P(x, my + amp * (1 if i % 2 else -1) + (-.01 if e == "embarrassed" else 0)) for i, x in enumerate(xs)], np.int32)
        cv2.polylines(img, [pts], False, K, lw + 1, cv2.LINE_AA)
    elif e == "thinking":
        cv2.ellipse(img, P(.56, my), (R(.025), R(.02)), 0, 0, 360, K, lw, cv2.LINE_AA)
    elif e == "doubt":
        cv2.line(img, P(.43, my + .01), P(.57, my - .015), K, lw + 2, cv2.LINE_AA)
    elif e == "sleepy":
        cv2.ellipse(img, P(.5, my), (R(.025), R(.03)), 0, 0, 360, K, lw, cv2.LINE_AA)
    else:  # smile, idea
        cv2.ellipse(img, P(.5, my - .05), (R(.1), R(.07)), 0, 20, 160, K, lw + 2, cv2.LINE_AA)
    if e in ("nervous", "scared", "worried"):          # giọt mồ hôi
        pts = np.array([P(.84, .28), P(.81, .36), P(.84, .39), P(.87, .36)], np.int32)
        cv2.fillPoly(img, [pts], (120, 190, 250, 240), cv2.LINE_AA)
    if e == "embarrassed": _face_extra(img, "ma_hong")
    return img


def _face_extra(img, name):
    s = img.shape[0]; K = (22, 22, 26, 255); lw = int(s * .02)
    P = lambda x, y: (int(x * s), int(y * s)); R = lambda r: max(1, int(r * s))
    if name in ("kinh", "kinh_vuong", "kinh_den"):
        for cx in (.335, .665):
            if name == "kinh":
                cv2.circle(img, P(cx, .42), R(.12), K, lw, cv2.LINE_AA)
            else:
                col = (25, 25, 30, 245) if name == "kinh_den" else None
                if col: cv2.rectangle(img, P(cx - .13, .33), P(cx + .13, .51), col, -1, cv2.LINE_AA)
                cv2.rectangle(img, P(cx - .13, .33), P(cx + .13, .51), K, lw, cv2.LINE_AA)
        cv2.line(img, P(.455, .41), P(.545, .41), K, lw, cv2.LINE_AA)
        cv2.line(img, P(.2, .4), P(.04, .37), K, lw, cv2.LINE_AA); cv2.line(img, P(.8, .4), P(.96, .37), K, lw, cv2.LINE_AA)
    elif name == "mi":
        for cx, sg in ((.335, -1), (.665, 1)):
            for a in (0, 1, 2):
                x0 = cx + sg * (.05 + .02 * a); cv2.line(img, P(x0, .35 + .01 * a), P(x0 + sg * .035, .32 + .012 * a), K, lw, cv2.LINE_AA)
    elif name == "ria":
        for sg in (-1, 1):
            cv2.ellipse(img, P(.5 + sg * .055, .575), (R(.065), R(.03)), sg * 10, 0, 360, (70, 60, 58, 255), -1, cv2.LINE_AA)
    elif name == "ria_trang":
        for sg in (-1, 1):
            cv2.ellipse(img, P(.5 + sg * .055, .575), (R(.065), R(.03)), sg * 10, 0, 360, (235, 235, 235, 255), -1, cv2.LINE_AA)
            cv2.ellipse(img, P(.5 + sg * .055, .575), (R(.065), R(.03)), sg * 10, 0, 360, K, lw // 2, cv2.LINE_AA)
    elif name == "rau":
        cv2.ellipse(img, P(.5, .78), (R(.17), R(.1)), 0, 0, 180, (60, 50, 48, 255), -1, cv2.LINE_AA)
    elif name == "ma_hong":
        for cx in (.25, .75):
            ov = img.copy(); cv2.ellipse(ov, P(cx, .56), (R(.07), R(.035)), 0, 0, 360, (245, 120, 140, 255), -1, cv2.LINE_AA)
            m = (ov[..., 3] > 0) & (img[..., 3] == 0); img[m] = (245, 120, 140, 150)
    elif name == "tan_nhang":
        for cx in (.24, .76):
            for dx, dy in ((-.03, 0), (0, .02), (.03, -.005), (.01, -.02)):
                cv2.circle(img, P(cx + dx, .55 + dy), R(.008), (150, 95, 70, 220), -1, cv2.LINE_AA)

def _face(expr): return face(expr, "a")


def _logo_decal(letter="M", size=256):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", int(size * 0.72))
    except Exception: f = ImageFont.load_default()
    d.text((size / 2, size / 2), letter, font=f, fill=(20, 20, 24, 255), anchor="mm")
    return np.array(im)
_LOGO = {}


def _look(d):
    """Rotation whose local +y points along direction d."""
    d = norm(d); up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    x = norm(np.cross(d, up)); z = np.cross(x, d)
    return np.stack([x, d, z], 1)


def _shade(c, k):
    c = BC[c] if isinstance(c, str) else c
    return tuple(int(np.clip(v * k, 0, 255)) for v in c)


def character(base, yaw=0.0, skin="Light orange", shirt="Bright blue", pants="Dark stone grey", shoes="White",
              hair="Reddish brown", hair_style="short", sleeves="short", expr="smile", face_style="a",
              armL=0.0, armR=0.0, armL_side=0.0, armR_side=0.0, legswing=0.0, head_yaw=0.0, head_tilt=0.0,
              scale=1.0, hat=None, outfit="tee", pants_style="plain", shoe_style="sneaker", handL="open", handR="open",
              logo=None, torso_mat=None, seed=7, limbs="block", sleeve_color=None, torso_decal=None, arm_decal=None,
              leg_decal=None, pants_len="long"):
    """Roblox-style avatar with soft clothing, standing on base=(x, y, z) and facing +z (before yaw). Angles in degrees.
    outfit: tee | hoodie.   pants_style: plain | cargo.   shoe_style: sneaker | block.
    hair_style: short | messy | long | spiky | bun | bald.   hat: None | crown | cap | tophat (or (name, colour)).
    expr: one of EXPRESSIONS (Vietnamese names in EXPR_ALIAS work too); face_style: a | b | c.
    arm>0 raise forward/up; arm_side>0 raise sideways; hand: open | fist | point (only with limbs="soft").
    limbs: "block" = classic square Roblox arms/legs (hand = skin end of the arm, no fingers, no stripes at the feet)
           | "soft" = rounded limbs with separate hands, cuffs and sneakers.
    sleeve_color: màu tay áo khác thân (áo bóng chày). torso_decal / arm_decal / leg_decal: ảnh RGBA vẽ lên mặt trước
    thân áo / tay áo / ống quần (nhanvat.py tạo sẵn). pants_len: "long" | "shorts" (quần đùi, lộ chân)."""
    bx, by, bz = base; Ry = rot_y(rad(yaw)); k = scale
    B = np.array([bx, by, bz], float)
    def P(local): return B + Ry @ (np.array(local, float) * k)
    def S(v): return np.array(v, float) * k
    out = []
    cloth = torso_mat or "Cotton"
    # ---------------- legs (pivot at the hip)
    if limbs == "block":
        for side, sw in ((-1, legswing), (1, -legswing)):
            Rl = Ry @ rot_x(rad(sw)); hip = P([0.5 * side, 2.0, 0])
            def L(l): return hip + Rl @ S(l)
            if pants_len == "shorts":
                out.append(Part(L([0, -0.36, 0]), S([1.0, 0.72, 1.0]), pants, Rl, bevel=0.05 * k, mat=cloth, decal=leg_decal))
                out.append(Part(L([0, -1.12, 0]), S([1.0, 0.8, 1.0]), skin, Rl, bevel=0.05 * k))
            else:
                out.append(Part(L([0, -0.76, 0]), S([1.0, 1.52, 1.0]), pants, Rl, bevel=0.05 * k, mat=cloth, decal=leg_decal))
            out.append(Part(L([0, -1.76, 0]), S([1.0, 0.48, 1.0]), shoes, Rl, bevel=0.05 * k, mat="Plastic"))
            if pants_style == "cargo":
                out.append(Part(L([0.51 * side, -0.78, 0.0]), S([0.04, 0.6, 0.5]), _shade(pants, 1.15), Rl, mat=cloth))
    else:
        for side, sw in ((-1, legswing), (1, -legswing)):
            Rl = Ry @ rot_x(rad(sw)); hip = P([0.5 * side, 2.0, 0])
            def L(l): return hip + Rl @ S(l)
            out.append(Part(L([0, -0.78, 0]), S([1.0, 1.6, 1.02]), pants, Rl, shape="rbox", rad=0.2 * k, mat=cloth))
            out.append(Part(L([0, -1.5, 0]), S([1.06, 0.26, 1.08]), _shade(pants, 0.9), Rl, shape="rbox", rad=0.12 * k, mat=cloth))
            if pants_style == "cargo":
                out.append(Part(L([0.52 * side, -0.82, 0.04]), S([0.1, 0.62, 0.56]), _shade(pants, 1.1), Rl, shape="rbox", rad=0.04 * k, mat=cloth))
                out.append(Part(L([0.55 * side, -0.53, 0.04]), S([0.08, 0.13, 0.6]), _shade(pants, 1.18), Rl, shape="rbox", rad=0.03 * k, mat=cloth))
            if shoe_style == "sneaker":
                out.append(Part(L([0, -1.69, 0.2]), S([1.0, 0.58, 1.42]), shoes, Rl, shape="rbox", rad=0.25 * k, mat="Leather"))
                out.append(Part(L([0, -1.93, 0.21]), S([1.02, 0.14, 1.45]), (178, 178, 184), Rl, shape="rbox", rad=0.06 * k, mat="Rubber"))
                out.append(Part(L([0, -1.47, 0.5]), S([0.5, 0.12, 0.42]), _shade(shoes, 0.96), Rl, shape="rbox", rad=0.05 * k, mat="Fabric"))
                for zz in (0.4, 0.52, 0.64):
                    out.append(Part(L([0, -1.41, zz]), S([0.56, 0.05, 0.06]), (200, 200, 206), Rl, shape="rbox", rad=0.02 * k, mat="Fabric"))
            else:
                out.append(Part(L([0, -1.8, 0.05]), S([1.0, 0.4, 1.1]), shoes, Rl, shape="rbox", rad=0.12 * k, mat="Plastic"))
    # ---------------- torso
    if outfit == "hoodie":
        out.append(Part(P([0, 3.05, 0]), S([2.1, 2.0, 1.1]), shirt, Ry, shape="rbox", rad=(0.12 if limbs == "block" else 0.32) * k, mat=cloth,
                        decal=torso_decal))
        out.append(Part(P([0, 2.12, 0]), S([2.12, 0.26, 1.13]), _shade(shirt, 0.85), Ry, shape="rbox", rad=0.12 * k, mat="Knit"))
        out.append(Part(P([0, 2.62, 0.55]), S([1.3, 0.62, 0.1]), _shade(shirt, 1.12), Ry, shape="rbox", rad=0.05 * k, mat=cloth))
        out.append(Part(P([0, 3.98, -0.4]), S([1.75, 0.62, 0.66]), shirt, Ry, shape="rbox", rad=0.28 * k, mat=cloth))   # hood
        out.append(Part(P([0, 4.0, 0.1]), S([1.45, 0.22, 0.95]), _shade(shirt, 1.06), Ry, shape="rbox", rad=0.1 * k, mat=cloth))
        for sx in (-0.3, 0.3):     # drawstrings with metal tips
            out.append(Part(P([sx, 3.6, 0.6]), S([0.07, 0.72, 0.07]), (240, 240, 240), Ry, shape="cylinder", mat="Fabric"))
            out.append(Part(P([sx, 3.2, 0.6]), S([0.1, 0.13, 0.1]), (200, 200, 205), Ry, shape="cylinder", mat="Metal"))
        if logo:
            if logo not in _LOGO: _LOGO[logo] = _logo_decal(logo if isinstance(logo, str) else "M")
            out.append(Part(P([0.55, 3.45, 0.585]), S([0.36, 0.36, 0.05]), (245, 245, 245), Ry, shape="rbox", rad=0.04 * k,
                            decal=_LOGO[logo]))
    else:
        out.append(Part(P([0, 3.0, 0]), S([2.0, 2.0, 1.0]), shirt, Ry, shape="rbox", rad=(0.1 if limbs == "block" else 0.22) * k, mat=cloth,
                        decal=torso_decal))
        if logo:
            if logo not in _LOGO: _LOGO[logo] = _logo_decal(logo if isinstance(logo, str) else "M")
            out.append(Part(P([0, 3.3, 0.53]), S([0.6, 0.6, 0.02]), shirt, Ry, decal=_LOGO[logo]))
    # ---------------- arms (pivot at the shoulder)
    if limbs == "block":
        for side, a, sa in ((-1, armL, armL_side), (1, armR, armR_side)):
            Ra = Ry @ rot_z(rad(sa * side)) @ rot_x(-rad(a)); sh = P([1.5 * side, 3.86, 0])
            def A(l): return sh + Ra @ S(l)
            if outfit == "hoodie" or sleeves == "long":
                out.append(Part(A([0, -0.79, 0]), S([1.0, 1.58, 1.0]), sleeve_color or shirt, Ra, bevel=0.05 * k, mat=cloth, decal=arm_decal))
                out.append(Part(A([0, -1.79, 0]), S([1.0, 0.42, 1.0]), skin, Ra, bevel=0.05 * k))
            else:
                out.append(Part(A([0, -0.4, 0]), S([1.0, 0.8, 1.0]), sleeve_color or shirt, Ra, bevel=0.05 * k, mat=cloth, decal=arm_decal))
                out.append(Part(A([0, -1.4, 0]), S([1.0, 1.2, 1.0]), skin, Ra, bevel=0.05 * k))
    else:
        for side, a, sa, hand in ((-1, armL, armL_side, handL), (1, armR, armR_side, handR)):
            Ra = Ry @ rot_z(rad(sa * side)) @ rot_x(-rad(a)); sh = P([1.5 * side, 3.86, 0])
            def A(l): return sh + Ra @ S(l)
            if outfit == "hoodie" or sleeves == "long":
                out.append(Part(A([0, -0.8, 0]), S([1.02, 1.72, 1.02]), shirt, Ra, shape="rbox", rad=0.3 * k, mat=cloth))
                out.append(Part(A([0, -1.6, 0]), S([0.9, 0.24, 0.9]), _shade(shirt, 0.85), Ra, shape="rbox", rad=0.1 * k,
                                mat="Knit" if outfit == "hoodie" else cloth))
            else:
                out.append(Part(A([0, -0.36, 0]), S([1.06, 0.74, 1.06]), shirt, Ra, shape="rbox", rad=0.24 * k, mat=cloth))
                out.append(Part(A([0, -1.05, 0]), S([0.88, 1.3, 0.88]), skin, Ra, shape="rbox", rad=0.28 * k))
            # hand
            if hand == "point":
                out.append(Part(A([0, -1.92, 0.05]), S([0.74, 0.5, 0.7]), skin, Ra, shape="rbox", rad=0.22 * k))
                out.append(Part(A([0, -2.3, 0.18]), S([0.2, 0.6, 0.2]), skin, Ra, shape="rbox", rad=0.09 * k))
                out.append(Part(A([-0.3 * side, -2.0, 0.22]), S([0.18, 0.35, 0.18]), skin, Ra @ rot_z(rad(25 * side)), shape="rbox", rad=0.08 * k))
            elif hand == "fist":
                out.append(Part(A([0, -1.94, 0.02]), S([0.74, 0.56, 0.74]), skin, Ra, shape="rbox", rad=0.25 * k))
            else:
                out.append(Part(A([0, -1.98, 0]), S([0.76, 0.62, 0.62]), skin, Ra, shape="rbox", rad=0.22 * k))
                out.append(Part(A([0.32 * side, -1.84, 0.16]), S([0.18, 0.36, 0.18]), skin, Ra, shape="rbox", rad=0.08 * k))
    # ---------------- head + face
    Rh = Ry @ rot_y(rad(head_yaw)) @ rot_x(rad(head_tilt))
    hc = P([0, 4.66, 0])
    def H(l): return hc + Rh @ S(l)
    out.append(Part(hc, S([1.3, 1.26, 1.3]), skin, Rh, shape="head", decal=face(expr, face_style)))
    # ---------------- hair
    if hair_style != "bald":
        hm = "Hair"
        out.append(Part(H([0, 0.5, -0.09]), S([1.42, 0.52, 1.42]), hair, Rh, shape="head", mat=hm))
        back = {"short": (0.85, -0.02), "messy": (0.95, -0.05), "spiky": (0.85, -0.02), "long": (1.45, -0.32),
                "bun": (0.85, -0.05)}.get(hair_style, (0.85, -0.02))
        out.append(Part(H([0, 0.14 + back[1], -0.44]), S([1.38, back[0], 0.56]), hair, Rh, shape="rbox", rad=0.24 * k, mat=hm))
        if hair_style in ("messy", "spiky"):
            rng = np.random.default_rng(seed)
            # fringe falling over the forehead
            def spike(base_pt, dvec, ln, r1):
                dvec = norm(dvec)
                out.append(Part(H(np.asarray(base_pt) + dvec * (ln / 2 - r1)), S([2 * r1, ln, 2 * r1 * 0.8]), hair,
                                Rh @ _look(dvec), shape="spike", rad=0.025 * k, mat=hm))
            for i, x in enumerate(np.linspace(-0.58, 0.52, 9)):              # fringe falling over the forehead
                spike([x, 0.66 + rng.uniform(-0.02, 0.05), 0.47], [rng.uniform(-0.45, 0.45) - 0.3 * x, -0.92, 0.38],
                      rng.uniform(0.4, 0.55), rng.uniform(0.12, 0.16))
            n_t = 30 if hair_style == "messy" else 16
            for i in range(n_t):                                            # spikes on top, sides and back
                ph_ = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / n_t
                el = rng.uniform(0.05, 1.25)
                if math.cos(ph_) > 0.75 and el < 0.7: continue             # keep the face clear
                o = np.array([math.sin(ph_) * math.cos(el), math.sin(el), math.cos(ph_) * math.cos(el)])
                dvec = o + np.array([0, 0.35, -0.35]) + rng.normal(0, 0.18, 3)
                spike(np.array([0, 0.38, -0.08]) + o * np.array([0.5, 0.3, 0.48]), dvec,
                      rng.uniform(0.6, 0.95) * (1.2 if hair_style == "spiky" else 1.0), rng.uniform(0.17, 0.24))
        if hair_style == "bun":
            out.append(Part(H([0, 0.9, -0.25]), S([0.6, 0.6, 0.6]), hair, Rh, shape="ball", mat=hm))
    # ---------------- hats
    if hat:
        hname, hcol = (hat if isinstance(hat, tuple) else (hat, None))
        if hname == "crown":
            hcol = hcol or (255, 196, 40)
            Rc = Rh @ rot_z(rad(-14)) @ rot_x(rad(-6)); cc = H([0.18, 0.98, -0.02])
            def C(l): return cc + Rc @ S(l)
            out.append(Part(C([0, 0, 0]), S([1.0, 0.3, 1.0]), hcol, Rc, shape="cylinder", mat="Gold"))
            out.append(Part(C([0, -0.12, 0]), S([1.04, 0.07, 1.04]), _shade(hcol, 0.9), Rc, shape="cylinder", mat="Gold"))
            for j in range(5):
                an = 2 * math.pi * j / 5 + 0.3
                Rp = Rc @ rot_y(an)
                out.append(Part(C([0.42 * math.sin(an), 0.3, 0.42 * math.cos(an)]), S([0.24, 0.42, 0.07]), hcol, Rp,
                                shape="rbox", rad=0.03 * k, mat="Gold"))
                out.append(Part(C([0.44 * math.sin(an), 0.56, 0.44 * math.cos(an)]), S([0.17, 0.17, 0.17]), hcol, Rc,
                                shape="ball", mat="Gold"))
        elif hname == "tophat":
            hcol = hcol or "Really black"
            out.append(Part(H([0, 0.74, 0]), S([1.7, 0.08, 1.7]), hcol, Rh, shape="cylinder", mat="Fabric"))
            out.append(Part(H([0, 1.17, 0]), S([1.15, 0.85, 1.15]), hcol, Rh, shape="cylinder", mat="Fabric"))
            out.append(Part(H([0, 0.86, 0]), S([1.17, 0.18, 1.17]), "Bright red", Rh, shape="cylinder", mat="Fabric"))
        elif hname == "cap":
            hcol = hcol or "Bright red"
            out.append(Part(H([0, 0.52, 0]), S([1.44, 0.56, 1.44]), hcol, Rh, shape="head", mat="Cotton"))
            out.append(Part(H([0, 0.34, 0.76]), S([1.1, 0.08, 0.7]), hcol, Rh, shape="rbox", rad=0.03 * k, mat="Cotton"))
    return out


# Nhân vật chính cố định của kênh: hoodie đen, quần túi hộp đen, giày trắng, tóc đen rối, vương miện vàng.
MINH = dict(skin=(234, 188, 152), outfit="hoodie", shirt=(26, 26, 30), pants=(24, 24, 28), pants_style="cargo",
            shoes=(246, 246, 246), shoe_style="block", limbs="block", hair=(24, 22, 30), hair_style="messy", hat="crown",
            logo="M", face_style="a")


def minh(base, yaw=0.0, expr="smile", **kw):
    """Nhân vật chính Minh. Mọi tham số của character() đều dùng được (expr, armR, handR='point', legswing...)."""
    cfg = dict(MINH); cfg.update(kw)
    return character(base, yaw=yaw, expr=expr, **cfg)


def tree(x, z, s=1.0, leaves="Bright green", trunk="Reddish brown", kind="round", y=0.0):
    out = [Part((x, y + 3.2 * s, z), (1.4 * s, 6.4 * s, 1.4 * s), trunk, shape="cylinder", mat="Wood")]
    if kind == "round":
        for dx, dy, dz, r in ((0, 8.4, 0, 6.5), (1.9, 7.2, 0.8, 4.6), (-1.8, 7.4, -0.6, 4.6), (0.3, 10.4, -0.4, 4.2), (-0.6, 7.0, 1.8, 4.0)):
            out.append(Part((x + dx * s, y + dy * s, z + dz * s), (r * s,) * 3, leaves, shape="ball", mat="Grass"))
    else:  # classic blocky Roblox tree
        out.append(Part((x, y + 8.0 * s, z), (6 * s, 4 * s, 6 * s), leaves, mat="Grass", bevel=0.2))
        out.append(Part((x, y + 10.8 * s, z), (4 * s, 2.4 * s, 4 * s), leaves, mat="Grass", bevel=0.2))
    return out


def house(x, z, w=16, d=12, h=9, yaw=0.0, wall="Brick yellow", wall_mat="Brick", roof="Bright red",
          roof_mat="Slate", trim="White", door="Reddish brown", windows=True, lit=False):
    """Front faces +z (before yaw). Gable roof made of two WedgeParts."""
    R = rot_y(rad(yaw)); c0 = np.array([x, 0, z])
    def Q(l): return c0 + R @ np.array(l, float)
    out = [Part(Q([0, 0.4, 0]), (w + 0.8, 0.8, d + 0.8), "Medium stone grey", R, mat="Concrete"),
           Part(Q([0, h / 2 + 0.4, 0]), (w, h, d), wall, R, mat=wall_mat)]
    rh = h * 0.5
    for sgn in (1, -1):
        Rr = R @ rot_y(0 if sgn > 0 else math.pi)
        out.append(Part(Q([0, h + 0.4 + rh / 2, sgn * (d / 4 + 0.25)]), (w + 1.2, rh, d / 2 + 0.5), roof, Rr, shape="wedge", mat=roof_mat))
    out.append(Part(Q([0, h + 0.4 + 0.15, 0]), (w + 1.4, 0.3, d + 1.2), trim, R, mat="SmoothPlastic"))
    fz = d / 2
    out.append(Part(Q([0, 3.0, fz + 0.1]), (3.0, 5.2, 0.3), trim, R))
    out.append(Part(Q([0, 2.9, fz + 0.2]), (2.4, 4.8, 0.2), door, R, mat="WoodPlanks"))
    out.append(Part(Q([0.8, 2.8, fz + 0.36]), (0.25, 0.25, 0.25), "Gold", R, shape="ball", mat="Metal"))
    if windows:
        glass = (255, 214, 140) if lit else (120, 160, 190)
        for wx in (-w / 2 + 3.2, w / 2 - 3.2):
            out.append(Part(Q([wx, 5.0, fz + 0.08]), (3.4, 3.4, 0.2), trim, R))
            out.append(Part(Q([wx, 5.0, fz + 0.18]), (2.8, 2.8, 0.1), glass, R, mat="Glass", emissive=0.9 if lit else 0.0))
            out.append(Part(Q([wx, 5.0, fz + 0.24]), (0.15, 2.8, 0.06), trim, R))
            out.append(Part(Q([wx, 5.0, fz + 0.24]), (2.8, 0.15, 0.06), trim, R))
            out.append(Part(Q([wx, 3.2, fz + 0.3]), (3.8, 0.3, 0.6), trim, R))
    return out


def lamp_post(x, z, h=10, on=False, yaw=0.0):
    R = rot_y(rad(yaw)); c0 = np.array([x, 0, z])
    def Q(l): return c0 + R @ np.array(l, float)
    out = [Part(Q([0, 0.3, 0]), (1.2, 0.6, 1.2), "Dark stone grey", R, shape="cylinder", mat="Metal"),
           Part(Q([0, h / 2, 0]), (0.45, h, 0.45), "Dark stone grey", R, shape="cylinder", mat="Metal"),
           Part(Q([0, h + 0.2, 0.9]), (0.4, 0.4, 2.2), "Dark stone grey", R, mat="Metal"),
           Part(Q([0, h - 0.1, 1.8]), (1.1, 0.4, 1.1), "Dark stone grey", R, mat="Metal")]
    out.append(Part(Q([0, h - 0.4, 1.8]), (0.8, 0.25, 0.8), (255, 220, 160) if on else (220, 220, 210), R, mat="Neon" if on else "Glass",
                    light=((255, 200, 130), 26, 2.2) if on else None, shadow=False))
    return out


def coin(pos, flat=False, s=1.0, spin=0.0, color=(255, 204, 48)):
    """Gold coin: bright metallic gold with a raised rim and centre."""
    R = rot_y(rad(spin)) @ (np.eye(3) if flat else rot_x(math.pi / 2))
    c = np.asarray(pos, float)
    return [Part(c, (1.2 * s, 0.2 * s, 1.2 * s), color, R, shape="cylinder", mat="Gold"),
            Part(c + R @ np.array([0, 0.1 * s, 0]), (0.82 * s, 0.04 * s, 0.82 * s), _shade(color, 0.92), R, shape="cylinder", mat="Gold"),
            Part(c + R @ np.array([0, 0.12 * s, 0]), (0.5 * s, 0.03 * s, 0.5 * s), (255, 226, 110), R, shape="cylinder", mat="Gold"),
            Part(c - R @ np.array([0, 0.1 * s, 0]), (0.82 * s, 0.04 * s, 0.82 * s), _shade(color, 0.92), R, shape="cylinder", mat="Gold")]


def fence(x0, z0, x1, z1, color="White", h=3.2):
    out = []; L = math.hypot(x1 - x0, z1 - z0); n = max(int(L / 4), 1)
    yaw = math.atan2(x1 - x0, z1 - z0); R = rot_y(yaw - math.pi / 2)
    for i in range(n + 1):
        f = i / n; out.append(Part((x0 + (x1 - x0) * f, h / 2, z0 + (z1 - z0) * f), (0.5, h, 0.5), color, mat="WoodPlanks", bevel=0.05))
    for y in (h * 0.4, h * 0.8):
        out.append(Part(((x0 + x1) / 2, y, (z0 + z1) / 2), (L, 0.35, 0.2), color, R, mat="WoodPlanks"))
    return out


def road(x, z, length=200, width=18, yaw=0.0, sidewalk=(178, 150, 132)):
    """Asphalt road with paver sidewalks (top y = 0.6) and kerbs."""
    R = rot_y(rad(yaw)); c0 = np.array([x, 0, z])
    def Q(l): return c0 + R @ np.array(l, float)
    out = [Part(Q([0, 0.1, 0]), (width, 0.2, length), (74, 76, 82), R, mat="Asphalt", shadow=False)]
    for sgn in (-1, 1):
        out.append(Part(Q([sgn * (width / 2 + 2.5), 0.3, 0]), (5, 0.6, length), sidewalk, R, mat="Pavers", shadow=False))
        out.append(Part(Q([sgn * (width / 2 + 0.25), 0.32, 0]), (0.5, 0.64, length), "Light stone grey", R, mat="Concrete", shadow=False))
    for zz in np.arange(-length / 2 + 3, length / 2, 8):
        out.append(Part(Q([0, 0.21, zz]), (0.5, 0.02, 4), "White", R, shadow=False))
    return out
