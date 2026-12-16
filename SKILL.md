---
name: "nguoi-hop-story-shorts"
description: "Làm video Shorts dọc kể chuyện người hộp kiểu Roblox cho kênh Tớ Là Minh bằng Python: ~50 động tác, 15 con vật, 46 biểu cảm, nhân vật không xuyên nhau/xuyên nhà, không trùng màu với đồ vật, trẻ con thu nhỏ theo tuổi, đồ hỏng khác hẳn đồ lành, máy quay theo cỡ cảnh, giọng kể ngôi thứ nhất, không đoạn kết; mỗi tập chọn chế độ Việt Nam (lời Việt, nhạc Numbers) hoặc châu Âu (lời Anh, kinh dị hồi hộp, nhạc nền tự làm)."
---

# Người hộp 3D Story Shorts

Dùng khi Minh (kênh "Tớ Là Minh") muốn làm hoặc làm tiếp một video kể chuyện 9:16 với **người hộp giống Roblox**, dựng 3D bằng Python (numpy + OpenCV, ffmpeg). Làm trong Roblox Studio thì dùng skill `roblox-shorts-studio`. Trả lời tiếng Việt, ngắn gọn (người dùng hay xem trên điện thoại).

## 0. Lấy file từ repo (đầu mỗi tập)

```
git clone --depth 1 https://github.com/leduccongminhmedia-prog/to-la-minh-shorts.git tlm && cd tlm
```
Làm việc **ngay trong thư mục `tlm`**. Sửa code thì gửi file (hoặc zip) cho người dùng đưa lên repo (phiên này không đẩy lên GitHub được).

## 0a. Chọn chế độ: Việt Nam hay châu Âu (BẮT BUỘC, đầu mỗi tập)

Trước kịch bản, **hỏi người dùng** (AskUserQuestion, 2 lựa chọn): *"Video này làm cho Việt Nam hay châu Âu?"*. Tin nhắn đã nói rõ thì không hỏi lại. Rồi chạy trong `tlm`:
```
python3 che_do.py vn     # Việt Nam
python3 che_do.py eu     # châu Âu
```
Lựa chọn lưu ở `che_do.txt` (không đưa lên repo, nên lần lấy repo sau sẽ hỏi lại). Chưa chọn thì `ghep_giong.py`, `hoan_thien.py`, `kiem_tra.py`, `epN.py` dừng và báo "CHƯA CHỌN CHẾ ĐỘ"; chạy trong terminal thì tự hỏi 1/2. Đặt `CHE_DO=vn|eu` để ghi đè một lệnh. Trong `epN.py` có sẵn `CD` (cấu hình chế độ), `CD["anh_sang"]` là ánh sáng gợi ý.

| | Việt Nam (`vn`) | Châu Âu (`eu`) |
|---|---|---|
| Lời, phụ đề, chữ trên hình | Tiếng Việt có dấu | Tiếng Anh |
| Mở đầu (BẮT BUỘC 1) | "Ở thế giới này, …", "Ở cái xã hội này, …", "Ở cái cuộc sống này, …", "Ở thị trấn này, …" | "In this town, …", "In this world, …", "In this house, …", "In this school, …", "In this city, …" |
| Giọng | 1.15x cao giọng theo | Tốc độ gốc (chậm, trầm) |
| Nhạc | `numbers.mp3` 1.15x | `nhac_kinh_di.flac` (tự tổng hợp, không bản quyền), tốc độ gốc |
| Thể loại | Hài, luật lạ | Luật lạ + rùng rợn hồi hộp |
| Đếm âm tiết (chia giọng/phụ đề) | Mỗi chữ 1 âm tiết | Ước lượng tiếng Anh |
| Ánh sáng gợi ý | `day` | `night` / `indoor` |
| Tiêu đề, mô tả, hashtag | Tiếng Việt | Tiếng Anh |

**Riêng châu Âu:**
- Rùng rợn kiểu hồi hộp: tiếng động lạ, thứ gì đó sau lưng, đèn chập chờn, cửa tự mở, cú lật bất ngờ. **Không máu me, không cảnh ghê** (giữ quảng cáo); không làm kiểu trẻ con.
- Đêm và trong nhà vẫn phải thấy rõ mặt (BẮT BUỘC 17): đặt nhân vật gần đèn, thêm `light=`.
- Mỗi tập luật lạ, bối cảnh, cú lật **khác hẳn** nhau; không chỉ thay lời trên cùng một khuôn.
- Chỉ dùng nhạc nền của repo hoặc nhạc người dùng tự có quyền dùng; không lấy nhạc ngoài. Muốn nhạc khác cho series mới: `python3 lam_nhac_kinh_di.py --seed <số> --tong <A|C|D|E…>` (ghi đè `assets/nhac_kinh_di.flac`, hoặc `--ra` file khác rồi `hoan_thien.py --nhac`).
- Câu tiếng Anh ngắn, từ dễ; từ khóa đỏ mận vẫn đánh `*từ*`.

| File | Dùng làm gì |
|---|---|
| `che_do.py` | **Chọn chế độ** Việt Nam / châu Âu (mục 0a); các file khác đọc cấu hình từ đây |
| `lam_nhac_kinh_di.py` | Tự tổng hợp nhạc nền rùng rợn lặp vòng cho chế độ châu Âu |
| `ep_mau.py` | **Khuôn một tập** (clip mẫu 10 giây Minh + mèo + chó dưới tuyết). Chép thành `epN.py` |
| `cam.py` | Máy quay theo **tên cỡ cảnh** + kiểu máy, tự đặt mắt ở 40%, `kiem_khung()` (mục A2) |
| `chuyen_dong.py` | **~50 động tác + 9 tư thế** gọi bằng tên, đồ cầm tay, đặt tay vào điểm (mục B3) |
| `dong_vat.py` | **15 con vật**, mỗi con 12 động tác (mục B4) |
| `hieu_ung.py` | Tuyết, mưa, lá rơi, nắng lóa, khói bụi, nổ, lấp lánh, ?/!/tim/zzz, mồ hôi, nước mắt, vạch tốc độ; cảnh tuyết 3D (mục B5) |
| `rbx3d.py` | Bộ dựng 3D: hình khối, vật liệu, ánh sáng, `minh()`, `character()` (có tư thế), mặt, `zoom_blur()` |
| `dien.py` | Chớp mắt `chop()` |
| `ghep_giong.py` / `hoan_thien.py` / `kiem_tra.py` | Ghép giọng + phụ đề (C) / video cuối (D) / kiểm tra tự động (F) |
| `nhanvat.py`, `bando.py` | 22 nhân vật phụ `CAST` (B6, có trẻ con), bối cảnh + ~50 đạo cụ, nhà đúng tỉ lệ người (B7) |
| `va_cham.py` | **Chống xuyên**: người/con vật không lồng nhau, luôn có khe hở, không đi xuyên nhà; `render()` tự gọi (B9) |
| `hu_hong.py` | **Bản hỏng** của mọi đạo cụ/nhà/xe, 3 mức + cảnh đang sập (B10) |
| `kiem_hinh.py` | **Luật tự kiểm từng khung**: che mặt, mặt tối, chân đất, ngồi ghế, tay chạm, chữ trên hình, thương hiệu thật (B13) |
| `lien_mach.py` | **Luật kiểm cả tập**: liền mạch qua cú cắt, nhân vật phụ giữ nguyên, âm khớp hình (B14) |
| `dao_cu.py` | **45 đạo cụ dựng sẵn** (trong nhà, đường phố, tiền/cửa hàng, đồ ăn, trường học, kỳ ảo) + 10 đồ cầm tay mới (B12) |
| `tuong_phan.py` | **Không trùng màu**: đo trên ảnh xem nhân vật có hòa màu với đồ vật/nền/người sát bên; `render()` tự gọi (B11) |
| `sfx.py` | ~125 hiệu ứng tổng hợp + 127 âm thật, `sfx.mix()` (B8) |
| `subs.py`, `hieu_ung_chu.py`, `xem_thu.py` | Phụ đề; chữ/emoji bật ra; bảng xem thử |
| `giangho/` | **4 nhân vật giang hồ mạng** dựng sẵn (Huấn Hoa Hòe, Khá Quá Nhỉ, Phú Loe, Trường Nhỏ; tên hư cấu): xăm quấn kín tay, vòng cổ, trang sức 3D, tiểu sử từng người (B6b) |
| `quai_vat.py` | **Quái vật từ mô hình 3D thật** (`assets/quai_vat/*.glb`): `ke_bat_song`, `smiler`, `poppy`; khung xương theo khúc, 13 động tác (mục B15) |
| `luoi.py`, `luoi_c.c` | Vẽ lưới tam giác (`shape="mesh"`) cho mô hình .glb, có texture theo UV; C tự biên dịch lần đầu (cần gcc) |
| `mo_hinh.py` | Nạp mô hình .glb tĩnh (bối cảnh, đồ vật) thành Part lưới có texture; `bando.BACKROOMS()` dùng nó |
| `assets/` | `numbers.mp3`, **bảng tra bằng ảnh** `bang_*.jpg`, `sfx/`, `sfx_that/`, `quai_vat/` (mô hình .glb + ảnh 6 góc) |

Người dùng đã biết rủi ro bản quyền của `numbers.mp3` và `assets/sfx_that/` khi repo công khai và tự quyết giữ; không nhắc lại. Không đưa giọng chưa đăng, mật khẩu, khóa API lên repo.

## Bảng tra bằng ảnh (xem trước khi chọn)

