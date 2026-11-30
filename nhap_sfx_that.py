"""nhap_sfx_that.py - nhập âm thanh thật (CC0/MIT) từ các kho GitHub vào assets/sfx_that/ (đổi tên tiếng Việt, mono 44,1 kHz,
cắt lặng, cân đỉnh -1 dB) và ghi assets/sfx_that/danh_muc.json + NGUON.md.
    python3 nhap_sfx_that.py <thư mục chứa các repo đã clone>
Repo: wyzowl/sfx-kit (CC0), Calinou/kenney-interface-sounds (CC0), zulubo/Zulubo-Sounds (MIT), adafruit/Adafruit-Sound-Samples (CC0)."""
import os, sys, json, subprocess
import numpy as np
from scipy.io import wavfile

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "sfx_that")

SRC = {
    "sfxkit": ("sfx-kit/sounds", "wyzowl/sfx-kit", "CC0 1.0", "https://github.com/wyzowl/sfx-kit"),
    "kenney": ("kenney-interface-sounds/addons/kenney_interface_sounds", "Kenney – Interface Sounds (Calinou/kenney-interface-sounds)", "CC0 1.0",
               "https://github.com/Calinou/kenney-interface-sounds"),
    "zulubo": ("Zulubo-Sounds", "zulubo/Zulubo-Sounds (© 2020 Zach Tsiakalis-Brown)", "MIT", "https://github.com/zulubo/Zulubo-Sounds"),
    "ada": ("Adafruit-Sound-Samples", "adafruit/Adafruit-Sound-Samples (sonic-pi / misc, từ freesound.org)", "CC0 1.0",
            "https://github.com/adafruit/Adafruit-Sound-Samples"),
}

