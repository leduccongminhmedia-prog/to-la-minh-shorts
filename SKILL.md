---
name: "nguoi-hop-story-shorts"
description: "Làm video Shorts dọc kể chuyện người hộp kiểu Roblox cho kênh Tớ Là Minh: dựng 3D như Roblox Studio, nhân vật và bối cảnh có sẵn, 118 hiệu ứng âm thanh, mở đầu \"Ở thế giới này\", kết logo, nhạc Numbers."
---

# Người hộp 3D Story Shorts

Dùng khi Minh (kênh "Tớ Là Minh") muốn làm hoặc làm tiếp một video kể chuyện 9:16 với **người hộp giống Roblox**, dựng 3D có chiều sâu, ánh sáng, bóng đổ, quần áo, vật liệu nổi khối, xóa phông, không cần Roblox Studio. Hình dựng bằng `rbx3d.py` (numpy + OpenCV), nhân vật phụ `nhanvat.py`, bối cảnh `bando.py`, âm thanh `sfx.py`, xuất bằng ffmpeg. Trả lời tiếng Việt, ngắn gọn (người dùng hay xem trên điện thoại).

Phong cách cũ (hình phẳng 2D, `r3d.py`) không dùng nữa.

## 0. Lấy file từ repo (đầu mỗi tập)

```
git clone --depth 1 https://github.com/leduccongminhmedia-prog/to-la-minh-shorts.git tlm && cd tlm
```
Làm việc **ngay trong thư mục `tlm`** (code tự tìm `assets/`). Không chép code vào skill.

| File | Dùng làm gì |
|---|---|
| `rbx3d.py` | Bộ dựng 3D: hình khối, vật liệu, ánh sáng, `character()`, nhân vật chính `minh()`, mặt `face()` |
| `nhanvat.py` | **Nhân vật phụ chi tiết** `npc(base, yaw, look, expr, ...)` + 19 nhân vật dựng sẵn `CAST` (mục B5) |
| `bando.py` | **Bối cảnh dựng sẵn** (phố, quảng trường, trường, công viên, lớp học, thư viện, phòng ngủ, tiệm bánh) + ~50 đạo cụ (mục B6) |
| `sfx.py` | **118 hiệu ứng tự tổng hợp** (`assets/sfx/`) + **127 âm thanh thật** (`assets/sfx_that/`) + `sfx.mix()` (mục B4) |
| `hieu_ung_chu.py` | Chữ/emoji/nhãn tên bật ra trên khung: `tag()`, `pop()`, `sprite()` |
| `ket_logo.py` | Đoạn kết logo có sẵn: `outro_frame(t)`, `OUTRO_DUR`, `OUTRO_SFX` (mục E) |
| `ep_mau.py` | Khuôn một tập ngắn: cảnh, máy quay, giật zoom, render song song, ghép. Chép thành `epN.py` rồi sửa |
| `episodes/biet_danh/` | Tập "Biệt danh động vật" hoàn chỉnh: `ep_bietdanh.py` (24 cảnh + kết logo), `ghep_giong.py` (ghép giọng + tiếng mèo thật + phụ đề), `chen_phu_de.py`. Khuôn tốt nhất cho tập mới |
| `subs.py` | Phụ đề 1 dòng, tối đa 4 chữ, từ khóa đỏ mận |
| `xem_thu.py` | Vẽ bảng xem thử: `python3 xem_thu.py nhan_vat | ban_do | mat` |
| `assets/faces/` | 24 biểu cảm × kiểu mắt a/b/c (PNG); kiểu d vẽ bằng code. Bảng: `assets/bang_bieu_cam.png`, `assets/bang_bieu_cam_d.jpg` |
| `assets/bang_nhan_vat.jpg`, `assets/bang_ban_do.jpg` | Ảnh xem nhanh nhân vật và bối cảnh có sẵn |
| `assets/sfx/` | 118 file .wav + `danh_sach.md` + `nghe_thu.html` (mở trên điện thoại, bấm nghe, có ô tìm) |
| `assets/sfx_that/` | 127 âm thanh thật CC0/MIT tải từ GitHub (wyzowl/sfx-kit, Kenney, Zulubo, Adafruit) + file người dùng gửi (`meo_that`). Nguồn, giấy phép: `NGUON.md`, `giay_phep/` |
| `nhap_sfx_that.py` | Nhập thêm âm thật từ repo đã clone vào `assets/sfx_that/` (đổi tên, cắt lặng, cân âm lượng) |
| `assets/minh_mau.jpg` | Ảnh mẫu trang phục nhân vật chính |
| `assets/numbers.mp3`, `assets/logo_to_la_minh.png` | Nhạc nền TEMPOREX – Numbers (48 kHz, ~3:04); logo kênh 1254×1254 |

- Code trong repo là bản chuẩn. Sửa code thì sửa file, rồi gửi file (hoặc zip) cho người dùng đưa lên repo (phiên này không đẩy lên GitHub được).
- Chỉ khi clone thất bại mới nhờ người dùng gửi nhạc, logo hoặc code.
- Người dùng đã biết rủi ro bản quyền của `numbers.mp3` và file trong `assets/sfx_that/` khi repo công khai và tự quyết định giữ; không nhắc lại. Không đưa giọng đọc chưa đăng, mật khẩu, khóa API hay thông tin riêng tư lên repo.