| Ảnh | Có gì |
|---|---|
| `assets/bang_chuyen_dong.jpg` | Mọi động tác + tư thế của `chuyen_dong.py`, có tên dưới mỗi ô |
| `assets/bang_dong_vat.jpg` | 15 con vật cạnh Minh (đúng tỉ lệ) + 12 động tác của chó |
| `assets/bang_hieu_ung.jpg` | Mọi hiệu ứng của `hieu_ung.py` trên cùng một cảnh |
| `assets/bang_co_canh.jpg` | 6 cỡ cảnh của `cam.py` (+ máy cao / thấp), có vạch mắt 40% và vùng phụ đề |
| `assets/bang_dao_cu.jpg` | 45 đạo cụ của `dao_cu.py`, mỗi món cạnh Minh để thấy tỉ lệ |
| `assets/bang_cam_tay.jpg` | Minh cầm từng đồ cầm tay (13 cũ + 10 mới) |
| `assets/bang_tuoi.jpg` | 6 cỡ tuổi (em bé → người lớn to) đứng trước cửa nhà |
| `assets/bang_hong.jpg` | Nhà, cửa hàng, ô tô, cây/đèn/ghế: LÀNH và HỎNG 0,3 / 0,6 / 1,0 + nhà đang sập |
| `assets/bang_quai_vat.jpg` | 2 quái vật × 10 động tác, Minh đứng cạnh để thấy tỉ lệ |
| `assets/bang_nhan_vat.jpg`, `bang_ban_do.jpg`, `bang_bieu_cam_minh.jpg`, `bang_bieu_cam_d.jpg` | Nhân vật phụ, bối cảnh, 46 biểu cảm của Minh (tên Anh / Việt), biểu cảm mặt tròn |

## BẮT BUỘC (kiểm tra trước khi giao)

1. **Mở đầu**: câu đầu bắt đầu bằng một câu mở đầu của chế độ (mục 0a; Việt Nam: **"Ở thế giới này, …"**, **"Ở cái xã hội này, …"**, **"Ở cái cuộc sống này, …"**, **"Ở thị trấn này, …"**; châu Âu: **"In this town, …"**, …), nêu luật lạ ngay trong câu. Mở đầu khác thì sửa và báo.
2. **Không có đoạn kết logo, không câu kêu gọi follow ở cuối**: video kết thúc ngay ở cú lật.
3. **Nhạc theo chế độ** luôn có (`hoan_thien.py` tự chọn): Việt Nam = Numbers 1.15x cao giọng theo; châu Âu = `nhac_kinh_di.flac` tốc độ gốc. Không thay nhạc khác.
4. **Giọng đọc theo chế độ** (`ghep_giong.py` tự làm): Việt Nam 1.15x cao giọng theo (`asetrate`); châu Âu giữ tốc độ gốc.
5. **Phụ đề**: 1 dòng, ≤4 chữ, từ khóa **đỏ mận (206, 32, 82)**, y ≈ 1240, **không dấu câu**. Không dùng chữ vàng.
6. **Đồ họa chân thật, không chói**: `REAL=1` (mặc định). Không tăng độ rực, không bloom mạnh. Tuyết: `Lighting("snow")` + `ground="Snow"`.
7. **Nhân vật chính luôn là `minh()`** (hoặc `cd.minh_dong()`), cậu bé bình thường, dễ đồng cảm, trang phục cố định: **đầu trọc chỉ có một sợi tóc xoăn trên đỉnh** (`hair_style="mot_soi"`), áo khoác đỏ gạch mở khóa (`outfit="jacket"`), áo phông trắng ngà bên trong, quần jean xanh, giày trắng, ba lô xanh rêu đeo sau lưng (`balo=`), tay chân khối vuông. Không mũ, không vương miện, không logo. Không đổi trang phục, không logo Roblox.
8. **Nhân vật sống**: mỗi cảnh có động tác (không đứng đơ: tối thiểu `dung_tho`); **không nhép miệng theo lời**: giọng là Minh kể chuyện ngôi thứ nhất ở ngoài khung, nên không truyền `talk`, miệng để theo biểu cảm (`expr`); mọi nhân vật `blink=dien.chop(T, seed=…)`; **biểu cảm đổi theo tình huống** (mục B2a): mỗi nhịp truyện, mỗi câu chốt, mỗi phản ứng với sự việc đều đổi mặt, không để Minh cười mỉm cả tập.
9. **Hiệu ứng âm thanh** có trong mọi video (B8); con vật xuất hiện thì có tiếng kêu (`dv.TIENG`).
10. **Không xuyên, đúng tỉ lệ** (B9): nhân vật không lồng vào nhau, luôn cách nhau một khe; không đi xuyên nhà, cây, xe; nhân vật luôn nhỏ hơn nhà (dùng nhà của `bando.py`, cửa 7,4 stud). Sheet có dòng "bị đẩy … stud" thì dời vị trí gốc theo số in ra.
11. **Truyện có trẻ con** → nhân vật trẻ con phải nhỏ hẳn: `tuoi="tre_em"` / `"tre_nho"` / `"em_be"` (không chỉnh `scale` tay). Minh là trẻ con trong truyện thì `minh(..., tuoi="tre_em")`.
12. **Hỏng phải khác hẳn lành** (B10): đồ hỏng luôn dựng bằng `hu_hong.lam_hong()`; không làm "hỏng" bằng cách chỉ đổi màu hay nghiêng nhẹ.
13. **Tóc, mũ, phụ kiện dính vào đầu**: luôn dùng `minh()`, `npc()`, `cd.*_dong()`. Đồ tự thêm lên đầu/thân thì truyền `head_extra=` / `body_extra=` / `root_extra=` (B2), không cộng Part rời vào danh sách.
14. **Không trùng màu** (B11): nhân vật và con vật phải tách hẳn khỏi thứ ngay sát quanh nó trên hình (bàn, quầy, tường sau lưng, cửa, người tuyết, người khác). Áo trắng/kem thì sau lưng là gỗ, gạch, màu đậm; Minh áo đỏ gạch, đầu trọc màu da (một sợi tóc): sau lưng không để tường/đồ đỏ cam hay màu kem sát đầu, đêm có đèn gần. Sheet báo "TRÙNG MÀU (phải sửa)" thì phải sửa trước khi dựng; "hơi trùng màu" thì xem lại khung đó.
15. **Đạo cụ lấy từ thư viện** (B12): cần đồ vật thì tìm trong `dao_cu.py` / `bando.py` trước; chưa có thì viết thêm vào `dao_cu.py` (không dựng tạm trong `epN.py`), giữ tỉ lệ 1 m ≈ 3,1 stud.
16. **Không che mặt** (B13): mặt Minh không bị cây, cột, người, con vật che giữa máy và mặt (báo khi che ≥ 35%).
17. **Mặt đủ sáng** (B13): đêm, trong nhà, ngược nắng thì mặt vẫn phải rõ (đứng gần đèn, thêm `light=`, máy cùng phía nắng).
18. **Chân chạm đất, ngồi chạm ghế** (B13): không lơ lửng, không lún (đường 0,2; vỉa hè 0,6; trong nhà 0); ngồi ghế dùng `them=cd.ngoi_len(độ cao mặt ghế)`.
19. **Nhìn đúng chỗ**: nói chuyện thì nhìn nhau, có tiếng động / con vật chạy tới thì quay về phía đó đúng lúc, câu chốt cạn lời thì nhìn máy: `**dien.nhin(t, [(giây, điểm), …])`.
20. **Liền mạch qua cú cắt** (B14): đồ đang cầm, đồ đã hỏng, ánh sáng, vị trí đứng giữ nguyên giữa hai cảnh liền nhau.
21. **Tay chạm đồ thật** (B13): đẩy, kéo, cầm, gõ thì tay chạm vật (dời người sát vật hoặc `them=cd.tay_toi(điểm)`).
22. **Nhân vật phụ giữ nguyên cả tập** (B14): cùng một người thì cùng `look`, cùng `tuoi` từ đầu tới cuối.
23. **Không thương hiệu thật**: không logo, tên hãng, quán thật, nhân vật có bản quyền, người thật trên biển hiệu / màn hình (máy báo ngay khi tạo chữ); tự đặt tên.
24. **Chữ trên hình đọc được**: biển, màn hình quan trọng chữ cao ≥ 30 px trên khung 1080×1920, đúng ngôn ngữ của chế độ (Việt Nam: tiếng Việt có dấu; châu Âu: tiếng Anh), không nằm vùng phụ đề (55–74%).
25. **Âm khớp hình** (B14): tiếng bước chân, tiếp đất, ngã, vỗ tay, búa đập lệch khung va chạm không quá 2 khung; đặt bằng `cd.am_thanh(T0, động_tác)`.
26. **Động tác thật**: dùng động tác của `chuyen_dong.py` (bàn chân bám đất, không trượt, không lơ lửng, có dồn trọng tâm và chuyển động nhỏ khi đứng); muốn nhân vật dịch chỗ thì dùng động tác đi/chạy/đẩy (`_tien` tự khớp bước chân), không kéo `base` trượt bằng tay khi chân đứng yên.
27. **Không giật** (B16): `python3 epN.py giat` (sheet và render tự gọi) phải in "giật: không có". Đổi động tác trong một cảnh luôn dùng tuple `(cũ, mới, giây)` (con vật cũng vậy: `dong=("chay", "ngoi", giây)`), không viết `"chay" if t < 1 else "dung"`; vị trí, góc quay, yaw đổi theo t thì nội suy êm (`cd._ez`), không đổi bậc thang; người đi tới người khác thì dừng trước mặt, không đi thẳng vào nhau.

## Nguyên tắc

- Truyện phải mới: giữ được *ý tưởng* từ video mẫu, nhưng nhân vật, tình huống, lời, kết phải khác. Video mẫu kênh khác: nhắc rủi ro reup một lần.
- Giọng do người dùng làm (ElevenLabs; Việt Nam: "Nhật Phong"; châu Âu: giọng tiếng Anh người dùng chọn). Mình không nghe được: căn theo khoảng lặng, đo bằng `kiem_tra.py`, nhờ người dùng nghe câu lệch.

## Quy trình một tập (tạo task list)