# (tên mới, nguồn, đường dẫn trong repo, nhóm, mô tả)
L = [
    # ---- chuyển cảnh
    ("luot_that", "sfxkit", "whooshes/whoosh-medium-medium.wav", "Chuyển cảnh", "lướt qua vừa, chuyển cảnh"),
    ("luot_nhanh_that", "sfxkit", "whooshes/whoosh-fast-hard.wav", "Chuyển cảnh", "lướt nhanh, mạnh (lia máy)"),
    ("luot_tram_that", "sfxkit", "whooshes/whoosh-slow-hard.wav", "Chuyển cảnh", "lướt chậm, nặng, đuôi dài"),
    ("vut_gio_that", "sfxkit", "swishes-and-zips/swish-medium.wav", "Chuyển cảnh", "vút qua như que quất gió"),
    ("vut_vao_that", "sfxkit", "swishes-and-zips/zip-in-medium.wav", "Chuyển cảnh", "vụt vào, dừng lại"),
    ("vut_di_that", "sfxkit", "swishes-and-zips/zip-out-medium.wav", "Chuyển cảnh", "vụt đi mất"),
    ("vuot_that", "sfxkit", "swipes/swipe-medium-firm.wav", "Chuyển cảnh", "vuốt màn hình"),
    ("hut_nguoc_that", "sfxkit", "reverse-whooshes/reverse-whoosh-medium-strong.wav", "Chuyển cảnh", "hút ngược dồn vào cú cắt"),
    ("cang_thang_that", "sfxkit", "risers-and-fallers/riser-2s-strong.wav", "Chuyển cảnh", "dâng lên 2 giây trước cú lật"),
    ("ha_xuong_that", "sfxkit", "risers-and-fallers/faller-1s-strong.wav", "Chuyển cảnh", "hạ xuống sau cao trào"),
    ("zoom_vao_that", "sfxkit", "bounce-spin-zoom/move-zoom-in.wav", "Chuyển cảnh", "zoom vào (giật zoom)"),
    ("zoom_ra_that", "sfxkit", "bounce-spin-zoom/move-zoom-out.wav", "Chuyển cảnh", "zoom ra"),
    # ---- va chạm, điện ảnh
    ("dam_manh_that", "sfxkit", "impacts/impact-heavy-hard.wav", "Va chạm", "cú nện chắc, mạnh"),
    ("cop_that", "sfxkit", "impacts/impact-medium-firm.wav", "Va chạm", "cốc! vật vừa rơi xuống gỗ"),
    ("roi_that", "sfxkit", "impacts/impact-heavy-soft.wav", "Va chạm", "rơi phịch xuống chỗ mềm"),
    ("roi_nhe_that", "sfxkit", "impacts/impact-light-firm.wav", "Va chạm", "vật nhỏ đặt xuống bàn"),
    ("va_dap_that", "sfxkit", "impacts/impact-deep-hard.wav", "Va chạm", "va đập sâu, rung"),
    ("trong_dien_anh_that", "sfxkit", "cinematic-hits/cinematic-drum-big.wav", "Va chạm", "trống lớn kiểu phim (câu chốt)"),
    ("dong_sam_that", "sfxkit", "cinematic-hits/cinematic-slam-big.wav", "Va chạm", "cửa lớn đóng sầm trong sảnh"),
    ("kim_loai_that", "sfxkit", "cinematic-hits/cinematic-metal-big.wav", "Va chạm", "thép va mạnh ngân dài"),
    ("sam_that", "sfxkit", "cinematic-hits/cinematic-thunder-big.wav", "Va chạm", "sấm sét"),
    ("bum_that", "sfxkit", "booms-and-bass/boom-hit-strong.wav", "Va chạm", "bùm trầm to"),
    ("tut_tram_that", "sfxkit", "booms-and-bass/bass-sub-drop-medium.wav", "Va chạm", "tụt trầm (sự thật phũ phàng)"),
    ("rung_dat_that", "sfxkit", "booms-and-bass/bass-rumble-medium.wav", "Va chạm", "mặt đất rung, sấm xa"),
    ("bum_dien_anh_that", "ada", "sonic-pi/misc_cineboom.wav", "Va chạm", "bùm điện ảnh"),
    # ---- bật ra, xuất hiện, biến đổi
    ("bat_ra_that", "sfxkit", "pops/pop-medium-in.wav", "Bật ra & biến hình", "bật ra (chữ, nhãn tên)"),
    ("bat_ra_to_that", "sfxkit", "pops/pop-large-in.wav", "Bật ra & biến hình", "bật ra to, tròn"),
    ("bat_ra_nho_that", "sfxkit", "pops/pop-small-in.wav", "Bật ra & biến hình", "bật ra nhỏ, sáng"),
    ("bien_mat_that", "sfxkit", "pops/pop-medium-out.wav", "Bật ra & biến hình", "biến mất (pop chìm xuống)"),
    ("bong_bong_that", "sfxkit", "pops/pop-large-bubble.wav", "Bật ra & biến hình", "bong bóng bloop"),
    ("bum_khoi_that", "sfxkit", "appear-and-vanish/appear-poof.wav", "Bật ra & biến hình", "bụp! biến mất trong làn khói"),
    ("no_tung_that", "sfxkit", "appear-and-vanish/appear-burst.wav", "Bật ra & biến hình", "nổ tung văng mảnh"),
    ("hien_ra_that", "sfxkit", "appear-and-vanish/appear-materialise.wav", "Bật ra & biến hình", "hiện ra từ hạt sáng"),
    ("tan_bien_that", "sfxkit", "appear-and-vanish/appear-dissolve.wav", "Bật ra & biến hình", "tan thành hạt bay đi"),
    ("lat_the_that", "sfxkit", "appear-and-vanish/appear-flip-quick.wav", "Bật ra & biến hình", "lật thẻ nhanh"),
    ("bong_nay_that", "sfxkit", "bounce-spin-zoom/move-bounce.wav", "Bật ra & biến hình", "bóng cao su nảy bonk bonk"),
    ("lo_xo_that", "sfxkit", "bounce-spin-zoom/move-spring.wav", "Bật ra & biến hình", "lò xo boing rung"),
    ("xoay_tit_that", "sfxkit", "bounce-spin-zoom/move-spin.wav", "Bật ra & biến hình", "xoay tít rồi dừng"),
    ("xi_hoi_that", "sfxkit", "shape-changes/transform-deflate.wav", "Bật ra & biến hình", "bóng bay xì hơi (thất bại hài)"),
    ("bom_hoi_that", "sfxkit", "shape-changes/transform-inflate.wav", "Bật ra & biến hình", "bơm phồng lên"),
    ("lon_len_that", "sfxkit", "shape-changes/transform-grow.wav", "Bật ra & biến hình", "to lên, lớn lên"),
    ("thu_nho_that", "sfxkit", "shape-changes/transform-shrink.wav", "Bật ra & biến hình", "thu nhỏ lại"),
    ("cao_su_that", "sfxkit", "shape-changes/transform-stretch.wav", "Bật ra & biến hình", "dây cao su kéo căng"),
    ("lap_lanh_that", "sfxkit", "shimmers/shimmer-medium-sparkle.wav", "Bật ra & biến hình", "lấp lánh (vàng, phép)"),
    ("lung_linh_that", "sfxkit", "shimmers/shimmer-long-bright.wav", "Bật ra & biến hình", "lung linh dài"),
    # ---- đoạn nhạc hiệu ngắn (sting) – chỉ dùng làm điểm nhấn, không làm nhạc nền
    ("nhan_vui_that", "sfxkit", "logo-stings/sting-playful-short.wav", "Điểm nhấn ngắn", "điểm nhấn vui nhộn"),
    ("nhan_manh_that", "sfxkit", "logo-stings/sting-bold-short.wav", "Điểm nhấn ngắn", "điểm nhấn mạnh, trống + hợp âm"),
    ("nhan_sang_that", "sfxkit", "logo-stings/sting-bright-short.wav", "Điểm nhấn ngắn", "điểm nhấn sáng lấp lánh"),
    # ---- ăn mừng, tiền
    ("vo_tay_that", "sfxkit", "celebration/celebration-applause-small.wav", "Ăn mừng & tiền", "vài người vỗ tay"),
    ("vo_tay_lon_that", "sfxkit", "celebration/celebration-applause-big.wav", "Ăn mừng & tiền", "cả hội trường vỗ tay"),
    ("phao_giay_that", "sfxkit", "celebration/celebration-confetti.wav", "Ăn mừng & tiền", "pháo giấy rơi"),
    ("phao_hoa_that", "sfxkit", "celebration/celebration-fireworks.wav", "Ăn mừng & tiền", "pháo hoa"),
    ("phao_no_that", "sfxkit", "celebration/celebration-popper.wav", "Ăn mừng & tiền", "pháo bông tay nổ"),
    ("dong_xu_roi_that", "sfxkit", "money/money-coin-drop.wav", "Ăn mừng & tiền", "đồng xu rơi lăn trên bàn"),
    ("mua_xu_that", "sfxkit", "money/money-coins-pour.wav", "Ăn mừng & tiền", "đổ cả nắm xu"),
    ("xu_xoay_that", "sfxkit", "money/money-coin-spin.wav", "Ăn mừng & tiền", "đồng xu xoay rồi nằm im"),
    ("ka_ching_that", "sfxkit", "money/money-register.wav", "Ăn mừng & tiền", "máy tính tiền ka-ching"),
    ("dem_tien_that", "sfxkit", "money/money-notes.wav", "Ăn mừng & tiền", "đếm tiền giấy"),
    # ---- thông báo, đúng sai
    ("dung_that", "sfxkit", "notifications/notification-success-ding-ding.wav", "Đúng/sai & thông báo", "ding ding! đúng rồi"),
    ("ta_da_that", "sfxkit", "notifications/notification-success-fanfare.wav", "Đúng/sai & thông báo", "ta-da nhỏ (marimba)"),
    ("thanh_cong_that", "sfxkit", "notifications/notification-success-sparkle.wav", "Đúng/sai & thông báo", "thành công lấp lánh"),
    ("hong_viec_that", "sfxkit", "notifications/notification-failure-deflate.wav", "Đúng/sai & thông báo", "xì hơi – hỏng việc kiểu hài"),
    ("that_vong_nhe_that", "sfxkit", "notifications/notification-failure-wobble.wav", "Đúng/sai & thông báo", "womp – thất vọng nhẹ"),
    ("bonk_that", "sfxkit", "notifications/notification-failure-thud.wav", "Đúng/sai & thông báo", "bonk – không ăn thua"),
    ("sai_that", "sfxkit", "notifications/notification-error-clear.wav", "Đúng/sai & thông báo", "sai rồi (chuông đi xuống)"),
    ("tin_nhan_that", "sfxkit", "notifications/notification-message-in-clear.wav", "Đúng/sai & thông báo", "tin nhắn đến"),
    ("thong_bao_that", "sfxkit", "notifications/notification-alert-clear.wav", "Đúng/sai & thông báo", "thông báo ding đôi"),
    ("ting_that", "sfxkit", "tones/tone-ding-mid.wav", "Đúng/sai & thông báo", "ting! có ý tưởng"),
    ("hoi_that", "kenney", "question_001.wav", "Đúng/sai & thông báo", "hả? câu hỏi"),
    ("xac_nhan_that", "kenney", "confirmation_002.wav", "Đúng/sai & thông báo", "xác nhận"),
    ("tu_choi_that", "sfxkit", "digital/digital-denied.wav", "Đúng/sai & thông báo", "từ chối, bíp bíp"),
    # ---- thời gian, điện thoại, máy móc
    ("bao_thuc_that", "sfxkit", "time/time-alarm.wav", "Đồ vật", "đồng hồ báo thức reo"),
    ("dong_ho_that", "sfxkit", "time/time-clock.wav", "Đồ vật", "đồng hồ tích tắc"),
    ("dem_nguoc_that", "sfxkit", "time/time-countdown.wav", "Đồ vật", "đếm ngược 3-2-1"),
    ("hen_gio_that", "sfxkit", "time/time-timer.wav", "Đồ vật", "hẹn giờ hết: ting ting"),
    ("chuong_dt_that", "sfxkit", "phone/phone-ring-classic.wav", "Đồ vật", "điện thoại bàn reo"),
    ("rung_dt_that", "sfxkit", "phone/phone-vibrate-table.wav", "Đồ vật", "điện thoại rung trên bàn"),
    ("bam_so_that", "sfxkit", "phone/phone-keypad.wav", "Đồ vật", "bấm số điện thoại"),
    ("chup_anh_that", "sfxkit", "mechanical/mechanical-shutter-heavy.wav", "Đồ vật", "bấm máy ảnh"),
    ("khoa_cua_that", "sfxkit", "mechanical/mechanical-lock-heavy.wav", "Đồ vật", "khóa cửa cạch"),
    ("chuong_cua_that", "sfxkit", "everyday-props/props-doorbell.wav", "Đồ vật", "chuông cửa ding dong"),
    ("chuong_tiem_that", "sfxkit", "everyday-props/props-shop-bell.wav", "Đồ vật", "chuông cửa tiệm leng keng"),
    ("lat_trang_that", "sfxkit", "everyday-props/props-page-turn.wav", "Đồ vật", "lật trang sách"),
    ("gap_sach_that", "sfxkit", "everyday-props/props-book-close.wav", "Đồ vật", "gập sách"),
    ("tom_nuoc_that", "sfxkit", "everyday-props/props-splash.wav", "Đồ vật", "rơi tõm xuống nước"),
    ("mo_hop_that", "sfxkit", "everyday-props/props-box-open.wav", "Đồ vật", "mở hộp các-tông"),
    ("keo_khoa_that", "sfxkit", "everyday-props/props-zip.wav", "Đồ vật", "kéo khóa áo/balo"),
    ("cat_keo_that", "sfxkit", "everyday-props/props-scissors.wav", "Đồ vật", "kéo cắt giấy"),
    ("go_chu_that", "sfxkit", "keyboard/keyboard-typing-quick-medium.wav", "Đồ vật", "gõ bàn phím nhanh"),
    ("viet_phan_that", "sfxkit", "writing-and-drawing/writing-chalk-write.wav", "Đồ vật", "viết phấn lên bảng"),
    ("viet_but_that", "sfxkit", "writing-and-drawing/writing-pencil-write.wav", "Đồ vật", "viết bút chì"),
    ("nguech_ngoac_that", "sfxkit", "writing-and-drawing/writing-scribble.wav", "Đồ vật", "vẽ nguệch ngoạc"),
    ("bung_tay_that", "sfxkit", "interface/click-snap-medium.wav", "Đồ vật", "búng tay tách"),
    ("vo_tay_mot_that", "sfxkit", "interface/click-clap-medium.wav", "Đồ vật", "vỗ tay một cái"),
    ("bam_that", "sfxkit", "interface/click-button-medium.wav", "Đồ vật", "bấm nút"),
    ("cham_ly_that", "sfxkit", "foley/foley-glass-touch.wav", "Đồ vật", "chạm ly leng keng"),
    ("giay_that", "sfxkit", "foley/foley-paper-touch.wav", "Đồ vật", "sột soạt giấy"),
    ("tha_xuong_that", "kenney", "drop_002.wav", "Đồ vật", "thả đồ nhỏ xuống"),
    ("gay_day_that", "kenney", "pluck_001.wav", "Đồ vật", "gảy dây"),
    # ---- kỹ thuật số
    ("nhieu_so_that", "sfxkit", "digital/digital-glitch-clear.wav", "Kỹ thuật số", "nhiễu số, lỗi game"),
    ("bat_may_that", "sfxkit", "digital/digital-power-up.wav", "Kỹ thuật số", "bật máy, khởi động"),
    ("tat_may_that", "sfxkit", "digital/digital-power-down.wav", "Kỹ thuật số", "tắt máy, sập nguồn"),
    ("tivi_nhieu_that", "sfxkit", "digital/digital-static.wav", "Kỹ thuật số", "tivi rè rè"),
    ("giai_ma_that", "sfxkit", "digital/digital-scramble.wav", "Kỹ thuật số", "chữ chạy loạn rồi giải mã"),
    ("dem_so_that", "sfxkit", "data/data-countup-medium.wav", "Kỹ thuật số", "số chạy tăng"),
    ("robot_that", "ada", "sonic-pi/glitch_robot1.wav", "Kỹ thuật số", "tiếng robot"),
    # ---- đổ vỡ, đồ vật thật (Zulubo, MIT)
    ("vo_cua_kinh_that", "zulubo", "Destruction/Window/windowBreak_LARGE.wav", "Đổ vỡ", "vỡ cửa kính lớn"),
    ("vo_ly_that", "zulubo", "Destruction/Glass/glass_break_02.wav", "Đổ vỡ", "vỡ ly"),
    ("bop_lon_that", "zulubo", "Destruction/Can/can_crush_0.wav", "Đổ vỡ", "bóp méo lon"),
    ("cua_ket_that", "zulubo", "Environment/cabinDoor_creak_lp.wav", "Đổ vỡ", "cửa gỗ kẽo kẹt"),
    ("cua_bi_khoa_that", "zulubo", "Interaction/DoorHandle/DoorLocked_03.wav", "Đổ vỡ", "vặn tay nắm, cửa bị khóa"),
    ("xa_nuoc_that", "zulubo", "Environment/toilet_flush.wav", "Đổ vỡ", "xả nước bồn cầu (hài)"),
    ("roi_kim_loai_that", "zulubo", "Interaction/Metal/drop_metal_03.wav", "Đổ vỡ", "rơi đồ kim loại"),
    ("roi_hop_that", "zulubo", "Interaction/Cardboard/drop_cardboard_02.wav", "Đổ vỡ", "rơi hộp các-tông"),
    ("buoc_that", "zulubo", "Footsteps/_Impacts/footstep_impact_concrete_02.wav", "Đổ vỡ", "một bước chân trên bê tông"),
    # ---- âm nhạc cụ, hài, động vật (Adafruit / sonic-pi, CC0)
    ("khung_lai_that", "ada", "sonic-pi/vinyl_scratch.wav", "Hài hước", "rít đĩa than – khoan đã!"),
    ("tua_nguoc_that", "ada", "sonic-pi/vinyl_rewind.wav", "Hài hước", "tua ngược băng"),
    ("quay_dia_that", "ada", "sonic-pi/vinyl_backspin.wav", "Hài hước", "quay ngược đĩa than"),
    ("trong_cuon_that", "ada", "sonic-pi/drum_roll.wav", "Hài hước", "trống cuộn"),
    ("chum_choe_that", "ada", "sonic-pi/drum_cymbal_hard.wav", "Hài hước", "chũm chọe"),
    ("o_that", "ada", "sonic-pi/misc_burp.wav", "Hài hước", "ợ (hài)"),
    ("mo_go_that", "ada", "sonic-pi/drum_cowbell.wav", "Hài hước", "chuông bò / mõ"),
    ("chuong_nho_that", "ada", "sonic-pi/perc_bell.wav", "Hài hước", "chuông nhỏ"),
    ("chuong_lac_that", "ada", "misc/sleigh_bell_adafruit.wav", "Hài hước", "chuông lắc leng keng"),
    ("ma_am_that", "ada", "sonic-pi/ambi_haunted_hum.wav", "Hài hước", "ù ù ma ám (cảnh rùng rợn)"),
    ("qua_keu_that", "ada", "sonic-pi/misc_crow.wav", "Động vật", "quạ kêu"),
]


