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

# REAL=1: ánh sáng/màu chân thật (bóng mềm theo khoảng cách, sáng mềm, màu tự nhiên). REAL=0: hình như bản cũ.
REAL = float(os.environ.get("REAL", 1))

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
       "Water": (0.05, 0.03, 0),
       # lông thú, tuyết
       "Fur": (0.9, 0.02, 0), "Snow": (0.8, 0.025, 0)}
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
    if m == "Fur":          # lông ngắn: sợi chạy dọc + mảng đậm nhạt
        return alb * ((0.9 + 0.16 * noise(a * 130, b * 70)) * (0.9 + 0.2 * noise(a * 4, b * 4, NZ2)))[:, None]
    if m == "Snow":         # tuyết: trắng ngà, lấm tấm hạt lấp lánh
        sp = (noise(a * 260, b * 260, NZ2) > 0.93).astype(F) * 0.35
        return alb * ((0.93 + 0.09 * noise(a * 2.5, b * 2.5)) * (0.97 + 0.05 * noise(a * 60, b * 60)) + sp)[:, None]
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
    if m == "Fur":
        return 0.01 * noise(a * 130, b * 70) + 0.006 * noise(a * 5, b * 5, NZ2)
    if m == "Snow":         # mặt tuyết gợn mềm
        return 0.05 * noise(a * 0.7, b * 0.7, NZ2) + 0.012 * noise(a * 5, b * 5) + 0.002 * noise(a * 60, b * 60)
    if m == "Water":        # gợn sóng
        return 0.03 * noise(a * 1.5, b * 1.5) + 0.012 * noise(a * 6, b * 6, NZ2)
    return None

BUMP_K = {"Cotton": 0.6, "Hair": 0.7, "Fur": 0.8, "Snow": 0.7}      # per-material bump strength (default 1)
PATTERNED = {"Brick", "Pavers", "Cobblestone", "CeramicTiles", "WoodPlanks", "Grass", "LeafyGrass", "Asphalt", "Slate"}
FLAT_K = {"Brick": 0.82, "Pavers": 0.88, "Cobblestone": 0.75, "CeramicTiles": 0.95, "WoodPlanks": 0.9,
          "Grass": 0.78, "LeafyGrass": 0.78, "Asphalt": 0.9, "Slate": 0.85}
GROUND_COLORS = {"Grass": (106, 127, 63), "LeafyGrass": (96, 125, 58), "Pavers": (178, 150, 132), "Asphalt": (74, 76, 82),
                 "WoodPlanks": (150, 105, 70), "CeramicTiles": (222, 222, 216), "Concrete": (160, 160, 158),
                 "Sand": (215, 190, 140), "Cobblestone": (140, 135, 128), "Brick": (160, 90, 70),
                 "Snow": (232, 238, 246), "Ice": (176, 206, 228)}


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
              | head (rounded cylinder, Roblox head mesh) | mesh (lưới tam giác: gán thêm p.luoi = (luoi.Mesh, k)).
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
    act = np.arange(len(tk))                       # rays still marching (converged / escaped ones drop out)
    for _ in range(iters):
        if not len(act): break
        P = Ok[act] + tk[act, None] * Dk[act]; da = sdf(P)
        d[act] = da
        tk[act] = tk[act] + np.maximum(da, 0) / dl[act]
        keep = (da > 4e-4) & (tk[act] <= tfk[act] + 1e-3)
        act = act[keep]
    hitk = (d < 3e-3) & (tk <= tfk + 1e-3)
    tout = np.full(shape, INF, F); tout[idx] = np.where(hitk, tk, INF)
    P = Ok + tk[:, None] * Dk; e = 2e-3
    k1, k2, k3, k4 = (np.array(v, F) for v in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)))
    n = (k1 * sdf(P + k1 * e)[:, None] + k2 * sdf(P + k2 * e)[:, None] + k3 * sdf(P + k3 * e)[:, None]
         + k4 * sdf(P + k4 * e)[:, None])             # tetrahedral gradient: 4 sdf calls instead of 6
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    nl = np.zeros(shape + (3,), F); nl[idx] = n
    return tout, nl