0. **Hỏi chế độ** Việt Nam / châu Âu và chạy `che_do.py` (mục 0a).
1. **Kịch bản + danh sách cảnh** (A), viết bằng ngôn ngữ của chế độ. Người dùng nói "làm luôn" thì làm luôn.
2. Lấy repo, chép `ep_mau.py` → `epN.py`, viết cảnh mới: chọn động tác/con vật/hiệu ứng/cỡ cảnh **theo tên** từ bảng ảnh.
3. **Xem thử** 10–20 khung: `SCALE=0.3 SRES=768 python3 epN.py sheet k:t …` — lệnh in luôn kiểm cả tập (liền mạch, nhân vật phụ, âm khớp hình, **GIẬT**) và cảnh báo từng khung (khung, xuyên, trùng màu, che mặt, mặt tối, chân đất, ngồi ghế, tay chạm, chữ). Mọi dòng "phải sửa" sửa hết trước khi dựng. Sửa lún/lơ lửng, che mặt, cắt đầu, quay lưng, con vật che người, vị trí bị đẩy.
4. **Bản xem nhanh**: `TAG=nhap FPS=24 SCALE=0.25 SRES=512 python3 epN.py render && … ghep`, gửi người dùng. Không dùng FPS 12: hình 12 khung/giây trông khựng như bị giật dù chuyển động đúng.
5. **Bản thật**: `python3 epN.py render` (B1; tự tắt các luật chỉ-báo-lỗi `KIEM=0` vì đã sửa ở bước 3–4, luật chống xuyên vẫn chạy). Chạy nền, chờ bằng `sleep` ≤ 9 phút mỗi lần; bị dừng thì chạy lại, đoạn xong được giữ.
6. **Giao bản chưa giọng** + `loi_doc.txt` (`số | giây → giây | lời`, dán trong khối code).
7. **Người dùng gửi giọng** → `ghep_giong.py` (C) → chỉnh cảnh có câu tràn → dựng lại cảnh Minh nói với `GIONG=…` → `GIONG=… PHU_DE=… python3 epN.py ghep`.
8. **`kiem_tra.py … --khung epN_khung.txt`** (F) + xem 5–8 khung, gửi bằng SendUserFile kèm lời đọc. Gợi ý 3 tiêu đề, mô tả, hashtag bằng ngôn ngữ của chế độ.

## A. Kịch bản

- Khung: mở đầu (BẮT BUỘC 1) → luật lệ → ví dụ hài (2–3) → Minh → biến cố → cao trào → **cú lật gắn với Minh** → hết.
- **Cảnh đầu (1–2 giây)**: thấy ngay Minh và luật lạ bằng hình, máy đang đẩy vào; không mở bằng phong cảnh trống.
- Cứ 2–3 cảnh có một trò hài bằng hình: ngã (`nga_sap`, `nga_ngua`, `truot_chan`), giật mình + `!`, con vật phản ứng, nổ, vạch tốc độ.
- Video 40 giây–2 phút; cảnh 1,2–3 giây, không quá 4 giây. Lời ~0,175 giây/âm tiết sau tăng tốc (Việt Nam) hoặc ~0,22 giây/âm tiết tiếng Anh (châu Âu), +0,3 giây mỗi dấu phẩy.
- Mỗi cảnh ghi: `#số | giây | bối cảnh | cỡ cảnh + kiểu máy | Minh: động tác + biểu cảm | con vật | hiệu ứng | âm thanh | lời`.
- **Series**: HUD trên cùng (tên series trái, "Tập N" đỏ mận phải); tập giữa kết bằng câu hỏi + "Còn tiếp…".

## A2. Máy quay: `cam.py`

```python
import cam as C
C.Canh("trung_canh", chu_the=M0, huong=25, goc=-30, kieu="giat", giat_luc=0.3)   # máy cho một cảnh
C.Canh("can_trung", MEO, huong=-30, goc=10, kieu="day_vao", diem=dau_meo, span=4.4)  # cận con vật / người ngồi
cam, blur = canh.voi_mo(t)          # Camera + độ nhòe giật zoom;  C.hai_nguoi(A, B), C.qua_vai(A, B)
```
- **Cỡ cảnh** (`C.CO`, chiều cao khung tại mắt, nhân vật scale 1): `toan_canh` 22, `toan_than` 9,8, `trung_canh` 5,4, `can_trung` 3,6, `can_mat` 2,7, `can_do_vat` 1,6 (+ `diem=`). `span=` để chỉnh tay (khung có người + con vật thường cần rộng hơn). `diem` là hàm `t -> điểm` thì máy bám theo (cú ngã, cú nhảy). Tỉ lệ trong tập: trung cảnh ~40%, toàn cảnh ~20%, toàn thân ~17%, cận trung ~13%, cận đồ vật ~9%, cận mặt ít.
- **Kiểu máy** (`kieu`, nối bằng `+`): `day_vao` (~40% số cảnh), `truot_trai/truot_phai` (~35%), `keo_ra` (~20%), `len`, `xuong`, `xoay_trai/phai`, `giat` (giật zoom 0,12–0,25 giây rồi trôi tiếp, ~5 lần/100 cú cắt, cho câu chốt), `rung` (va chạm, nổ), `dung_yen` (hiếm). `chu_the` là hàm `t -> (x, y, z)` thì máy đi theo.
- **Luật**: FOV 58° (cao thấy được = 1,11 × khoảng cách); mắt ở 40% từ trên; phụ đề ở 55–74% chiều cao, mặt luôn ở trên; máy chạy đều, cắt khi máy đang chạy; cảnh liền nhau **đổi cỡ một bậc hoặc góc ≥30°**; luật 180° khi hai người nói chuyện; **góc chéo** (`goc` 15–40) là chính. Kẻ mạnh: `nhin_len="duoi"`; người yếu/bị bắt nạt: `"tren"`.
- Nắng ngày từ trước-phải: máy phía x dương (`goc` dương khi nhân vật quay về +z). Đêm: máy phía x âm, có đèn gần nhân vật.
- **Con vật/vật đứng trước máy che người** là lỗi hay gặp: đặt con vật lệch sang bên, xem sheet.

## B. Dựng hình với `rbx3d.py`

- `Lighting("day" | "sunset" | "night" | "indoor" | "overcast" | "snow")`. `render(cam, lt, parts, ground="Grass" | "Snow" | "Concrete" | None…, dof=, scale=, shadow_res=)`.
- `Part(center, size, color, R=, shape=, mat=, rad=, decal=, light=, emissive=)`. `shape`: `block`, `rbox`, `spike` (cao > bán kính đáy), `wedge`, `ball`, `cylinder`, `head`.
- Vật liệu: Grass, Pavers, Brick, Cobblestone, CeramicTiles, WoodPlanks, Concrete, Asphalt, Slate, Sand, Marble, Cotton, Knit, Hair, **Fur** (lông thú), **Snow**, Leather, Rubber, Metal, Gold, Glass, Neon, Ice, Water.
- Đơn vị stud, đất y = 0; chân đặt đúng mặt đang đứng (đường 0,2; vỉa hè 0,6; trong nhà 0). `dof` 0,4–0,8 trung/cận, 0–0,35 toàn cảnh. Bối cảnh tĩnh dựng một lần ở mức module.
- `REAL=0` = đồ họa bản cũ.

## B1. Thời gian dựng (2 nhân CPU)

| Thiết lập | Giây/khung | 60 giây video |
|---|---|---|
| Bản thật `SCALE=0.667 SRES=1536`, 30 fps | ~2–4 (tuyết ~2,1; phố ~3,3; cận mặt ~4) | ~35–60 phút |
| Bản xem nhanh `SCALE=0.35 SRES=768`, 12 fps | ~0,5–0,8 | ~4 phút |

Đổi giọng, phụ đề, nhạc, âm thanh không cần dựng lại 3D. Dựng lại một cảnh: `lai k` rồi `render`.

## B2. Tư thế và biểu cảm của `character()` / `minh()`

- **Tuổi / cỡ**: `tuoi=` (`em_be` 0,5 · `tre_nho` 0,6 · `tre_em` 0,7 · `thieu_nien` 0,88 · `nguoi_lon` 1 · `nguoi_lon_to` 1,12) đặt cả `scale` lẫn `head_k` (trẻ con đầu to hơn so với thân); `head_k=` chỉnh tay.
- **Gắn thêm** (luôn đi theo người): `head_extra=[Part…]` khung đầu (gốc = tâm đầu, +z = mặt, chưa nhân scale); `body_extra=` khung thân (gốc = bàn chân); `root_extra=` khung hông/chân (váy, tạp dề).
- **Va chạm**: `nang=` (Minh 5, người 1, con vật 0,5: bên nhẹ bị đẩy), `va_cham=False` cho phép chạm (ôm, bế, cõng, bắt tay, đi vào cửa).
- Cũ: `armL/armR` (giơ trước), `armL_side/armR_side`, `legswing`, `head_yaw/head_tilt`, `scale`, `talk`, `blink`, `expr`.
- **Mới** (độ): `elbowL/R` gập khuỷu; `armL/R_twist` (90 = khuỷu gập vào trong: chống nạnh, khoanh tay); `legL/R` đá chân trước/sau, `kneeL/R` gập gối, `legL/R_side`; `lean` cúi, `side` nghiêng, `twist` vặn thân; `pitch/roll` đổ cả người (nằm, ngã); `lift`, `squash` (0,8 bẹp, 1,15 vươn); `breath`; `head_roll`; **`look_at=(x, y, z)`** tự quay đầu + liếc mắt; `eyes=(x, y)`; **`holdL/holdR=cd.do_vat("bua")`**; **`grounded=True`** tự chạm đất; **`anchors={}`** nhận lại tọa độ `head`, `handL`, `handR`, `hip`, `chest` (để đặt hiệu ứng, máy quay).
- Biểu cảm (46, xem `assets/bang_bieu_cam_minh.jpg`, tên Việt dùng được ngay): `neutral smile happy laugh smug wink surprised shocked awe scared nervous worried sad crying disappointed angry annoyed disgusted thinking idea doubt determined embarrassed sleepy` và 22 cái mới: `furious` (dien_tiet, có gân giận), `panic` (hoang), `terrified` (kinh_hai, trán tái), `dizzy` (choang, mắt xoáy), `love` (me_tit, mắt tim), `starstruck` (mat_sao), `excited` (phan_khich), `blush` (then), `awkward` (cuoi_guong), `bawling` (khoc_to), `teary` (rung_rung), `evil` (cuoi_gian), `deadpan` (can_loi), `glare` (luom), `yawn` (ngap), `hungry` (them, chảy nước miếng), `yum` (ngon, thè lưỡi), `confused` (boi_roi), `relieved` (tho_phao), `proud` (tu_hao), `pout` (doi), `sick` (met, mặt xanh). Kiểu mặt `a` (Minh, vẽ đủ cả 46), `d` mắt tròn (biểu cảm mới mượn cái gần nhất); thêm `+kinh`, `+mi`, `+ria`, `+rau`, `+ma_hong`…

