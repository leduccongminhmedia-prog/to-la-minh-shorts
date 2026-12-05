# giangho (bản 2) - 4 nhân vật "giang hồ mạng" dạng người hộp Roblox

Đặt thư mục này trong repo `to-la-minh-shorts` (cạnh `rbx3d.py`, `nhanvat.py`, `chuyen_dong.py`).

| File | Nội dung |
|---|---|
| `giangho.py` | Model: `nv()`, `nv_dong()`, `vong_co()`; tóc/kính/nón/khuyên 3D, trang sức tay 3D, bọc xăm quanh tay |
| `xam.py` | Vẽ hình xăm (hồng, mẫu đơn, cá chép, đại bàng, mây, sóng, vạch gió, nền mực xám) và họa tiết áo, quần |
| `dao_cu_gh.py` | `xap_tien`, `ghe_da`, `ban_go`, `xe_tai` |
| `tao_sheet.py` | Vẽ lại bảng tra: `bang`, `bien_the`, `mat`, `dong_tac`, `xam`, `phu_kien`, `demo`, `anh` |
| `tieu_su/*.md` | Tiểu sử (tên hư cấu) + đặc điểm nhận dạng đã dựng |
| `assets/bang_*.jpg`, `assets/demo_4_nguoi.jpg` | Bảng tra: turnaround, biến thể, biểu cảm, động tác, xăm 4 phía, phụ kiện, đạo cụ, cảnh demo |
| `assets/anh/` | Ảnh rời: nhân vật × biến thể × 4 góc |
| `assets/tham_chieu/` | Ảnh tham chiếu bạn gửi |

## Dùng nhanh (trong epN.py ở gốc repo)
```python
import sys; sys.path.insert(0, "giangho")
import giangho as G, dao_cu_gh as D, chuyen_dong as cd
P += G.nv("nhan_vat_01.md", (0, 0, -10), yaw=15)                         # biến thể mặc định
P += G.nv_dong("nhan_vat_02.md", (4, 0, -10), "chong_nanh", t, yaw=-20)
P += G.nv("nhan_vat_03.md", base, vong_co=False)                                # bỏ vòng cổ
P += G.vong_co("nhan_vat_03.md")                                                # chỉ vòng cổ (khung thân: gốc = bàn chân)
P += D.ghe_da(14, -4, -25) + G.nv_dong("nhan_vat_03.md", (14, 0, -4), "ngoi_ghe", t, yaw=-25, bien_the="tee_dai_bang", them=cd.ngoi_len(1.99))
```

## Cách xăm được gắn
- Mỗi cánh tay có một dải xăm 4 mặt (trước, +x, sau, -x) × 2 stud. Dải dán lên mặt trước khối tay và 3 tấm mỏng ốp mặt bên/sau, nên nhìn góc nào cũng thấy, gập khuỷu vẫn đi theo tay.
- **Tay phải** của nhân vật nằm bên **trái màn hình** khi nhân vật quay mặt vào máy (trong rbx3d là `armL`).
- `giangho.py` móc vào hàm `_limb` của rbx3d lúc import; chỉ có tác dụng trong `G.nv()`, nhân vật khác không đổi.

## Nguyên tắc
- Mặt là mặt hộp Roblox. Nhận ra nhân vật qua tóc, kính, xăm, trang sức, trang phục. Tên lấy theo tên thư mục bạn đặt.
- Áo không in chữ nhãn hàng (luật 23 của skill).
- Chỉ nói những gì có trong `tieu_su/`; mục nào ghi "Chưa có thông tin" thì không tự thêm.