## BẮT BUỘC (kiểm tra trước khi giao)

1. **Mở đầu**: câu đầu lời dẫn bắt đầu bằng một trong: **"Ở thế giới này, …"**, **"Ở cái xã hội này, …"**, **"Ở cái cuộc sống này, …"**, **"Ở thị trấn này, …"**, và nêu luật lạ ngay trong câu. Người dùng viết mở đầu nào thì giữ mở đầu đó; mở đầu khác bốn câu trên thì sửa và báo.
2. **Kết**: đoạn kết logo (mục E) với chữ **"Hãy nhớ FOLLOW nhé!"**; câu kết lời dẫn **"Và hãy nhớ, tớ là Minh, hãy follow để theo dõi các video tiếp theo nhé."** (hoặc "Và tớ là Minh, hãy follow mình nhé.") đặt đúng lúc logo bật ra.
3. **Nhạc Numbers** luôn có trong bản cuối, tăng tốc 1.15x và cao giọng theo (mục D). Không thay nhạc khác, không tự tổng hợp nhạc (hiệu ứng âm thanh thì được).
4. **Giọng đọc** tăng tốc 1.15x và cao giọng theo (`asetrate`, không dùng `atempo`).
5. **Phụ đề**: 1 dòng, tối đa 4 chữ, từ khóa **đỏ mận (206, 32, 82)**, y ≈ 1240. Không dùng chữ vàng ở bất cứ đâu (đồng xu, vương miện màu vàng kim là vật thể, không phải chữ).
6. **Phong cách Roblox Studio chân thật**: nhân vật có quần áo, giày; vật liệu nổi khối; bóng đổ thật, AO, trời có mây, sương xa, xóa phông, máy quay luôn chuyển động; ngày `Lighting("day")`, đêm `Lighting("night")` + đèn, trong nhà `Lighting("indoor")`.
7. **Nhân vật chính luôn là `minh()`**, trang phục cố định như `assets/minh_mau.jpg`: hoodie đen có dây rút và túi trước, quần đen có túi hộp bên hông, giày trắng, tóc đen nhọn rối, vương miện vàng. Tay chân **khối vuông kiểu Roblox** (`limbs="block"`): bàn tay chỉ là phần màu da ở cuối khối tay, **không có ngón tay**; chân là khối quần + khối giày trắng, **không có vạch ngang**. Không đổi trang phục giữa các cảnh/tập; không dùng `npc()` cho Minh. Không vẽ logo Roblox: miếng vá trên ngực dùng chữ "M".
8. **Biểu cảm đúng lời kể**: mỗi cảnh chọn `expr` hợp cảm xúc của câu (mục B2), đổi biểu cảm ngay trên chữ quan trọng.
9. **Hiệu ứng âm thanh** có trong mọi video, chọn từ thư viện có sẵn (mục B4), không tự tổng hợp lại trừ khi thiếu thật.

## Nguyên tắc

- Truyện phải mới: có thể giữ *ý tưởng* từ video mẫu, nhưng nhân vật, tình huống, lời kể, kết phải khác. Video mẫu của kênh khác: nhắc rủi ro reup một lần.
- Không dùng logo Roblox hay nhân vật/trang phục có bản quyền. Logo kênh của người dùng thì dùng được.
- Giọng do người dùng làm (ElevenLabs, giọng "Nhật Phong"). Mình không tạo được giọng và không nghe được lời, chỉ căn theo khoảng lặng.

## Quy trình một tập (tạo task list)

1. **Kịch bản + danh sách cảnh quay** (mục A), ghi biểu cảm và hiệu ứng âm thanh cho từng cảnh. Người dùng nói "làm luôn"/"hoàn thiện" thì làm luôn.
2. **Lấy repo** (mục 0). Tập mới: chép `episodes/biet_danh/ep_bietdanh.py` thành `epN.py` (đã có kết logo, nhãn tên, chữ hiệu ứng, chia 2 tiến trình), xóa cảnh cũ, viết cảnh mới. Ưu tiên dùng `bando` và `npc` có sẵn.
3. **Dựng cảnh** trong `epN.py`. Vẽ thử 10–20 khung quan trọng thành contact sheet (`python3 epN.py sheet k:t k:t …`, `SCALE=0.3 SRES=768`), xem, sửa (lún/lơ lửng, che mặt, quá tối, sai biểu cảm, nhân vật quay lưng, khung cắt đầu).
4. **Bản xem nhanh** (mục B1): ~4 phút cho 60 giây, đã có hiệu ứng âm thanh + nhạc, gửi người dùng.
5. **Render bản thật** (~35–40 phút cho 60 giây), chạy nền rồi chờ bằng vòng `sleep` ≤ 9 phút mỗi lần (không trả lời khi chưa xong, tiến trình nền bị dừng sau khi trả lời).
6. **Giao bản chưa có giọng** + `phu_de_*.txt` (chỉ lời dẫn, mỗi câu một dòng, giữ dấu câu; dán nội dung vào chat trong khối code) + `*_loi_doc.txt` (theo cảnh, giây bắt đầu mỗi câu).
7. **Người dùng gửi giọng** (và file âm thanh thật nếu có) → ghép (mục C), chèn phụ đề (~1 phút, không render lại 3D), trộn nhạc + hiệu ứng (mục D).
8. **Kiểm tra** (mục F), gửi bằng SendUserFile (`display: render`). Lưu `epN.py`, lời đọc, phụ đề, script ghép vào `episodes/<tên>/`, gửi zip cho người dùng đưa lên repo.

