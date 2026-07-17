import glob
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt, hilbert, iirnotch, medfilt

# ==========================================
# 1. CẤU HÌNH ĐƯỜNG DẪN FILE VÀ THÔNG SỐ
# ==========================================
# file_list = glob.glob("D:/VXL/VXL/inmp441_*.csv")
file_list = glob.glob("D:/VXL/VXL/inmp441_*.csv")
SAMPLE_RATE = 8000

RAW_24BIT_MIN = -8388608
RAW_24BIT_MAX = 8388607


# ==========================================
# 2. CÁC BƯỚC XỬ LÝ TÍN HIỆU
# ==========================================
def reject_out_of_range(data, lo=RAW_24BIT_MIN, hi=RAW_24BIT_MAX):
    mask = (data < lo) | (data > hi)
    cleaned = data.copy()
    if mask.any():
        valid_idx = np.where(~mask)[0]
        cleaned[mask] = np.interp(np.where(mask)[0], valid_idx, data[valid_idx])
    return cleaned, mask


def despike(data, kernel_size=9, threshold=6):
    med = medfilt(data, kernel_size=kernel_size)
    diff = data - med
    mad = np.median(np.abs(diff - np.median(diff)))
    robust_std = 1.4826 * mad + 1e-9
    spike_mask = np.abs(diff) > threshold * robust_std
    cleaned = data.copy()
    cleaned[spike_mask] = med[spike_mask]
    return cleaned, spike_mask


def remove_baseline(data, fs, cutoff=0.5, order=2):
    nyq = 0.5 * fs
    b, a = butter(order, cutoff / nyq, btype="high")
    return filtfilt(b, a, data)


def notch_filter(data, fs, freq=50.0, q=20.0):
    nyq = 0.5 * fs
    b, a = iirnotch(freq / nyq, q)
    return filtfilt(b, a, data)


def bandpass_filter(data, lowcut, highcut, fs, order=4):
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(order, [low, high], btype="band")
    return filtfilt(b, a, data)


def hilbert_envelope(signal, fs, smooth_ms=20):
    analytic = hilbert(signal)
    amplitude_envelope = np.abs(analytic)
    window_len = max(1, int(fs * smooth_ms / 1000))
    window = np.ones(window_len) / window_len
    return np.convolve(amplitude_envelope, window, mode="same")


# ==========================================
# 3. TIẾN TRÌNH ĐỌC DỮ LIỆU VÀ LÀM SẠCH ĐƯỜNG CẮT
# ==========================================
if not file_list:
    print("[ERROR] Khong tim thay bat ky file CSV nao!")
else:
    target_file = file_list[0]
    print(f"[INFO] Dang xu ly toan bo file: {target_file}")

    df = pd.read_csv(target_file, on_bad_lines="skip")

    if "raw_24bit" not in df.columns or "timestamp_ms" not in df.columns:
        print("[ERROR] Cau truc file CSV khong hop le!")
    else:
        # Sửa lỗi cấu trúc thời gian và đường cắt ngang
        df = df.sort_values(by="timestamp_ms").reset_index(drop=True)
        df = df.drop_duplicates(subset=["timestamp_ms"])

        mask_flatline = df["raw_24bit"].diff() == 0
        df = df[~mask_flatline].reset_index(drop=True)

        # Trích xuất dữ liệu mẫu
        time_sec = df["timestamp_ms"].values / 1000.0
        signal_raw = df["raw_24bit"].values.astype(float)

        # Pipeline lọc tín hiệu
        signal_valid, out_of_range = reject_out_of_range(signal_raw)
        signal_despiked, spikes = despike(
            signal_valid, kernel_size=9, threshold=6
        )
        signal_hp = remove_baseline(signal_despiked, fs=SAMPLE_RATE, cutoff=0.5)
        signal_notched = notch_filter(signal_hp, fs=SAMPLE_RATE, freq=50.0)

        # Giảm order xuống 2 (thành bậc 4 sau khi qua filtfilt) để tín hiệu đỡ bị mượt quá mức
        signal_bp = bandpass_filter(
            signal_notched,
            lowcut=20,
            highcut=150,
            fs=SAMPLE_RATE,
            order=2,
        )
        envelope = hilbert_envelope(signal_bp, fs=SAMPLE_RATE, smooth_ms=20)

        # ==========================================
        # 4. VẼ ĐỒ THỊ TOÀN BỘ GIÁ TRỊ FILE
        # ==========================================
        plt.figure(figsize=(15, 8))

        # Đồ thị 1: Toàn bộ tín hiệu PCG đã lọc
        plt.subplot(2, 1, 1)
        plt.plot(
            time_sec,
            signal_bp,
            color="steelblue",
            linewidth=0.8,
            label="Tin hieu PCG da loc (20-150Hz)",
        )
        # Tự động tối ưu trục X và Y theo toàn bộ chiều dài file
        plt.xlim(time_sec.min(), time_sec.max())
        plt.title(
            f"Toan bo bien do tin hieu am tim trong file ({time_sec.min():.1f}s -> {time_sec.max():.1f}s)",
            fontsize=14,
            fontweight="bold",
        )
        plt.ylabel("Bien do (Amplitude)", fontsize=12)
        plt.legend(loc="upper right")
        plt.grid(True, linestyle=":", alpha=0.6)

        # Đồ thị 2: Toàn bộ đường bao biên độ Hilbert
        plt.subplot(2, 1, 2)
        plt.plot(
            time_sec,
            envelope,
            color="crimson",
            linewidth=1.2,
            label="Duong bao Hilbert (Nang luong song)",
        )
        plt.xlim(time_sec.min(), time_sec.max())
        plt.title("Toan bo duong bao bien do Hilbert", fontsize=12)
        plt.xlabel("Thoi gian (Giay)", fontsize=12)
        plt.ylabel("Nang luong (Energy)", fontsize=12)
        plt.legend(loc="upper right")
        plt.grid(True, linestyle=":", alpha=0.6)

        plt.tight_layout()
        plt.show()