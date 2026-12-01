---
name: "nguoi-hop-story-shorts"
description: "Làm video Shorts dọc kể chuyện người hộp kiểu Roblox cho kênh Tớ Là Minh bằng Python: ~50 động tác, 15 con vật, máy quay theo cỡ cảnh, tuyết/mưa/nổ, giọng kể ngôi thứ nhất (miệng không nhép), nhạc Numbers, không đoạn kết."
---

# Người hộp 3D Story Shorts

Dùng khi Minh (kênh "Tớ Là Minh") muốn làm hoặc làm tiếp một video kể chuyện 9:16 với **người hộp giống Roblox**, dựng 3D bằng Python (numpy + OpenCV, ffmpeg). Làm trong Roblox Studio thì dùng skill `roblox-shorts-studio`. Trả lời tiếng Việt, ngắn gọn (người dùng hay xem trên điện thoại).

## 0. Lấy file từ repo (đầu mỗi tập)

```
git clone --depth 1 https://github.com/leduccongminhmedia-prog/to-la-minh-shorts.git tlm && cd tlm
```
Làm việc **ngay trong thư mục `tlm`**. Sửa code thì gửi file (hoặc zip) cho người dùng đưa lên repo (phiên này không đẩy lên GitHub được).

| File | Dùng làm gì |
|---|---|
| `ep_mau.py` | **Khuôn một tập** (clip mẫu 10 giây Minh + mèo + chó dưới tuyết). Chép thành `epN.py` |
| `cam.py` | Máy quay theo **tên cỡ cảnh** + kiểu máy, tự đặt mắt ở 40%, `kiem_khung()` (mục A2) |
| `chuyen_dong.py` | **~50 động tác + 9 tư thế** gọi bằng tên, đồ cầm tay, đặt tay vào điểm (mục B3) |
| `dong_vat.py` | **15 con vật**, mỗi con 12 động tác (mục B4) |
| `hieu_ung.py` | Tuyết, mưa, lá rơi, nắng lóa, khói bụi, nổ, lấp lánh, ?/!/tim/zzz, mồ hôi, nước mắt, vạch tốc độ; cảnh tuyết 3D (mục B5) |
| `rbx3d.py` | Bộ dựng 3D: hình khối, vật liệu, ánh sáng, `minh()`, `character()` (có tư thế), mặt, `zoom_blur()` |
| `dien.py` | Chớp mắt `chop()` |
| `ghep_giong.py` / `hoan_thien.py` / `kiem_tra.py` | Ghép giọng + phụ đề (C) / video cuối (D) / kiểm tra tự động (F) |
| `nhanvat.py`, `bando.py` | 19 nhân vật phụ `CAST` (B6), bối cảnh + ~50 đạo cụ (B7) |
| `sfx.py` | ~125 hiệu ứng tổng hợp + 127 âm thật, `sfx.mix()` (B8) |
| `subs.py`, `hieu_ung_chu.py`, `xem_thu.py` | Phụ đề; chữ/emoji bật ra; bảng xem thử |
| `assets/` | `numbers.mp3`, **bảng tra bằng ảnh** `bang_*.jpg`, `sfx/`, `sfx_that/` |

Người dùng đã biết rủi ro bản quyền của `numbers.mp3` và `assets/sfx_that/` khi repo công khai và tự quyết giữ; không nhắc lại. Không đưa giọng chưa đăng, mật khẩu, khóa API lên repo.

## Bảng tra bằng ảnh (xem trước khi chọn)