## A. Kịch bản & máy quay

- Khung truyện: mở đầu (BẮT BUỘC 1) → luật lệ → ví dụ hài (2–3 cái) → nhân vật chính → biến cố → cao trào → cú lật → kết + đoạn kết logo.
- Video 45 giây–2 phút, cảnh quay 1,4–3 giây, không cảnh nào quá 4 giây. Lời đọc ~0,175 giây/âm tiết sau khi tăng tốc: cảnh phải đủ dài cho câu (tính trước, cộng 0,3 giây mỗi dấu phẩy).
- Máy quay chuyển động ≈95% cảnh: đẩy vào ~40%, trượt ngang ~35%, kéo ra ~20%; chạy đều, cắt khi máy đang chạy. Câu chốt: giật zoom 0,15–0,25 giây (`JOLT`) rồi trôi chậm; rung máy (`SHAKE`) khi va chạm.
- FOV dọc 58°. Mắt nhân vật ở ~40% chiều cao từ trên xuống; chừa phần dưới cho phụ đề. Trung cảnh ~40%, toàn cảnh ~20%, toàn thân ~17%, cận trung ~13%, cận đồ vật ~9%. Góc chéo là chính.
- Cảnh liền nhau đổi cỡ hoặc góc ≥30°; hai người nói chuyện giữ luật 180°.
- Nhân vật đang di chuyển: cho hướng mặt chéo về phía máy (không quay lưng), máy đặt phía trước hướng đi.
- Mỗi cảnh ghi: `#số | giây | bối cảnh | cỡ cảnh | kiểu máy | nhân vật + biểu cảm | hiệu ứng âm thanh | lời kể`.

**Series nhiều tập**: HUD trên cùng (tên series trái, Inter-ExtraBold 32 trắng viền đen; "Tập N" đỏ mận phải; không hiện ở đoạn kết logo). Tập giữa kết mở: câu hỏi + "Còn tiếp… Tập N+1". Tập cuối: "HẾT" + "Cảm ơn bạn đã xem!". Giữ nguyên nhân vật phụ (tên trong `CAST` hoặc dict `look`), chép sang tập sau.

## B. Dựng hình với `rbx3d.py`

- `Lighting("day" | "sunset" | "night" | "indoor" | "overcast")`, ghi đè được (`sun_dir=`, `haze=`).
- `Camera(pos, target, fov=58)`.
- `Part(center, size, color, R=, shape=, mat=, rad=, decal=, light=, emissive=)`. `shape`: `block`, `rbox` (bo góc), `spike` (nón/gai: cao phải lớn hơn bán kính đáy), `wedge` (dốc hướng +z), `ball`, `cylinder`, `head`.
- Vật liệu: Grass, Pavers, Brick, Cobblestone, CeramicTiles, WoodPlanks, Concrete, Asphalt, Slate, Sand, Marble, Cotton, Knit, Hair, Leather, Rubber, Metal, **Gold**, Glass, Neon, **Water** (mặt nước gợn, phản chiếu trời).
- **Decal** chỉ dán lên mặt +z của Part. Muốn dán lên mặt nằm ngang (vạch đường, khe vỉa hè) thì xoay tấm bằng `bando.UP`. Ảnh decal phải có viền trong suốt nếu Part bo góc.
- `render(cam, lt, parts, ground="Grass" | "Concrete" | None…, dof=, scale=, shadow_res=, bump=1)` → ảnh RGB 1080×1920. Trong nhà dùng `ground=None` (sàn là Part).
- Đồ cũ vẫn dùng được: `road()`, `house()`, `tree()`, `lamp_post()`, `fence()`, `coin()`; nhưng ưu tiên đồ mới trong `bando.py`.
- **`minh(base, yaw, expr, ...)`**: nhân vật chính. `character(...)` cho nhân vật đơn giản; nhân vật phụ chi tiết dùng `npc()` (B5). Diễn: `armL/armR` (giơ trước; chỉ tay `armR=88`; giơ thẳng lên 175), `armL_side/armR_side`, `legswing` (sin khi đi/chạy), `head_yaw/head_tilt` (âm = ngẩng lên), `scale` (người lớn 1.1–1.15, trẻ con 0.8–0.85, tí hon 0.3).

