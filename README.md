# Tớ Là Minh – Shorts người hộp

Kho code và tài nguyên của kênh "Tớ Là Minh" (repo đang để Public). Quy trình đầy đủ: `SKILL.md`.

- `ep_mau.py` – khuôn một tập (clip mẫu 10 giây: Minh, mèo, chó dưới tuyết), dựng song song, ghép
- `cam.py` – máy quay theo tên cỡ cảnh (toàn cảnh … cận mặt) + kiểu máy (đẩy vào, trượt, kéo ra, giật zoom, rung), kiểm tra khung
- `chuyen_dong.py` – ~50 động tác + 9 tư thế gọi bằng tên, đồ cầm tay, đặt tay vào một điểm
- `dong_vat.py` – 15 con vật kiểu khối, mỗi con 12 động tác
- `hieu_ung.py` – tuyết, mưa, lá rơi, nắng lóa, khói bụi, nổ, lấp lánh, dấu ?/!/tim/zzz, mồ hôi, nước mắt, vạch tốc độ; người tuyết, thông tuyết
- `ghep_giong.py` – file giọng + lời đọc → giọng đặt đúng cảnh + phụ đề + báo cáo
- `hoan_thien.py` – hình + phụ đề + giọng + hiệu ứng + nhạc Numbers → video cuối
- `kiem_tra.py` – kiểm tra tự động trước khi giao (cả khung hình)
- `dien.py` – chớp mắt tự nhiên, lịch đổi biểu cảm theo tình huống `mat()`, gợi ý biểu cảm từ lời kể `mat_theo_loi()` (giọng kể ngôi thứ nhất nên miệng không nhép)
- `rbx3d.py` – bộ dựng 3D kiểu Roblox, đồ họa chân thật (`REAL=1`), nhân vật `minh()` / `character()` có tư thế (khuỷu, gối, cúi, ngồi, nằm, nhìn theo điểm, cầm đồ)
- `nhanvat.py` – nhân vật phụ `npc()` + 19 nhân vật dựng sẵn (`CAST`)
- `bando.py` – bối cảnh dựng sẵn + ~50 đạo cụ
- `sfx.py` – ~125 hiệu ứng tổng hợp (có tiếng gà, heo, ngựa, cừu, cáo…) + 127 âm thật
- `hieu_ung_chu.py`, `subs.py` – chữ bật ra; phụ đề 1 dòng ≤4 chữ, từ khóa đỏ mận
- `xem_thu.py` – vẽ bảng tra: `nhan_vat`, `ban_do`, `mat`, `dong_tac`, `dong_vat`, `hieu_ung`, `co_canh`
- `nhap_sfx_that.py` – nhập thêm âm thật từ repo GitHub
- `assets/` – nhạc `numbers.mp3` (không phải của kênh), bảng ảnh `bang_*.jpg`, `sfx/`, `sfx_that/` (nguồn và giấy phép trong `NGUON.md`, `giay_phep/`)