## B2a. Biểu cảm theo tình huống

Giọng kể ở ngoài khung, nên mặt Minh là thứ duy nhất cho người xem thấy cảm xúc: mặt phải phản ứng với chuyện đang xảy ra. Quy tắc:
- Mỗi cảnh chọn biểu cảm theo **chuyện xảy ra với Minh trong cảnh đó**, không theo cảnh trước. Cảnh dài hơn ~1,2 giây hoặc có biến cố giữa cảnh thì **đổi mặt ngay trong cảnh** đúng lúc sự việc xảy ra (giật mình, bị ngã, thấy con vật...).
- Đổi bằng `dien.mat()` (tự chớp mắt nửa nhịp lúc đổi để không "nhảy mặt"):
```python
P += cd.minh_dong(M0, "dung_tho", t, anchors=an, **dien.mat(t, [(0, "smile"), (0.6, "shocked"), (1.1, "panic")]))
```
- Không ghi `expr` thì mặt tự theo động tác (`cd.GOI_Y_MAT`: `chay_tron` → panic, `run_so` → terrified, `khoc` → bawling, `an` → yum, `nga_sap` → dizzy...). Ghi `expr` khi tình huống cần khác.
- `dien.mat_theo_loi("Nhưng không ngờ...")` gợi ý biểu cảm từ lời kể (ví dụ: không ngờ → surprised, tức điên → furious, thở phào → relieved, buồn ngủ → yawn). Chỉ là gợi ý để lập lịch; vẫn đọc ý câu mà chọn.
- Cùng một cảm xúc thì tăng dần theo truyện: smile → happy → laugh; surprised → shocked → panic; annoyed → angry → furious; sad → crying → bawling.
- Nhân vật phụ và con vật cũng phản ứng (npc `expr`, con vật `dong="so"`/`"keu"`, dấu `!` `?` tim trên đầu bằng `hieu_ung`).

| Tình huống trong truyện | Biểu cảm gợi ý |
|---|---|
| Mở đầu, giới thiệu luật lạ | `smug`, `smile`, `thinking` |
| Phát hiện điều lạ, "hóa ra" | `surprised` → `shocked`, `idea` khi hiểu ra |
| Bị dọa, nguy hiểm, bỏ chạy | `scared`, `panic`, `terrified` |
| Ngã, va, bị đập | `shocked` lúc va, `dizzy` sau khi ngã |
| Bị trêu, bị cản | `annoyed`, `glare`, `angry`, `furious` (câu chốt) |
| Thua, mất đồ, bị từ chối | `disappointed`, `sad`, `teary`, `bawling` (gây cười) |
| Lỡ làm hỏng, bị bắt quả tang | `awkward`, `embarrassed`, `blush` |
| Thấy đồ ăn, món ngon | `hungry`, `yum` |
| Thấy con vật dễ thương, người mình thích | `love`, `blush` |
| Thấy người giỏi, điều kỳ diệu | `starstruck`, `awe` |
| Âm mưu, cú lật sắp tới | `evil`, `smug` |
| Câu chốt cạn lời, chuyện vô lý | `deadpan`, `confused`, `doubt` |
| Xong việc, thoát nạn | `relieved`, `proud`, `happy` |
| Mệt, đêm khuya | `yawn`, `sleepy`, `sick` |

## B3. Động tác: `chuyen_dong.py`

```python
import chuyen_dong as cd
P += cd.minh_dong(M0, "vay_tay", t, yaw=15, blink=dien.chop(T), anchors=an)
P += cd.minh_dong(M0, ("dung", "nga_ngua", 0.2), t)          # đổi động tác ở giây 0.2, trộn mượt
P += cd.npc_dong(B, "chay", t, yaw=-90, look="co_giao")        # nhân vật phụ (CAST)
P += cd.minh_dong(M0, "dung_tho", t, them=cd.tay_toi((0.1, 4.05, 0.75)))   # đặt tay vào điểm (chống cằm…)
```
- **Di chuyển**: `dung`, `dung_tho`, `di` (~3,7 stud/giây, tự tiến theo `yaw`), `chay` (~10, có pha bật khỏi đất), `ron_ren`, `chay_tron`, `nhay_tai_cho`, `nhay_toi`, `nga_sap`, `nga_ngua`, `truot_chan`, `lan`, `ngoi_xuong`, `dung_day`.
- **Cử chỉ**: `vay_tay`, `vay_hai_tay`, `chi_tay`, `chi_len`, `vo_tay`, `khoanh_tay`, `chong_nanh`, `cui_chao`, `up_mat`, `gai_dau`, `suy_nghi`, `nhun_vai`, `lac_dau`, `gat_dau`, `dang_tay`, `gio_tay_hoi`.
- **Hành động**: `dap_bua`, `nem`, `day` (bước chậm, cả người nghiêng chéo), `keo` (bước lùi), `be_do` (đứng), `be_do_di` (bê và đi), `be_qua_dau`, `goi_dien`, `xem_dien_thoai`, `an`.
- **Cảm xúc**: `run_so`, `giat_minh`, `cuoi_rung_vai`, `cuoi_lan`, `nhay_mung`, `guc_dau`, `khoc`, `gian_dam_chan`, `ngai`, `ngu_gat`.
- **Tư thế tĩnh**: `ngoi_ghe`, `ngoi_xom`, `ngoi_bet`, `ngoi_bo_goi`, `quy`, `quy_mot_goi`, `nam_ngua`, `nam_up`, `nam_nghieng`.
- Không truyền `expr` thì tự chọn biểu cảm hợp (`cd.GOI_Y_MAT`). Động tác một lần dài `cd.DAI[tên]` giây rồi giữ tư thế cuối. `toc=` tốc độ, `manh=` biên độ.
- **Đồ cầm tay** `cd.do_vat(tên)`: `bua`, `dien_thoai`, `hop`, `co`, `coc`, `sach`, `kiem`, `gay`, `hoa`, `kem`, `bong_bay`, `tui`, `muong`; mới (B12): `tra_sua`, `tien`, `chia_khoa`, `cup`, `banh_mi`, `dui_ga`, `den_pin`, `o`, `micro`, `the`. Xem `assets/bang_cam_tay.jpg`.
- Tay Roblox ngắn: chạm cằm/miệng thì khuỷu tay phải nâng cao (bình thường, giống Roblox).
- **Cho động tác trông thật** (tự làm trong `minh_dong` / `npc_dong`):
  - *Dáng bước* (`_buoc`, dùng cho `di`, `chay`, `chay_tron`, `ron_ren`, `day`, `keo`, `be_do_di`): độ cao hông đi theo một đường cong trơn định sẵn (đi: nhún nhẹ hai lần mỗi chu kỳ; chạy: nảy hình sin, bay ở pha hai chân rời đất), rồi giải IK hai đoạn đùi–cẳng (Newton nhiều điểm khởi đầu, `_ik_chan`) cho chân trụ đặt đúng chỗ trên đất. Pha đưa chân nội suy từ dáng nhấc tới dáng đặt, co gối giữa chừng cho khỏi quẹt đất. Hông không bao giờ cao quá tầm với của chân. Quãng tiến `_tien` tính từ chính bước chân. Thân vặn ngược hông, tay vung ngược chân trễ pha, đầu giữ nhìn thẳng. `lech=` ngả cả hai chân (đẩy: -22, kéo: +18) để cả người thành một đường chéo.
  - *Đo độ mượt* (gia tốc dọc của hông, p95): chạy 43 (bản cũ 1335), đẩy 2,3 (cũ 57), đi 4,7, kéo 0,8; chân trụ bám đất trong ±0,03 stud. Đổi tham số `_buoc` thì đo lại: gia tốc hông vọt lên là thấy giật ngay.
  - *Chạm đất*: các động tác bước tự lo chân bằng IK (`grounded=False`, `lift` = hông so với đứng thẳng). Các động tác còn lại (trừ `ngoi_ghe`, `ngoi_xuong`) tự đặt `grounded=True`: điểm thấp nhất của người (không tính đồ cầm) chạm mặt đứng; `lift` dương là độ cao bay (nhảy). Tắt: `them=dict(grounded=False)`.
  - *Tiếng bước chân* lấy theo nhịp bước `NHIP_BUOC` (mỗi lần một chân đặt xuống), nên `cd.am_thanh(...)` luôn khớp hình.
  - *Lớp sống* (`song_dong`): khi đứng tại chỗ (đứng, vẫy, chống nạnh, nói chuyện…) đầu khẽ đảo, trọng tâm dồn qua lại, vai thở, mỗi nhân vật một nhịp riêng. `song=0` tắt, `song=0.5` nhẹ hơn.
  - *Chuyển động tác* `("di", "dung", luc)`: quãng đã đi dừng đúng lúc đổi (không trôi tiếp, không giật lùi).

## B4. Con vật: `dong_vat.py`

```python
import dong_vat as dv
P += dv.con_vat("meo", (2.6, 0, -15), T, yaw=-55, dong="ngoi", look_at=cam_pos, anchors=a)
```
- **Loài**: `meo`, `cho`, `ga`, `heo`, `tho`, `chuot`, `chim`, `vit`, `bo`, `ngua`, `cuu`, `cao`, `gau`, `ech`, `soc`. `mau=`/`mau2=` đổi màu lông, `co=` cỡ.
- **Động tác**: `tho` (đứng thở), `di`, `chay` (tự tiến theo `yaw`, `dv.toc_do()`), `ngoi` (heo, cừu ngồi bệt mông chạm đất; bò, ngựa nằm phục gập chân, ngẩng đầu), `ngu` (nhắm mắt; thú móng guốc nằm gập chân, một chân sau duỗi ra hông), `nhay`, `keu` (mở miệng), `ve_duoi`, `giat_tai`, `nhin` (+ `look_at`), `an`, `so`. `them=dict(hy=, hp=, hr=, mouth=, blink=, ear=)` chỉnh tay.
- Chạy tới một chỗ: đặt `base` lùi lại `toc_do × thời gian chạy` theo hướng ngược `yaw`, hết giờ thì đổi sang `ngoi`/`tho` tại đích (xem `meo()` trong `ep_mau.py`).
- Tiếng kêu: `dv.TIENG[loai]` → tên trong `sfx.py` (`meo`, `cho_sua`, `ga_gay`, `heo_keu`, `chip_chip`, `chuot_keu`, `chim_hot`, `vit_keu`, `bo_rong`, `ngua_hi`, `cuu_keu`, `cao_keu`, `gau_gu`, `ech_keu`).

