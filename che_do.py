"""che_do.py - chọn làm video cho Việt Nam hay châu Âu. Các file khác đọc chế độ từ đây.

    python3 che_do.py          # hỏi: 1) Việt Nam  2) Châu Âu, rồi lưu vào che_do.txt
    python3 che_do.py vn       # đặt luôn Việt Nam   (eu = châu Âu)
    python3 che_do.py xem      # in chế độ đang dùng

Thứ tự đọc: biến môi trường CHE_DO=vn|eu → file che_do.txt (cạnh file này) → hỏi (nếu chạy trong terminal).
Chưa chọn mà không hỏi được (chạy nền, không có terminal) thì dừng và báo cần chọn trước.
che_do.txt không đưa lên repo (.gitignore), nên mỗi lần lấy repo về sẽ được hỏi lại.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "che_do.txt")

CHE_DO = {
    "vn": dict(
        ten="Việt Nam",
        ngon_ngu="vi",
        toc_giong=1.15,                 # giọng tăng tốc 1.15x, cao giọng theo
        toc_nhac=1.15,                  # nhạc tăng tốc 1.15x, cao giọng theo
        nhac=os.path.join(HERE, "assets", "numbers.mp3"),
        mo_dau=["Ở thế giới này,", "Ở cái xã hội này,", "Ở cái cuộc sống này,", "Ở thị trấn này,"],
        anh_sang="day",
    ),
    "eu": dict(
        ten="Châu Âu",
        ngon_ngu="en",
        toc_giong=1.0,                  # giọng tiếng Anh giữ tốc độ gốc (chậm, trầm hợp không khí rùng rợn)
        toc_nhac=1.0,
        nhac=os.path.join(HERE, "assets", "numbers.mp3"),         # người dùng chọn: châu Âu cũng dùng nhạc Numbers (tốc độ gốc)
        mo_dau=["In this town,", "In this world,", "In this house,", "In this school,", "In this city,"],
        anh_sang="night",
    ),
}
TEN_GOI = {"vn": "vn", "viet": "vn", "vietnam": "vn", "1": "vn", "eu": "eu", "chau_au": "eu", "europe": "eu", "en": "eu", "2": "eu"}


def _chuan(x):
    return TEN_GOI.get(re.sub(r"[\s-]+", "_", (x or "").strip().lower()))


def luu(ma):
    open(FILE, "w", encoding="utf-8").write(ma + "\n")


def hoi():
    print("Làm video cho:\n  1) Việt Nam  (lời Việt, nhạc Numbers, giọng 1.15x)\n  2) Châu Âu   (lời Anh, nhạc nền rùng rợn, giọng gốc)")
    while True:
        ma = _chuan(input("Chọn 1 hoặc 2: "))
        if ma:
            luu(ma); print("Đã chọn:", CHE_DO[ma]["ten"]); return ma
        print("Gõ 1 (Việt Nam) hoặc 2 (Châu Âu).")


def ma_hien_tai(cho_hoi=True):
    ma = _chuan(os.environ.get("CHE_DO"))
    if ma: return ma
    if os.path.exists(FILE):
        ma = _chuan(open(FILE, encoding="utf-8").read())
        if ma: return ma
    if cho_hoi and sys.stdin and sys.stdin.isatty():
        return hoi()
    raise SystemExit("CHƯA CHỌN CHẾ ĐỘ: hỏi người dùng làm video cho Việt Nam hay châu Âu, "
                     "rồi chạy `python3 che_do.py vn` hoặc `python3 che_do.py eu` (hoặc đặt CHE_DO=vn|eu).")


def lay(cho_hoi=True):
    """dict cấu hình của chế độ đang dùng (có thêm khóa 'ma')."""
    ma = ma_hien_tai(cho_hoi); return dict(CHE_DO[ma], ma=ma)


# ---- đếm âm tiết để chia thời gian giọng / phụ đề ----

def _tu(text):
    return [w for w in re.sub(r"[*/|]", " ", text).split() if any(c.isalnum() for c in w)]


def am_tiet_anh(w):
    """Ước lượng số âm tiết một từ tiếng Anh (nhóm nguyên âm, trừ 'e' câm). Số viết bằng chữ số tính theo độ dài."""
    w = re.sub(r"[^a-z0-9]", "", w.lower())
    if not w: return 0
    if w.isdigit(): return max(1, min(6, len(w) + (1 if len(w) > 2 else 0)))
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and n > 1: n -= 1
    if w.endswith("ed") and n > 1 and not re.search(r"[td]ed$", w): n -= 1                 # closed, knocked: -ed câm
    if w.endswith("es") and n > 1 and not re.search(r"(s|x|z|ch|sh|ge|ce)es$", w): n -= 1   # times: -es câm
    if w.startswith("some") and len(w) > 4 and n > 1: n -= 1                                 # somebody, something: 'e' câm
    return max(1, n)


def am_tiet(text, ma=None):
    """Số âm tiết của một câu: tiếng Việt mỗi chữ 1 âm tiết; tiếng Anh ước lượng theo từng từ."""
    ma = ma or ma_hien_tai()
    tu = _tu(text)
    if CHE_DO[ma]["ngon_ngu"] == "vi": return max(1, len(tu))
    return max(1, sum(am_tiet_anh(w) for w in tu))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        if sys.stdin.isatty(): hoi()
        else: c = lay(cho_hoi=False); print("Chế độ:", c["ten"], f"({c['ma']})")
    elif a[0] == "xem":
        try: c = lay(cho_hoi=False); print("Chế độ:", c["ten"], f"({c['ma']})")
        except SystemExit as e: print(e)
    else:
        ma = _chuan(a[0])
        if not ma: raise SystemExit("Dùng: python3 che_do.py [vn|eu|xem]")
        luu(ma); print("Đã chọn:", CHE_DO[ma]["ten"])
