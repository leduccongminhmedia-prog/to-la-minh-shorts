"""dien.py - diễn xuất tự động: chớp mắt.

    import dien
    P += minh(base, expr="smile", blink=dien.chop(t_video))
    P += npc(base, look="ban_than", blink=dien.chop(t_video, seed=2))   # mỗi nhân vật một seed

t_video là giây tính từ đầu video (START[k] + t trong cảnh), không phải giây trong cảnh.
Không có miệng nhép theo giọng: kênh dùng giọng kể ngôi thứ nhất ở ngoài khung, miệng để theo biểu cảm (expr).
"""
import re, numpy as np


def chop(t, seed=0, chu_ky=(2.2, 4.8), dai=0.14):
    """Chớp mắt tự nhiên: 0 (mở) / 0.5 / 1 (nhắm). Mỗi nhân vật dùng seed khác để không chớp cùng lúc."""
    rng = np.random.default_rng(1000 + seed)
    moc = np.cumsum(rng.uniform(*chu_ky, 64)) - rng.uniform(0, chu_ky[0])
    if rng.random() < 0.5: moc = np.sort(np.concatenate([moc, moc[::5] + 0.3]))   # thỉnh thoảng chớp đôi
    d = t - moc[np.searchsorted(moc, t) - 1] if np.searchsorted(moc, t) > 0 else 99
    if d < 0 or d > dai: return 0.0
    u = d / dai
    return 1.0 if 0.25 < u < 0.7 else 0.5


# ------------------------------------------------------------------ biểu cảm đổi theo tình huống
def mat(t, lich, seed=0):
    """Biểu cảm theo lịch trong một cảnh / cả video + chớp mắt tự nhiên. lich = [(giây, biểu cảm), ...] theo cùng
    thang giờ với t. Lúc đổi biểu cảm mắt chớp nửa nhịp (~0,1 giây) cho tự nhiên, không bị "nhảy mặt".
        P += cd.minh_dong(M0, "dung_tho", t, **dien.mat(T, [(0, "smile"), (1.2, "shocked"), (2.0, "panic")]))
    """
    lich = sorted(lich); expr = lich[0][1]; doi = None
    for g, e in lich:
        if t >= g: expr = e; doi = g
    b = chop(t, seed)
    if doi is not None and doi > lich[0][0] and -0.04 <= t - doi < 0.06: b = max(b, 0.5)
    return dict(expr=expr, blink=b)


# từ khóa trong lời kể -> biểu cảm gợi ý (đọc từ trên xuống, gặp từ đầu tiên thì lấy)
TU_KHOA_MAT = [
    (("buồn ngủ", "ngáp"), "yawn"), (("buồn nôn",), "sick"), (("khóc to", "gào khóc", "nức nở"), "bawling"),
    (("điên tiết", "tức điên", "sôi máu", "phát điên"), "furious"), (("tức", "giận", "cáu", "bực mình"), "angry"),
    (("bực", "phiền", "khó chịu"), "annoyed"), (("hoảng", "cuống", "chạy mất dép", "loạn"), "panic"),
    (("kinh hoàng", "khiếp", "rợn"), "terrified"), (("sợ", "run"), "scared"), (("lo lắng", "lo"), "worried"),
    (("choáng", "chóng mặt", "quay cuồng", "xỉu"), "dizzy"), (("sốc", "đứng hình", "chết lặng"), "shocked"),
    (("không ngờ", "bất ngờ", "ngạc nhiên", "hóa ra", "bỗng", "đột nhiên"), "surprised"),
    (("yêu", "mê", "thích quá", "crush"), "love"), (("ngưỡng mộ", "thần tượng", "lấp lánh"), "starstruck"),
    (("phấn khích", "háo hức", "tuyệt vời"), "excited"), (("ngại", "xấu hổ", "đỏ mặt", "thẹn"), "blush"),
    (("gượng", "lúng túng", "toang"), "awkward"), (("khóc to", "gào khóc", "nức nở"), "bawling"),
    (("xúc động", "rưng rưng", "cảm động"), "teary"), (("khóc",), "crying"), (("buồn", "tủi", "cô đơn"), "sad"),
    (("thất vọng", "chán"), "disappointed"), (("âm mưu", "kế hoạch", "cười gian", "lừa"), "evil"),
    (("cạn lời", "hết nói", "bó tay"), "deadpan"), (("lườm", "nhìn chằm chằm"), "glare"),
    (("ngủ",), "sleepy"), (("đói", "thèm"), "hungry"), (("ngon",), "yum"), (("bối rối", "khó hiểu", "sao lại"), "confused"),
    (("nghi ngờ", "có thật không", "nghi"), "doubt"), (("suy nghĩ", "nghĩ mãi", "tự hỏi"), "thinking"),
    (("nảy ra", "ý tưởng", "à ra thế", "hiểu rồi"), "idea"), (("thở phào", "may quá", "nhẹ nhõm"), "relieved"),
    (("tự hào", "giỏi", "chiến thắng", "thắng"), "proud"), (("dỗi", "giận dỗi", "hờn"), "pout"),
    (("mệt", "ốm", "say", "buồn nôn"), "sick"), (("ghê", "kinh tởm", "eo"), "disgusted"),
    (("quyết tâm", "nhất định", "phải làm"), "determined"), (("tự đắc", "dễ ợt", "chuyện nhỏ"), "smug"),
    (("cười", "hài", "vui quá"), "laugh"), (("vui", "hạnh phúc", "sướng"), "happy"),
]


def mat_theo_loi(loi, mac_dinh="smile"):
    """Gợi ý biểu cảm từ một câu lời kể (để lập lịch mặt cho từng cảnh). Chỉ là gợi ý: vẫn chọn lại theo ý câu."""
    s = loi.lower().replace("*", "")
    for tus, e in TU_KHOA_MAT:
        if any(re.search(r"(?<!\w)" + re.escape(tu) + r"(?!\w)", s) for tu in tus): return e
    return mac_dinh


# ------------------------------------------------------------------ nhìn đúng chỗ (luật: nhìn người đang nói, nhìn về phía sự việc)
def nhin(t, lich, dai=0.25):
    """Lịch nhìn theo thời gian, quay đầu mượt trong `dai` giây khi đổi chỗ nhìn. lich = [(giây, điểm), ...];
    điểm là (x, y, z), hàm t -> (x, y, z) (bám theo con vật đang chạy), hoặc None (nhìn thẳng). Trả dict(look_at=...):
        P += cd.minh_dong(M0, "dung_tho", t, **dien.nhin(t, [(0, dau_meo), (0.9, cam.pos)]))
    Gợi ý: hai người nói chuyện thì nhìn đầu nhau (anchors["head"]); có tiếng động / con vật chạy tới thì quay về phía đó
    ngay lúc sự việc xảy ra; câu chốt cạn lời thì nhìn thẳng máy (cam.pos)."""
    lich = sorted(lich, key=lambda a: a[0])
    def P(d, tt):
        if d is None: return None
        return np.asarray(d(tt) if callable(d) else d, float)
    cur = P(lich[0][1], t); prev = None; t_doi = None
    for i, (g, d) in enumerate(lich):
        if t >= g:
            prev = P(lich[i - 1][1], t) if i > 0 else None; cur = P(d, t); t_doi = g if i > 0 else None
    if t_doi is not None and prev is not None and cur is not None and t - t_doi < dai:
        u = (t - t_doi) / dai; u = u * u * (3 - 2 * u); cur = prev + (cur - prev) * u
    return {} if cur is None else dict(look_at=tuple(cur))