| Ảnh | Có gì |
|---|---|
| `assets/bang_chuyen_dong.jpg` | Mọi động tác + tư thế của `chuyen_dong.py`, có tên dưới mỗi ô |
| `assets/bang_dong_vat.jpg` | 15 con vật cạnh Minh (đúng tỉ lệ) + 12 động tác của chó |
| `assets/bang_hieu_ung.jpg` | Mọi hiệu ứng của `hieu_ung.py` trên cùng một cảnh |
| `assets/bang_co_canh.jpg` | 6 cỡ cảnh của `cam.py` (+ máy cao / thấp), có vạch mắt 40% và vùng phụ đề |
| `assets/bang_nhan_vat.jpg`, `bang_ban_do.jpg`, `bang_bieu_cam_minh.jpg`, `bang_bieu_cam_d.jpg` | Nhân vật phụ, bối cảnh, 46 biểu cảm của Minh (tên Anh / Việt), biểu cảm mặt tròn |

## BẮT BUỘC (kiểm tra trước khi giao)

1. **Mở đầu**: câu đầu bắt đầu bằng **"Ở thế giới này, …"**, **"Ở cái xã hội này, …"**, **"Ở cái cuộc sống này, …"** hoặc **"Ở thị trấn này, …"**, nêu luật lạ ngay trong câu. Mở đầu khác thì sửa và báo.
2. **Không có đoạn kết logo, không câu kêu gọi follow ở cuối**: video kết thúc ngay ở cú lật.
3. **Nhạc Numbers** luôn có, 1.15x cao giọng theo (`hoan_thien.py` tự làm). Không thay nhạc khác.
4. **Giọng đọc** 1.15x cao giọng theo (`asetrate`; `ghep_giong.py` tự làm).
5. **Phụ đề**: 1 dòng, ≤4 chữ, từ khóa **đỏ mận (206, 32, 82)**, y ≈ 1240, **không dấu câu**. Không dùng chữ vàng.
6. **Đồ họa chân thật, không chói**: `REAL=1` (mặc định). Không tăng độ rực, không bloom mạnh. Tuyết: `Lighting("snow")` + `ground="Snow"`.
7. **Nhân vật chính luôn là `minh()`** (hoặc `cd.minh_dong()`), trang phục cố định: hoodie đen, quần đen túi hộp, giày trắng, tóc đen nhọn rối, vương miện vàng, tay chân khối vuông, miếng vá chữ "M". Không đổi trang phục, không logo Roblox.
8. **Nhân vật sống**: mỗi cảnh có động tác (không đứng đơ: tối thiểu `dung_tho`); **không nhép miệng theo lời**: giọng là Minh kể chuyện ngôi thứ nhất ở ngoài khung, nên không truyền `talk`, miệng để theo biểu cảm (`expr`); mọi nhân vật `blink=dien.chop(T, seed=…)`; **biểu cảm đổi theo tình huống** (mục B2a): mỗi nhịp truyện, mỗi câu chốt, mỗi phản ứng với sự việc đều đổi mặt, không để Minh cười mỉm cả tập.
9. **Hiệu ứng âm thanh** có trong mọi video (B8); con vật xuất hiện thì có tiếng kêu (`dv.TIENG`).

## Nguyên tắc

- Truyện phải mới: giữ được *ý tưởng* từ video mẫu, nhưng nhân vật, tình huống, lời, kết phải khác. Video mẫu kênh khác: nhắc rủi ro reup một lần.
- Giọng do người dùng làm (ElevenLabs, "Nhật Phong"). Mình không nghe được: căn theo khoảng lặng, đo bằng `kiem_tra.py`, nhờ người dùng nghe câu lệch.

## Quy trình một tập (tạo task list)