## B5. Hiệu ứng: `hieu_ung.py` (vẽ sau `render`, theo vị trí 3D, có che khuất)

```python
img = render(cam, Lighting("snow"), P, ground="Snow", scale=SCALE, shadow_res=SRES)
img = hu.tuyet(img, cam, T)                                  # T trên video để hạt liền mạch qua cú cắt
img = hu.dau_tren_dau(img, cam, an["head"], t - 0.3, "!")    # t âm = chưa xảy ra
```
- **Thời tiết** (cả cảnh): `tuyet(mat_do, gio)`, `mua(mat_do, toi)`, `la_roi`, `nang_choi(img, cam, lt)`.
- **Tức thời** (t từ lúc bắt đầu, tự tắt): `khoi_bui(P)` (tuyết tung: `mau=(245,248,252)`), `no(P)` (+ `rung` + sfx `no`), `lap_lanh(P, lap=True)`, `mo_hoi(head)`, `nuoc_mat(head, kieu="suoi"|"chay")`, `dau_tren_dau(head, "?" | "!" | "?!" | "!!" | "..." | "tim" | "zzz" | "gian" | "y_tuong")`, `vach_toc_do(kieu="tron"|"ngang")`, `chop_trang`.
- **Cảnh tuyết 3D**: `phu_tuyet(parts)` (thêm lớp tuyết lên mái, rào, ghế), `nguoi_tuyet(x, z)`, `thong_tuyet(x, z)`.

## B6. Nhân vật phụ `nhanvat.py`

```python
P += npc((2, 0.2, -17), yaw=-20, look="co_giao", expr="smile", armR=60, blink=dien.chop(T, seed=3))
P += npc(base, look=dict(CAST["hoc_sinh_nam"], shirt=(200, 60, 60), toc="xoan"))    # sửa chi tiết
P += cd.npc_dong(B, "vo_tay", t, look="co_giao")                                    # NPC làm động tác
```
- `CAST`: `hoc_sinh_nam`, `hoc_sinh_nu`, `ban_than`, `lop_truong`, `co_giao`, `thay_giao`, `bac_nong_dan`, `ba_ngoai`, `ong_ngoai`, `nha_khoa_hoc`, `bac_si`, `thi_truong`, `dj`, `doanh_nhan`, `vo_si`, `dau_bep`, `cong_nhan`, `ten_trom`; **trẻ con**: `be_gai`, `be_trai` (tre_nho), `hs_tieu_hoc_nam`, `hs_tieu_hoc_nu` (tre_em). Xem `assets/bang_nhan_vat.jpg`, `assets/bang_tuoi.jpg`.
- Khóa `tuoi` trong `look` hoặc `npc(..., tuoi="tre_em")`. Tóc, mũ, kính, khăn, váy được gắn vào khung đầu/thân/hông nên cúi, ngã, nhảy, quay đầu, `look_at` đều không rời ra.
- Khóa `look`: `skin, shirt, ao, sleeve, sleeves, pants, quan ("long"/"shorts"/"vay"), vay, shoes, hair, toc, mu, mu_mau, acc, phu_kien, mat, scale, chu, mau2, mau3, blouse, tap_de, outfit`.
- `ao`: tron, so_mi, ke_ngang, cham_bi, bong_chay, cardigan, vest, blouse_lab, yem, tap_de, dong_phuc, vo_phuc, ao_bep, ao_phan_quang, hoodie_tron. `toc`: ngan, re_ngoi, xoan, xu, bob, buoc_hai_ben, duoi_ngua, bui, bui_roi, dai, dinh, troc. `mu`: mu_len, mu_noi, non_la, mu_rong_vanh, mu_bao_ho, mu_dau_bep, cap, tophat. `acc`: tai_nghe, kinh_tren_dau, kinh_bao_ho, tui_xach. `phu_kien`: khan_quang_do, day_deo_the, vong_ngoc, deo_cheo, ca_vat, no, ong_nghe, dai_vo, but.
- Nhân vật phụ khác màu áo/tóc/kiểu mặt với Minh; giữ một kiểu mặt suốt tập. Cỡ theo tuổi bằng `tuoi=` (bảng ở B2): người lớn `nguoi_lon_to`, học sinh cùng tuổi Minh `thieu_nien`, trẻ con `tre_em`/`tre_nho`/`em_be`.

## B6b. Chủ đề giang hồ: `giangho/`

Truyện có giang hồ, giang hồ mạng, đại ca, xăm trổ, dây chuyền vàng… thì **dùng model có sẵn**, không tự dựng nhân vật giang hồ mới:
```python
import sys; sys.path.insert(0, "giangho")
import giangho as G, dao_cu_gh as D
P += G.nv("nhan_vat_03.md", (2, 0.2, -16), yaw=-20)                          # nhan_vat_01.md | nhan_vat_02.md | nhan_vat_03.md | nhan_vat_04.md
P += G.nv_dong("nhan_vat_02.md", B, "chong_nanh", t, yaw=20, expr="smug")   # động tác của chuyen_dong.py
P += G.nv("nhan_vat_03.md", B, vong_co=False)                                # bỏ vòng cổ; G.vong_co("nhan_vat_03.md") = chỉ vòng cổ
```
- Xem trước khi chọn: `giangho/assets/bang_bien_the.jpg` (biến thể trang phục), `bang_dong_tac.jpg`, `bang_xam.jpg` (xăm 4 phía), `bang_phu_kien.jpg` (vòng cổ, cận mặt). Danh sách biến thể: `G.DANH_SACH`.
- **Đọc `giangho/tieu_su/<tên>.md` trước khi viết lời.** Chỉ dùng chi tiết có trong đó; mục nào ghi "Chưa có thông tin" thì không tự thêm.
- Mặt giữ mặt hộp; không đặt tên thật, ảnh thật lên biển hiệu, màn hình (luật 23). Cùng một người thì cùng `bien_the` cả tập (luật 22).
- Tay phải của nhân vật nằm bên trái màn hình khi quay mặt vào máy (Huấn Hoa Hòe: tay phải 7 bông hồng, tay trái một mảng ở bắp tay).
- Đạo cụ đi kèm: `D.xap_tien`, `D.ban_go`, `D.ghe_da` (ngồi: `them=cd.ngoi_len(1.99)`), `D.xe_tai`.

## B7. Bối cảnh `bando.py`

`PHO(dem=)` (đường z ≈ −14…−18, vỉa hè y = 0,6), `QUANG_TRUONG`, `TRUONG_HOC`, `CONG_VIEN()`, `LOP_HOC`, `THU_VIEN()`, `PHONG_NGU`, `TIEM_BANH`; cảnh tuyết: tự ghép từ `hieu_ung` (xem `_canh_tuyet()` trong `ep_mau.py`).

Ba bối cảnh mới, mỗi cái đi kèm ánh sáng và mặt đất riêng (nhân vật đứng quanh khoảng trống ghi trong docstring, máy z > 0 nhìn về −z):

| Bối cảnh | `ground=` | Ánh sáng | Nhân vật đứng | Có gì |
|---|---|---|---|---|
| `B.BIEN()` | `"Sand"` | `B.anh_sang("bien")` | (0, 0, −6), trống x −6…6 | biển + bọt sóng từ z ≈ −16, dừa, dù, khăn tắm, lâu đài cát, chòi cứu hộ, thuyền, đảo xa |
| `B.RUNG()` | `"LeafyGrass"` | `B.anh_sang("rung")` | (0, 0, −6) trên đường mòn | cây rừng to, thông, đường mòn đất chạy sâu, nấm đỏ, khúc gỗ, sương xanh |
| `B.PHO_DEM()` | `"Grass"` | `B.anh_sang("dem")` | như `PHO`, gần đèn x ≈ −8 hoặc 13 cho mặt sáng | phố đêm + biển neon, dây đèn, vũng nước sau mưa |
| `B.BACKROOMS(t=T)` | `None` (sàn có trong mô hình) | `B.anh_sang("backrooms")` | sàn y = 0; sảnh giữa quanh (0, 0, 6), hai cột ở x ≈ −9 và 8, z ≈ 2 | **Backrooms Level 0** (mô hình .glb của kênh, `mo_hinh.py`): phòng vàng 96 × 72 stud, trần 11,6, giấy dán tường/thảm/trần có texture, vách so le chạy vòng, 37 đèn huỳnh quang |

**Backrooms**: mặt bằng ở `assets/boi_canh/backrooms_plan.jpg` (tâm sàn = gốc tọa độ, +x sang phải, +z xuống dưới ảnh). Đèn: `B.den_backrooms()` trả tên + vị trí 37 đèn (6 tắt sẵn, 8 đèn hỏng tự chập chờn theo `t`, 3 đèn mờ). `tat={"Light_12", …}` tắt từng đèn (tắt dần: thêm tên theo `t`), `tat="het"` tắt hết, `sang=0.4` cả phòng mờ đi, `chap_chon=False` cho đèn đứng yên. Texture đã nướng sẵn ánh sáng nên phòng tự giữ màu vàng; nhân vật được chiếu bằng đèn trần (đứng gần đèn cho mặt sáng). Quái vật cao 8,6–9 stud vừa trần 11,6. Bản cho Roblox Studio: `assets/boi_canh/backrooms_level0.rbxmx` (+ `backrooms_wallpaper.png`). Thêm bối cảnh .glb khác: `mo_hinh.canh(path, goc=, yaw=, k=, bo=, vat_lieu=, sang=)`.

