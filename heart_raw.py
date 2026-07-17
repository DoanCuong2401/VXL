import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import pywt

from scipy.signal import (
    butter,
    filtfilt,
    medfilt,
    iirnotch,
    find_peaks
)

from scipy.ndimage import gaussian_filter1d

# ==========================================
# CẤU HÌNH
# ==========================================

FILE_PATH = "D:/VXL/VXL/inmp441_20260617_175323.csv"

SAMPLE_RATE = 8000

RAW_24BIT_MIN = -8388608
RAW_24BIT_MAX = 8388607

# ==========================================
# HÀM XỬ LÝ
# ==========================================

def reject_out_of_range(data):

    mask = (
        (data < RAW_24BIT_MIN)
        |
        (data > RAW_24BIT_MAX)
    )

    clean = data.copy()

    if mask.any():

        valid_idx = np.where(~mask)[0]

        clean[mask] = np.interp(
            np.where(mask)[0],
            valid_idx,
            data[valid_idx]
        )

    return clean, mask


# ==========================================

def despike(data,
            kernel_size=9,
            threshold=6):

    med = medfilt(
        data,
        kernel_size=kernel_size
    )

    diff = data - med

    mad = np.median(
        np.abs(
            diff - np.median(diff)
        )
    )

    robust_std = 1.4826 * mad + 1e-9

    spike_mask = (
        np.abs(diff)
        >
        threshold * robust_std
    )

    clean = data.copy()

    clean[spike_mask] = med[spike_mask]

    return clean, spike_mask


# ==========================================

def highpass(data,
             fs,
             cutoff=20,
             order=4):

    nyq = fs / 2

    b, a = butter(
        order,
        cutoff / nyq,
        btype='high'
    )

    return filtfilt(b, a, data)


# ==========================================

def notch50(data,
            fs,
            q=30):

    nyq = fs / 2

    b, a = iirnotch(
        50 / nyq,
        q
    )

    return filtfilt(b, a, data)


# ==========================================

def bandpass(data,
             fs,
             low=25,
             high=90,
             order=6):

    nyq = fs / 2

    b, a = butter(
        order,
        [low/nyq, high/nyq],
        btype='band'
    )

    return filtfilt(b, a, data)


# ==========================================

def wavelet_denoise(signal,
                    wavelet='db6',
                    level=5):

    coeffs = pywt.wavedec(
        signal,
        wavelet,
        level=level
    )

    sigma = (
        np.median(
            np.abs(coeffs[-1])
        )
        /
        0.6745
    )

    threshold = (
        sigma
        *
        np.sqrt(
            2*np.log(len(signal))
        )
    )

    coeffs[1:] = [

        pywt.threshold(
            c,
            threshold,
            mode='soft'
        )

        for c in coeffs[1:]
    ]

    return pywt.waverec(
        coeffs,
        wavelet
    )[:len(signal)]


# ==========================================

def shannon_energy(signal):

    x = signal.copy()

    x = x / (
        np.max(np.abs(x))
        + 1e-12
    )

    energy = -(
        x**2
    ) * np.log(
        x**2 + 1e-12
    )

    return energy


# ==========================================

def estimate_snr(signal):

    signal_power = np.mean(signal**2)

    noise = signal - gaussian_filter1d(signal, 20)

    noise_power = np.mean(noise**2)

    snr = 10*np.log10(
        signal_power /
        (noise_power + 1e-12)
    )

    return snr


# ==========================================
# ĐỌC FILE
# ==========================================

if not os.path.exists(FILE_PATH):

    print("Không tìm thấy file")

    exit()

df = pd.read_csv(FILE_PATH)

raw = df["raw_24bit"].values.astype(float)

time_sec = (
    df["timestamp_ms"].values
    / 1000
)

print("Tổng số mẫu:", len(raw))

# ==========================================
# XỬ LÝ
# ==========================================

print("Loại dữ liệu lỗi...")

sig1, bad = reject_out_of_range(raw)

print(
    "Outlier:",
    bad.sum()
)

print("Despike...")

sig2, spikes = despike(sig1)

print(
    "Artifact:",
    spikes.sum()
)

print("Highpass 20Hz...")

sig3 = highpass(
    sig2,
    SAMPLE_RATE,
    cutoff=20
)

print("Notch 50Hz...")

sig4 = notch50(
    sig3,
    SAMPLE_RATE
)

print("Bandpass 25-90Hz...")

sig5 = bandpass(
    sig4,
    SAMPLE_RATE,
    low=25,
    high=90
)

print("Wavelet Denoise...")

sig6 = wavelet_denoise(sig5)

# ==========================================
# ENVELOPE
# ==========================================

energy = shannon_energy(sig6)

envelope = gaussian_filter1d(
    energy,
    sigma=int(
        SAMPLE_RATE*0.02
    )
)

# ==========================================
# PEAK DETECTION
# ==========================================

threshold = (
    np.mean(envelope)
    +
    2*np.std(envelope)
)

peaks, _ = find_peaks(
    envelope,
    height=threshold,
    distance=int(
        0.25*SAMPLE_RATE
    )
)

# ==========================================
# SNR
# ==========================================

snr_before = estimate_snr(sig1)

snr_after = estimate_snr(sig6)

print()

print(
    f"SNR trước lọc : {snr_before:.2f} dB"
)

print(
    f"SNR sau lọc   : {snr_after:.2f} dB"
)

print(
    f"Cải thiện     : {snr_after-snr_before:.2f} dB"
)

# ==========================================
# VẼ
# ==========================================

fig, ax = plt.subplots(
    4,
    1,
    figsize=(16,12)
)

# ==========================================

ax[0].plot(
    time_sec,
    sig1,
    linewidth=0.5
)

ax[0].set_title(
    "1. Raw PCG Signal"
)

ax[0].grid(True)

# ==========================================

ax[1].plot(
    time_sec,
    sig6,
    linewidth=0.7,
    color='steelblue'
)

ax[1].set_title(
    f"2. Filtered PCG | SNR={snr_after:.2f} dB"
)

ax[1].grid(True)

# ==========================================

zoom_start = 8
zoom_end = 12

mask = (
    (time_sec >= zoom_start)
    &
    (time_sec <= zoom_end)
)

ax[2].plot(
    time_sec[mask],
    sig6[mask],
    linewidth=0.8
)

ax[2].set_title(
    "3. Zoom tín hiệu PCG"
)

ax[2].grid(True)

# ==========================================

ax[3].plot(
    time_sec,
    envelope,
    color='crimson'
)

ax[3].scatter(
    time_sec[peaks],
    envelope[peaks],
    color='blue',
    s=30,
    zorder=5
)

ax[3].axhline(
    threshold,
    color='green',
    linestyle='--',
    label='Threshold'
)

ax[3].legend()

ax[3].set_title(
    f"4. Shannon Envelope | Peaks={len(peaks)}"
)

ax[3].grid(True)

plt.tight_layout()

plt.show()