1. **Kịch bản + danh sách cảnh** (A). Người dùng nói "làm luôn" thì làm luôn.
2. Lấy repo, chép `ep_mau.py` → `epN.py`, viết cảnh mới: chọn động tác/con vật/hiệu ứng/cỡ cảnh **theo tên** từ bảng ảnh.
3. **Xem thử** 10–20 khung: `SCALE=0.3 SRES=768 python3 epN.py sheet k:t …` — lệnh in luôn cảnh báo khung (đầu sát mép, mặt đè phụ đề). Sửa lún/lơ lửng, che mặt, cắt đầu, quay lưng, con vật che người.
4. **Bản xem nhanh**: `TAG=nhap FPS=12 SCALE=0.35 SRES=768 python3 epN.py render && … ghep`, gửi người dùng.
5. **Bản thật**: `python3 epN.py render` (B1). Chạy nền, chờ bằng `sleep` ≤ 9 phút mỗi lần; bị dừng thì chạy lại, đoạn xong được giữ.
6. **Giao bản chưa giọng** + `loi_doc.txt` (`số | giây → giây | lời`, dán trong khối code).
7. **Người dùng gửi giọng** → `ghep_giong.py` (C) → chỉnh cảnh có câu tràn → dựng lại cảnh Minh nói với `GIONG=…` → `GIONG=… PHU_DE=… python3 epN.py ghep`.
8. **`kiem_tra.py … --khung epN_khung.txt`** (F) + xem 5–8 khung, gửi bằng SendUserFile kèm lời đọc. Gợi ý 3 tiêu đề, mô tả, hashtag.

## A. Kịch bản

- Khung: mở đầu (BẮT BUỘC 1) → luật lệ → ví dụ hài (2–3) → Minh → biến cố → cao trào → **cú lật gắn với Minh** → hết.
- **Cảnh đầu (1–2 giây)**: thấy ngay Minh và luật lạ bằng hình, máy đang đẩy vào; không mở bằng phong cảnh trống.
- Cứ 2–3 cảnh có một trò hài bằng hình: ngã (`nga_sap`, `nga_ngua`, `truot_chan`), giật mình + `!`, con vật phản ứng, nổ, vạch tốc độ.
- Video 40 giây–2 phút; cảnh 1,2–3 giây, không quá 4 giây. Lời ~0,175 giây/âm tiết sau tăng tốc (+0,3 giây mỗi dấu phẩy).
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
- **Di chuyển**: `dung`, `dung_tho`, `di` (~4 stud/giây, tự tiến theo `yaw`), `chay` (~11), `ron_ren`, `chay_tron`, `nhay_tai_cho`, `nhay_toi`, `nga_sap`, `nga_ngua`, `truot_chan`, `lan`, `ngoi_xuong`, `dung_day`.
- **Cử chỉ**: `vay_tay`, `vay_hai_tay`, `chi_tay`, `chi_len`, `vo_tay`, `khoanh_tay`, `chong_nanh`, `cui_chao`, `up_mat`, `gai_dau`, `suy_nghi`, `nhun_vai`, `lac_dau`, `gat_dau`, `dang_tay`, `gio_tay_hoi`.
- **Hành động**: `dap_bua`, `nem`, `day`, `keo`, `be_do`, `be_qua_dau`, `goi_dien`, `xem_dien_thoai`, `an`.
- **Cảm xúc**: `run_so`, `giat_minh`, `cuoi_rung_vai`, `cuoi_lan`, `nhay_mung`, `guc_dau`, `khoc`, `gian_dam_chan`, `ngai`, `ngu_gat`.
- **Tư thế tĩnh**: `ngoi_ghe`, `ngoi_xom`, `ngoi_bet`, `ngoi_bo_goi`, `quy`, `quy_mot_goi`, `nam_ngua`, `nam_up`, `nam_nghieng`.
- Không truyền `expr` thì tự chọn biểu cảm hợp (`cd.GOI_Y_MAT`). Động tác một lần dài `cd.DAI[tên]` giây rồi giữ tư thế cuối. `toc=` tốc độ, `manh=` biên độ.
- **Đồ cầm tay** `cd.do_vat(tên)`: `bua`, `dien_thoai`, `hop`, `co`, `coc`, `sach`, `kiem`, `gay`, `hoa`, `kem`, `bong_bay`, `tui`, `muong`.
- Tay Roblox ngắn: chạm cằm/miệng thì khuỷu tay phải nâng cao (bình thường, giống Roblox).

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
- `CAST`: `hoc_sinh_nam`, `hoc_sinh_nu`, `ban_than`, `lop_truong`, `co_giao`, `thay_giao`, `bac_nong_dan`, `ba_ngoai`, `ong_ngoai`, `nha_khoa_hoc`, `bac_si`, `thi_truong`, `dj`, `doanh_nhan`, `be_gai`, `vo_si`, `dau_bep`, `cong_nhan`, `ten_trom`. Xem `assets/bang_nhan_vat.jpg`.
- Khóa `look`: `skin, shirt, ao, sleeve, sleeves, pants, quan ("long"/"shorts"/"vay"), vay, shoes, hair, toc, mu, mu_mau, acc, phu_kien, mat, scale, chu, mau2, mau3, blouse, tap_de, outfit`.
- `ao`: tron, so_mi, ke_ngang, cham_bi, bong_chay, cardigan, vest, blouse_lab, yem, tap_de, dong_phuc, vo_phuc, ao_bep, ao_phan_quang, hoodie_tron. `toc`: ngan, re_ngoi, xoan, xu, bob, buoc_hai_ben, duoi_ngua, bui, bui_roi, dai, dinh, troc. `mu`: mu_len, mu_noi, non_la, mu_rong_vanh, mu_bao_ho, mu_dau_bep, cap, tophat. `acc`: tai_nghe, kinh_tren_dau, kinh_bao_ho, tui_xach. `phu_kien`: khan_quang_do, day_deo_the, vong_ngoc, deo_cheo, ca_vat, no, ong_nghe, dai_vo, but.
- Nhân vật phụ khác màu áo/tóc/kiểu mặt với Minh; giữ một kiểu mặt suốt tập. Người lớn `scale` 1.1–1.15, trẻ con 0.8–0.85.

