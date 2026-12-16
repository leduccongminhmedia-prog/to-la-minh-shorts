# Tớ Là Minh – Shorts người hộp

Kho code và tài nguyên của kênh "Tớ Là Minh" (repo đang để Public). Quy trình đầy đủ: `SKILL.md`.

**Mỗi tập chọn chế độ trước:** `python3 che_do.py` (hỏi 1 = Việt Nam, 2 = Châu Âu) hoặc `python3 che_do.py vn|eu`.
Việt Nam: lời Việt, giọng + nhạc Numbers 1.15x. Châu Âu: lời Anh, giọng tốc độ gốc, nhạc nền rùng rợn tự làm.

- `che_do.py` – chọn chế độ Việt Nam / châu Âu; lưu ở `che_do.txt` (không đưa lên repo)
- `lam_nhac_kinh_di.py` – tự tổng hợp nhạc nền rùng rợn lặp vòng `assets/nhac_kinh_di.flac` (không bản quyền)
- `ep_mau.py` – khuôn một tập (clip mẫu 10 giây: Minh, mèo, chó dưới tuyết), dựng song song, ghép
- `cam.py` – máy quay theo tên cỡ cảnh (toàn cảnh … cận mặt) + kiểu máy (đẩy vào, trượt, kéo ra, giật zoom, rung), kiểm tra khung
- `chuyen_dong.py` – ~50 động tác + 9 tư thế gọi bằng tên, đồ cầm tay, đặt tay vào một điểm
- `dong_vat.py` – 15 con vật kiểu khối, mỗi con 12 động tác
- `hieu_ung.py` – tuyết, mưa, lá rơi, nắng lóa, khói bụi, nổ, lấp lánh, dấu ?/!/tim/zzz, mồ hôi, nước mắt, vạch tốc độ; người tuyết, thông tuyết
- `ghep_giong.py` – file giọng + lời đọc → giọng đặt đúng cảnh + phụ đề + báo cáo
- `hoan_thien.py` – hình + phụ đề + giọng + hiệu ứng + nhạc Numbers → video cuối
- `kiem_tra.py` – kiểm tra tự động trước khi giao (cả khung hình)
- `giat.py` – luật chống GIẬT: đo hông/đầu mọi nhân vật theo từng khung, báo chỗ đổi vận tốc đột ngột và nguyên nhân (`python3 epN.py giat`)
- `dien.py` – chớp mắt tự nhiên, lịch đổi biểu cảm theo tình huống `mat()`, gợi ý biểu cảm từ lời kể `mat_theo_loi()` (giọng kể ngôi thứ nhất nên miệng không nhép)
- `rbx3d.py` – bộ dựng 3D kiểu Roblox, đồ họa chân thật (`REAL=1`), nhân vật `minh()` / `character()` có tư thế (khuỷu, gối, cúi, ngồi, nằm, nhìn theo điểm, cầm đồ)
- `nhanvat.py` – nhân vật phụ `npc()` + 22 nhân vật dựng sẵn (`CAST`, có trẻ con); tóc, mũ, phụ kiện gắn chặt vào đầu
- `va_cham.py` – chống xuyên: người/con vật không lồng nhau, có khe hở, không đi xuyên nhà (render tự gọi)
- `kiem_hinh.py` – luật tự kiểm từng khung: che mặt, mặt tối, chân đất, ngồi ghế, tay chạm, chữ trên hình, thương hiệu thật
- `lien_mach.py` – luật kiểm cả tập: liền mạch qua cú cắt, nhân vật phụ giữ nguyên, âm khớp hình
- `dao_cu.py` – 45 đạo cụ dựng sẵn (sofa, tivi, tủ lạnh, xe máy, ATM, rương báu, trà sữa, UFO, tên lửa…) + 10 đồ cầm tay mới
- `tuong_phan.py` – luật không trùng màu: tự báo khi nhân vật hòa màu với bàn, tường, nền sát bên
- `hu_hong.py` – bản hỏng của mọi đạo cụ/nhà/xe (nứt, hư nặng, đổ nát) + cảnh đang sập
- `bando.py` – bối cảnh dựng sẵn + ~50 đạo cụ, nhà đúng tỉ lệ người (tầng 8,5 stud, cửa 7,4 stud)
- `sfx.py` – ~125 hiệu ứng tổng hợp (có tiếng gà, heo, ngựa, cừu, cáo…) + 127 âm thật
- `hieu_ung_chu.py`, `subs.py` – chữ bật ra; phụ đề 1 dòng ≤4 chữ, từ khóa đỏ mận
- `xem_thu.py` – vẽ bảng tra: `nhan_vat`, `ban_do`, `mat`, `dong_tac`, `dong_vat`, `hieu_ung`, `co_canh`, `tuoi`, `hong`, `dao_cu`, `cam_tay`
- `nhap_sfx_that.py` – nhập thêm âm thật từ repo GitHub
- `quai_vat.py` – quái vật từ mô hình 3D thật (`assets/quai_vat/*.glb`): `ke_bat_song` (Backrooms Signal), `smiler`, `poppy` (búp bê lên dây cót); 13 động tác, khung xương theo khúc
- `luoi.py`, `luoi_c.c` – vẽ lưới tam giác cho mô hình .glb, có texture theo UV (cắt tia bằng C, tự biên dịch lần đầu, cần gcc)
- `mo_hinh.py` – nạp mô hình .glb tĩnh (bối cảnh, đồ vật); `bando.BACKROOMS()` = Backrooms Level 0 (`assets/boi_canh/`, kèm bản .rbxmx cho Roblox Studio)
- `assets/` – nhạc `numbers.mp3` (không phải của kênh), `nhac_kinh_di.flac` (tự làm), bảng ảnh `bang_*.jpg`, `sfx/`, `sfx_that/` (nguồn và giấy phép trong `NGUON.md`, `giay_phep/`)
