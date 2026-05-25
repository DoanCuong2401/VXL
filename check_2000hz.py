"""
check_2000hz.py
Kiểm tra tín hiệu 2000Hz từ INMP441
- Lấy 2000 mẫu ổn định (tránh đoạn nhiễu đầu)
- Vẽ waveform + FFT để xác nhận tần số
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import glob
import os

# ── Đọc file CSV mới nhất ──
files = glob.glob("D:/VXL/VXL/inmp441_*.csv")
latest = max(files, key=os.path.getmtime)
print(f"Doc file: {os.path.basename(latest)}")

df  = pd.read_csv(latest)
raw = df["raw_24bit"].to_numpy(dtype=np.float64)
N_total = len(raw)
FS = 16000  # sample rate thực tế trong firmware

print(f"Tong mau: {N_total} | fs={FS}Hz")

# ── Lấy 2000 mẫu ổn định từ đoạn giữa ──
# Tránh đoạn đầu (nhiễu khởi động) và đoạn âm lượng thay đổi
START = 10000   # bắt đầu từ mẫu 10000
END   = 12000   # lấy đúng 2000 mẫu
segment = raw[START:END]
n_seg   = len(segment)
t_seg   = np.arange(n_seg) / FS * 1000  # ms

# ── Bỏ DC offset ──
segment_ac = segment - segment.mean()

# ── Tính chu kỳ lý thuyết ──
# fs=16000Hz, f=2000Hz → T = 1/2000 = 0.5ms = 8 mẫu/chu kỳ
T_theory   = FS / 2000  # = 8 mẫu/chu kỳ
cycles_expected = n_seg / T_theory  # số chu kỳ trong 2000 mẫu = 250

print(f"\nLy thuyet 2000Hz:")
print(f"  T = {T_theory:.1f} mau/chu ky")
print(f"  2000 mau = {cycles_expected:.0f} chu ky")

# ── FFT ──
window   = np.hanning(n_seg)
fft_vals = np.fft.rfft(segment_ac * window)
fft_mag  = np.abs(fft_vals) * 2 / n_seg
freqs    = np.fft.rfftfreq(n_seg, d=1.0/FS)

# Tìm peak tần số
peak_idx  = np.argmax(fft_mag[1:]) + 1  # bỏ DC
peak_freq = freqs[peak_idx]
peak_amp  = fft_mag[peak_idx]
error_hz  = peak_freq - 2000

print(f"\nKet qua FFT:")
print(f"  Peak do duoc : {peak_freq:.1f} Hz")
print(f"  Tan so chuan : 2000.0 Hz")
print(f"  Sai so       : {error_hz:+.1f} Hz ({error_hz/2000*100:+.2f}%)")
print(f"  Bien do peak : {peak_amp:.0f}")
if abs(error_hz) < 50:
    print(f"  => DAT (sai so < 50Hz)")
else:
    print(f"  => CAN KIEM TRA LAI")

# ══════════════════════════════════════════
# VẼ ĐỒ THỊ
# ══════════════════════════════════════════
fig, axes = plt.subplots(3, 1, figsize=(14, 10))
fig.suptitle(f"Kiểm tra tín hiệu 2000Hz — INMP441  (fs={FS}Hz)",
             fontsize=13, fontweight="bold")

# ── Đồ thị 1: Toàn bộ tín hiệu, đánh dấu đoạn phân tích ──
ax1 = axes[0]
ax1.plot(raw, color="steelblue", linewidth=0.4, alpha=0.7)
ax1.axvspan(START, END, color="orange", alpha=0.25, label=f"Đoạn phân tích [{START}–{END}]")
ax1.axhline(0, color="red", linewidth=0.6, linestyle="--")
ax1.set_title("Toàn bộ tín hiệu — vùng cam là đoạn dùng để phân tích")
ax1.set_xlabel("Chỉ số mẫu (n)")
ax1.set_ylabel("raw 24-bit")
ax1.legend(fontsize=9)
ax1.grid(True, alpha=0.2)

# ── Đồ thị 2: Zoom 2000 mẫu — xem dạng sóng ──
ax2 = axes[1]
# Chỉ vẽ 400 mẫu đầu để thấy rõ chu kỳ
SHOW = 400
ax2.plot(t_seg[:SHOW], segment_ac[:SHOW],
         color="darkorange", linewidth=1.0)
ax2.axhline(0, color="red", linewidth=0.6, linestyle="--")

# Đánh dấu chu kỳ lý thuyết
for k in range(0, SHOW, int(T_theory)):
    ax2.axvline(k/FS*1000, color="green", linewidth=0.5,
                linestyle=":", alpha=0.6)

ax2.set_title(
    f"Dạng sóng 400 mẫu đầu của đoạn phân tích  |  "
    f"Lý thuyết: {T_theory:.0f} mẫu/chu kỳ  |  "
    f"Vạch xanh = mỗi chu kỳ 2000Hz")
ax2.set_xlabel("Thời gian (ms)")
ax2.set_ylabel("Biên độ (bỏ DC)")
ax2.grid(True, alpha=0.2)

# ── Đồ thị 3: FFT spectrum ──
ax3 = axes[2]
# Chỉ hiển thị 0–4000Hz
mask = freqs <= 4000
ax3.plot(freqs[mask], fft_mag[mask],
         color="#117A65", linewidth=1.0)
ax3.fill_between(freqs[mask], fft_mag[mask], alpha=0.2, color="#117A65")

# Đánh dấu 2000Hz chuẩn
ax3.axvline(2000, color="red", linewidth=1.2,
            linestyle="--", label="2000 Hz chuẩn")
# Đánh dấu peak đo được
ax3.axvline(peak_freq, color="orange", linewidth=1.2,
            linestyle="-", label=f"Peak đo: {peak_freq:.1f} Hz (sai số {error_hz:+.1f} Hz)")
ax3.scatter(peak_freq, peak_amp, s=50, color="orange", zorder=5)

ax3.set_title("FFT Spectrum — đỉnh phổ phải nằm đúng tại 2000 Hz")
ax3.set_xlabel("Tần số (Hz)")
ax3.set_ylabel("Biên độ")
ax3.legend(fontsize=9)
ax3.grid(True, alpha=0.2)
ax3.set_xlim(0, 4000)

plt.tight_layout()

out = latest.replace(".csv", "_check2000hz.png")
plt.savefig(out, dpi=130, bbox_inches="tight")
print(f"\n[FILE] {out}")
plt.show()