def intersect(p, O, D, need_n=True):
    """O, D in part-local space (broadcastable (...,3)). Returns t (inf = miss), local normal."""
    h = (p.s / 2).astype(F); shp = p.shape
    if shp == "mesh":                                        # lưới tam giác (mô hình .glb, quai_vat.py) -> luoi.py (C, BVH)
        import luoi
        return luoi.cat(p, O, D, need_n)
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
    """preset: day | sunset | night | indoor | overcast | snow (trời tuyết, giảm phơi sáng để tuyết không cháy). Every field can be overridden by keyword.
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
        "snow": dict(sun_dir=(0.4, 0.6, 0.55), sun_col=(255, 246, 236), sun_k=1.9, sky_amb=(170, 190, 225), sky_k=0.75,
                     gnd_amb=(170, 175, 185), gnd_k=0.4, zen=(110, 140, 185), hor=(215, 225, 238), sky_k2=1.05, clouds=0.75,
                     haze=0.012, haze_start=18, exposure=0.82, stars=0.0, sat=0.92),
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
    """PCF with 4 rotated taps. REAL: penumbra grows with the distance to the blocker (contact-hard, far-soft)."""
    if sm is None: return np.ones(len(P), F)
    tex = sm["tex"]
    Pq = P + N * (tex * 2.0 + 0.015)
    su = (Pq @ sm["lx"] - sm["u0"]) / tex - 0.5; sv = (Pq @ sm["ly"] - sm["v0"]) / tex - 0.5
    sd = (Pq @ sm["ld"] - sm["d0"]).astype(F) - (tex * 1.0 + 0.02)
    SM = sm["SM"]; nv, nu = SM.shape
    def tap(u, v):
        u0 = np.floor(u); v0 = np.floor(v); fu = (u - u0).astype(F); fv = (v - v0).astype(F)
        i0 = np.clip(u0.astype(np.int64), 0, nu - 2); j0 = np.clip(v0.astype(np.int64), 0, nv - 2)
        c00 = SM[j0, i0] >= sd; c10 = SM[j0, i0 + 1] >= sd; c01 = SM[j0 + 1, i0] >= sd; c11 = SM[j0 + 1, i0 + 1] >= sd
        return (c00 * (1 - fu) + c10 * fu) * (1 - fv) + (c01 * (1 - fu) + c11 * fu) * fv
    rad = np.full(len(P), sm["soft"], F)
    if REAL > 0:
        # blocker search: mean distance to occluders around the point -> penumbra size (sun ~3 deg wide)
        sr = 6.0 / max(sm["soft"], 1.0) * sm["soft"]
        dsum = np.zeros(len(P), F); cnt = np.zeros(len(P), F)
        for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            i = np.clip((su + ox * sr).astype(np.int64), 0, nu - 1); j = np.clip((sv + oy * sr).astype(np.int64), 0, nv - 1)
            z = SM[j, i]; occ = z < sd
            dsum += np.where(occ, sd - z, 0); cnt += occ
        db = dsum / np.maximum(cnt, 1)
        pen = (0.022 * REAL * db + 0.01) / tex
        rad = np.where(cnt > 0, np.clip(pen, sm["soft"], 7.0), sm["soft"]).astype(F)
        taps = ((0.5, 0.0), (-0.25, 0.43), (-0.25, -0.43), (1.0, 0.0), (0.5, 0.87), (-0.5, 0.87), (-1.0, 0.0), (-0.5, -0.87), (0.5, -0.87))
    else:
        taps = ((0.6, 0.2), (-0.2, 0.6), (-0.6, -0.2), (0.2, -0.6))
    lit = np.zeros(len(P), F)
    for ox, oy in taps:
        lit += tap(su + ox * rad, sv + oy * rad)
    lit /= len(taps)
    out = (su < 0) | (su >= nu - 1) | (sv < 0) | (sv >= nv - 1)
    lit[out] = 1.0
    return lit


# ------------------------------------------------------------------ main render
def _aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def _bevel_n(p, pl, nl):
    if p.bevel > 0 and p.shape == "block":
        hs = (p.s / 2).astype(F); e = hs - np.abs(pl)
        wgt = np.clip(1 - e / p.bevel, 0, 1) ** 2 * (1 - np.abs(nl))
        nb = nl + np.sign(pl) * wgt * 0.9
        return nb / (np.linalg.norm(nb, axis=-1, keepdims=True) + 1e-9)
    return nl


def render(cam, lt, parts, ground="Grass", ground_color=None, ground_y=0.0, dof=0.0, bloom=0.3,
           sunrays=0.35, ao=0.75, vignette=0.22, grain=0.008, seed=0, shadow_res=1536, hdr=False, scale=1.0, bump=1.0, _vc=True):
    """Returns uint8 RGB (cam.h, cam.w, 3). ground=None for no ground plane.
    dof: 0 = off, 0.4..1 = Roblox DepthOfField (focus = camera target).
    scale: internal resolution (video: 0.667 -> ~2.3x faster, upscaled with Lanczos + sharpen)."""
    global LAST_Z, LAST_ID
    if _vc:                                  # chống xuyên: người/con vật không lồng nhau, không đi xuyên nhà (va_cham.py)
        import va_cham; va_cham.sua(parts)
        img = render(cam, lt, parts, ground, ground_color, ground_y, dof, bloom, sunrays, ao, vignette, grain, seed,
                     shadow_res, hdr, scale, bump, _vc=False)
        if not hdr and os.environ.get("KIEM", "1") != "0":   # luật chỉ báo lỗi (tắt khi dựng bản thật: KIEM=0)
            import tuong_phan, kiem_hinh
            tuong_phan.kiem(img, LAST_ID, parts)              # không trùng màu
            kiem_hinh.kiem(img, LAST_ID, parts, cam, ground, ground_y)   # che mặt, mặt tối, chân đất, ngồi ghế, tay chạm, chữ
        return img
    if scale != 1.0 and not hdr:
        small = render(cam.scaled(scale), lt, parts, ground, ground_color, ground_y, dof, bloom, sunrays, ao,
                       vignette, 0, seed, shadow_res, False, 1.0, bump=bump, _vc=False)
        LAST_Z = cv2.resize(LAST_Z, (cam.w, cam.h), interpolation=cv2.INTER_NEAREST)
        LAST_ID = cv2.resize(LAST_ID.astype(np.float32), (cam.w, cam.h), interpolation=cv2.INTER_NEAREST).astype(np.int32)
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
    # parts -> z-buffer (front-to-back + early depth test: skip pixels already covered by something nearer)
    slices = []
    order = []
    for i, p in enumerate(parts):
        C = cam.to_cam(p.corners())
        if (C[:, 2] < 0.05).all(): continue
        order.append((max(float(C[:, 2].min()), 0.0), i, C))
    order.sort(key=lambda o: o[0])
    Rm = cam.R
    for zmin, i, C in order:
        p = parts[i]
        if (C[:, 2] < 0.05).any():
            x0, y0, x1, y1 = 0, 0, w, h
        else:
            S = np.stack([w / 2 + cam.fx * C[:, 0] / C[:, 2], h / 2 - cam.fy * C[:, 1] / C[:, 2]], -1)
            x0 = max(int(S[:, 0].min()) - 2, 0); x1 = min(int(S[:, 0].max()) + 3, w)
            y0 = max(int(S[:, 1].min()) - 2, 0); y1 = min(int(S[:, 1].max()) + 3, h)
        if x0 >= x1 or y0 >= y1: continue
        Zs = Z[y0:y1, x0:x1]
        need = Zs > zmin - 1e-3
        if not need.any(): continue
        if need.mean() > 0.4:                                        # mostly visible: plain rectangle (fast slicing)
            Ds = D[y0:y1, x0:x1]
            Ol = ((O - p.c) @ p.R).astype(F); Dl = (Ds @ p.R.astype(F))
            t, nl = intersect(p, Ol, Dl)
            m = t < Zs
            if not m.any(): continue
            pl = Ol + t[..., None] * Dl
            nb = _bevel_n(p, pl, nl)
            Zs[m] = t[m]; ID[y0:y1, x0:x1][m] = i
            N[y0:y1, x0:x1][m] = (nb @ p.R.T.astype(F))[m]
            PL[y0:y1, x0:x1][m] = pl[m]; NL[y0:y1, x0:x1][m] = nl[m]
        else:                                                        # mostly hidden: only the uncovered pixels
            yy, xx = np.nonzero(need)
            Ds = D[y0:y1, x0:x1][yy, xx]
            Ol = ((O - p.c) @ p.R).astype(F); Dl = (Ds @ p.R.astype(F))
            t, nl = intersect(p, Ol, Dl)
            m = t < Zs[yy, xx]
            if not m.any(): continue
            t = t[m]; nl = nl[m]; Dl = Dl[m]; ry = yy[m] + y0; rx = xx[m] + x0
            pl = Ol + t[:, None] * Dl
            nb = _bevel_n(p, pl, nl)
            Z[ry, rx] = t; ID[ry, rx] = i
            N[ry, rx] = nb @ p.R.T.astype(F)
            PL[ry, rx] = pl; NL[ry, rx] = nl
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
    if REAL > 0:   # tone down neon greens / over-saturated albedo (real-world materials are greyer than toys)
        lumA = (ALB @ np.array([0.2126, 0.7152, 0.0722], F))[..., None]
        gr = np.isin(MID, [MAT_ID[m] for m in ("Grass", "LeafyGrass")])[..., None]
        mtl = np.isin(MID, [MAT_ID[m] for m in ("Gold", "Metal", "Foil", "Neon")])[..., None]
        ALB = np.where(gr, (lumA + (ALB - lumA) * 0.85) * 0.88, np.where(mtl, ALB, lumA + (ALB - lumA) * (1 - 0.06 * REAL))).astype(F)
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
    # texture theo UV cho Part lưới có p.tex (mô hình .glb: giấy dán tường, thảm, trần...)
    for i, y0, y1, x0, x1 in slices:
        p = parts[i]
        if p.shape != "mesh" or getattr(p, "tex", None) is None: continue
        sl = (slice(y0, y1), slice(x0, x1)); m = ID[sl] == i
        if not m.any(): continue
        import luoi
        Dm = D[sl][m]; Ol = ((O - p.c) @ p.R).astype(F); Dl = (Dm @ p.R.astype(F))
        rgb, ok = luoi.mau_texture(p, Ol, Dl)
        A = ALB[sl][m]; A[ok] = rgb[ok] * getattr(p, "tex_k", 1.0); ALB[sl][m] = A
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
        for sig, kk in (((2, 0.45), (5, 0.6), (16, 0.55)) if REAL > 0 else ((5, 0.6), (16, 0.5))):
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
    if REAL > 0:
        soft_m = np.array([1.0 if p.mat in ("Cotton", "Knit", "Fabric", "Fur", "Snow", "Hair") else 0.45 for p in parts] + [0.3], F)[ids]
        wr = 0.35 * REAL * soft_m                              # wrap lighting: soft light-to-shadow transition on cloth/skin
        ndl_d = np.clip(((Ng @ Lv) + wr) / (1 + wr), 0, 1) * np.minimum(1, ndl * 6 + 0.2 * wr)
        gcol = lin(ground_color) if ground is not None else lt.gnd_amb / max(lt.gnd_amb.max(), 1e-3) * 0.4
        bounce = gcol * lt.sun * max(float(lt.L[1]), 0.1) * 0.22 * REAL     # light bounced up from the ground
        amb = amb + bounce * np.clip(-Ng[:, 1] * 0.5 + 0.35, 0, 1)[:, None]
        col = diffc * (lt.sun * (ndl_d * sh)[:, None] + amb * aog[:, None])
        rim = (1 - np.clip((Ng * Vg).sum(-1), 0, 1)) ** 4 * 0.10 * REAL * (ids < len(parts))   # faint sky rim on objects (not the ground)
        col += diffc * lt.sky_amb * (rim * aog)[:, None]
    else:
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
    LAST_Z = np.minimum(Z, 1e4).astype(F)            # độ sâu theo máy (stud) cho hieu_ung.py che khuất hạt tuyết/mưa
    LAST_ID = ID.copy()                              # chỉ số Part ở từng điểm ảnh (-1 trời, -2 mặt đất) cho tuong_phan.py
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
        img = img + cv2.resize(bl, (w, h)) * bloom * (1 - 0.45 * min(REAL, 1))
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
            img = img + cv2.resize(acc / wsum, (w, h)) * sunrays * 2.0 * (1 - 0.4 * min(REAL, 1))
    # tonemap + grade
    if REAL > 0:
        out = _aces(img * 0.9)
        lum = (out @ np.array([0.2126, 0.7152, 0.0722], F))[..., None]
        out = np.clip(lum + (out - lum) * (lt.sat * 0.96), 0, 1)
        # split-tone like a real camera: warm highlights, slightly cool shadows; gentle contrast
        warm = np.array([1.03, 1.0, 0.95], F); cool = np.array([0.96, 0.99, 1.04], F)
        tw = np.clip((lum - 0.25) / 0.6, 0, 1)
        out = out * (cool * (1 - tw) + warm * tw)
    else:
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


# ------------------------------------------------------------------ mặt kiểu Roblox cổ điển (Minh): đủ mọi biểu cảm
# Mắt bầu dục đen (giữ đúng dáng mặt "smile" cũ của Minh), lông mày nét mảnh, miệng nét đơn; thêm má hồng, mồ hôi, nước mắt, gân giận...
_A_EY, _A_EX, _A_MY = .40, (.36, .64), .64
_A_K = (20, 20, 22, 255); _A_MO = (45, 18, 22, 255); _A_W = (250, 250, 250, 255); _A_TG = (236, 110, 120, 255)
_A_NUOC = (110, 185, 250, 235); _A_DO = (220, 40, 50, 255); _A_VANG = (255, 206, 40, 255)

# mắt: oval | to | sang (to + 2 đốm sáng) | nhim (^) | nham (‿) | ngang (—) | nua (mí trên sụp) | nheo (khe hẹp) | x (><) | cham (chấm nhỏ)
#       | xoay (xoắn ốc) | tim | sao | khoc (nhắm chặt ><  có dòng lệ)
# lông mày: số nghiêng (+ = nhíu giận, − = cụp buồn), None = không vẽ; "le" = một bên nhướn
# miệng: cuoi (cung cười) | cuoi_to (D mở có lưỡi) | cuoi_nho | rang (cười nhe răng) | gian (cười lệch nhe răng) | nhech (nhếch mép)
#        | ngang | meu (cung úp) | meu_mo (úp mở, khóc) | o (tròn nhỏ) | O (tròn to) | gao (há to méo) | luon (nét lượn sóng)
#        | nghien (nghiến răng) | le_luoi (thè lưỡi) | chu (chu môi dỗi) | ngap (há dọc)
BIEU_CAM_A = {
    "neutral":      dict(mat="oval", may=None, mieng="ngang"),
    "smile":        dict(mat="oval", may=None, mieng="cuoi"),
    "happy":        dict(mat="oval", may=-.2, mieng="cuoi_to"),
    "laugh":        dict(mat="nhim", may=-.3, mieng="cuoi_to", to=1.25),
    "smug":         dict(mat="nua", may=.35, mieng="nhech"),
    "surprised":    dict(mat="to", may=0, may_y=-.05, mieng="o"),
    "shocked":      dict(mat="cham", may=0, may_y=-.07, mieng="O"),
    "awe":          dict(mat="sang", may=-.2, may_y=-.04, mieng="o"),
    "scared":       dict(mat="to", may=-.8, mieng="luon", them=("mo_hoi",)),
    "nervous":      dict(mat="oval", may=-.6, mieng="rang", them=("mo_hoi",), nhin=(.4, 0)),
    "worried":      dict(mat="oval", may=-.9, mieng="meu"),
    "sad":          dict(mat="oval", may=-1, mieng="meu", nhin=(0, .5)),
    "crying":       dict(mat="nham", may=-1, mieng="meu_mo", them=("le",)),
    "angry":        dict(mat="oval", may=1, mieng="meu"),
    "annoyed":      dict(mat="nua", may=.5, mieng="ngang", nhin=(.6, 0)),
    "disgusted":    dict(mat="nheo", may=.6, mieng="luon", lech=.015),
    "thinking":     dict(mat="oval", may="le", mieng="nhech_trai", nhin=(.5, -.6)),
    "idea":         dict(mat="to", may=-.2, may_y=-.05, mieng="cuoi_to", them=("sang_y",)),
    "doubt":        dict(mat="nua_trai", may="le", mieng="ngang_xeo"),
    "determined":   dict(mat="oval", may=.8, mieng="ngang", day=1.4),
    "embarrassed":  dict(mat="oval", may=-.5, mieng="luon", them=("ma_hong",), nhin=(0, .6)),
    "disappointed": dict(mat="nua", may=-.6, mieng="meu"),
    "sleepy":       dict(mat="nham", may=None, mieng="o_nho"),
    "wink":         dict(mat="nhay", may=None, mieng="cuoi_to"),
    # ---- biểu cảm mới
    "furious":      dict(mat="oval", may=1.6, mieng="nghien", them=("gan",)),
    "panic":        dict(mat="cham", may=-1, may_y=-.06, mieng="gao", them=("mo_hoi", "mo_hoi2")),
    "terrified":    dict(mat="cham", may=-1.2, may_y=-.07, mieng="gao", them=("tai_mat", "mo_hoi")),
    "dizzy":        dict(mat="xoay", may=None, mieng="luon"),
    "love":         dict(mat="tim", may=None, mieng="cuoi_to", them=("ma_hong",)),
    "starstruck":   dict(mat="sao", may=None, mieng="cuoi_to"),
    "excited":      dict(mat="sang", may=-.3, may_y=-.05, mieng="cuoi_to", to=1.2),
    "blush":        dict(mat="nhim", may=-.3, mieng="cuoi_nho", them=("ma_hong",)),
    "awkward":      dict(mat="oval", may=-.4, mieng="rang", them=("mo_hoi",)),
    "bawling":      dict(mat="khoc", may=-1.2, mieng="gao", them=("le_dai",)),
    "teary":        dict(mat="sang", may=-1, mieng="luon", them=("le_rung",)),
    "evil":         dict(mat="nua", may=1.2, mieng="gian"),
    "deadpan":      dict(mat="ngang", may=None, mieng="ngang"),
    "glare":        dict(mat="nheo", may=1.1, mieng="ngang", nhin=(.6, 0)),
    "yawn":         dict(mat="nham", may=-.3, mieng="ngap", them=("le_giot",)),
    "hungry":       dict(mat="sang", may=-.3, mieng="cuoi_to", them=("nuoc_mieng",), nhin=(0, -.6)),
    "yum":          dict(mat="nhim", may=None, mieng="le_luoi", them=("ma_hong",)),
    "confused":     dict(mat="lech", may="le", mieng="luon"),
    "relieved":     dict(mat="nham", may=-.5, mieng="cuoi", them=("mo_hoi",)),
    "proud":        dict(mat="nhim", may=-.2, may_y=-.03, mieng="cuoi", to=1.15),
    "pout":         dict(mat="oval", may=.3, mieng="chu", them=("ma_hong",), nhin=(-.7, 0)),
    "sick":         dict(mat="nua", may=-.7, mieng="luon", them=("xanh_mat", "mo_hoi")),
}


def face_a(expr="smile", size=512):
    """Mặt cổ điển của Minh cho mọi biểu cảm trong BIEU_CAM_A (smile giữ đúng như cũ)."""
    if expr == "smile": return face_tex("smile", size)       # mặt mặc định của Minh: giữ nguyên từng điểm ảnh
    s = size; img = np.zeros((s, s, 4), np.uint8); lw = int(s * .035); K = _A_K
    P = lambda x, y: (int(x * s), int(y * s)); R = lambda r: max(1, int(r * s))
    sp = BIEU_CAM_A.get(expr, BIEU_CAM_A["smile"]); ey = _A_EY; my = _A_MY
    nx, ny = sp.get("nhin", (0, 0)); dx, dy = nx * .018, ny * .02
    ov = lambda cx, rx, ry, col=K, y=ey: cv2.ellipse(img, P(cx + dx, y + dy), (R(rx), R(ry)), 0, 0, 360, col, -1, cv2.LINE_AA)

    def tim(cx, cy, r, col):
        t = np.linspace(0, 2 * np.pi, 60)
        xs = 16 * np.sin(t) ** 3; ys = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
        pts = np.stack([cx + xs / 17 * r, cy + ys / 17 * r], -1) * s
        cv2.fillPoly(img, [pts.astype(np.int32)], col, cv2.LINE_AA); cv2.polylines(img, [pts.astype(np.int32)], True, K, max(2, lw // 2), cv2.LINE_AA)

    def sao(cx, cy, r, col):
        a = np.arange(10) * np.pi / 5 - np.pi / 2; rr = np.where(np.arange(10) % 2 == 0, r, r * .45)
        pts = (np.stack([cx + rr * np.cos(a), cy + rr * np.sin(a)], -1) * s).astype(np.int32)
        cv2.fillPoly(img, [pts], col, cv2.LINE_AA); cv2.polylines(img, [pts], True, K, max(2, lw // 2), cv2.LINE_AA)

    def mat(i, cx, kind):
        sg = -1 if i == 0 else 1; to = sp.get("to", 1.0)
        if kind == "nhay": kind = "oval" if i == 0 else "nhim"
        if kind == "nua_trai": kind = "nua" if i == 0 else "oval"
        if kind == "lech": kind = "to" if i == 1 else "nheo"
        if kind == "oval": ov(cx, .045, .072)
        elif kind in ("to", "sang"):
            ov(cx, .058, .082)
            cv2.circle(img, P(cx + dx - .018, ey + dy - .03), R(.017), _A_W, -1, cv2.LINE_AA)
            if kind == "sang": cv2.circle(img, P(cx + dx + .016, ey + dy + .025), R(.009), _A_W, -1, cv2.LINE_AA)
        elif kind == "cham":
            cv2.ellipse(img, P(cx, ey), (R(.075), R(.088)), 0, 0, 360, _A_W, -1, cv2.LINE_AA)
            cv2.ellipse(img, P(cx, ey), (R(.075), R(.088)), 0, 0, 360, K, max(2, lw // 2), cv2.LINE_AA)
            cv2.circle(img, P(cx, ey), R(.018), K, -1, cv2.LINE_AA)
        elif kind == "nhim": cv2.ellipse(img, P(cx, ey + .025), (R(.06 * to), R(.05 * to)), 0, 200, 340, K, lw, cv2.LINE_AA)
        elif kind == "nham": cv2.ellipse(img, P(cx, ey - .005), (R(.065), R(.04)), 0, 20, 160, K, lw, cv2.LINE_AA)
        elif kind == "ngang": cv2.line(img, P(cx - .06, ey + .005), P(cx + .06, ey + .005), K, lw, cv2.LINE_AA)
        elif kind == "nua":
            ov(cx, .05, .072)
            img[R(ey - .09):R(ey - .005), R(cx - .08):R(cx + .08)] = 0
            cv2.line(img, P(cx - .065, ey - .005 + sg * .0), P(cx + .065, ey - .005), K, lw, cv2.LINE_AA)
        elif kind == "nheo":
            ov(cx, .055, .026)
            cv2.line(img, P(cx - .07, ey - .03 - sg * .012), P(cx + .07, ey - .03 + sg * .012), K, max(2, lw // 2 + 2), cv2.LINE_AA)
        elif kind == "khoc":
            for a, b in (((cx - .055 * sg, ey - .035), (cx + .045 * sg, ey)), ((cx + .045 * sg, ey), (cx - .055 * sg, ey + .035))):
                cv2.line(img, P(*a), P(*b), K, lw, cv2.LINE_AA)
        elif kind == "xoay":
            t = np.linspace(0, 5 * np.pi, 80); r = .012 + .062 * t / t[-1]
            pts = (np.stack([cx + r * np.cos(t * sg), ey + r * np.sin(t * sg)], -1) * s).astype(np.int32)
            cv2.polylines(img, [pts], False, K, max(2, lw // 2 + 1), cv2.LINE_AA)
        elif kind == "tim": tim(cx, ey, .085, _A_DO)
        elif kind == "sao": sao(cx, ey, .09, _A_VANG)

    for e in sp.get("them", ()):                          # nhuộm mặt (vẽ trước để mắt, miệng nằm trên)
        if e in ("tai_mat", "xanh_mat"):
            col = (90, 110, 200) if e == "tai_mat" else (110, 175, 90)
            y = np.arange(s)[:, None] / s; a = np.clip((.42 - y) / .2, 0, 1) if e == "tai_mat" else np.clip((y - .44) / .12, 0, 1) * np.clip((.86 - y) / .1, 0, 1)
            x = np.arange(s)[None, :] / s; a = a * np.clip((.45 - np.abs(x - .5)) / .08, 0, 1) * (110 if e == "tai_mat" else 95)
            img[..., :3] = col; img[..., 3] = cv2.GaussianBlur(a.astype(np.float32), (0, 0), s * .03).astype(np.uint8)
    for i, cx in enumerate(_A_EX): mat(i, cx, sp["mat"])
    # lông mày
    may = sp.get("may"); yb = ey - .12 + sp.get("may_y", 0.0); lwb = int(lw * sp.get("day", 1.0) * .85)
    if may == "le":
        cv2.line(img, P(_A_EX[0] - .06, yb + .02), P(_A_EX[0] + .06, yb + .02), K, lwb, cv2.LINE_AA)
        cv2.ellipse(img, P(_A_EX[1], yb), (R(.065), R(.03)), 0, 190, 350, K, lwb, cv2.LINE_AA)
    elif may is not None:
        d = may * .028
        for i, cx in enumerate(_A_EX):
            sg = -1 if i == 0 else 1
            cv2.line(img, P(cx - .065, yb + d * sg), P(cx + .065, yb - d * sg), K, lwb, cv2.LINE_AA)   # may > 0: đầu trong cụp xuống (giận)
    # miệng
    m = sp["mieng"]; lech = sp.get("lech", 0.0)
    if m == "cuoi": cv2.ellipse(img, P(.5, my - .06), (R(.15), R(.1)), 0, 25, 155, K, lw, cv2.LINE_AA)
    elif m == "cuoi_nho": cv2.ellipse(img, P(.5, my - .04), (R(.09), R(.06)), 0, 25, 155, K, lw, cv2.LINE_AA)
    elif m in ("cuoi_to", "le_luoi"):
        w, h = (.15, .12) if m == "cuoi_to" else (.12, .08)
        cv2.ellipse(img, P(.5, my - .05), (R(w), R(h)), 0, 0, 180, _A_MO, -1, cv2.LINE_AA)
        if m == "cuoi_to":
            cv2.rectangle(img, P(.5 - w * .8, my - .05), P(.5 + w * .8, my - .05 + h * .25), _A_W, -1)
            cv2.ellipse(img, P(.5, my - .05 + h * .75), (R(w * .5), R(h * .3)), 0, 180, 360, _A_TG, -1, cv2.LINE_AA)
        else:
            cv2.ellipse(img, P(.53, my - .05 + h * .9), (R(.05), R(.065)), 0, 0, 360, _A_TG, -1, cv2.LINE_AA)
            cv2.line(img, P(.53, my - .05 + h * .55), P(.53, my - .05 + h * 1.3), (190, 70, 85, 255), max(1, lw // 3), cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my - .05), (R(w), R(h)), 0, 0, 180, K, max(2, lw // 2), cv2.LINE_AA)
        cv2.line(img, P(.5 - w, my - .05), P(.5 + w, my - .05), K, max(2, lw // 2), cv2.LINE_AA)
    elif m in ("rang", "nghien"):
        w, h = (.13, .035) if m == "rang" else (.12, .045)
        y0 = my - (.02 if m == "rang" else 0)
        cv2.rectangle(img, P(.5 - w, y0 - h), P(.5 + w, y0 + h), _A_W, -1)
        cv2.rectangle(img, P(.5 - w, y0 - h), P(.5 + w, y0 + h), K, max(2, lw // 2), cv2.LINE_AA)
        cv2.line(img, P(.5 - w, y0), P(.5 + w, y0), K, max(1, lw // 3), cv2.LINE_AA)
        for k in range(1, 5 if m == "rang" else 6):
            x = .5 - w + 2 * w * k / (5 if m == "rang" else 6); cv2.line(img, P(x, y0 - h), P(x, y0 + h), K, max(1, lw // 3), cv2.LINE_AA)
    elif m == "gian":
        pts = np.array([P(.36, my - .05), P(.5, my + .01), P(.66, my - .07), P(.6, my - .075 + .0)], np.int32)
        cv2.fillPoly(img, [np.array([P(.36, my - .05), P(.5, my + .02), P(.66, my - .07)], np.int32)], _A_W, cv2.LINE_AA)
        cv2.polylines(img, [np.array([P(.36, my - .05), P(.5, my + .02), P(.66, my - .07), P(.36, my - .05)], np.int32)], False, K, max(2, lw // 2), cv2.LINE_AA)
        for x in (.44, .52, .6): cv2.line(img, P(x, my - .05 + (x - .36) * -.07), P(x, my - .01 - abs(x - .5) * .3), K, max(1, lw // 3), cv2.LINE_AA)
    elif m in ("nhech", "nhech_trai"):
        sg = 1 if m == "nhech" else -1
        pts = np.array([P(.5 - .09 * sg, my - .01), P(.5, my + .01), P(.5 + .1 * sg, my - .015), P(.5 + .14 * sg, my - .05)], np.int32)
        cv2.polylines(img, [pts], False, K, lw, cv2.LINE_AA)
    elif m == "ngang": cv2.line(img, P(.42, my), P(.58, my), K, lw, cv2.LINE_AA)
    elif m == "ngang_xeo": cv2.line(img, P(.42, my + .012), P(.58, my - .014), K, lw, cv2.LINE_AA)
    elif m == "meu": cv2.ellipse(img, P(.5, my + .04), (R(.12), R(.06)), 0, 200, 340, K, lw, cv2.LINE_AA)
    elif m == "meu_mo":
        cv2.ellipse(img, P(.5, my + .04), (R(.11), R(.075)), 0, 180, 360, _A_MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .04), (R(.11), R(.075)), 0, 180, 360, K, max(2, lw // 2), cv2.LINE_AA)
        cv2.line(img, P(.39, my + .04), P(.61, my + .04), K, max(2, lw // 2), cv2.LINE_AA)
    elif m in ("o", "o_nho"):
        r = .035 if m == "o" else .022
        cv2.ellipse(img, P(.5, my), (R(r), R(r * 1.25)), 0, 0, 360, _A_MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my), (R(r), R(r * 1.25)), 0, 0, 360, K, max(2, lw // 2), cv2.LINE_AA)
    elif m == "O":
        cv2.ellipse(img, P(.5, my + .01), (R(.06), R(.085)), 0, 0, 360, _A_MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .06), (R(.035), R(.025)), 0, 180, 360, _A_TG, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .01), (R(.06), R(.085)), 0, 0, 360, K, max(2, lw // 2), cv2.LINE_AA)
    elif m == "gao":
        pts = np.array([P(.38, my - .03), P(.62, my - .05), P(.6, my + .09), P(.4, my + .1)], np.int32)
        cv2.fillPoly(img, [pts], _A_MO, cv2.LINE_AA)
        cv2.rectangle(img, P(.41, my - .04), P(.6, my - .02), _A_W, -1)
        cv2.ellipse(img, P(.5, my + .085), (R(.06), R(.025)), 0, 180, 360, _A_TG, -1, cv2.LINE_AA)
        cv2.polylines(img, [pts], True, K, max(2, lw // 2), cv2.LINE_AA)
    elif m == "luon":
        xs = np.linspace(.4, .6, 9)
        pts = np.array([P(x, my + lech * (x - .5) * 6 + .013 * (1 if k % 2 else -1)) for k, x in enumerate(xs)], np.int32)
        cv2.polylines(img, [pts], False, K, max(2, lw - 2), cv2.LINE_AA)
    elif m == "chu":
        cv2.ellipse(img, P(.53, my), (R(.03), R(.022)), 0, 90, 270, K, lw - 2, cv2.LINE_AA)
        cv2.ellipse(img, P(.53, my + .044), (R(.03), R(.022)), 0, 90, 270, K, lw - 2, cv2.LINE_AA)
    elif m == "ngap":
        cv2.ellipse(img, P(.5, my + .02), (R(.055), R(.1)), 0, 0, 360, _A_MO, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .08), (R(.035), R(.03)), 0, 180, 360, _A_TG, -1, cv2.LINE_AA)
        cv2.ellipse(img, P(.5, my + .02), (R(.055), R(.1)), 0, 0, 360, K, max(2, lw // 2), cv2.LINE_AA)
    # chi tiết thêm
    def giot(x, y, r, col=_A_NUOC):
        pts = np.array([P(x, y - r * 1.9), P(x - r, y), P(x, y + r), P(x + r, y)], np.int32)
        cv2.fillPoly(img, [pts], col, cv2.LINE_AA); cv2.circle(img, P(x, y), R(r), col, -1, cv2.LINE_AA)
    for e in sp.get("them", ()):
        if e == "ma_hong": _face_extra(img, "ma_hong")
        elif e == "mo_hoi": giot(.81, .37, .03)
        elif e == "mo_hoi2": giot(.19, .37, .025)
        elif e == "le":
            for cx in _A_EX: giot(cx, .52, .02)
        elif e == "le_giot": giot(_A_EX[1] + .03, .47, .017)
        elif e == "le_rung":
            for cx in _A_EX: cv2.ellipse(img, P(cx, ey + .065), (R(.05), R(.018)), 0, 0, 360, _A_NUOC, -1, cv2.LINE_AA)
        elif e == "le_dai":
            for cx in _A_EX:
                pts = np.array([P(cx - .025, ey + .035), P(cx + .025, ey + .035), P(cx + .035, .86), P(cx - .035, .86)], np.int32)
                cv2.fillPoly(img, [pts], _A_NUOC, cv2.LINE_AA)
        elif e == "nuoc_mieng": giot(.61, my + .06, .02)
        elif e == "gan":                                   # gân giận đỏ góc trán
            for a in (45, 135, 225, 315):
                u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); c = np.array([.82, .32]) + .045 * u
                cv2.ellipse(img, P(*c), (R(.032), R(.032)), 0, a + 180 - 55, a + 180 + 55, _A_DO, max(3, lw // 2), cv2.LINE_AA)
        elif e == "sang_y":                                # tia sáng cạnh đầu
            for a in (-75, -40, -5):
                c = np.array([.8, .33]); u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
                cv2.line(img, P(*(c + u * .04)), P(*(c + u * .12)), (235, 170, 20, 255), max(3, lw // 2), cv2.LINE_AA)
    return img

_FACES = {}
LAST_Z = None
LAST_ID = None
_HERE = os.path.dirname(os.path.abspath(__file__))
FACE_DIRS = [os.path.join(_HERE, "assets", "faces"), os.path.join(os.getcwd(), "assets", "faces"),
             os.path.join(os.getcwd(), "tlm", "assets", "faces")]
# 23 biểu cảm tách từ bảng biểu cảm (+ wink), mỗi cái 3 kiểu mắt: a = mắt đen to bóng, b = mắt chấm, c = mắt anime
EXPRESSIONS = ["neutral", "smile", "happy", "laugh", "smug", "surprised", "shocked", "awe", "scared", "nervous",
               "worried", "sad", "crying", "angry", "annoyed", "disgusted", "thinking", "idea", "doubt", "determined",
               "embarrassed", "disappointed", "sleepy", "wink",
               "furious", "panic", "terrified", "dizzy", "love", "starstruck", "excited", "blush", "awkward", "bawling", "teary",
               "evil", "deadpan", "glare", "yawn", "hungry", "yum", "confused", "relieved", "proud", "pout", "sick"]
EXPR_ALIAS = {"grin": "laugh", "wow": "surprised", "closed": "sleepy", "sleep": "sleepy", "flat": "neutral",
              "cry": "crying", "binh_thuong": "neutral", "cuoi_mim": "smile", "vui": "happy", "cuoi_lon": "laugh",
              "tu_dac": "smug", "ngac_nhien": "surprised", "soc": "shocked", "tram_tro": "awe", "so": "scared",
              "lo_lang": "nervous", "lo": "worried", "buon": "sad", "khoc": "crying", "gian": "angry", "buc": "annoyed",
              "ghe": "disgusted", "suy_nghi": "thinking", "nay_ra_y": "idea", "nghi_ngo": "doubt",
              "quyet_tam": "determined", "ngai": "embarrassed", "that_vong": "disappointed", "buon_ngu": "sleepy",
              "nhay_mat": "wink",
              "dien_tiet": "furious", "hoang": "panic", "kinh_hai": "terrified", "choang": "dizzy", "me_tit": "love",
              "mat_sao": "starstruck", "phan_khich": "excited", "then": "blush", "cuoi_guong": "awkward", "khoc_to": "bawling",
              "rung_rung": "teary", "cuoi_gian": "evil", "can_loi": "deadpan", "luom": "glare", "ngap": "yawn", "them": "hungry",
              "ngon": "yum", "boi_roi": "confused", "tho_phao": "relieved", "tu_hao": "proud", "doi": "pout", "met": "sick"}


_D_GAN = {"furious": "angry", "panic": "scared", "terrified": "scared", "dizzy": "nervous", "love": "happy", "starstruck": "awe",
          "excited": "happy", "blush": "embarrassed", "awkward": "nervous", "bawling": "crying", "teary": "sad", "evil": "smug",
          "deadpan": "annoyed", "glare": "angry", "yawn": "sleepy", "hungry": "happy", "yum": "laugh", "confused": "doubt",
          "relieved": "smile", "proud": "smug", "pout": "annoyed", "sick": "disappointed"}


def face(expr="smile", style="a", talk=0.0, blink=0.0, look=(0.0, 0.0)):
    """Face decal (RGBA uint8). Loads assets/faces/<expr>_<style>.png; falls back to the drawn classic face.
    style "d" = mắt tròn to kiểu hoạt hình (vẽ bằng code). Thêm chi tiết bằng dấu +, vd. "d+mi+ria", "b+kinh":
    kinh (kính tròn), kinh_vuong, kinh_den, mi (lông mi), ria (ria mép), ma_hong (má hồng), tan_nhang, rau (râu cằm)."""
    expr = EXPR_ALIAS.get(expr, expr)
    talk = 0.0 if talk <= 0 else max(0.02, round(float(np.clip(talk, 0, 1)) * 12) / 12); blink = round(float(np.clip(blink, 0, 1)) * 2) / 2
    look = tuple(round(float(np.clip(v, -1, 1)) * 4) / 4 for v in look)
    key = (expr, style, talk, blink, look)
    if key not in _FACES:
        base, *extras = style.split("+")
        img = None
        if base == "d":                                     # mặt hoạt hình: biểu cảm mới mượn biểu cảm gần nhất
            img = face_d(_D_GAN.get(expr, expr), gaze=look)
        else:
            for d in FACE_DIRS:
                f = os.path.join(d, f"{expr}_{base}.png")
                if os.path.exists(f):
                    img = cv2.cvtColor(cv2.imread(f, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA); break
        if img is None:
            img = face_a(expr)                              # mặt cổ điển, đủ mọi biểu cảm trong BIEU_CAM_A
        if base != "d" and look != (0.0, 0.0):
            img = _shift_eyes(img, (.36, .64), .40, look[0] * .04 * _EYE_SIGN, look[1] * .03)
        if talk > 0 or blink > 0:
            img = _face_anim(img.copy(), expr, base, talk, blink)
        if extras:
            img = img.copy()
            for e in extras: _face_extra(img, e)
        _FACES[key] = img
    return _FACES[key]


_EYE_SIGN = 1.0     # chiều liếc mắt trên ảnh mặt (đã kiểm tra bằng ảnh: eyes x>0 = nhìn sang phải nhân vật)


def _shift_eyes(img, exs, ey, dx, dy):
    """Dời hai con mắt (cụm mực ở tâm mắt) đi (dx, dy) theo tỉ lệ ảnh: liếc mắt cho mặt vẽ sẵn."""
    s = img.shape[0]; a = (img[..., 3] > 20).astype(np.uint8)
    n, lab = cv2.connectedComponents(a)
    res = img.copy(); ker = np.ones((5, 5), np.uint8)
    for cx in exs:
        l = lab[int(ey * s), int(cx * s)]
        if l == 0: continue
        m = (lab == l).astype(np.uint8)
        ys, xs = np.where(m)
        if ys.max() - ys.min() > .25 * s or xs.max() - xs.min() > .2 * s: continue
        m = cv2.dilate(m, ker)
        src = img * m[..., None]
        res[m > 0] = 0
        sh = cv2.warpAffine(src, np.float32([[1, 0, dx * s], [0, 1, dy * s]]), (s, s), flags=cv2.INTER_LINEAR)
        al = sh[..., 3:4].astype(np.float32) / 255
        res = (res.astype(np.float32) * (1 - al) + sh.astype(np.float32) * al).astype(np.uint8)
        res[..., 3] = np.maximum(res[..., 3], sh[..., 3])
    return res


_HAPPY_MOUTH = {"smile", "happy", "laugh", "wink", "awe", "idea", "smug", "determined"}
_SAD_MOUTH = {"sad", "crying", "disappointed", "worried"}


def _face_anim(img, expr, base, talk, blink):
    """Miệng mở theo giọng (talk 0..1) và chớp mắt (blink 0 / 0.5 / 1) vẽ đè lên mặt có sẵn."""
    s = img.shape[0]; K = (22, 22, 26, 255); MO = (120, 28, 40, 255); TG = (236, 110, 120, 255)
    P = lambda x, y: (int(x * s), int(y * s)); R = lambda r: max(1, int(r * s)); lw = max(2, int(s * .022))
    if base == "d":
        big = {"surprised": 1.15, "shocked": 1.25, "scared": 1.15, "awe": 1.1}.get(expr, 1.0)
        ey, exs, er, my = .42, (.335, .665), .085 * big + .022, .66
    else: ey, exs, er, my = .40, (.36, .64), .085, .64
    if blink > 0 and expr not in ("laugh", "sleepy"):
        for i, cx in enumerate(exs):
            if expr == "wink" and i == 1: continue
            if blink >= 1:
                img[R(ey - er):R(ey + er), R(cx - er):R(cx + er)] = 0
                cv2.ellipse(img, P(cx, ey + .005), (R(.065), R(.026)), 0, 15, 165, K, lw + 1, cv2.LINE_AA)
            else:     # nửa nhắm: xóa nửa trên con mắt, kẻ mí
                img[R(ey - er):R(ey - er * .05), R(cx - er):R(cx + er)] = 0
                cv2.line(img, P(cx - er * .9, ey - er * .05), P(cx + er * .9, ey - er * .05), K, lw + 1, cv2.LINE_AA)
    if talk > 0:
        img[R(my - .11):R(my + .1), R(.31):R(.69)] = 0
        w0 = .15 if base != "d" else .11                      # cùng bề rộng miệng cười của kiểu mặt -> không co giãn khi nói
        w = w0 * (1 - 0.18 * talk)                            # há to thì tròn lại
        h = .012 + .085 * talk
        if expr in _HAPPY_MOUTH or expr in ("neutral", "thinking", "doubt", "annoyed"):
            cy = my - (.05 if base != "d" else .045)          # miệng chữ D: mép trên phẳng ở ngang đường cười
            cv2.ellipse(img, P(.5, cy), (R(w), R(h)), 0, 0, 180, MO, -1, cv2.LINE_AA)
            if talk >= .45: cv2.ellipse(img, P(.5, cy + h * .7), (R(w * .5), R(h * .32)), 0, 180, 360, TG, -1, cv2.LINE_AA)
            cv2.ellipse(img, P(.5, cy), (R(w), R(h)), 0, 0, 180, K, lw, cv2.LINE_AA)
            cv2.line(img, P(.5 - w, cy), P(.5 + w, cy), K, lw, cv2.LINE_AA)
        else:                                                 # miệng tròn (ngạc nhiên, sợ) / buồn
            cy = my + (.02 if expr in _SAD_MOUTH else 0)
            ww = w * .6
            cv2.ellipse(img, P(.5, cy), (R(ww), R(h * .8 + .006)), 0, 0, 360, MO, -1, cv2.LINE_AA)
            if talk >= .45: cv2.ellipse(img, P(.5, cy + h * .4), (R(ww * .6), R(h * .3)), 0, 0, 360, TG, -1, cv2.LINE_AA)
            cv2.ellipse(img, P(.5, cy), (R(ww), R(h * .8 + .006)), 0, 0, 360, K, lw, cv2.LINE_AA)
    return img


def face_d(expr="smile", size=512, gaze=(0.0, 0.0)):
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
    look = (look[0] + gaze[0] * .03 * _EYE_SIGN, look[1] + gaze[1] * .026)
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


def _c3(c): return tuple(int(x) for x in (BC[c] if isinstance(c, str) else c))


def _jacket_decal(jacket, inner, size=400):
    """Mặt trước áo khoác mở khóa: áo phông bên trong lộ ở giữa, hai mép khóa kéo, cổ chữ V, hai túi chéo. Viền trong suốt."""
    from PIL import Image, ImageDraw
    key = ("JK", tuple(jacket), tuple(inner))
    if key in _LOGO: return _LOGO[key]
    J = tuple(int(v) for v in jacket); I = tuple(int(v) for v in inner)
    dk = tuple(int(v * 0.68) for v in J); lt = tuple(min(255, int(v * 1.15)) for v in J)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); m = 10; c = size // 2; w = int(size * 0.15)
    d.polygon([(c - w, m), (c + w, m), (c + w - 8, size - m), (c - w + 8, size - m)], fill=I + (255,))          # áo trong
    d.polygon([(c - w + 18, m), (c + w - 18, m), (c, m + 52)], fill=tuple(int(v * 0.86) for v in I) + (255,))    # cổ áo trong
    for sx in (-1, 1):                                                                                          # mép khóa kéo
        x = c + sx * w
        d.line([(x, m), (x - sx * 8, size - m)], fill=dk + (255,), width=9)
        d.line([(x + sx * 7, m), (x + sx * 1, size - m)], fill=lt + (200,), width=3)
        d.line([(c + sx * (w + 40), int(size * 0.62)), (c + sx * (w + 95), int(size * 0.80))], fill=dk + (230,), width=7)   # túi
    d.rectangle([m, size - m - 30, size - m, size - m], fill=tuple(int(v * 0.82) for v in J) + (255,))              # gấu áo
    d.rectangle([c - w + 8, size - m - 30, c + w - 8, size - m], fill=I + (255,))
    _LOGO[key] = np.array(im); return _LOGO[key]


def _look(d):
    """Rotation whose local +y points along direction d."""
    d = norm(d); up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    x = norm(np.cross(d, up)); z = np.cross(x, d)
    return np.stack([x, d, z], 1)


def _shade(c, k):
    c = BC[c] if isinstance(c, str) else c
    return tuple(int(np.clip(v * k, 0, 255)) for v in c)


_I3 = np.eye(3)


def _limb(out, items, pivot, Rl, joint, Rb, k):
    """Phát các khối của một chi (tay/chân). items: (tâm, cỡ, màu, R_thêm, kw) theo tọa độ chi chưa nhân k, gốc ở khớp
    vai/hông, chi buông theo -y. joint: y của khuỷu/gối (âm). Rb: xoay đoạn dưới quanh khớp (None = thẳng, giữ hình cũ)."""
    J = np.array([0.0, joint, 0.0]); fill = None
    for c, s, col, Rx, kw in items:
        c = np.asarray(c, float); s = np.asarray(s, float)
        top, bot = c[1] + s[1] / 2, c[1] - s[1] / 2
        if Rb is None or bot >= joint - 1e-6:                       # đoạn trên (hoặc chi thẳng)
            out.append(Part(pivot + Rl @ (c * k), s * k, col, Rl @ Rx, **kw)); continue
        if top <= joint + 1e-6 or Rx is not _I3:                      # đoạn dưới
            out.append(Part(pivot + Rl @ ((J + Rb @ (c - J)) * k), s * k, col, Rl @ Rb @ Rx, **kw)); continue
        # khối vắt qua khớp -> cắt đôi
        hu = top - joint; hl = joint - bot
        cu = np.array([c[0], joint + hu / 2, c[2]]); cl = np.array([c[0], joint - hl / 2, c[2]])
        out.append(Part(pivot + Rl @ (cu * k), np.array([s[0], hu, s[2]]) * k, col, Rl, **kw))
        kw2 = dict(kw); kw2.pop("decal", None)
        out.append(Part(pivot + Rl @ ((J + Rb @ (cl - J)) * k), np.array([s[0], hl, s[2]]) * k, col, Rl @ Rb, **kw2))
        if fill is None: fill = (s, col, kw2)
    if fill is not None:                                              # khớp tròn lấp khe ở mặt ngoài khi gập
        s, col, kw2 = fill
        out.append(Part(pivot + Rl @ (J * k), np.array([s[2] * 0.98, s[0] * 0.97, s[2] * 0.98]) * k, col,
                        Rl @ rot_z(math.pi / 2), shape="cylinder", mat=kw2.get("mat", "SmoothPlastic")))


def _attach(out, parts, anchor, Rg, k):
    """Gắn đồ vật (định nghĩa trong khung bàn tay: gốc ở lòng bàn tay, -y = hướng ngón tay, +z = phía trước) vào tay."""
    import copy
    for p in parts:
        q = copy.copy(p); q.c = anchor + Rg @ (np.asarray(p.c, float) * k); q.R = Rg @ p.R; q.s = p.s * k; q.rad = p.rad * k
        q._cam = True                        # đồ cầm tay: không tính khi tìm điểm chạm đất
        out.append(q)


def thap_nhat_em(ys, tau=0.03):
    """Điểm thấp nhất "êm": trung bình có trọng số các điểm sát đáy (trong vài tau). Khi hai bộ phận thay nhau thấp nhất
    (bàn chân - đầu gối - lưng khi ngã, lăn...), giá trị đổi liên tục thay vì nhảy bậc -> người không bị nảy/giật theo khung."""
    ys = np.asarray(ys, float); m = float(ys.min())
    w = np.exp(-(ys - m) / max(tau, 1e-6)); w[ys - m > 8 * tau] = 0.0
    return float((ys * w).sum() / w.sum())


def character(base, yaw=0.0, skin="Light orange", shirt="Bright blue", pants="Dark stone grey", shoes="White",
              hair="Reddish brown", hair_style="short", sleeves="short", expr="smile", face_style="a",
              armL=0.0, armR=0.0, armL_side=0.0, armR_side=0.0, legswing=0.0, head_yaw=0.0, head_tilt=0.0,
              scale=1.0, hat=None, outfit="tee", pants_style="plain", shoe_style="sneaker", handL="open", handR="open",
              logo=None, torso_mat=None, seed=7, limbs="block", sleeve_color=None, torso_decal=None, arm_decal=None,
              leg_decal=None, pants_len="long", talk=0.0, blink=0.0,
              elbowL=0.0, elbowR=0.0, legL=None, legR=None, kneeL=0.0, kneeR=0.0, legL_side=0.0, legR_side=0.0,
              lean=0.0, side=0.0, twist=0.0, pitch=0.0, roll=0.0, lift=0.0, squash=1.0, breath=0.0,
              head_roll=0.0, look_at=None, eyes=(0.0, 0.0), holdL=None, holdR=None, anchors=None, grounded=False,
              armL_twist=0.0, armR_twist=0.0, tuoi=None, head_k=None, head_extra=None, body_extra=None, root_extra=None,
              nang=1.0, va_cham=True, nv_ten=None, dong_ten=None, dong_t=None, dong_toc=1.0, ao_trong=None, balo=None):
    """Roblox-style avatar with soft clothing, standing on base=(x, y, z) and facing +z (before yaw). Angles in degrees.
    outfit: tee | hoodie | jacket (áo khoác mở khóa, áo phông màu ao_trong bên trong).   pants_style: plain | cargo.
    balo: màu ba lô đeo sau lưng (None = không đeo); quai ba lô vòng qua vai ra trước ngực.   shoe_style: sneaker | block.
    hair_style: short | ngan_roi (ngắn hơi rối) | mai_ngo | re_ngoi | vuot_nguoc | xoan | dinh | mot_soi (trọc, 1 sợi tóc) | messy | long | spiky | bun | bald.   hat: None | crown | cap | tophat (or (name, colour)).
    expr: one of EXPRESSIONS (Vietnamese names in EXPR_ALIAS work too); face_style: a | b | c.
    arm>0 raise forward/up; arm_side>0 raise sideways; hand: open | fist | point (only with limbs="soft").
    limbs: "block" = classic square Roblox arms/legs (hand = skin end of the arm, no fingers, no stripes at the feet)
           | "soft" = rounded limbs with separate hands, cuffs and sneakers.
    talk: miệng mở 0..1 (mặc định 0; kênh dùng giọng kể ngôi thứ nhất nên không nhép miệng); blink: chớp mắt 0 / 0.5 / 1.
    sleeve_color: màu tay áo khác thân (áo bóng chày). torso_decal / arm_decal / leg_decal: ảnh RGBA vẽ lên mặt trước
    thân áo / tay áo / ống quần (nhanvat.py tạo sẵn). pants_len: "long" | "shorts" (quần đùi, lộ chân).

    TƯ THẾ (độ; mặc định 0 = đứng thẳng như cũ; chuyen_dong.py có sẵn ~30 động tác gọi bằng tên):
      elbowL/R   gập khuỷu, cẳng tay gập ra trước (0..150)
      armL/R_twist  vặn cả cánh tay quanh trục của nó: 90 = khuỷu gập vào trong (chống nạnh, khoanh tay, ôm)
      legL/R     đá chân ra trước (+) / ra sau (-); None = lấy theo legswing.  legL_side/R_side: dạng chân sang ngang
      kneeL/R    gập gối, cẳng chân gập ra sau (0..150)
      lean       cúi thân ra trước (+) / ngả ra sau (-), xoay quanh hông.  side: nghiêng thân sang phải (+).  twist: vặn thân
      pitch/roll cả người đổ ra trước / nghiêng ngang, xoay quanh bàn chân (ngã, nằm: pitch ±90 + lift 0.5)
      lift       nhấc/hạ cả người (stud, nhân scale): nhảy > 0, ngồi xổm/ngồi ghế < 0
      squash     co giãn kiểu hoạt hình theo chiều cao (0.8 bẹp khi tiếp đất, 1.15 vươn khi bật lên), giữ thể tích
      breath     thở 0..1 (vai và đầu nhô lên nhẹ)
      head_roll  nghiêng đầu sang bên.  look_at: điểm (x, y, z) cần nhìn -> tự quay đầu (giới hạn ±60°) và liếc mắt
      eyes       (x, y) -1..1 liếc mắt tay (x>0 = sang phải nhân vật, y>0 = xuống)
      holdL/R    danh sách Part trong khung bàn tay (xem do_vat trong chuyen_dong.py) -> đồ vật đi theo tay
      anchors    dict rỗng truyền vào -> nhận lại tọa độ thế giới của handL, handR, head, hip, chest
      grounded   True = tự nhấc/hạ để điểm thấp nhất chạm đất (ngồi xổm, quỳ, nằm, ngã); lift cộng thêm sau đó

    TUỔI / CỠ:
      tuoi       "em_be" | "tre_nho" | "tre_em" | "thieu_nien" | "nguoi_lon" | "nguoi_lon_to" (bảng TUOI): đặt luôn scale và
                 head_k (trẻ con đầu to hơn so với thân). scale= truyền tay vẫn được ưu tiên.
      head_k     cỡ đầu so với thân (1 = người lớn). Tóc, mũ, vương miện to theo đầu.
    GẮN THÊM (đi theo cơ thể, không bao giờ rời ra):
      head_extra Part định nghĩa trong khung ĐẦU (gốc = tâm đầu, chưa nhân scale, +z = mặt): tóc, mũ, kính...
      body_extra Part trong khung THÂN (gốc = bàn chân, chưa nhân scale): khăn, tai nghe đeo cổ, túi đeo vai
      root_extra Part trong khung GỐC (theo chân/hông, không cúi theo thân): váy, vạt áo dài, tạp dề
    CHỐNG XUYÊN (va_cham.py, render() tự gọi):
      nang       độ "nặng" khi hai nhân vật chạm nhau: bên nhẹ hơn bị đẩy ra (Minh = 5, người khác 1, con vật 0.5)
      va_cham    False = cho phép chạm/xuyên (ôm, bế, cõng, ngồi lên giường...)"""
    if tuoi is not None:
        sk, hk_ = TUOI[tuoi]
        if scale == 1.0: scale = sk
        if head_k is None: head_k = hk_
    hk = 1.0 if head_k is None else float(head_k)
    bx, by, bz = base; Ry = rot_y(rad(yaw)); k = scale
    Rroot = Ry @ rot_x(rad(pitch)) @ rot_z(rad(-roll))
    Bw = np.array([bx, by + lift * k, bz], float)
    def S(v): return np.array(v, float) * k
    out = []
    cloth = torso_mat or "Cotton"
    Rt = rot_y(rad(twist)) @ rot_x(rad(lean)) @ rot_z(rad(-side))
    H0 = np.array([0.0, 2.0 * k, 0.0])
    def T(l):                                   # điểm của nửa thân trên (thân, tay, đầu) theo tọa độ thân
        l = np.array(l, float)
        if breath: l[1] += 0.06 * breath * float(np.clip((l[1] - 2.2) / 1.6, 0, 1))
        return H0 + Rt @ (l * k - H0)
    def P(l): return T(l)
    legL = -legswing if legL is None else legL
    legR = legswing if legR is None else legR
    # ---------------- legs (pivot at the hip)
    for side_, fwd, out_, kn in ((-1, legL, legL_side, kneeL), (1, legR, legR_side, kneeR)):
        Rl = rot_z(rad(out_ * side_)) @ rot_x(-rad(fwd)); hip = np.array([0.5 * side_, 2.0, 0]) * k
        Rb = rot_x(rad(kn)) if abs(kn) > 1e-6 else None
        it = []
        if limbs == "block":
            if pants_len == "shorts":
                it.append(([0, -0.36, 0], [1.0, 0.72, 1.0], pants, _I3, dict(bevel=0.05 * k, mat=cloth, decal=leg_decal)))
                it.append(([0, -1.12, 0], [1.0, 0.8, 1.0], skin, _I3, dict(bevel=0.05 * k)))
            else:
                it.append(([0, -0.76, 0], [1.0, 1.52, 1.0], pants, _I3, dict(bevel=0.05 * k, mat=cloth, decal=leg_decal)))
            it.append(([0, -1.76, 0], [1.0, 0.48, 1.0], shoes, _I3, dict(bevel=0.05 * k, mat="Plastic")))
            if pants_style == "cargo":
                it.append(([0.51 * side_, -0.78, 0.0], [0.04, 0.6, 0.5], _shade(pants, 1.15), _I3, dict(mat=cloth)))
            _limb(out, it, hip, Rl, -0.76, Rb, k)
        else:
            it.append(([0, -0.78, 0], [1.0, 1.6, 1.02], pants, _I3, dict(shape="rbox", rad=0.2 * k, mat=cloth)))
            it.append(([0, -1.5, 0], [1.06, 0.26, 1.08], _shade(pants, 0.9), _I3, dict(shape="rbox", rad=0.12 * k, mat=cloth)))
            if pants_style == "cargo":
                it.append(([0.52 * side_, -0.82, 0.04], [0.1, 0.62, 0.56], _shade(pants, 1.1), _I3, dict(shape="rbox", rad=0.04 * k, mat=cloth)))
                it.append(([0.55 * side_, -0.53, 0.04], [0.08, 0.13, 0.6], _shade(pants, 1.18), _I3, dict(shape="rbox", rad=0.03 * k, mat=cloth)))
            if shoe_style == "sneaker":
                it.append(([0, -1.69, 0.2], [1.0, 0.58, 1.42], shoes, _I3, dict(shape="rbox", rad=0.25 * k, mat="Leather")))
                it.append(([0, -1.93, 0.21], [1.02, 0.14, 1.45], (178, 178, 184), _I3, dict(shape="rbox", rad=0.06 * k, mat="Rubber")))
                it.append(([0, -1.47, 0.5], [0.5, 0.12, 0.42], _shade(shoes, 0.96), _I3, dict(shape="rbox", rad=0.05 * k, mat="Fabric")))
                for zz in (0.4, 0.52, 0.64):
                    it.append(([0, -1.41, zz], [0.56, 0.05, 0.06], (200, 200, 206), _I3, dict(shape="rbox", rad=0.02 * k, mat="Fabric")))
            else:
                it.append(([0, -1.8, 0.05], [1.0, 0.4, 1.1], shoes, _I3, dict(shape="rbox", rad=0.12 * k, mat="Plastic")))
            _limb(out, it, hip, Rl, -0.8, Rb, k)
    # ---------------- torso
    tb = 0.06 * breath
    if outfit == "hoodie":
        out.append(Part(P([0, 3.05 + tb / 2, 0]), S([2.1, 2.0 + tb, 1.1]), shirt, Rt, shape="rbox", rad=(0.12 if limbs == "block" else 0.32) * k,
                        mat=cloth, decal=torso_decal))
        out.append(Part(P([0, 2.12, 0]), S([2.12, 0.26, 1.13]), _shade(shirt, 0.85), Rt, shape="rbox", rad=0.12 * k, mat="Knit"))
        out.append(Part(P([0, 2.62, 0.55]), S([1.3, 0.62, 0.1]), _shade(shirt, 1.12), Rt, shape="rbox", rad=0.05 * k, mat=cloth))
        out.append(Part(P([0, 3.98, -0.4]), S([1.75, 0.62, 0.66]), shirt, Rt, shape="rbox", rad=0.28 * k, mat=cloth))   # hood
        out.append(Part(P([0, 4.0, 0.1]), S([1.45, 0.22, 0.95]), _shade(shirt, 1.06), Rt, shape="rbox", rad=0.1 * k, mat=cloth))
        for sx in (-0.3, 0.3):     # drawstrings with metal tips
            out.append(Part(P([sx, 3.6, 0.6]), S([0.07, 0.72, 0.07]), (240, 240, 240), Rt, shape="cylinder", mat="Fabric"))
            out.append(Part(P([sx, 3.2, 0.6]), S([0.1, 0.13, 0.1]), (200, 200, 205), Rt, shape="cylinder", mat="Metal"))
        if logo:
            if logo not in _LOGO: _LOGO[logo] = _logo_decal(logo if isinstance(logo, str) else "M")
            out.append(Part(P([0.55, 3.45, 0.585]), S([0.36, 0.36, 0.05]), (245, 245, 245), Rt, shape="rbox", rad=0.04 * k,
                            decal=_LOGO[logo]))
    elif outfit == "jacket":
        inner = ao_trong or (238, 236, 228)
        dec = torso_decal if torso_decal is not None else _jacket_decal(_c3(shirt), _c3(inner))
        out.append(Part(P([0, 3.02 + tb / 2, 0]), S([2.06, 2.0 + tb, 1.06]), shirt, Rt, shape="rbox", rad=(0.1 if limbs == "block" else 0.24) * k,
                        mat=cloth, decal=dec))
        out.append(Part(P([0, 3.99, -0.36]), S([1.62, 0.34, 0.3]), _shade(shirt, 0.88), Rt, shape="rbox", rad=0.08 * k, mat=cloth))  # cổ đứng sau gáy
        for sx in (-1, 1):
            out.append(Part(P([0.72 * sx, 3.99, 0.02]), S([0.26, 0.32, 0.86]), _shade(shirt, 0.92), Rt, shape="rbox", rad=0.07 * k, mat=cloth))
    else:
        out.append(Part(P([0, 3.0 + tb / 2, 0]), S([2.0, 2.0 + tb, 1.0]), shirt, Rt, shape="rbox", rad=(0.1 if limbs == "block" else 0.22) * k,
                        mat=cloth, decal=torso_decal))
        if logo:
            if logo not in _LOGO: _LOGO[logo] = _logo_decal(logo if isinstance(logo, str) else "M")
            out.append(Part(P([0, 3.3, 0.53]), S([0.6, 0.6, 0.02]), shirt, Rt, decal=_LOGO[logo]))
    # ---------------- arms (pivot at the shoulder)
    hand_pts = {}
    for side_, a, sa, el, hand, hold, tw in ((-1, armL, armL_side, elbowL, handL, holdL, armL_twist), (1, armR, armR_side, elbowR, handR, holdR, armR_twist)):
        Ra = Rt @ rot_z(rad(sa * side_)) @ rot_x(-rad(a)); sh = P([1.5 * side_, 3.86, 0])
        if tw: Ra = Ra @ rot_y(rad(-tw * side_))
        Rb = rot_x(-rad(el)) if abs(el) > 1e-6 else None
        it = []
        if limbs == "block":
            if outfit in ("hoodie", "jacket") or sleeves == "long":
                it.append(([0, -0.79, 0], [1.0, 1.58, 1.0], sleeve_color or shirt, _I3, dict(bevel=0.05 * k, mat=cloth, decal=arm_decal)))
                it.append(([0, -1.79, 0], [1.0, 0.42, 1.0], skin, _I3, dict(bevel=0.05 * k)))
            else:
                it.append(([0, -0.4, 0], [1.0, 0.8, 1.0], sleeve_color or shirt, _I3, dict(bevel=0.05 * k, mat=cloth, decal=arm_decal)))
                it.append(([0, -1.4, 0], [1.0, 1.2, 1.0], skin, _I3, dict(bevel=0.05 * k)))
            grip = np.array([0, -1.8, 0.0]); joint = -1.0
        else:
            if outfit in ("hoodie", "jacket") or sleeves == "long":
                it.append(([0, -0.8, 0], [1.02, 1.72, 1.02], shirt, _I3, dict(shape="rbox", rad=0.3 * k, mat=cloth)))
                it.append(([0, -1.6, 0], [0.9, 0.24, 0.9], _shade(shirt, 0.85), _I3, dict(shape="rbox", rad=0.1 * k,
                                                                                         mat="Knit" if outfit == "hoodie" else cloth)))
            else:
                it.append(([0, -0.36, 0], [1.06, 0.74, 1.06], shirt, _I3, dict(shape="rbox", rad=0.24 * k, mat=cloth)))
                it.append(([0, -1.05, 0], [0.88, 1.3, 0.88], skin, _I3, dict(shape="rbox", rad=0.28 * k)))
            if hand == "point":
                it.append(([0, -1.92, 0.05], [0.74, 0.5, 0.7], skin, _I3, dict(shape="rbox", rad=0.22 * k)))
                it.append(([0, -2.3, 0.18], [0.2, 0.6, 0.2], skin, _I3, dict(shape="rbox", rad=0.09 * k)))
                it.append(([-0.3 * side_, -2.0, 0.22], [0.18, 0.35, 0.18], skin, rot_z(rad(25 * side_)), dict(shape="rbox", rad=0.08 * k)))
            elif hand == "fist":
                it.append(([0, -1.94, 0.02], [0.74, 0.56, 0.74], skin, _I3, dict(shape="rbox", rad=0.25 * k)))
            else:
                it.append(([0, -1.98, 0], [0.76, 0.62, 0.62], skin, _I3, dict(shape="rbox", rad=0.22 * k)))
                it.append(([0.32 * side_, -1.84, 0.16], [0.18, 0.36, 0.18], skin, _I3, dict(shape="rbox", rad=0.08 * k)))
            grip = np.array([0, -1.98, 0.0]); joint = -1.0
        _limb(out, it, sh, Ra, joint, Rb, k)
        J = np.array([0, joint, 0.0]); Rg = Ra @ (Rb if Rb is not None else _I3)
        g = sh + Ra @ ((J + (Rb if Rb is not None else _I3) @ (grip - J)) * k)
        hand_pts["handL" if side_ < 0 else "handR"] = (g, Rg)
        if hold: _attach(out, hold, g, Rg, k)
    # ---------------- head + face
    hc = P([0, 4.05 + 0.61 * hk, 0])
    hy, ht = head_yaw, head_tilt; ex, eyv = eyes
    if look_at is not None:
        hw = Bw + Rroot @ hc
        d = (Rroot @ Rt).T @ (np.asarray(look_at, float) - hw)
        yw = math.degrees(math.atan2(d[0], d[2])); pt = math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
        hy = head_yaw + float(np.clip(yw, -60, 60)); ht = head_tilt + float(np.clip(-pt * 0.8, -22, 30))
        ex = float(np.clip((yw - (hy - head_yaw)) / 20 + yw / 150, -1, 1)) if eyes == (0.0, 0.0) else ex
        eyv = float(np.clip(-pt / 45, -1, 1)) if eyes == (0.0, 0.0) else eyv
    Rh = Rt @ rot_y(rad(hy)) @ rot_x(rad(ht)) @ rot_z(rad(-head_roll))
    kh = k * hk                                    # cỡ của đầu (và mọi thứ đội trên đầu)
    def H(l): return hc + Rh @ (np.array(l, float) * kh)
    def S(v, _k=kh): return np.array(v, float) * _k
    head_part = Part(hc, S([1.3, 1.26, 1.3]), skin, Rh, shape="head", decal=face(expr, face_style, talk, blink, (ex, eyv)))
    out.append(head_part)
    # ---------------- hair
    if hair_style == "mot_soi":                                              # đầu trọc chỉ còn MỘT sợi tóc xoăn trên đỉnh
        soi = hair if hair is not None else (40, 30, 24)
        pts = []; Cy, Cz = 1.1, 0.04
        for i in range(10):                                                  # thân sợi tóc: mọc lên, hơi cong ra sau
            v = i / 9; pts.append(np.array([0.0, 0.55 + (Cy - 0.55) * v, 0.0 - 0.14 * v * v]))
        for i in range(1, 23):                                               # đầu sợi cuộn xoắn ốc ra trước như dấu hỏi
            w = i / 22; th = math.pi - 1.6 * math.pi * w; r = 0.14 - 0.07 * w
            pts.append(np.array([0.0, Cy + r * math.sin(th), Cz + r * math.cos(th)]))
        xoay = rot_y(rad(40)); pts = [xoay @ q for q in pts]                 # nghiêng mặt phẳng cuộn 40° để nhìn trước lẫn nghiêng đều thấy
        for p0, p1 in zip(pts[:-1], pts[1:]):
            d = p1 - p0; ln = float(np.linalg.norm(d))
            if ln < 1e-4: continue
            out.append(Part(H((p0 + p1) / 2), S([0.09, ln + 0.03, 0.09]), soi, Rh @ _look(d), shape="cylinder", mat="Hair"))
        out.append(Part(H(pts[-1]), S([0.11, 0.11, 0.11]), soi, Rh, shape="ball", mat="Hair"))
    if hair_style not in ("bald", "mot_soi"):
        hm = "Hair"
        if hair_style == "dinh":                                             # đầu đinh: sát, mỏng
            out.append(Part(H([0, 0.47, -0.09]), S([1.36, 0.4, 1.36]), hair, Rh, shape="head", mat=hm))
            out.append(Part(H([0, 0.2, -0.42]), S([1.34, 0.6, 0.5]), hair, Rh, shape="rbox", rad=0.22 * kh, mat=hm))
        else:
            out.append(Part(H([0, 0.5, -0.09]), S([1.42, 0.52, 1.42]), hair, Rh, shape="head", mat=hm))
            back = {"short": (0.85, -0.02), "messy": (0.95, -0.05), "spiky": (0.85, -0.02), "long": (1.45, -0.32),
                    "bun": (0.85, -0.05), "ngan_roi": (0.9, -0.04), "mai_ngo": (1.05, -0.1), "re_ngoi": (0.88, -0.03),
                    "vuot_nguoc": (0.85, -0.02), "xoan": (0.95, -0.05)}.get(hair_style, (0.85, -0.02))
            out.append(Part(H([0, 0.14 + back[1], -0.44]), S([1.38, back[0], 0.56]), hair, Rh, shape="rbox", rad=0.24 * kh, mat=hm))
        if hair_style == "mai_ngo":                                          # mái dày cắt thẳng che nửa trán, hai bên dài xuống tai
            out.append(Part(H([0, 0.52, 0.5]), S([1.34, 0.4, 0.34]), hair, Rh, shape="rbox", rad=0.16 * kh, mat=hm))
            for sx in (-1, 1):
                out.append(Part(H([0.6 * sx, 0.22, -0.02]), S([0.24, 0.62, 0.9]), hair, Rh, shape="rbox", rad=0.11 * kh, mat=hm))
        if hair_style == "re_ngoi":                                          # rẽ ngôi lệch, mái hất sang một bên, gọn gàng
            out.append(Part(H([-0.16, 0.7, 0.36]), S([1.12, 0.36, 0.5]), hair, Rh @ rot_z(rad(-12)), shape="rbox", rad=0.16 * kh, mat=hm))
            out.append(Part(H([0.1, 0.72, -0.05]), S([1.16, 0.3, 1.1]), hair, Rh @ rot_z(rad(-6)), shape="rbox", rad=0.15 * kh, mat=hm))
        if hair_style == "vuot_nguoc":                                       # vuốt ngược: mái dựng lên rồi hất ra sau
            out.append(Part(H([0, 0.8, 0.3]), S([1.2, 0.5, 0.62]), hair, Rh @ rot_x(rad(-20)), shape="rbox", rad=0.2 * kh, mat=hm))
            out.append(Part(H([0, 0.76, -0.12]), S([1.24, 0.36, 0.95]), hair, Rh @ rot_x(rad(6)), shape="rbox", rad=0.16 * kh, mat=hm))
        if hair_style == "xoan":                                             # xoăn: nhiều cụm tròn
            rng = np.random.default_rng(seed)
            for i in range(28):
                ph_ = 2 * math.pi * rng.uniform(); el = rng.uniform(-0.1, 1.3)
                if math.cos(ph_) > 0.55 and el < 0.6: continue
                o = np.array([math.sin(ph_) * math.cos(el), math.sin(el), math.cos(ph_) * math.cos(el)])
                out.append(Part(H(np.array([0, 0.3, -0.1]) + o * np.array([0.74, 0.56, 0.74])), S([rng.uniform(0.34, 0.46)] * 3), hair, Rh,
                                shape="ball", mat=hm))
        if hair_style in ("messy", "spiky"):
            rng = np.random.default_rng(seed)
            def spike(base_pt, dvec, ln, r1):
                dvec = norm(dvec)
                out.append(Part(H(np.asarray(base_pt) + dvec * (ln / 2 - r1)), S([2 * r1, ln, 2 * r1 * 0.8]), hair,
                                Rh @ _look(dvec), shape="spike", rad=0.025 * kh, mat=hm))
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
        if hair_style == "ngan_roi":                                         # tóc ngắn hơi rối: mái lệch một bên + vài lọn ngắn nằm xuôi
            rng = np.random.default_rng(seed)
            def lon(base_pt, dvec, ln, r1):
                dvec = norm(dvec)
                out.append(Part(H(np.asarray(base_pt) + dvec * (ln / 2 - r1)), S([2 * r1, ln, 2 * r1 * 0.75]), hair,
                                Rh @ _look(dvec), shape="spike", rad=0.03 * kh, mat=hm))
            for x in np.linspace(-0.5, 0.42, 6):                               # mái chải lệch sang phải, phủ nhẹ trán
                lon([x, 0.72 + rng.uniform(-0.02, 0.03), 0.44], [0.75 + rng.uniform(-0.15, 0.15), -0.55, 0.45],
                    rng.uniform(0.36, 0.48), rng.uniform(0.13, 0.17))
            for i in range(12):                                                # lọn trên đỉnh và hai bên, nằm xuôi ra sau
                ph_ = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / 12; el = rng.uniform(0.45, 1.2)
                if math.cos(ph_) > 0.6 and el < 0.9: continue                  # chừa mặt
                o = np.array([math.sin(ph_) * math.cos(el), math.sin(el), math.cos(ph_) * math.cos(el)])
                dvec = o * np.array([1, 0.35, 1]) + np.array([0.15, 0.1, -0.7]) + rng.normal(0, 0.12, 3)
                lon(np.array([0, 0.44, -0.08]) + o * np.array([0.52, 0.32, 0.5]), dvec, rng.uniform(0.38, 0.55), rng.uniform(0.15, 0.2))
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
                                shape="rbox", rad=0.03 * kh, mat="Gold"))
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
            out.append(Part(H([0, 0.34, 0.76]), S([1.1, 0.08, 0.7]), hcol, Rh, shape="rbox", rad=0.03 * kh, mat="Cotton"))
    # ---------------- ba lô (khung thân: đi theo thân khi cúi, xoay)
    if balo is not None:
        bc = balo; bd = _shade(bc, 0.78); qc = _shade(bc, 0.62)
        out.append(Part(P([0, 3.02, -0.95]), S([1.62, 1.8, 0.8]), bc, Rt, shape="rbox", rad=0.22 * k, mat="Fabric"))          # thân ba lô
        out.append(Part(P([0, 2.75, -1.39]), S([1.15, 0.78, 0.16]), bd, Rt, shape="rbox", rad=0.08 * k, mat="Fabric"))        # túi ngoài
        out.append(Part(P([0, 3.86, -0.95]), S([1.5, 0.16, 0.74]), bd, Rt, shape="rbox", rad=0.06 * k, mat="Fabric"))         # nắp
        out.append(Part(P([0, 4.02, -0.95]), S([0.5, 0.1, 0.12]), qc, Rt, shape="rbox", rad=0.04 * k, mat="Fabric"))          # quai xách
        for sx in (-1, 1):
            out.append(Part(P([0.55 * sx, 3.2, 0.55]), S([0.24, 1.55, 0.06]), qc, Rt, shape="rbox", rad=0.03 * k, mat="Fabric"))   # quai trước ngực
            out.append(Part(P([0.55 * sx, 4.03, -0.2]), S([0.24, 0.07, 1.4]), qc, Rt, shape="rbox", rad=0.03 * k, mat="Fabric"))   # quai qua vai
            out.append(Part(P([0.55 * sx, 2.62, 0.59]), S([0.3, 0.12, 0.05]), (150, 150, 155), Rt, mat="Metal"))                     # khóa quai
    # ---------------- đồ gắn thêm: đi theo đúng khung đầu / thân / gốc (không bao giờ rời khỏi người)
    import copy as _cp
    for lst, Rf, place, kk in ((head_extra, Rh, lambda c: hc + Rh @ (c * kh), kh),
                               (body_extra, Rt, lambda c: P(c), k),
                               (root_extra, _I3, lambda c: c * k, k)):
        for p0 in (lst or ()):
            q_ = _cp.copy(p0); q_.c = place(np.asarray(p0.c, float)); q_.R = Rf @ p0.R; q_.s = p0.s * kk; q_.rad = p0.rad * kk
            out.append(q_)
    # ---------------- đặt vào thế giới: xoay cả người, nhấc, co giãn
    q = float(squash); sq = np.array([1 / math.sqrt(q), q, 1 / math.sqrt(q)]) if abs(q - 1) > 1e-6 else None
    drop = 0.0
    if grounded:                                     # điểm thấp nhất (sau khi xoay cả người) chạm mặt đất base_y
        ys = np.concatenate([(Rroot @ ((p.corners() - 0) * (sq if sq is not None else 1)).T)[1] for p in out
                             if p.shape not in ("spike",) and not getattr(p, "_cam", False)])
        drop = -thap_nhat_em(ys, 0.03 * k) * (1.0 if grounded is True else float(grounded))   # số 0..1: đang trộn động tác
    Bw = Bw + np.array([0, drop, 0])
    for p in out:
        c = p.c
        if sq is not None:
            c = c * sq; p.s = p.s * np.linalg.norm(sq[:, None] * p.R, axis=0)
        p.c = Bw + Rroot @ c; p.R = Rroot @ p.R
    if anchors is not None:
        W_ = lambda v: Bw + Rroot @ (v * (sq if sq is not None else 1))
        for nm, (g, Rg) in hand_pts.items(): anchors[nm] = W_(g)
        anchors["head"] = W_(hc); anchors["hip"] = W_(H0); anchors["chest"] = W_(P([0, 3.3, 0.5]))
        anchors["R_handL"] = Rroot @ hand_pts["handL"][1]; anchors["R_handR"] = Rroot @ hand_pts["handR"][1]
    W2 = lambda v: Bw + Rroot @ (v * (sq if sq is not None else 1))
    def _c(c): return tuple(int(x) for x in (BC[c] if isinstance(c, str) else c))
    tag = dict(loai="nguoi", nang=float(nang), yaw=float(yaw), anchors=anchors, k=k, tat=not va_cham,
               cao=float(5.3 * k * (1 + 0.1 * (hk - 1))),
               # cho các luật kiểm tra (kiem_hinh.py, lien_mach.py)
               ten=nv_ten, dong=dong_ten, dong_t=dong_t, toc=dong_toc, dau=head_part,
               tay={"L": W2(hand_pts["handL"][0]), "R": W2(hand_pts["handR"][0])}, cam=(holdL is not None, holdR is not None),
               hong=W2(H0),
               bay=bool(lift * k > 0.08 or abs(pitch) > 20 or abs(roll) > 20),
               sig=(_c(skin), _c(shirt), _c(pants), _c(hair), hair_style, str(hat), round(float(k), 2), round(hk, 2)),
               huong=Rroot @ Rh @ np.array([0.0, 0.0, 1.0]))
    for p in out: p.nv = tag
    return out


# Tuổi -> (scale, head_k). Trẻ con nhỏ hơn hẳn và đầu to hơn so với thân (dễ nhận ra là trẻ con).
TUOI = {"em_be": (0.5, 1.35), "tre_nho": (0.6, 1.25), "tre_em": (0.7, 1.16), "thieu_nien": (0.88, 1.05),
        "nguoi_lon": (1.0, 1.0), "nguoi_lon_to": (1.12, 1.0)}


# Nhân vật chính cố định của kênh: cậu bé bình thường, dễ đồng cảm. Áo khoác đỏ gạch mở khóa, áo phông trắng ngà bên trong,
# quần jean xanh, giày trắng, đầu trọc chỉ còn một sợi tóc xoăn trên đỉnh, ba lô xanh rêu. Không mũ, không logo.
MINH = dict(skin=(234, 188, 152), outfit="jacket", shirt=(176, 60, 46), ao_trong=(238, 236, 228), pants=(62, 92, 140), pants_style="plain",
            shoes=(244, 244, 244), shoe_style="block", limbs="block", hair=(40, 30, 24), hair_style="mot_soi", hat=None,
            balo=(70, 84, 62), face_style="a", nang=5.0, nv_ten="minh")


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


def house(x, z, w=16, d=12, h=12, yaw=0.0, wall="Brick yellow", wall_mat="Brick", roof="Bright red",
          roof_mat="Slate", trim="White", door="Reddish brown", windows=True, lit=False):
    """Front faces +z (before yaw). Gable roof made of two WedgeParts. Cửa cao 7,4 stud, nhà cao 12 -> to hơn người."""
    R = rot_y(rad(yaw)); c0 = np.array([x, 0, z])
    def Q(l): return c0 + R @ np.array(l, float)
    out = [Part(Q([0, 0.4, 0]), (w + 0.8, 0.8, d + 0.8), "Medium stone grey", R, mat="Concrete"),
           Part(Q([0, h / 2 + 0.4, 0]), (w, h, d), wall, R, mat=wall_mat)]
    rh = h * 0.45
    for sgn in (1, -1):
        Rr = R @ rot_y(0 if sgn > 0 else math.pi)
        out.append(Part(Q([0, h + 0.4 + rh / 2, sgn * (d / 4 + 0.25)]), (w + 1.2, rh, d / 2 + 0.5), roof, Rr, shape="wedge", mat=roof_mat))
    out.append(Part(Q([0, h + 0.4 + 0.15, 0]), (w + 1.4, 0.3, d + 1.2), trim, R, mat="SmoothPlastic"))
    fz = d / 2; ch = 7.4
    out.append(Part(Q([0, 0.8 + ch / 2 + 0.1, fz + 0.1]), (3.6, ch + 0.4, 0.3), trim, R))
    out.append(Part(Q([0, 0.8 + ch / 2, fz + 0.2]), (3.0, ch, 0.2), door, R, mat="WoodPlanks"))
    out.append(Part(Q([1.0, 0.8 + ch * 0.47, fz + 0.36]), (0.25, 0.25, 0.25), "Gold", R, shape="ball", mat="Metal"))
    if windows:
        glass = (255, 214, 140) if lit else (120, 160, 190)
        for wx in (-w / 2 + 3.2, w / 2 - 3.2):
            out.append(Part(Q([wx, 5.4, fz + 0.08]), (3.4, 4.0, 0.2), trim, R))
            out.append(Part(Q([wx, 5.4, fz + 0.18]), (2.8, 3.4, 0.1), glass, R, mat="Glass", emissive=0.9 if lit else 0.0))
            out.append(Part(Q([wx, 5.4, fz + 0.24]), (0.15, 3.4, 0.06), trim, R))
            out.append(Part(Q([wx, 5.4, fz + 0.24]), (2.8, 0.15, 0.06), trim, R))
            out.append(Part(Q([wx, 3.3, fz + 0.3]), (3.8, 0.3, 0.6), trim, R))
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


def zoom_blur(rgb, amt, center=None):
    """Nhòe zoom (dùng ở khung giật zoom): amt 0..1. Trộn vài bản phóng to quanh tâm khung."""
    if amt <= 0.01: return rgb
    h, w = rgb.shape[:2]; cx, cy = center or (w / 2, h * 0.42)
    acc = rgb.astype(np.float32); n = 6
    for i in range(1, n):
        s = 1 + 0.035 * amt * i / (n - 1)
        M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        acc += cv2.warpAffine(rgb, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    return np.clip(acc / n + 0.5, 0, 255).astype(np.uint8)