## B7. Bối cảnh `bando.py`

`PHO(dem=)` (đường z ≈ −14…−18, vỉa hè y = 0,6), `QUANG_TRUONG`, `TRUONG_HOC`, `CONG_VIEN()`, `LOP_HOC`, `THU_VIEN()`, `PHONG_NGU`, `TIEM_BANH`; cảnh tuyết: tự ghép từ `hieu_ung` (xem `_canh_tuyet()` trong `ep_mau.py`).

Ba bối cảnh mới, mỗi cái đi kèm ánh sáng và mặt đất riêng (nhân vật đứng quanh khoảng trống ghi trong docstring, máy z > 0 nhìn về −z):

| Bối cảnh | `ground=` | Ánh sáng | Nhân vật đứng | Có gì |
|---|---|---|---|---|
| `B.BIEN()` | `"Sand"` | `B.anh_sang("bien")` | (0, 0, −6), trống x −6…6 | biển + bọt sóng từ z ≈ −16, dừa, dù, khăn tắm, lâu đài cát, chòi cứu hộ, thuyền, đảo xa |
| `B.RUNG()` | `"LeafyGrass"` | `B.anh_sang("rung")` | (0, 0, −6) trên đường mòn | cây rừng to, thông, đường mòn đất chạy sâu, nấm đỏ, khúc gỗ, sương xanh |
| `B.PHO_DEM()` | `"Grass"` | `B.anh_sang("dem")` | như `PHO`, gần đèn x ≈ −8 hoặc 13 cho mặt sáng | phố đêm + biển neon, dây đèn, vũng nước sau mưa |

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

## C. Ghép giọng: `ghep_giong.py`

```
python3 ghep_giong.py --giong giong.mp3 --loi loi_doc.txt --ra out [--dai <giây>]
```
- `loi_doc.txt`: `số | giây → giây | lời`; `*từ*` = từ khóa đỏ mận; `/` = ngắt cụm; `[-]` cuối câu = không phụ đề.
- Ra `voice_final.wav`, `subs.json`, `bao_cao.txt`. Câu "TRÀN" > 0,3 giây vào cảnh có hành động: kéo dài cảnh hoặc dời hành động; số đoạn ít hơn số câu thì giảm `--lang` hoặc gộp câu.