Quy tắc dựng cảnh:
- Đơn vị stud, mặt đất y = 0; nhân vật cao ~5,9. **Chân đặt đúng mặt đang đứng**: mặt đường y = 0,2; vỉa hè 0,6; quảng trường lát đá 0,6; sàn trong nhà 0.
- Nhân vật phụ khác màu áo/tóc/kiểu mặt với Minh; mỗi nhân vật giữ một kiểu mặt suốt tập.
- Nền luôn kín. `dof=0.4–0.8` cho trung/cận, `0–0.3` cho toàn cảnh.
- Nắng ngày từ trước-phải (0.45, 0.78, 0.5): đặt máy phía x dương. Đêm "trăng" từ trước-trái: đặt máy phía x âm, có đèn gần nhân vật.
- Mũ rộng vành, nón lá, mũ bảo hộ đổ bóng lên mặt: chọn góc máy thấp hơn đầu một chút hoặc dùng `Lighting("overcast")`.
- Đồ vàng: `mat="Gold"`, màu (255, 204, 48).
- Chữ, nhãn tên, emoji trên khung: dùng `hieu_ung_chu.py` (vẽ trên layer riêng rồi `alpha_composite`).
- Nhân vật bị thứ khác (cây, đèn, bảng chữ) che: dời máy hoặc đồ, không để che mặt.

## B1. Thời gian render & cách giảm

| Thiết lập | Giây/khung | 60 giây video, 2 tiến trình |
|---|---|---|
| Bản thật: `SCALE=0.667 SRES=1536`, 30 fps | ~2,5 (phố `bando.PHO` ~3,3; cận mặt ~4) | ~35–40 phút |
| Bản thật 24 fps (`FPS=24`) | như trên | ~30 phút |
| Bản xem nhanh: `SCALE=0.35 SRES=768`, 12 fps | ~0,5–0,75 | ~4 phút |

- Luôn làm bản xem nhanh trước (`TAG=nhap`). Chỉ render lại cảnh bị sửa (xóa đúng `shotK.mp4`). Đổi giọng, phụ đề, nhạc, hiệu ứng âm thanh không cần render lại 3D.
- Bối cảnh tĩnh dựng một lần ở mức module; `build(t)` chỉ thêm nhân vật/đồ chuyển động. Chia cảnh chẵn/lẻ cho 2 tiến trình.
- Ảnh tĩnh, thumbnail dùng `scale=1` (~4–5 giây/khung).

## B2. Biểu cảm (`expr=`) và kiểu mặt

| Cảm xúc trong lời kể | `expr` |
|---|---|
| bình thường, kể chuyện | `neutral`, `smile` |
| vui, được lợi, khoe | `happy`, `laugh`, `smug`, `wink` |
| bất ngờ, phát hiện | `surprised`, `shocked`, `awe` |
| sợ, run, toát mồ hôi | `scared`, `nervous`, `worried` |
| buồn, hỏng việc | `sad`, `crying`, `disappointed` |
| tức, khó chịu | `angry`, `annoyed`, `disgusted` |
| nghĩ, có ý, nghi | `thinking`, `idea`, `doubt`, `determined` |
| ngượng, buồn ngủ | `embarrassed`, `sleepy` |

Tên tiếng Việt cũng dùng được (`"ngac_nhien"`, `"khoc"`, `"nhay_mat"`…, xem `EXPR_ALIAS`). Kiểu mặt (`face_style` / `mat` trong `look`): `a` mắt đen bóng (Minh dùng `a`), `b` mắt chấm, `c` mắt anime, **`d` mắt tròn to kiểu hoạt hình** (vẽ bằng code, đủ 24 biểu cảm). Thêm chi tiết bằng `+`: `kinh`, `kinh_vuong`, `kinh_den`, `mi`, `ria`, `ria_trang`, `rau`, `ma_hong`, `tan_nhang` (vd. `"d+kinh+mi"`). Đổi biểu cảm trong cảnh: `expr="surprised" if t < 0.9 else "laugh"`.

## B3. Phụ đề `subs.py`

Mỗi đoạn nói khai báo `(giây đặt trên video, [(src_s, src_e)], "chữ")` (mốc trên file giọng **gốc**). `SB.build(lines, [])` chia cụm ≤4 chữ, đổi mốc theo 1.15x (truyền `[]` để phụ đề không bị cắt ở ranh giới cảnh khi câu nói kéo sang cảnh sau); `SB.draw(frame_rgba, t, subs)`. Từ khóa `*từ*` (dấu câu sau từ khóa vẫn đúng: `*lâm*.`); ngắt cụm thủ công bằng `/`. Bỏ phụ đề cho câu đã có chữ trên màn hình (vd. "MEO!") và cho đoạn kết logo. Chèn lên video có sẵn: `chen_phu_de.py hinh.mp4 ra.mp4` (đọc `subs_*.json`).

## B4. Hiệu ứng âm thanh `sfx.py` — thư viện có sẵn

Hai kho có sẵn, không phải làm lại: **127 âm thanh thật** trong `assets/sfx_that/` (tên kết thúc `_that`) và 118 hiệu ứng tự tổng hợp trong `assets/sfx/`. Danh sách đầy đủ: `assets/sfx/danh_sach.md`; nghe thử cả hai: `assets/sfx/nghe_thu.html`. **Ưu tiên âm thật**: `sfx.PREFER_REAL = True` (mặc định) nên gọi tên thường như `"luot"`, `"meo"`, `"ka_ching"`, `"khung_lai"` mà có bản `_that` thì tự dùng bản thật; muốn bản tổng hợp thì gọi tên tiếng Anh (`"whoosh"`) hoặc đặt `sfx.PREFER_REAL = False`.