**Tỉ lệ nhà**: Minh cao ~5,4 stud (đầu trọc, không mũ). `bando.TANG = 8,5` stud mỗi tầng, `bando.CUA_CAO = 7,4` stud; cửa hàng cao 14, mái hiên ở 8–9 stud, tòa nhà công cộng 17. Nhà tự dựng thì giữ cửa ≥ 7 stud, tầng ≥ 8 stud. Nhân vật đứng sát nhà mà cao gần bằng khối nhà thì `va_cham` in cảnh báo.

Khung dọc chỉ rộng khoảng ±4 stud ở khoảng cách 12 stud, nên đạo cụ muốn lọt khung phải đặt gần trục máy. Đạo cụ mới: `cay_dua`, `du_bien`, `khan_tam`, `lau_dai_cat`, `choi_cuu_ho`, `thuyen`, `da_bien`, `cay_rung`, `nam`, `khuc_go`, `duong_mon`, `bien_neon`, `day_den`, `vung_nuoc`. Lưu ý: `shape="ball"` luôn là hình cầu bán kính bằng nửa cạnh nhỏ nhất, không dẹt được; muốn tán dù hay mái vòm thì chồng các đĩa `cylinder`.

Đạo cụ: `duong`, `den_long`, `cay_thu`, `cay_thong`, `nha_ong`, `cua_hang`, `toa_nha`, `oto`, `xe_buyt`, `ghe_cong_vien`, `ho_nuoc`, `ban_hoc`, `giuong`… (danh sách đủ trong `bando.py`). Trong nhà: `Lighting("indoor")`, `ground=None`.

## B8. Hiệu ứng âm thanh `sfx.py`

```python
SFX = [at(0, 0.0, "luot"), at(2, 0.5, "giat_zoom"), at(3, 0.2, "meo", 0, 0.0, +2),   # (giây, tên, dB, pan, nửa cung)
       dict(t=0, ten="gio", db=-10, dai=12.0)]                                     # tiếng nền lặp
```
- Danh sách đủ: `assets/sfx/danh_sach.md`; nghe thử `assets/sfx/nghe_thu.html`. File thật `assets/sfx_that/<tên>_that` được ưu tiên khi gọi tên thường.

| Nhóm | Tên |
|---|---|
| Chuyển cảnh | `luot`, `luot_nhanh`, `luot_tram`, `luot_doi`, `giat_zoom`, `dap_zoom`, `va_dap`, `hut_nguoc`, `nhieu_so`, `dung_bang`, `tua_nguoc`, `chup_anh`, `chop_sang` |
| Chữ & giao diện | `bat_ra`, `bat_ra_2`, `bong_bong`, `bam`, `chon`, `vuot`, `go_chu`, `thong_bao`, `tin_nhan`, `dem_so`, `ting`, `dung`, `sai`, `coi_sai`, `len_cap`, `tang_suc`, `mat_suc`, `dong_xu`, `mua_xu`, `ka_ching`, `lap_lanh`, `phep_thuat`, `lung_linh` |
| Hài hước | `nhun`, `nhun_to`, `lo_xo`, `huyt_len`, `huyt_xuong`, `bop_coi`, `chit`, `truot_chan`, `bet`, `chay_vut`, `vut_di`, `rinh_rinh`, `im_lang`, `lac_lu`, `chop_mat`, `nuot`, `khung_lai`, `chot_hai`, `that_vong`, `thanh_cong`, `trong_cuon`, `chum_choe`, `vo_tay`, `cuoi_dam_dong`, `thac_mac`, `bat_ngo` |
| Căng thẳng | `dun_dun`, `cang_thang`, `hoi_hop`, `rung_ron`, `bi_an`, `tim_dap`, `dong_ho` |
| Hành động | `roi`, `dam`, `da`, `tat`, `nhay`, `tiep_dat`, `vung`, `rut_kiem`, `no`, `lua`, `vo_kinh`, `te_nuoc`, `suc_suc`, `buoc`, `buoc_chan`, `chay_bo` |
| Đồ vật | `go_cua`, `mo_cua`, `dong_cua`, `coi_xe`, `no_may`, `phanh_gap`, `chuong_dt`, `rung_dt`, `bao_thuc`, `chuong_truong`, `chuong`, `chuong_thap`, `nhai`, `ngay` |
| Động vật | `meo`, `gam`, `gau_gu`, `cho_sua`, `chim_hot`, `chuot_keu`, `vit_keu`, `bo_rong`, `ech_keu`, `ong_vo_ve`, `meo_xi`, `ga_gay`, `heo_keu`, `ngua_hi`, `cuu_keu`, `chip_chip`, `cao_keu` |
| Tiếng nền | `gio`, `mua`, `sam`, `buoi_sang`, `dem`, `pho_xa`, `suoi`, `dam_dong` |

- Gợi ý: chuyển cảnh `luot`; chữ hiện `bat_ra`; câu chốt `dap_zoom`, `chot_hai`; ý tưởng `ting`; tiền `dong_xu` + `lap_lanh`; ngã `truot_chan` + `bet`/`roi`; im lặng ngượng `im_lang`; thất bại `that_vong`; trước cú lật `cang_thang`, `dun_dun`; sợ `rung_ron` + `tim_dap`.
- ~1 hiệu ứng mỗi 1,5–3 giây, ở cú cắt, giật zoom, va chạm, câu chốt; −6 dB khi trùng giọng.
- Thêm hiệu ứng tổng hợp: viết hàm trong `sfx.py`, thêm dòng `CATALOG`, `sfx.build(only=[...])`, `python3 sfx.py html`. Thêm âm thật CC0/MIT: `nhap_sfx_that.py`; không lấy file không rõ giấy phép.

## B9. Không xuyên, có khoảng cách: `va_cham.py`

`render()` tự sửa mọi khung trước khi vẽ (không phải gọi gì):
- Người với người / con vật: so từng khối cùng tầm cao (tay giơ trên đầu không đụng con mèo dưới đất), chạm hoặc gần hơn `KHE` (0,35 stud) thì đẩy ra; bên nhẹ (`nang`) đi nhiều hơn, nên Minh gần như đứng yên và máy vẫn đúng khung.
- Người với vật cố định cao ngang người (tường nhà, cây, cột đèn, ô tô, kệ sách, quầy…): chỉ người bị đẩy ra. Mặt đất, vỉa hè, bậc, mặt ghế, mặt bàn, tấm mỏng không chắn, nên vẫn đứng/ngồi lên được. Lún sâu quá 2,5 stud thì không đẩy mà báo (thường là cố ý).
- `anchors` (đầu, tay) dời theo, nên dấu `!`, nước mắt, máy bám đầu vẫn đúng.
- Cố ý chạm: `va_cham=False` ở nhân vật đó (ôm, bế, cõng, bắt tay, đi vào cửa nhà, mèo ngồi trong lòng). Tắt hẳn: `VA_CHAM=0`.
- Bị đẩy là dấu hiệu đặt sai: sheet in `bị đẩy X stud … nên dời vị trí gốc ra (x=…, z=…)` → sửa vị trí trong `epN.py` cho hết cảnh báo (tránh nhân vật trượt nhẹ giữa các khung).
- Hai người nói chuyện: cách nhau ≥ 3,5 stud (tay buông); một người vung tay/động tác rộng: ≥ 4,5 stud; con vật cạnh người: ≥ 2,5 stud.

## B10. Hỏng và lành: `hu_hong.py`

```python
import hu_hong as HH
NHA = B.nha_ong(0, -20)                         # bản lành
NHA_HONG = HH.lam_hong(NHA, muc=1.0, seed=3)    # bản hỏng, dựng một lần ở mức module
P += HH.lam_hong(NHA, muc=1.0, seed=3, tien=u)  # đang sập: u 0 -> 1 trong ~0,8 giây (+ hu.no, hu.khoi_bui, rung, sfx "no")
```
- `muc`: 0,3 nứt (khe nứt, kính vỡ đen có mảnh nhọn, đèn tắt, đồ lệch) · 0,6 hư nặng (lỗ thủng, mái sụt, đồ rơi, gạch vụn) · 1,0 đổ nát (nửa trên sập, mái gãy, cháy xém, đống vụn lớn). Dùng được cho mọi list Part: nhà, cửa hàng, ô tô, cây, đèn, ghế, đồ cầm tay.
- Cùng `seed` thì cùng kiểu vỡ qua mọi cảnh. Bản lành và bản hỏng của cùng một vật phải đi đúng cảnh (trước/sau biến cố); xem `assets/bang_hong.jpg`.
- Hỏng trong truyện thì có thêm âm `vo_kinh`, `roi`, `no` và khói bụi.

## B11. Không trùng màu: `tuong_phan.py`

`render()` tự đo mỗi khung: lấy viền của từng nhân vật/con vật trên ảnh, so màu với vòng điểm ảnh ngay bên ngoài (đồ vật, tường, trời, người khác) theo độ chênh ΔE. Mặt đất, sàn, vỉa hè dưới chân không tính.
- ≥ 33% viền hòa màu → `TRÙNG MÀU (phải sửa)`; 22–33% → `hơi trùng màu (nên xem lại)`. Dòng báo có màu nhân vật, màu vật bị trùng, loại vật và nên làm sáng hay tối nó.
- Sửa theo thứ tự: (1) đổi màu đồ vật/tường (không đổi trang phục cố định của Minh): `tuong_phan.doi_mau(P, (cũ), (mới))` hoặc tham số màu của `bando` (`toa_nha(trim=, bac=)`, `phong(tuong=)`…); (2) đổi màu áo/tóc/mũ nhân vật phụ (`look=dict(CAST[…], shirt=…)`); (3) đổi góc máy/dời nhân vật để sau lưng là nền khác màu.
- Khi chọn màu bối cảnh: đầu bếp, bác sĩ, học sinh áo trắng → quầy, tường, bậc, cột màu đậm hoặc có sắc (gỗ, gạch, vàng); Minh áo đỏ gạch → tường không đỏ/cam (xanh, xám, gỗ sẫm, trắng đều được), sau đầu không để mảng màu da/kem, đêm thì đứng gần đèn; hai nhân vật đứng sát không cùng màu áo; con vật khác màu nền (mèo trắng không ngồi trên tuyết trắng sát máy); mặt kính, mặt đá sáng ngay sau vai thì thêm viền/nắp gỗ sẫm.
- Đã chỉnh sẵn: `TIEM_BANH` (tường gạch nung, mặt quầy đá sẫm, kính ám, nắp gỗ), `TRUONG_HOC` (cột vàng, bậc sẫm cho học sinh áo trắng). Tắt: `TUONG_PHAN=0`.

