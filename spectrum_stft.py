"""
spectrum_stft.py
Vẽ 3 đồ thị:
  1. FFT Spectrum (phổ tần số toàn bộ)
  2. STFT Spectrogram (phổ theo thời gian)
  3. Waveform + đánh dấu vùng STFT
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
from scipy.signal import stft
import glob
import os

# ── Đọc CSV ──────────────────────────────────────────────
files = glob.glob("D:/VXL/VXL/inmp441_*.csv")
latest = max(files, key=os.path.getmtime)
print(f"Doc file: {os.path.basename(latest)}")

df  = pd.read_csv(latest)
raw = df["raw_24bit"].to_numpy(dtype=np.float64)
FS  = 16000

# Bỏ DC offset
raw_ac = raw - raw.mean()

print(f"  So mau : {len(raw_ac)}")
print(f"  fs     : {FS} Hz")
print(f"  Thoi gian : {len(raw_ac)/FS*1000:.0f} ms")

# ══════════════════════════════════════════════════════════
# TÍNH TOÁN
# ══════════════════════════════════════════════════════════

# ── FFT toàn bộ ──
N      = len(raw_ac)
window = np.hanning(N)
fft_v  = np.fft.rfft(raw_ac * window)
fft_db = 20 * np.log10(np.abs(fft_v) / N + 1e-10)
freqs  = np.fft.rfftfreq(N, d=1.0/FS)

# Peak tần số
mask      = (freqs >= 100) & (freqs <= FS/2 - 100)
peak_idx  = np.argmax(fft_db[mask])
peak_freq = freqs[mask][peak_idx]
peak_db   = fft_db[mask][peak_idx]
print(f"\n  FFT peak : {peak_freq:.1f} Hz  ({peak_db:.1f} dB)")

# ── STFT ──
# nperseg=512 → độ phân giải tần số = 16000/512 = 31.25 Hz/bin
# overlap=75% → cửa sổ dày, spectrogram mịn hơn
NPERSEG  = 512
NOVERLAP = NPERSEG * 3 // 4

f_stft, t_stft, Zxx = stft(
    raw_ac,
    fs       = FS,
    window   = "hann",
    nperseg  = NPERSEG,
    noverlap = NOVERLAP
)
# Đổi sang dB
Zxx_db = 20 * np.log10(np.abs(Zxx) + 1e-10)
t_stft_ms = t_stft * 1000  # đổi sang ms

print(f"  STFT    : {NPERSEG} pts/frame, overlap {NOVERLAP}")
print(f"  Do phan giai tan so : {FS/NPERSEG:.2f} Hz/bin")
print(f"  Do phan giai thoi gian : {(NPERSEG-NOVERLAP)/FS*1000:.2f} ms/frame")

# ══════════════════════════════════════════════════════════
# VẼ
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(15, 12))
fig.suptitle(
    f"Phân tích phổ tần — INMP441  |  fs={FS}Hz  |  {N} mẫu  |  {N/FS*1000:.0f}ms",
    fontsize=13, fontweight="bold")

gs = fig.add_gridspec(3, 1, hspace=0.42, height_ratios=[1, 1.4, 1])

# ─────────────────────────────────────────
# Đồ thị 1: Waveform
# ─────────────────────────────────────────
ax1 = fig.add_subplot(gs[0])
t_ms_all = np.arange(N) / FS * 1000

ax1.plot(t_ms_all, raw_ac,
         color="steelblue", linewidth=0.4, alpha=0.8)
ax1.axhline(0, color="red", linewidth=0.6, linestyle="--", alpha=0.5)
ax1.set_title("Waveform (bỏ DC offset)", fontsize=10)
ax1.set_xlabel("Thời gian (ms)")
ax1.set_ylabel("Biên độ")
ax1.set_xlim(0, t_ms_all[-1])
ax1.yaxis.set_major_formatter(
    plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
ax1.grid(True, alpha=0.2)
ax1.tick_params(labelsize=8)

# ─────────────────────────────────────────
# Đồ thị 2: STFT Spectrogram
# ─────────────────────────────────────────
ax2 = fig.add_subplot(gs[1])

# Giới hạn hiển thị 0–4000Hz để thấy rõ vùng quan tâm
freq_max_show = 8000
freq_mask     = f_stft <= freq_max_show

im = ax2.pcolormesh(
    t_stft_ms,
    f_stft[freq_mask],
    Zxx_db[freq_mask, :],
    shading  = "gouraud",       # nội suy mịn
    cmap     = "inferno",       # màu tối = yếu, sáng = mạnh
    vmin     = np.percentile(Zxx_db, 30),   # bỏ noise floor
    vmax     = Zxx_db.max()
)

# Colorbar
cbar = fig.colorbar(im, ax=ax2, pad=0.01)
cbar.set_label("Cường độ (dB)", fontsize=8)
cbar.ax.tick_params(labelsize=7)

# Đường ngang đánh dấu 2000Hz
ax2.axhline(2000, color="cyan", linewidth=1.2,
            linestyle="--", alpha=0.9, label="2000 Hz")
ax2.axhline(peak_freq, color="lime", linewidth=0.8,
            linestyle=":", alpha=0.7,
            label=f"Peak FFT: {peak_freq:.0f} Hz")

ax2.set_title(
    f"STFT Spectrogram  |  "
    f"Cửa sổ Hann {NPERSEG} mẫu  |  "
    f"Độ phân giải: {FS/NPERSEG:.1f} Hz/bin  ×  {(NPERSEG-NOVERLAP)/FS*1000:.1f} ms/frame",
    fontsize=10)
ax2.set_xlabel("Thời gian (ms)")
ax2.set_ylabel("Tần số (Hz)")
ax2.set_xlim(0, t_stft_ms[-1])
ax2.set_ylim(0, freq_max_show)
ax2.legend(fontsize=8, loc="upper right",
           facecolor="black", labelcolor="white")
ax2.tick_params(labelsize=8)

# ─────────────────────────────────────────
# Đồ thị 3: FFT Spectrum
# ─────────────────────────────────────────
ax3 = fig.add_subplot(gs[2])

# Chỉ hiển thị 0–4000Hz
show_mask = freqs <= 8000
ax3.plot(freqs[show_mask], fft_db[show_mask],
         color="#1ABC9C", linewidth=0.9)
ax3.fill_between(freqs[show_mask], fft_db[show_mask],
                 fft_db[show_mask].min(),
                 alpha=0.15, color="#1ABC9C")

# Đánh dấu peak
ax3.axvline(peak_freq, color="red", linewidth=1.2,
            linestyle="--", alpha=0.8,
            label=f"Peak: {peak_freq:.1f} Hz  ({peak_db:.1f} dB)")
ax3.scatter(peak_freq, peak_db, s=50, color="red", zorder=5)
ax3.annotate(f"{peak_freq:.1f} Hz\n{peak_db:.1f} dB",
             xy=(peak_freq, peak_db),
             xytext=(peak_freq + 150, peak_db - 8),
             fontsize=8, color="red",
             arrowprops=dict(arrowstyle="->", color="red", lw=0.8))

ax3.set_title(
    f"FFT Spectrum (Hanning window, N={N})  |  "
    f"Độ phân giải: {FS/N:.3f} Hz/bin",
    fontsize=10)
ax3.set_xlabel("Tần số (Hz)")
ax3.set_ylabel("Biên độ (dB)")
ax3.set_xlim(0, 8000)
ax3.legend(fontsize=8)
ax3.grid(True, alpha=0.2)
ax3.tick_params(labelsize=8)

# ── Lưu ──
out = latest.replace(".csv", "_spectrum_stft.png")
plt.savefig(out, dpi=140, bbox_inches="tight", facecolor="white")
print(f"\n[FILE] {out}")
plt.show()