```python
SFX = [(0.0, "luot"), (2.4, "dong_xu", -3), (3.0, "meo", 0, 0.0, +2),   # (giây, tên, dB, pan -1..1, cao độ nửa cung)
       dict(t=0, ten="mua", db=-4, dai=12.0)]                         # tiếng nền lặp/cắt đủ 12 giây, có fade
sfx.mix(SFX, DUR, "sfx.wav")
```
Mọi hiệu ứng tự cân độ to (hiệu ứng ngắn ~−21 dB RMS, tiếng nền ~−30 dB) nên dB chỉ để chỉnh thêm. File thật trong `assets/sfx_that/<tên>.wav|mp3` (vd. `meo_that`) dùng bằng đúng tên file. Thêm hiệu ứng mới: viết hàm trong `sfx.py`, thêm dòng vào `CATALOG`, chạy `python3 sfx.py chi <tên>` rồi `python3 sfx.py html`.

| Nhóm | Tên (tiếng Việt) |
|---|---|
| Chuyển cảnh | `luot`, `luot_nhanh`, `luot_tram`, `luot_doi`, `giat_zoom`, `dap_zoom`, `va_dap`, `hut_nguoc`, `nhieu_so`, `dung_bang`, `tua_nguoc`, `chup_anh`, `chop_sang` |
| Chữ & giao diện | `bat_ra`, `bat_ra_2`, `bong_bong`, `bam`, `chon`, `vuot`, `go_chu`, `thong_bao`, `tin_nhan`, `dem_so`, `ting`, `dung`, `sai`, `coi_sai`, `len_cap`, `tang_suc`, `mat_suc`, `dong_xu`, `mua_xu`, `ka_ching`, `lap_lanh`, `phep_thuat`, `lung_linh` |
| Hài hước | `nhun`, `nhun_to`, `lo_xo`, `huyt_len`, `huyt_xuong`, `bop_coi`, `chit`, `truot_chan`, `bet`, `chay_vut`, `vut_di`, `rinh_rinh`, `im_lang` (dế kêu), `lac_lu`, `chop_mat`, `nuot`, `khung_lai`, `chot_hai`, `that_vong`, `thanh_cong`, `trong_cuon`, `chum_choe`, `vo_tay`, `cuoi_dam_dong`, `thac_mac`, `bat_ngo` |
| Căng thẳng | `dun_dun`, `cang_thang`, `hoi_hop`, `rung_ron`, `bi_an`, `tim_dap`, `dong_ho` |
| Hành động | `roi`, `dam`, `da`, `tat`, `nhay`, `tiep_dat`, `vung`, `rut_kiem`, `no`, `lua`, `vo_kinh`, `te_nuoc`, `suc_suc`, `buoc`, `buoc_chan`, `chay_bo` |
| Đồ vật | `go_cua`, `mo_cua`, `dong_cua`, `coi_xe`, `no_may`, `phanh_gap`, `chuong_dt`, `rung_dt`, `bao_thuc`, `chuong_truong`, `chuong`, `chuong_thap`, `nhai`, `ngay` |
| Động vật | `meo`, `gam` (hổ), `gau_gu`, `cho_sua`, `chim_hot`, `chuot_keu`, `vit_keu`, `bo_rong`, `ech_keu`, `ong_vo_ve`, `meo_xi`; file thật: `meo_that` |
| Tiếng nền | `gio`, `mua`, `sam`, `buoi_sang`, `dem`, `pho_xa`, `suoi`, `dam_dong` |

