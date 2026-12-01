"""Máy quay gọi bằng tên cỡ cảnh: tự đặt máy đúng luật (FOV 58°, mắt ở ~40% từ trên, góc chéo, chừa chỗ phụ đề).

    import cam as C
    may = C.Canh("trung_canh", chu_the=(0, 0, -16), huong=15, goc=25, kieu="day_vao", dai=1.6)
    camera = may(t)                                  # t = giây trong cảnh -> rbx3d.Camera
    camera, blur = may.voi_mo(t)                     # kèm độ nhòe cho cú giật zoom (rbx3d.zoom_blur)

Cỡ cảnh (CO): toan_canh, toan_than, trung_canh, can_trung, can_mat, can_do_vat (+ hai_nguoi, qua_vai qua hàm riêng).
Kiểu máy (KIEU): dung_yen, day_vao, keo_ra, truot_trai, truot_phai, len, xuong, xoay_trai, xoay_phai, giat (giật zoom
rồi trôi), rung (kết hợp được: kieu="day_vao+rung"), di_theo (truyền chu_the là hàm t -> (x, y, z)).
goc: độ lệch so với hướng mặt nhân vật (0 = chính diện, 25 = chéo nhẹ - mặc định, 90 = ngang hông).
nhin_len: "ngang" | "tren" (máy cao nhìn xuống: nhân vật nhỏ bé, yếu thế) | "duoi" (máy thấp nhìn lên: oai, đáng sợ).
kiem_khung(camera, anchors) -> danh sách cảnh báo: đầu sát mép, mặt đè vùng phụ đề, mắt lệch xa 40%."""
import math
import numpy as np
from rbx3d import Camera

FOV = 58.0
K_H = 2 * math.tan(math.radians(FOV / 2))          # chiều cao thấy được = K_H * khoảng cách (≈1.11)
# chiều cao khung hình (stud) cần thấy cho nhân vật cao 5.3 (scale 1)
CO = {"toan_canh": 22.0, "toan_than": 9.8, "trung_canh": 5.4, "can_trung": 3.6, "can_mat": 2.7, "can_do_vat": 1.6}
CO_VI = {"toan_canh": "toàn cảnh (bối cảnh, nhân vật nhỏ)", "toan_than": "toàn thân", "trung_canh": "trung cảnh (ngang hông trở lên)",
         "can_trung": "cận trung (ngực trở lên)", "can_mat": "cận mặt", "can_do_vat": "cận đồ vật (truyền diem=)"}
KIEU = ["dung_yen", "day_vao", "keo_ra", "truot_trai", "truot_phai", "len", "xuong", "xoay_trai", "xoay_phai", "giat", "rung",
        "di_theo"]
MAT_Y = 4.7                                         # độ cao mắt nhân vật chuẩn (scale 1)
TI_LE_MAT = 0.40                                    # mắt ở 40% từ trên xuống
PHU_DE = (0.55, 0.74)                               # vùng phụ đề (tỉ lệ chiều cao khung)


