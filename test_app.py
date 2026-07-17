import glob
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from scipy.signal import (
    butter,
    filtfilt,
    iirnotch,
    find_peaks
)

from scipy.ndimage import gaussian_filter1d

# =====================================================
# THÔNG SỐ
# =====================================================

FS = 8000

file_list = glob.glob("D:/VXL/VXL/inmp441_*.csv")

if len(file_list) == 0:
    print("Khong tim thay file")
    exit()

FILE_PATH = max(file_list, key=os.path.getctime)

print("Dang xu ly:", FILE_PATH)

# =====================================================
# HÀM LỌC
# =====================================================

def highpass(data, cutoff=20):

    nyq = FS/2

    b,a = butter(
        3,
        cutoff/nyq,
        btype='high'
    )

    return filtfilt(b,a,data)


def bandpass(data, low=25, high=150):

    nyq = FS/2

    b,a = butter(
        4,
        [low/nyq, high/nyq],
        btype='band'
    )

    return filtfilt(b,a,data)


def notch50(data):

    nyq = FS/2

    b,a = iirnotch(
        50/nyq,
        30
    )

    return filtfilt(b,a,data)

# =====================================================
# ĐỌC FILE
# =====================================================

df = pd.read_csv(FILE_PATH)

df = df.dropna()

signal = df["raw_24bit"].astype(float).values

time = df["timestamp_ms"].values / 1000

# =====================================================
# TIỀN XỬ LÝ
# =====================================================

signal = signal - np.mean(signal)

signal = highpass(signal)

signal = notch50(signal)

signal = bandpass(signal)

# =====================================================
# SHANNON ENERGY
# =====================================================

x = signal / np.max(np.abs(signal))

energy = -(x**2) * np.log(x**2 + 1e-12)

energy = gaussian_filter1d(
    energy,
    sigma=int(0.02*FS)
)

energy = energy / np.max(energy)

# =====================================================
# TÌM PEAK
# =====================================================

threshold = 0.25

peaks, _ = find_peaks(
    energy,
    height=threshold,
    distance=int(0.08*FS)
)

peak_times = time[peaks]

# =====================================================
# PHÂN LOẠI S1 S2
# =====================================================

S1 = []
S2 = []

i = 0

while i < len(peak_times)-1:

    dt = peak_times[i+1] - peak_times[i]

    # khoảng S1-S2 sinh lý

    if 0.08 <= dt <= 0.25:

        S1.append(peaks[i])
        S2.append(peaks[i+1])

        i += 2

    else:

        i += 1

# =====================================================
# TÍNH BPM
# =====================================================

heart_periods = []

for k in range(len(S1)-1):

    t1 = time[S1[k]]

    t2 = time[S1[k+1]]

    heart_periods.append(t2 - t1)

if len(heart_periods):

    bpm = 60 / np.mean(heart_periods)

else:

    bpm = 0

# =====================================================
# KẾT QUẢ
# =====================================================

print("\n===================")
print("SO PEAK:", len(peaks))
print("SO CAP S1-S2:", len(S1))
print("BPM:", round(bpm,1))
print("===================\n")

# =====================================================
# VẼ ĐỒ THỊ
# =====================================================

plt.figure(figsize=(16,10))

# ----------------------------------
# PCG
# ----------------------------------

plt.subplot(3,1,1)

plt.plot(
    time,
    signal,
    linewidth=0.8
)

plt.title(
    "PCG Filtered"
)

plt.grid(True)

# ----------------------------------
# ENERGY
# ----------------------------------

plt.subplot(3,1,2)

plt.plot(
    time,
    energy,
    color='red'
)

plt.axhline(
    threshold,
    color='green',
    linestyle='--'
)

plt.title(
    "Shannon Energy"
)

plt.grid(True)

# ----------------------------------
# S1 S2
# ----------------------------------

plt.subplot(3,1,3)

plt.plot(
    time,
    energy,
    color='black'
)

plt.scatter(
    time[S1],
    energy[S1],
    color='blue',
    s=60,
    label='S1'
)

plt.scatter(
    time[S2],
    energy[S2],
    color='red',
    s=60,
    label='S2'
)

for idx in S1:

    plt.axvline(
        time[idx],
        color='blue',
        alpha=0.3
    )

for idx in S2:

    plt.axvline(
        time[idx],
        color='red',
        alpha=0.3
    )

plt.title(
    f"S1/S2 Detection | BPM = {bpm:.1f}"
)

plt.legend()

plt.grid(True)

plt.tight_layout()

plt.show()