Âm thật (`assets/sfx_that/`, thêm `_that`): chuyển cảnh `luot`, `luot_nhanh`, `luot_tram`, `vut_gio`, `vut_vao`, `vut_di`, `hut_nguoc`, `cang_thang`, `ha_xuong`, `zoom_vao`, `zoom_ra`; va chạm `dam_manh`, `cop`, `roi`, `roi_nhe`, `va_dap`, `trong_dien_anh`, `dong_sam`, `kim_loai`, `sam`, `bum`, `bum_dien_anh`, `tut_tram`, `rung_dat`; bật ra & biến hình `bat_ra`, `bat_ra_to`, `bat_ra_nho`, `bien_mat`, `bong_bong`, `bum_khoi`, `no_tung`, `hien_ra`, `tan_bien`, `lat_the`, `bong_nay`, `lo_xo`, `xoay_tit`, `xi_hoi`, `bom_hoi`, `lon_len`, `thu_nho`, `cao_su`, `lap_lanh`, `lung_linh`; điểm nhấn ngắn `nhan_vui`, `nhan_manh`, `nhan_sang` (không dùng làm nhạc nền); ăn mừng & tiền `vo_tay`, `vo_tay_lon`, `phao_giay`, `phao_hoa`, `phao_no`, `dong_xu_roi`, `mua_xu`, `xu_xoay`, `ka_ching`, `dem_tien`; đúng/sai `dung`, `ta_da`, `thanh_cong`, `hong_viec`, `that_vong_nhe`, `bonk`, `sai`, `tu_choi`, `tin_nhan`, `thong_bao`, `ting`, `hoi`, `xac_nhan`; đồ vật `bao_thuc`, `dong_ho`, `dem_nguoc`, `hen_gio`, `chuong_dt`, `rung_dt`, `bam_so`, `chup_anh`, `khoa_cua`, `chuong_cua`, `chuong_tiem`, `lat_trang`, `gap_sach`, `tom_nuoc`, `mo_hop`, `keo_khoa`, `cat_keo`, `go_chu`, `viet_phan`, `viet_but`, `nguech_ngoac`, `bung_tay`, `vo_tay_mot`, `bam`, `cham_ly`, `giay`, `tha_xuong`, `gay_day`; kỹ thuật số `nhieu_so`, `bat_may`, `tat_may`, `tivi_nhieu`, `giai_ma`, `dem_so`, `robot`; đổ vỡ `vo_cua_kinh`, `vo_ly`, `bop_lon`, `cua_ket`, `cua_bi_khoa`, `xa_nuoc`, `roi_kim_loai`, `roi_hop`, `buoc`; hài `khung_lai`, `tua_nguoc`, `quay_dia`, `trong_cuon`, `chum_choe`, `o`, `mo_go`, `chuong_nho`, `chuong_lac`, `ma_am`; động vật `meo` (người dùng gửi), `qua_keu`.
- Thêm âm thật mới: `git clone --depth 1` repo GitHub có giấy phép CC0/MIT (shell thường chỉ ra được GitHub), thêm dòng vào bảng `L` trong `nhap_sfx_that.py`, chạy `python3 nhap_sfx_that.py <thư mục chứa repo>`, chép file giấy phép vào `assets/sfx_that/giay_phep/`, rồi `python3 sfx.py html`. Không lấy file không rõ giấy phép hoặc CC BY-NC. Repo MIT phải giữ kèm file giấy phép khi phát tán.

- Mật độ: ~1 hiệu ứng mỗi 1,5–3 giây, đặt vào cú cắt, giật zoom, chữ bật ra, va chạm, câu chốt; tiếng nền (gió, mưa, đêm, phố) chạy suốt cảnh ở −4…−8 dB. Không đè lên chữ quan trọng của lời đọc (−6 dB khi trùng giọng).
- Gợi ý: chuyển cảnh `luot`/`luot_nhanh`; nhãn tên, chữ hiện `bat_ra`; giật zoom `giat_zoom` (+ `dam` nếu là cú đánh); câu chốt mạnh `dap_zoom`; ý tưởng `ting`; nhặt tiền `dong_xu` + `lap_lanh`, trúng lớn `mua_xu`/`ka_ching`; ngã `truot_chan` hoặc `huyt_xuong` + `roi`; ngượng, im lặng `im_lang`; câu chốt hài `chot_hai`; thất bại `that_vong`/`coi_sai`; trước cú lật `cang_thang` hoặc `dun_dun`; bí mật `bi_an`; sợ `rung_ron` + `tim_dap`; nhận sức mạnh `tang_suc`/`phep_thuat`; mất sức mạnh `mat_suc`; chạy nhanh `chay_vut`; biến mất `vut_di`; nhân vật động vật dùng tiếng con vật tương ứng (ưu tiên file thật nếu có); đoạn kết logo `OUTRO_SFX`.

## B5. Nhân vật phụ `nhanvat.py`

```python
from nhanvat import npc, CAST
P += npc((2, 0.2, -17), yaw=-20, look="co_giao", expr="smile", armR=60)
P += npc(base, look=dict(CAST["hoc_sinh_nam"], shirt=(200, 60, 60), toc="xoan"))   # sửa chi tiết
```
- `CAST` có sẵn: `hoc_sinh_nam`, `hoc_sinh_nu` (áo trắng + khăn quàng đỏ), `ban_than` (áo kẻ, mũ len, tai nghe, quần đùi), `lop_truong` (áo bóng chày chữ L), `co_giao` (cardigan, thẻ đeo), `thay_giao` (sơ mi cà vạt, kính), `bac_nong_dan` (yếm, nón lá, ria), `ba_ngoai` (tạp dề, kính, búi tóc bạc), `ong_ngoai` (mũ nồi, ria trắng), `nha_khoa_hoc` (áo blouse, kính bảo hộ), `bac_si` (ống nghe), `thi_truong` (vest, dây đeo chéo, mũ rộng vành), `dj`, `doanh_nhan` (vest, tóc bob), `be_gai`, `vo_si` (võ phục, đai), `dau_bep`, `cong_nhan` (áo phản quang, mũ bảo hộ), `ten_trom` (hoodie đen, mũ len, kính đen). Xem `assets/bang_nhan_vat.jpg`.
- Khóa của `look`: `skin, shirt, ao, sleeve, sleeves, pants, quan ("long"/"shorts"/"vay"), vay, shoes, hair, toc, mu, mu_mau, acc, phu_kien, mat, scale, chu, mau2, mau3, blouse, tap_de, outfit`.
- `ao`: tron, so_mi, ke_ngang, cham_bi, bong_chay, cardigan, vest, blouse_lab, yem, tap_de, dong_phuc, vo_phuc, ao_bep, ao_phan_quang, hoodie_tron (áo có nếp gấp ">" ở tay, cổ, nút, túi). `toc`: ngan, re_ngoi, xoan, xu, bob, buoc_hai_ben, duoi_ngua, bui, bui_roi, dai, dinh, troc. `mu`: mu_len, mu_noi, non_la, mu_rong_vanh, mu_bao_ho, mu_dau_bep, cap, tophat. `acc` (3D): tai_nghe, kinh_tren_dau, kinh_bao_ho, tui_xach. `phu_kien` (vẽ trên áo): khan_quang_do, day_deo_the, vong_ngoc, deo_cheo, ca_vat, no, ong_nghe, dai_vo, but.
- Tai/đuôi động vật, cánh: viết hàm phụ trong `epN.py` như `ears()`, `squirrel_tail()`, `wings()` trong `episodes/biet_danh/ep_bietdanh.py`.