def load(path):
    o = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(o, np.int16).astype(np.float32) / 32768


def clean(x, maxdur=6.0):
    a = np.abs(x); thr = max(a.max() * 0.01, 1e-4); idx = np.nonzero(a > thr)[0]
    if len(idx): x = x[max(0, idx[0] - int(0.005 * SR)): idx[-1] + int(0.05 * SR)]
    x = x[:int(maxdur * SR)].copy()
    n = min(len(x) // 4, int(0.004 * SR)); x[:n] *= np.linspace(0, 1, n)
    m = min(len(x) // 4, int(0.03 * SR)); x[-m:] *= np.linspace(1, 0, m)
    return x / (np.abs(x).max() + 1e-9) * 10 ** (-1 / 20)


def main(root):
    os.makedirs(OUT, exist_ok=True); cat = {}
    meo = os.path.join(OUT, "meo_that.wav")
    if os.path.exists(meo):
        cat["meo_that"] = dict(nhom="Động vật", mo="mèo kêu thật (người dùng gửi)", nguon="người dùng gửi", giay_phep="người dùng tự quyết", file="")
    names = set()
    for name, src, rel, nhom, mo in L:
        assert name not in names, name; names.add(name)
        base, label, lic, url = SRC[src]; p = os.path.normpath(os.path.join(root, base, rel))
        x = clean(load(p))
        wavfile.write(os.path.join(OUT, name + ".wav"), SR, (x * 32767).astype(np.int16))
        cat[name] = dict(nhom=nhom, mo=mo, nguon=label, giay_phep=lic, url=url, file=rel)
    json.dump(cat, open(os.path.join(OUT, "danh_muc.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "NGUON.md"), "w") as f:
        f.write("# Âm thanh thật – nguồn và giấy phép\n\nCác file trong thư mục này được cắt lặng, đổi sang mono 44,1 kHz và đổi tên. "
                "Giấy phép gốc nằm trong `giay_phep/`.\n\n"
                "- **CC0 1.0** (wyzowl/sfx-kit, Kenney, Adafruit): dùng tự do, kể cả thương mại, không bắt buộc ghi tên. "
                "Nếu muốn ghi: \"SFX Kit by Wyzowl\", \"Kenney.nl\".\n"
                "- **MIT** (zulubo/Zulubo-Sounds, © 2020 Zach Tsiakalis-Brown): dùng tự do; khi phát tán lại file (như trong repo này) "
                "phải giữ kèm `giay_phep/LICENSE_zulubo_MIT.txt`.\n\n| Tên | Dùng khi | Nguồn | File gốc | Giấy phép |\n|---|---|---|---|---|\n")
        for k, v in cat.items():
            f.write(f"| `{k}` | {v['mo']} | {v['nguon']} | {v.get('file', '')} | {v['giay_phep']} |\n")
    print(len(cat), "âm thanh ->", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