## D. Ghép cuối

`GIONG=out/voice_final.wav PHU_DE=out/subs.json python3 epN.py ghep`: nối hình, trộn âm thanh, phụ đề, nhạc Numbers 1.15x, giọng nén nhẹ, `alimiter level=0`; còn ghi `epN_khung.txt` (cảnh báo khung).

## F. Kiểm tra trước khi giao & lỗi đã gặp

```
python3 kiem_tra.py epN_video.mp4 --phu_de out/subs.json --giong out/voice_final.wav --dai <giây> --khung epN_khung.txt
```
Tự đo: 1080×1920, fps, độ dài, âm lượng, đỉnh, khung lặp, luật phụ đề, phụ đề ↔ tiếng nói, **khung hình** (đầu sát mép, mặt đè phụ đề). Rồi tự xem 5–8 khung: Minh đúng trang phục, có động tác, biểu cảm đúng lời, miệng không nhép theo giọng kể, chân chạm đất, con vật không che mặt, đủ sáng; câu đầu đúng mở đầu; không đoạn kết.

Lỗi đã gặp:
- Hai nhân vật ±1,5 với máy gần → một người ra khỏi khung → ±2,2, khung rộng hơn (`span`) hoặc `C.hai_nguoi()`.
- Giật zoom ở cận mặt mạnh hoặc máy quá gần → mất vương miện; dấu `?`/`!` bị cắt → tăng `span`.
- Con vật đứng giữa máy và Minh → che mặt → đặt lệch, đổi `goc`, nâng máy.
- Ngã ngửa làm mặt rơi xuống vùng phụ đề → `diem=` hàm bám theo đầu, quay ngang hông. Máy ở phía cánh tay đang vẫy → tay che mặt → quay Minh về phía máy.
- Con vật ngồi mà đầu ngửa lên trời → đã sửa (đầu bù góc ngồi); `look_at` của con vật lấy theo chỗ đầu thật.
- Quay ngược nắng → áo đen thành mảng tối. Thế giới hai nửa đảo dấu biên → kiểm tra sheet.
- Vẽ chữ alpha < 1 thẳng lên RGBA → ghi đè → layer trong suốt rồi `alpha_composite`. `cv2.putText` chỉ vẽ lên ảnh uint8.
- `alimiter` thiếu `level=0` → đỉnh 0 dB. Thời lượng cảnh lẻ → `round(dur*FPS)`.
- `spike` thấp hơn bán kính đáy hiện sai → dùng `cylinder` chồng tầng (cây thông tuyết).
- Khói nổ che kín khung → giảm cỡ, đặt xa máy.
- Phụ đề bị cắt cụt khi câu kéo sang cảnh sau → `SB.build(lines, [])`. Phụ đề tách từ ghép → ngắt bằng `/`; từ khóa đánh dấu riêng `*bánh* *mì*`.
- Decal trên mặt nằm ngang không hiện → xoay tấm bằng `bando.UP`. Thiếu hàm bị `hasattr`/try che đi → luôn xem contact sheet sau mỗi lần sửa.

## Ghi chú môi trường

- Workspace thường chỉ có numpy, OpenCV, PIL, scipy, ffmpeg; không cài thêm gói. Thường 2 nhân CPU. Font Inter ở `/usr/share/fonts/opentype/inter/`; emoji Noto ở `/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf`. Chữ trên bảng tra bằng PIL mặc định không có dấu tiếng Việt: dùng tên không dấu.
- Repo công khai nên `git clone` chạy được mà không cần nối GitHub; đẩy lên repo thì người dùng tự làm.
- Tiến trình nền bị dừng vài phút sau khi trả lời: chờ dựng xong rồi mới trả lời.