## B6. Bối cảnh `bando.py`

Dựng sẵn (gọi một lần ở mức module): `PHO(dem=)` (đường vạch vàng, vỉa hè bê tông, nhà ván ốp 2 tầng có chớp cửa và bồn hoa, tiệm bánh/tạp hóa mái hiên sọc, cây mùa thu, đèn lồng, ô tô, hộp thư, ghế, đồi xa; nhân vật trên đường z ≈ −14…−18, vỉa hè sau z ≈ −21, y = 0,6), `QUANG_TRUONG(dem=, ten=, bang=)` (ủy ban + tháp đồng hồ, băng rôn, đài phun nước; nhân vật y = 0,6 quanh z −12), `TRUONG_HOC(ten=)` (trường gạch đỏ, cột cờ, xe buýt, rổ bóng), `CONG_VIEN()` (hồ nước có lá súng, cầu gỗ, cây thông), `LOP_HOC(chu_bang=, ten_co=)`, `THU_VIEN()`, `PHONG_NGU(poster=)`, `TIEM_BANH(ten=)`. Trong nhà: `Lighting("indoor")`, `ground=None`, máy quay trong khoảng z = 0…12. Xem `assets/bang_ban_do.jpg`.

Đạo cụ lẻ: `duong`, `vach_qua_duong`, `den_long(on=)`, `cay_thu(mau=THU|XANH)`, `cay_thong`, `bui_cay`, `nha_ong(tang=, garage=, lit=)`, `cua_hang(ten=, mai_hien=)`, `toa_nha(ten=, thap=)`, `thap_dong_ho`, `oto(mau=)`, `xe_buyt(ten=)`, `hop_thu`, `ghe_cong_vien`, `thung_rac`, `tru_cuu_hoa`, `hang_rao_trang`, `doi`, `ho_nuoc`, `cau_go`, `ro_bong_ro`, `dai_phun_nuoc`, `bang_ron`, `bien` (biển chữ có emoji), `phong`, `cua_so_tuong`, `ke_sach`, `ban_hoc`, `ghe`, `giuong`, `tu_do`, `bang_trang`, `tranh`, `tham`, `chau_cay`, `dong_ho_tuong`. Chữ trên biển là tiếng Việt, tên tự đặt (không dùng tên thật của nơi khác).

## C. Ghép giọng đọc (khuôn: `episodes/biet_danh/ghep_giong.py`)

1. `ffmpeg -i vo.mp3 -vn -ac 1 -ar 44100 vo.wav`; `silencedetect=noise=-35dB:d=0.25` → các đoạn nói (in số đoạn, thời lượng).
2. Khớp đoạn với câu theo thứ tự và độ dài (~0,2 giây/âm tiết gốc); câu có dấu phẩy thường tách 2–4 đoạn. Viết bảng `MAP = [(chỉ số đoạn, chữ phụ đề từng đoạn), …]` theo `LINES` của tập; `assert` tổng số đoạn khớp. Nói rõ giả định với người dùng.
3. Tăng tốc `asetrate=44100*1.15,aresample=44100` → `vo115.wav`; mốc nguồn nhân 1/1.15.
4. Đặt từng đoạn: câu bắt đầu tại max(mốc kịch bản, câu trước kết thúc + 0,15); khoảng ngắt trong câu rút còn ≤0,20 giây (gốc). In bảng "mốc → nói từ…đến… (cảnh hết …)" để thấy câu nào tràn; tràn >0,3 giây vào cảnh có hành động thì dời hành động/giật zoom trong cảnh đó cho khớp chữ (chỉ render lại cảnh đó) và dời mốc hiệu ứng âm thanh theo.
5. File âm thanh thật người dùng gửi (tiếng mèo…): đổi sang wav mono 44,1 kHz, cắt khoảng lặng đầu, đặt đúng khung (có thể thay hẳn chữ tượng thanh trong giọng đọc), lưu vào `assets/sfx_that/` để dùng lại; báo người dùng đã thay hay chèn thêm.

## D. Trộn cuối: nhạc Numbers + giọng + hiệu ứng