## B12. Đạo cụ dựng sẵn: `dao_cu.py`

```python
import dao_cu as DC
P += DC.tivi(0, -9, bat=True, man="tin_tuc", chu="TIN NÓNG")   # mọi hàm: (x, z, yaw=0, y=0, s=1, ...), mặt trước +z
P += DC.lay("ruong_bau", 3, -6, yaw=-20, mo=70)                 # gọi theo tên
P += DC.tra_sua(0.5, -6, y=2.73)                                # đồ nhỏ đặt lên bàn: y = mặt bàn (ban_an cao 2,73)
```
- **Trong nhà**: `sofa`, `tivi` (`bat`, `man`=troi/tin_tuc/game/xanh, `chu`), `tu_lanh`, `bep`, `ban_an`, `den_ban` (sáng thật), `quat` (`quay`=góc cánh theo t), `laptop` (`mo`, `man`), `tu_quan_ao` (`mo`), `cua_ra_vao` (`mo`, `tuong`), `bon_cau`, `dong_ho_bao_thuc` (`reng`), `cay_noel`.
- **Đường phố**: `xe_may`, `xe_dap`, `den_giao_thong` (`den`=do/vang/xanh/tat), `bien_bao` (`chu`, `hinh`=tron/vuong/tam_giac), `tram_xe_buyt`, `atm`, `cot_dien`, `xe_day_hang`, `xe_banh_mi` (`ten`).
- **Tiền, cửa hàng**: `quay_thu_ngan`, `ke_hang`, `tien_giay` (`kieu`=xap/dong/rai), `bao_tien`, `ruong_bau` (`mo`, vàng ngọc phát sáng), `ket_sat` (`mo`), `hop_qua`.
- **Đồ ăn** (đặt lên bàn): `tra_sua`, `bat_pho`, `banh_kem` (`nen`, `chay`), `pizza`, `ga_ran`, `banh_mi`.
- **Trường, thể thao**: `cap_sach`, `chong_sach`, `bong_da` (`lan`), `cup_vang` (`chu`).
- **Kỳ ảo, cú lật**: `cong_dich_chuyen` (`quay`), `ufo` (`y`=độ cao, `tia`), `robot` (`vay`), `den_than` (`khoi`), `qua_cau_pha_le`, `ten_lua` (`lua`).
- Tham số động (`quay`, `reng`, `mo`, `lan`) truyền theo `t` để vật chuyển động (quạt quay `quay=900*t`, rương mở dần `mo=min(80, 160*t)`).
- Tỉ lệ thật: 1 m ≈ 3,1 stud; đồ ăn, tiền, cúp to hơn đời thật một chút để đọc được trên điện thoại. Mọi đạo cụ dùng được với `hu_hong.lam_hong()`, bị `va_cham` chặn đi xuyên, và được `tuong_phan` kiểm tra trùng màu.
- Món cần mà chưa có: viết thêm hàm cùng kiểu (lớp `_K` trong `dao_cu.py`), thêm vào `DANH_SACH`, chạy `python3 xem_thu.py dao_cu` để cập nhật bảng ảnh.

## B13. Luật tự kiểm từng khung: `kiem_hinh.py` (render tự gọi, chỉ báo)

| Luật | Báo khi | Sửa |
|---|---|---|
| CHE MẶT | ≥ 35% mặt Minh (≥ 50% người khác) bị vật/người/con vật khác che | dời vật che, đổi `goc`, nâng máy |
| MẶT TỐI | độ sáng mặt < 30/100 | đứng gần đèn, Part `light=`, máy cùng phía nắng, `exposure` |
| CHÂN ĐẤT | chân lơ lửng / lún > 0,3 stud so với mặt đứng (bỏ qua lúc nhảy, ngã, nằm) | sửa y gốc, `grounded=True` |
| NGỒI GHẾ | đang `ngoi_ghe` mà đùi cách mặt ghế > 0,3 hoặc không có ghế | `them=cd.ngoi_len(cao_ghe)` (ghế `bando.ghe` 1,99; `ghe_cong_vien` 1,79) |
| TAY CHẠM | `day`/`keo` mà tay cách vật > 0,6 stud | dời người sát vật, `cd.tay_toi()` |
| CHỮ TRÊN HÌNH | chữ đọc được nằm vùng phụ đề; chữ ở giữa khung, gần máy mà cao < 14 px | nâng/dời biển, cận hơn, biển to hơn |
| THƯƠNG HIỆU THẬT | chữ biển/màn hình có tên hãng, quán, game, nhân vật, ngân hàng thật (`kiem_hinh.THUONG_HIEU`) | tự đặt tên |

Tắt cả nhóm: `KIEM=0` (epN.py render tự đặt khi dựng bản thật). Đo trên khung thật: các luật tốn ~0,02 giây/khung (không đáng kể).

## B14. Luật kiểm cả tập: `lien_mach.py` (sheet / render / `python3 epN.py lien_mach`)

- **Liền mạch** qua mỗi cú cắt: đồ đang cầm tự mất / tự có; đồ đã hỏng (`hu_hong`) tự lành; ánh sáng đổi ngày ↔ đêm; nhân vật nhảy chỗ > 3 stud trong cùng bối cảnh (trừ đang đi/chạy).
- **Nhân vật phụ**: cùng tên CAST mà khác áo/tóc/mũ/cỡ giữa các cảnh → phải sửa. Hai người khác nhau dùng chung CAST thì đặt `look=dict(CAST[...], ten="ban_2")`.
- **Âm khớp hình**: `cd.su_kien(động_tác)` đo trên chính hình nhân vật lúc tiếp đất, thân đập đất khi ngã, hai tay chạm khi vỗ, bước chân, búa dừng sau cú bổ, giật mình. SFX tên `tiep_dat`, `nhun`, `bet`, `roi`, `vo_tay`, `buoc`, `chay_bo`, `dam`, `bat_ngo` lệch > 2 khung → báo giây đúng; ngã / tiếp đất / búa không có âm → nhắc thêm. Đặt tự động:
```python
SFX += cd.am_thanh(START[4] + 0.2, "nga_ngua", dai=1.4)            # "bet" đúng khung thân chạm đất
SFX += cd.am_thanh(START[0], "di", dai=1.6, ten_am={"buoc": "buoc"})  # tiếng từng bước chân
```
- **Nhìn đúng chỗ**: `**dien.nhin(t, [(0, dau_meo), (0.9, cam.pos)])` (điểm cố định, hàm t → điểm, hoặc None), đầu quay mượt 0,25 giây.

## B15. Quái vật: `quai_vat.py`

```python
import quai_vat as qv
P += qv.quai_vat("smiler", (-3, 0, -14), yaw=15, dong="nghieng_dau", t=T)              # đứng nghiêng đầu nhìn
P += qv.quai_vat("ke_bat_song", (5, 0, -15), yaw=-20, dong="gio_vuot", t=T - START[3])  # giơ 4 tay vuốt
an = {}; P += qv.quai_vat("smiler", B, yaw=180, dong="di", t=T, anchors=an)             # đi tới (tự tiến theo t)
```
- **Có sẵn**: `ke_bat_song` (Kẻ Bắt Sóng / Backrooms Signal: đầu tivi mắt đỏ, 4 tay vuốt, cao 9 stud), `smiler` (đầu hộp đen cười nhe răng, cao 8,6 stud), `poppy` (Poppy Creepy: búp bê sứ lên dây cót, mũ hoa anh túc đỏ, mắt đỏ phát sáng, miệng răng cưa, tay móng vuốt, cao 9,1 stud; chìa cót sau lưng luôn tự quay). Cao hơn Minh (~5,4) cho đáng sợ; đổi bằng `cao=`.
- **Động tác** (`qv.DONG_TAC`): `dung`, `tho_manh`, `nghieng_dau`, `nhin_trom` (ló người ra từ sau cột/cửa), `di`, `chay` (tự tiến; `tien=False` để đứng tại chỗ), `gio_vuot`, `lao_toi`, `ru_tay`, `cui_xuong`, `di_giat` (đi kiểu búp bê: khựng từng nhịp, đầu giật lệch; tự tiến), `quay_dau` (thân đứng im, đầu từ từ xoay ngược ra sau), `het_day_cot` (hết dây cót: chìa quay chậm dần, gục đầu, đứng im). Hợp nhất cho `poppy` nhưng quái vật nào cũng dùng được. Lúc nào cũng có lớp sống (thở, đầu lắc nhẹ, móng co giật). Chỉnh thêm từng khớp: `khop={"Head": (rx, ry, rz)}` (độ; tên khớp: Torso, Head, Left/Right Leg, Shin, Foot, Arm, Forearm, Hand; Kẻ Bắt Sóng có Upper/Lower Arm; Poppy có thêm Skirt, Key).
- **Điểm neo** (`anchors={}`): `dau`, `mat` (giữa mắt / màn hình: máy quay nhìn vào, đặt hiệu ứng), `hong`, `nguc`, `tayL`, `tayR`, `chan`.
- Mắt Smiler, răng, màn hình tivi, đèn ngực, mắt và viên đá ngực của Poppy tự phát sáng: đêm vẫn thấy rõ. `mat_sang=0` tắt, `>1` sáng hơn (nhá mắt).
- **Cảnh tắt đèn**: `bando.BACKROOMS(tat="het")` + `bando.anh_sang("backrooms_toi")`: phòng chìm tối, chỉ còn mắt, răng, mặt sứ quái vật hiện ra.
- Quái vật có nhãn `nv` (loai `quai_vat`) nên chống xuyên, liền mạch vẫn chạy; không có mặt kiểu người nên luật che mặt/mặt tối bỏ qua.
- **Kinh dị không máu me**: dọa bằng ló ra, nghiêng đầu, mắt sáng trong tối, lao tới rồi cắt cảnh. Quái vật không chạm vào người, không có cảnh bị thương.
- Thêm mô hình mới: đặt `assets/quai_vat/<tên>.glb` (mỗi khúc một nút có khớp, đặt tên kiểu Roblox: Head, Torso, Left Arm…, mặt trước +z) rồi thêm một dòng vào `QUAI_VAT` (tên, cao, nang, vị trí mắt) và vật liệu mới vào `VAT_LIEU`. Bảng xem: `python3 quai_vat.py assets/bang_quai_vat.jpg`.
- Vẽ lưới cần `gcc` (workspace có sẵn); lần đầu `luoi.py` tự biên dịch `_luoi.so` (không đưa lên repo).

