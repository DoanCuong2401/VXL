import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from scipy.signal import (
    butter,
    filtfilt,
    iirnotch,
    hilbert,
    find_peaks
)

# ==========================
# ĐỌC FILE
# ==========================

CSV_FILE = "heart.csv"
FS = 16000

df = pd.read_csv(CSV_FILE)

raw = df["raw_24bit"].values.astype(np.float64)

# ==========================
# BỎ DC
# ==========================

raw = raw - np.mean(raw)

# ==========================
# BANDPASS 20-250Hz
# ==========================

lowcut = 20
highcut = 250

b, a = butter(
    4,
    [lowcut/(FS/2), highcut/(FS/2)],
    btype='band'
)

pcg = filtfilt(b, a, raw)

# ==========================
# NOTCH 50Hz
# ==========================

b_notch, a_notch = iirnotch(
    50,
    30,
    FS
)

pcg = filtfilt(
    b_notch,
    a_notch,
    pcg
)

# ==========================
# ENVELOPE
# ==========================

env = np.abs(hilbert(pcg))

# ==========================
# PEAK DETECTION
# ==========================

peaks, _ = find_peaks(
    env,
    distance=int(0.2 * FS),
    prominence=np.max(env) * 0.25
)

# ==========================
# ĐÁNH GIÁ SNR
# ==========================

noise = raw - pcg

signal_power = np.mean(pcg**2)
noise_power  = np.mean(noise**2)

snr = 10*np.log10(
    signal_power /
    noise_power
)

print("\n===== FILTERED PCG =====")
print(f"SNR = {snr:.2f} dB")
print(f"Detected Peaks = {len(peaks)}")

# ==========================
# VẼ
# ==========================

t = np.arange(len(raw)) / FS

fig, ax = plt.subplots(
    3,
    1,
    figsize=(14,10),
    sharex=True
)

# Raw
ax[0].plot(t, raw)
ax[0].set_title("Raw Signal")
ax[0].grid(alpha=0.3)

# Filtered
ax[1].plot(t, pcg)
ax[1].set_title(
    f"Bandpass 20-250Hz + Notch50Hz | SNR={snr:.2f} dB"
)
ax[1].grid(alpha=0.3)

# Envelope
ax[2].plot(
    t,
    env,
    label="Envelope"
)

ax[2].scatter(
    peaks / FS,
    env[peaks],
    s=20
)

ax[2].set_title(
    f"Envelope + Peak Detection ({len(peaks)} peaks)"
)

ax[2].grid(alpha=0.3)

plt.tight_layout()
plt.show()