Thay DUR, DUR*1.15, DUR-1.5 bằng số (chưa có giọng thì dùng `ghep()` trong `epN.py`):
```
ffmpeg -i video.mp4 -stream_loop -1 -i assets/numbers.mp3 -i voice.wav -i sfx.wav -filter_complex "[1:a]atrim=0:DUR*1.15,asetpts=N/SR/TB,asetrate=48000*1.15,aresample=44100,atrim=0:DUR,asetpts=N/SR/TB,aformat=channel_layouts=stereo,volume=0.42,afade=t=in:st=0:d=0.3,afade=t=out:st=DUR-1.5:d=1.5[m];[2:a]aformat=sample_rates=44100:channel_layouts=stereo,acompressor=threshold=0.08:ratio=4:attack=5:release=120:makeup=3,asplit[v1][v2];[m][v1]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=400[md];[3:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.8[s];[md][v2][s]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.8:level=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t DUR -movflags +faststart out.mp4
```
Mục tiêu: chỉ có nhạc ~−22…−24 dB, có giọng ~−18…−19 dB, max ≤ −1,5 dB. **Luôn `level=0`** trong `alimiter` (mặc định nó tự kéo đỉnh lên 0 dB).

## E. Đoạn kết logo (`ket_logo.py`, ~6,3 giây, cuối mọi video)

`outro_frame(t)` vẽ sẵn: nền gradient xanh, tia sáng xoay, ô vuông trôi, logo bật ra (back easing 0,7 giây, xoay −25°→0) + chớp trắng, hào quang nhịp đập, vệt sáng chéo 1,4–2,4 giây, pháo giấy 0,5 giây, "Hãy nhớ FOLLOW nhé!" (FOLLOW đỏ mận) ở 1,0 giây, 👍 ❤️ 🔔 ở 1,4 / 1,7 / 2,0 giây (chuông rung), Minh nhỏ nháy mắt ở góc. Âm thanh: `OUTRO_SFX`. Câu kết lời đọc bắt đầu ~0,4 giây sau khi đoạn kết bắt đầu; kéo dài đoạn kết nếu câu dài.

## F. Kiểm tra trước khi giao & lỗi đã gặp

1. Câu đầu đúng một trong bốn mở đầu; câu cuối đúng câu kết; có đoạn kết logo + "Hãy nhớ FOLLOW nhé!".
2. Nhạc và giọng đều 1.15x cao giọng; có hiệu ứng âm thanh nhưng không át giọng; `volumedetect` đúng mục tiêu; đủ thời lượng.
3. Phụ đề: in danh sách cụm, số chữ lớn nhất ≤4; không cụm nào thời lượng âm/quá ngắn; không còn dấu `*`; không đè mặt; không chữ vàng.
4. Trích 5–8 khung: Minh đúng trang phục, biểu cảm đúng lời kể, mắt không bị tóc/mũ che, chân chạm đất, mặt đủ sáng, nền kín, xóa phông, vàng sáng.

Lỗi đã gặp:
- Quay ngược nắng → áo đen thành mảng tối → đặt máy cùng phía nắng.
- Vẽ chữ alpha < 1 thẳng bằng ImageDraw lên RGBA → ghi đè → luôn vẽ lên layer trong suốt rồi `alpha_composite`.
- Thời lượng cảnh lẻ → dùng `round(dur*FPS)`.
- Phụ đề tách từ ghép → ngắt thủ công bằng `/`; đánh dấu từng từ khóa riêng `*bánh* *mì*`.
- Phụ đề bị cắt cụt khi câu nói kéo sang cảnh sau → `SB.build(lines, [])`.
- `alimiter` không có `level=0` → đỉnh 0 dB, to hơn mục tiêu.
- Giật zoom quá mạnh ở cận mặt (>25%) làm cắt vương miện → giữ 15–20%.
- Nhân vật đi ngang trước máy bị quay lưng → máy đặt phía trước hướng đi.
- `spike` thấp hơn bán kính đáy (nón lá) hiện sai → dùng chồng đĩa (`hat("non_la")`).
- Decal trên mặt nằm ngang không hiện → xoay tấm bằng `bando.UP`.
- Thiếu hàm bị `hasattr`/try che đi, hình mất mà không báo lỗi → xem contact sheet sau mỗi lần sửa.
- Các lỗi đã sửa trong `rbx3d.py` (lơ lửng, kim loại đen ban đêm, tóc che mắt, bóng răng cưa, vệt AO, nhiễu sọc gạch ở xa): giữ nguyên code repo.

## Ghi chú môi trường

- Workspace thường chỉ có numpy, OpenCV, PIL, scipy, ffmpeg (có libmp3lame); không cài thêm gói được. Font Inter/InterDisplay ở `/usr/share/fonts/opentype/inter/`; emoji Noto ở `/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf` (vẽ cỡ 109 rồi resize).
- Repo công khai nên `git clone` chạy được mà không cần nối GitHub; đẩy lên repo thì người dùng tự làm.
- File trong workspace mất khi sang phiên mới: lưu mọi thứ của tập vào `episodes/<tên>/` (gửi người dùng đưa lên repo).