## B16. Chống giật: `giat.py` (`python3 epN.py giat`)

Giật = nhân vật đổi vận tốc đột ngột giữa hai khung liền nhau. Luật đo hông và đầu của mọi nhân vật / con vật / quái vật ở đúng FPS dựng (có chạy chống xuyên như lúc vẽ), khung nào gia tốc > 110 stud/s² mà cao gấp 4 lần các khung quanh nó thì in **"GIẬT (phải sửa)"** kèm nguyên nhân: đổi động tác cái rụp / bị chống xuyên đẩy / code cảnh đổi bậc thang. Bỏ qua cú cắt cảnh và động tác cố ý giật (nhảy, ngã, giật mình, dậm chân, run sợ, lao tới, con vật nhảy).

Đã sửa trong bộ dựng (không cần làm gì thêm):
- **Trộn động tác** `(cũ, mới, giây[, dai])`: tự chọn thời gian trộn theo độ đổi tư thế và tốc độ (`cd.dai_chuyen`, 0,33–1,1 giây); **vận tốc tiến trộn êm** (chạy → dừng thì trượt chậm dần rồi đứng, không khựng, không lùi); **độ cao thân trộn từ độ cao chạm đất của từng động tác** (đứng ↔ ngồi xổm ↔ quỳ ↔ nằm không bật lên/sụp xuống); lớp sống (thở, lắc nhẹ) tăng/giảm dần.
- **Chạm đất êm** (`rbx3d.thap_nhat_em`): khi bộ phận thấp nhất đổi (chân ↔ gối ↔ lưng), thân không nảy theo khung. Quái vật dùng cùng cách.
- **Chống xuyên mềm, hướng cố định**: mới chạm thì đẩy rất ít rồi tăng dần (`va_cham.MEM`); hướng đẩy theo tâm hai người nên không lật sang phía bên kia. Hai người lấn nhau quá 1,2 stud (đi thẳng vào nhau) thì không đẩy mà báo **"XUYÊN NGƯỜI (phải sửa)"**.
- Nảy theo nhịp (cười, vỗ tay, con vật chạy) bo tròn ở đáy, không gãy góc.
- Con vật đổi động tác được: `dv.con_vat(..., dong=("chay", "ngoi", giây, 0.4))`. Con vật đã dừng muốn xoay hướng thì gọi lại ở vị trí dừng với yaw nội suy (xem `meo()` trong `ep_mau.py`).

## C. Ghép giọng: `ghep_giong.py`

```
python3 ghep_giong.py --giong giong.mp3 --loi loi_doc.txt --ra out [--dai <giây>]
```
- `loi_doc.txt`: `số | giây → giây | lời`; `*từ*` = từ khóa đỏ mận; `/` = ngắt cụm; `[-]` cuối câu = không phụ đề.
- Tốc độ giọng và cách đếm âm tiết lấy theo chế độ (`--toc` để ghi đè). Ra `voice_final.wav`, `subs.json`, `bao_cao.txt`. Câu "TRÀN" > 0,3 giây vào cảnh có hành động: kéo dài cảnh hoặc dời hành động; số đoạn ít hơn số câu thì giảm `--lang` hoặc gộp câu.

## D. Ghép cuối

`GIONG=out/voice_final.wav PHU_DE=out/subs.json python3 epN.py ghep`: nối hình, trộn âm thanh, phụ đề, nhạc theo chế độ, giọng nén nhẹ, `alimiter level=0`; còn ghi `epN_khung.txt` (cảnh báo khung).

## F. Kiểm tra trước khi giao & lỗi đã gặp

```
python3 kiem_tra.py epN_video.mp4 --phu_de out/subs.json --giong out/voice_final.wav --dai <giây> --khung epN_khung.txt
```
Tự đo: 1080×1920, fps, độ dài, âm lượng, đỉnh, khung lặp, luật phụ đề, ngôn ngữ phụ đề đúng chế độ, phụ đề ↔ tiếng nói, **khung hình** (đầu sát mép, mặt đè phụ đề). Rồi tự xem 5–8 khung (và hết cảnh báo "TRÙNG MÀU (phải sửa)"): Minh đúng trang phục, có động tác, biểu cảm đúng lời, miệng không nhép theo giọng kể, chân chạm đất, con vật không che mặt, đủ sáng; câu đầu đúng mở đầu; không đoạn kết.

Lỗi đã gặp:
- Hai nhân vật ±1,5 với máy gần → một người ra khỏi khung → ±2,2, khung rộng hơn (`span`) hoặc `C.hai_nguoi()`.
- Giật zoom ở cận mặt mạnh hoặc máy quá gần → mất đỉnh đầu; dấu `?`/`!` bị cắt → tăng `span`.
- Con vật đứng giữa máy và Minh → che mặt → đặt lệch, đổi `goc`, nâng máy.
- Ngã ngửa làm mặt rơi xuống vùng phụ đề → `diem=` hàm bám theo đầu, quay ngang hông. Máy ở phía cánh tay đang vẫy → tay che mặt → quay Minh về phía máy.
- Con vật ngồi mà đầu ngửa lên trời → đã sửa (đầu bù góc ngồi); `look_at` của con vật lấy theo chỗ đầu thật.
- Quay ngược nắng → áo thành mảng tối (trước đây áo đen). Thế giới hai nửa đảo dấu biên → kiểm tra sheet.
- Vẽ chữ alpha < 1 thẳng lên RGBA → ghi đè → layer trong suốt rồi `alpha_composite`. `cv2.putText` chỉ vẽ lên ảnh uint8.
- `alimiter` thiếu `level=0` → đỉnh 0 dB. Thời lượng cảnh lẻ → `round(dur*FPS)`.
- `spike` thấp hơn bán kính đáy hiện sai → dùng `cylinder` chồng tầng (cây thông tuyết).
- Khói nổ che kín khung → giảm cỡ, đặt xa máy.
- Phụ đề bị cắt cụt khi câu kéo sang cảnh sau → `SB.build(lines, [])`. Phụ đề tách từ ghép → ngắt bằng `/`; từ khóa đánh dấu riêng `*bánh* *mì*`.
- Tóc, mũ nhân vật phụ bay khỏi đầu khi cúi/ngã/nhảy/`look_at` → đã sửa: dựng trong khung đầu và gắn qua `head_extra`. Đồ tự thêm lên đầu cũng phải đi qua `head_extra`.
- Hai nhân vật lồng vào nhau, đi xuyên tường → đã sửa bằng `va_cham.py`; còn cảnh báo "bị đẩy" thì dời vị trí gốc.
- Nhân vật cao hơn cửa, đầu xuyên mái hiên → nhà đã nâng tỉ lệ (tầng 8,5, cửa 7,4). Trẻ con gần bằng người lớn → dùng `tuoi=`.
- Đồ "hỏng" trông như đồ lành (chỉ đổi màu) → luôn dùng `hu_hong.lam_hong()`.
- Quầy tiệm bánh cao che kín người đứng sau → đã hạ quầy ngang hông.
- Thân đầu bếp áo trắng hòa làm một với quầy đá trắng, tường kem → đổi màu bối cảnh; nay `tuong_phan.py` tự báo trùng màu.
- Đồ cầm tay dựng theo trục y của bàn tay thì nằm ngang khi tay cầm đưa ra trước → dựng trong khung "đứng" rồi xoay X90 (xem `dao_cu.cam_tay()`).
- Ghế `bando.ghe` cao 1,99 mà tư thế `ngoi_ghe` mặc định chỉ hợp ghế ~0,8 → người lún vào ghế; dùng `cd.ngoi_len()`.
- Đặt tiếng "bet" bằng mắt lệch 100 ms so với lúc thân chạm đất → dùng `cd.am_thanh()`.
- Đi/chạy trượt như trên băng, chân lơ lửng hoặc lún khi bước, đẩy thùng mà chân đung đưa tại chỗ, người đứng im như tượng → đã sửa (dáng bước bám đất, tự chạm đất, lớp sống). Xem `assets/bang_chuyen_dong.jpg`.
- Chạy và đẩy giật giật vì hông bị kéo lên xuống theo điểm thấp nhất của chân, đổi chân là nhảy cao độ → đã sửa: hông đi theo đường cong trơn, chân giải IK. Hàm IK chân tên `_ik_chan`, không đặt trùng `_ik` (IK tay của `tay_toi`).
- Nhân vật "giật" ở bản cũ: đổi động tác bằng if theo t, độ cao chạm đất nhảy bậc khi trộn, chống xuyên đẩy lật phía, nảy |sin| gãy góc, bản xem nhanh 12 khung/giây → đã sửa (B16); `python3 epN.py giat` bắt lại mọi chỗ còn sót.
- Decal trên mặt nằm ngang không hiện → xoay tấm bằng `bando.UP`. Thiếu hàm bị `hasattr`/try che đi → luôn xem contact sheet sau mỗi lần sửa.

## Ghi chú môi trường

- Workspace thường chỉ có numpy, OpenCV, PIL, scipy, ffmpeg; không cài thêm gói. Thường 2 nhân CPU. Font Inter ở `/usr/share/fonts/opentype/inter/`; emoji Noto ở `/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf`. Chữ trên bảng tra bằng PIL mặc định không có dấu tiếng Việt: dùng tên không dấu.
- Repo công khai nên `git clone` chạy được mà không cần nối GitHub; đẩy lên repo thì người dùng tự làm.
- Tiến trình nền bị dừng vài phút sau khi trả lời: chờ dựng xong rồi mới trả lời.
