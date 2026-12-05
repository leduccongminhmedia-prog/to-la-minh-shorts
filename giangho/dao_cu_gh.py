"""dao_cu_gh.py - đạo cụ đi kèm bộ giangho (dựng bằng Part, tỉ lệ 1 m ≈ 3,1 stud, mọi hàm (x, z, yaw=0, y=0, s=1)).
    xap_tien   xấp bó tiền giấy xanh (hư cấu, không phải tiền thật) + dây buộc
    ghe_da     ghế bành da nâu đóng đinh tán (mặt ghế cao 1,99 stud, dùng với cd.ngoi_len(1.99))
    ban_go     bàn gỗ ngoài trời mặt ván, cao 2,6 stud
    xe_tai     xe tải trắng nhỏ (cảnh nền: không có biển số, không logo)"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from rbx3d import Part, rot_y, rad


def _W(x, y, z, yaw, s): 
    R = rot_y(rad(yaw)); return (lambda l: np.array([x, y, z], float) + R @ (np.array(l, float) * s)), R


def xap_tien(x, z, yaw=0.0, y=0.0, s=1.0, so_bo=9):
    W, R = _W(x, y, z, yaw, s); out = []
    xanh = [(104, 156, 92), (92, 142, 84), (118, 168, 104)]
    n = 0
    for tang in range(3):
        for i in range(3):
            if n >= so_bo: break
            ox, oz = (i - 1) * 0.74 + (0.05 if tang % 2 else 0), (-0.1 if tang % 2 else 0.1)
            out.append(Part(W([ox, 0.16 + tang * 0.32, oz]), np.array([0.7, 0.3, 1.2]) * s, xanh[(i + tang) % 3], R, shape="rbox", rad=0.03, mat="Cotton"))
            out.append(Part(W([ox, 0.16 + tang * 0.32, oz]), np.array([0.2, 0.32, 1.22]) * s, (236, 214, 150), R, shape="block", mat="Cotton"))
            n += 1
    return out


def ghe_da(x, z, yaw=0.0, y=0.0, s=1.0):
    W, R = _W(x, y, z, yaw, s); out = []
    nau = (96, 52, 36); nau2 = (120, 66, 44)
    out.append(Part(W([0, 1.55, 0]), np.array([4.2, 0.9, 3.4]) * s, nau2, R, shape="rbox", rad=0.3 * s, mat="Leather"))        # đệm ngồi (mặt ghế ~1.99)
    out.append(Part(W([0, 3.6, -1.4]), np.array([4.2, 3.6, 0.8]) * s, nau, R, shape="rbox", rad=0.35 * s, mat="Leather"))       # lưng ghế
    for sd in (-1, 1):
        out.append(Part(W([sd * 2.0, 2.4, 0.1]), np.array([0.8, 1.8, 3.3]) * s, nau, R, shape="rbox", rad=0.3 * s, mat="Leather"))  # tay vịn
        out.append(Part(W([sd * 1.6, 0.5, 1.3]), np.array([0.5, 1.0, 0.5]) * s, (50, 30, 20), R, shape="block", mat="Wood"))       # chân
        out.append(Part(W([sd * 1.6, 0.5, -1.3]), np.array([0.5, 1.0, 0.5]) * s, (50, 30, 20), R, shape="block", mat="Wood"))
    for i in range(7):                                                                                                        # đinh tán dọc lưng
        out.append(Part(W([-1.8 + i * 0.6, 5.0, -0.98]), np.array([0.16] * 3) * s, (214, 176, 80), R, shape="ball", mat="Gold"))
    for i in range(4):
        out.append(Part(W([-2.38, 1.8 + i * 0.5, 1.4 - i * 0.0]), np.array([0.14] * 3) * s, (214, 176, 80), R, shape="ball", mat="Gold"))
        out.append(Part(W([2.38, 1.8 + i * 0.5, 1.4]), np.array([0.14] * 3) * s, (214, 176, 80), R, shape="ball", mat="Gold"))
    return out


def ban_go(x, z, yaw=0.0, y=0.0, s=1.0):
    W, R = _W(x, y, z, yaw, s); out = []
    out.append(Part(W([0, 2.55, 0]), np.array([6.0, 0.18, 3.0]) * s, (126, 92, 62), R, shape="rbox", rad=0.04, mat="WoodPlanks"))
    for sx in (-1, 1):
        for sz in (-1, 1):
            out.append(Part(W([sx * 2.7, 1.25, sz * 1.25]), np.array([0.3, 2.5, 0.3]) * s, (96, 68, 44), R, shape="block", mat="Wood"))
    for i in range(1, 5): out.append(Part(W([-3 + i * 1.0, 2.66, 0]), np.array([0.03, 0.02, 3.0]) * s, (96, 68, 44), R, shape="block", mat="Wood"))
    return out


def xe_tai(x, z, yaw=0.0, y=0.0, s=1.0):
    W, R = _W(x, y, z, yaw, s); out = []
    out.append(Part(W([0, 3.4, 2.8]), np.array([5.6, 4.6, 5.0]) * s, (238, 240, 242), R, shape="rbox", rad=0.5 * s, mat="SmoothPlastic"))      # cabin
    out.append(Part(W([0, 4.1, 5.35]), np.array([4.8, 1.8, 0.14]) * s, (60, 80, 100), R, shape="block", mat="Glass"))
    out.append(Part(W([0, 4.2, -4.0]), np.array([6.0, 6.2, 9.0]) * s, (230, 232, 236), R, shape="rbox", rad=0.3 * s, mat="SmoothPlastic"))       # thùng
    for sx in (-1, 1):
        for zz in (2.6, -5.5):
            out.append(Part(W([sx * 2.9, 1.1, zz]), np.array([0.8, 2.2, 2.2]) * s, (30, 30, 34), R, shape="cylinder", mat="Rubber"))
    for sx in (-1, 1): out.append(Part(W([sx * 2.0, 1.9, 5.4]), np.array([0.9, 0.5, 0.15]) * s, (255, 245, 200), R, shape="block", emissive=0.5))
    return out