def _ez(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def dat_may(diem_mat, huong=0.0, goc=25.0, span=4.8, nhin_len="ngang", fov=FOV, lech_ngang=0.0, ti_le_mat=TI_LE_MAT):
    """Camera nhìn vào điểm mắt `diem_mat` sao cho khung cao `span` stud tại đó và mắt nằm ở `ti_le_mat` từ trên xuống.
    huong: hướng mặt nhân vật (yaw, độ). goc: máy lệch khỏi chính diện (độ, + = sang phải nhân vật).
    lech_ngang: dịch nhân vật sang trái/phải khung (tỉ lệ bề ngang, + = nhân vật lệch sang phải khung)."""
    kh = 2 * math.tan(math.radians(fov / 2)); d = span / kh
    el = {"ngang": 4.0, "tren": 22.0, "duoi": -14.0}.get(nhin_len, nhin_len if isinstance(nhin_len, (int, float)) else 4.0)
    a = math.radians(huong + goc); e = math.radians(el)
    E = np.asarray(diem_mat, float)
    dirv = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    pos = E + dirv * d
    f = -dirv; r = np.cross(f, [0, 1, 0]); r = r / (np.linalg.norm(r) + 1e-9); u = np.cross(r, f)
    # đưa mắt lên ti_le_mat: nhìn vào điểm thấp hơn mắt (theo trục dọc của máy)
    tgt = E - u * (0.5 - ti_le_mat) * span - r * lech_ngang * span * (9 / 16)
    return Camera(pos, tgt, fov=fov)


class Canh:
    """Một cảnh máy: cỡ cảnh + kiểu chuyển động trong `dai` giây.
    chu_the: chân nhân vật (x, y, z) hoặc hàm t -> (x, y, z) (đi theo). co_nv: scale nhân vật. diem: điểm nhìn cho cận đồ vật /
    con vật / người đang ngồi (đặt vào chỗ mắt; hoặc hàm t -> điểm để máy bám theo cú ngã, cú nhảy). span: tự chọn chiều cao khung (stud) thay cỡ cảnh."""
    def __init__(self, co="trung_canh", chu_the=(0, 0, 0), huong=0.0, goc=25.0, kieu="day_vao", dai=1.5, manh=1.0,
                 nhin_len="ngang", co_nv=1.0, diem=None, lech_ngang=0.0, giat_luc=0.0, giat_dai=0.16, giat_manh=0.28, seed=0, span=None):
        self.co, self.chu_the, self.huong, self.goc, self.dai, self.manh = co, chu_the, huong, goc, dai, manh
        self.kieu = kieu.split("+"); self.nhin_len, self.k, self.diem, self.lech = nhin_len, co_nv, diem, lech_ngang
        self.giat_luc, self.giat_dai, self.giat_manh, self.seed = giat_luc, giat_dai, giat_manh, seed
        self.span = span

    def _goc_mat(self, t):
        b = self.chu_the(t) if callable(self.chu_the) else self.chu_the
        if self.diem is not None: return np.asarray(self.diem(t) if callable(self.diem) else self.diem, float)
        return np.asarray(b, float) + np.array([0, MAT_Y * self.k, 0])

    def voi_mo(self, t):
        u = t / max(self.dai, 1e-6); m = self.manh
        span = self.span or CO[self.co] * (self.k if self.co != "can_do_vat" else 1.0)
        goc = self.goc; E = self._goc_mat(t if (callable(self.chu_the) or callable(self.diem)) else 0.0)
        lech = self.lech; dy = 0.0; blur = 0.0
        for k in self.kieu:
            if k == "day_vao": span *= 1 - 0.16 * m * u                    # ~10%/giây ở 1.5 s
            elif k == "keo_ra": span *= 0.86 + 0.14 * m * u
            elif k == "truot_trai": lech += 0.08 * m * (u - 0.5); goc -= 6 * m * (u - 0.5)
            elif k == "truot_phai": lech -= 0.08 * m * (u - 0.5); goc += 6 * m * (u - 0.5)
            elif k == "len": dy += 0.6 * m * (u - 0.5) * span / 4.8
            elif k == "xuong": dy -= 0.6 * m * (u - 0.5) * span / 4.8
            elif k == "xoay_trai": goc -= 18 * m * u
            elif k == "xoay_phai": goc += 18 * m * u
            elif k == "giat":                                               # giật zoom rồi vẫn trôi chậm tới hết cảnh
                tt = t - self.giat_luc
                if tt > 0:
                    a = _ez(tt / self.giat_dai); span *= (1 - self.giat_manh * a) * (1 - 0.04 * u)
                    blur = max(0.0, 1 - tt / self.giat_dai) * 0.6 if tt < self.giat_dai else 0.0
        cam = dat_may(E + np.array([0, dy, 0]), self.huong, goc, span, self.nhin_len, lech_ngang=lech)
        if "rung" in self.kieu:
            rng = np.random.default_rng(self.seed + int(t * 30)); amp = 0.05 * m * span / 4.8
            off = rng.normal(0, amp, 3); cam = Camera(cam.pos + off, cam.pos + off + cam.R[2] * 10, fov=cam.fov,
                                                      roll=float(rng.normal(0, 0.8 * m)))
        return cam, blur

    def __call__(self, t): return self.voi_mo(t)[0]


def hai_nguoi(A, B, goc=20.0, co="trung_canh", nhin_len="ngang", co_nv=1.0):
    """Hai người nói chuyện (luật 180°: máy luôn ở một phía trục A-B). A, B: chân hai nhân vật. Trả Camera."""
    A = np.asarray(A, float); B = np.asarray(B, float); M = (A + B) / 2
    ab = B - A; dist = float(np.hypot(ab[0], ab[2]))
    huong = math.degrees(math.atan2(-ab[2], ab[0]))                # pháp tuyến của trục A-B (phía +)
    span = max(CO[co] * co_nv, dist * 1.25 * 16 / 9)                 # đủ rộng chứa cả hai
    return dat_may(M + np.array([0, MAT_Y * co_nv, 0]), huong, goc, span, nhin_len)


def qua_vai(nguoi_truoc, nguoi_sau, ben=1, co="can_trung", co_nv=1.0):
    """Máy sau vai `nguoi_truoc`, nhìn mặt `nguoi_sau`. ben = 1 vai phải, -1 vai trái."""
    A = np.asarray(nguoi_truoc, float); B = np.asarray(nguoi_sau, float)
    v = B - A; v[1] = 0; L = np.linalg.norm(v); v = v / (L + 1e-9); r = np.cross([0, 1, 0], v) * -1
    pos = A + np.array([0, 5.1 * co_nv, 0]) - v * 2.2 + r * ben * 1.3
    tgt = B + np.array([0, MAT_Y * co_nv - 0.35, 0])
    return Camera(pos, tgt, fov=FOV)


def kiem_khung(cam, anchors, ten="", phu_de=True):
    """Cảnh báo khung hình. anchors: dict từ character(anchors=...) hoặc {"head": (x,y,z)}.
    Trả list chuỗi; rỗng = ổn."""
    out = []; h, w = cam.h, cam.w
    hd = np.asarray(anchors["head"], float)
    (x, y), z = cam.project(hd)
    if z <= 0.3: return [f"{ten}: đầu nhân vật ở sau máy quay"]
    r = 0.75 * cam.fy / z                                              # bán kính đầu (px)
    if r < 0.3 * w and (x - r < 0.04 * w or x + r > 0.96 * w): out.append(f"{ten}: đầu sát mép trái/phải ({x / w:.0%})")
    if y - r * 1.4 < -0.01 * h: out.append(f"{ten}: đỉnh đầu/ vương miện bị cắt ({(y - r * 1.4) / h:.0%})")
    if y + r > h: out.append(f"{ten}: mặt ra ngoài khung dưới")
    if phu_de and PHU_DE[0] * h < y < PHU_DE[1] * h: out.append(f"{ten}: mặt nằm trong vùng phụ đề ({y / h:.0%})")
    if r > 0.12 * h and not (0.3 * h < y < 0.5 * h): out.append(f"{ten}: cận mặt nhưng mắt ở {y / h:.0%} (nên ~40%)")
    return out
