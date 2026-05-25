"""
compare_discrete.py
So sánh tín hiệu rời rạc đo được vs 2000Hz chuẩn lý thuyết
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import glob
import os

# ── Đọc CSV ──────────────────────────────────────────────
files = glob.glob("D:/VXL/VXL/inmp441_*.csv")
latest = max(files, key=os.path.getmtime)
print(f"Doc file: {os.path.basename(latest)}")

df  = pd.read_csv(latest)
raw = df["raw_24bit"].to_numpy(dtype=np.float64)

FS     = 16000
F_TEST = 2000
START  = 11000
N_SHOW = 40      # 5 chu kỳ × 8 mẫu/chu kỳ

segment    = raw[START : START + N_SHOW]
segment_ac = segment - segment.mean()
amp        = np.max(np.abs(segment_ac))
seg_norm   = segment_ac / amp

n   = np.arange(N_SHOW)
ref = np.sin(2 * np.pi * F_TEST * n / FS)

diff      = seg_norm - ref
rms_error = np.sqrt(np.mean(diff**2))
max_error = np.max(np.abs(diff))

print(f"\nSo sanh voi 2000Hz chuan ({N_SHOW} mau = 5 chu ky):")
print(f"  RMS error : {rms_error:.4f}  (0 = hoan hao)")
print(f"  Max error : {max_error:.4f}")
print(f"  Danh gia  : {'TOT' if rms_error < 0.15 else 'CO SAI LECH'}")

# ════════════════════════════════════════════════════════
#  LAYOUT
# ════════════════════════════════════════════════════════
plt.rcParams.update({
    "font.size"       : 10,
    "axes.titlesize"  : 10,
    "axes.labelsize"  : 9,
    "xtick.labelsize" : 8,
    "ytick.labelsize" : 8,
    "legend.fontsize" : 8,
    "figure.dpi"      : 120,
})

fig = plt.figure(figsize=(15, 13))

# Tiêu đề tổng — đẩy xuống thấp hơn để không đè lên ax1
fig.suptitle(
    f"So sánh tín hiệu rời rạc đo được vs 2000 Hz chuẩn\n"
    f"fs = {FS} Hz  │  T = 8 mẫu/chu kỳ  │  "
    f"Hiển thị {N_SHOW} mẫu = 5 chu kỳ",
    fontsize=12, fontweight="bold", y=0.98)

# GridSpec: 3 hàng, khoảng cách dọc đủ rộng
gs = gridspec.GridSpec(
    3, 1,
    figure=fig,
    hspace=0.55,        # khoảng cách giữa các subplot
    top=0.91,           # tránh suptitle
    bottom=0.07,
    left=0.07,
    right=0.97
)

t_ms = n / FS * 1000

# ════════════════════════════════════════════════════════
#  ĐỒ THỊ 1 — Chồng tín hiệu
# ════════════════════════════════════════════════════════
ax1 = fig.add_subplot(gs[0])

# Đường chuẩn — vẽ trước (nền)
ax1.plot(t_ms, ref,
         color="red", linewidth=1.6, linestyle="--",
         alpha=0.75, label="2000 Hz chuẩn (lý thuyết)", zorder=2)

# Stem plot tín hiệu đo
markerline, stemlines, baseline = ax1.stem(
    t_ms, seg_norm, linefmt="steelblue",
    markerfmt="o", basefmt=" ")
markerline.set_markersize(5.5)
markerline.set_markerfacecolor("steelblue")
markerline.set_markeredgecolor("navy")
markerline.set_zorder(4)
plt.setp(stemlines, linewidth=1.1, alpha=0.75, zorder=3)

# Đường nối mờ
ax1.plot(t_ms, seg_norm,
         color="steelblue", linewidth=0.5,
         alpha=0.35, linestyle="-", zorder=1)

ax1.axhline(0, color="gray", linewidth=0.5, linestyle=":")

# Nhãn đầu mỗi chu kỳ — đặt xen kẽ trên/dưới tránh đè
for i in range(0, N_SHOW, 8):
    offset = 0.28 if seg_norm[i] >= 0 else -0.34
    va     = "bottom" if seg_norm[i] >= 0 else "top"
    ax1.annotate(
        f"n={i}",
        xy=(t_ms[i], seg_norm[i]),
        xytext=(t_ms[i], seg_norm[i] + offset),
        fontsize=7, ha="center", color="navy", va=va,
        arrowprops=dict(arrowstyle="-", color="navy",
                        lw=0.5, alpha=0.6))


ax1.set_xlabel("Thời gian (ms)")
ax1.set_ylabel("Biên độ chuẩn hóa")
ax1.legend(loc="upper right", framealpha=0.85)
ax1.set_xlim(-0.06, t_ms[-1] + 0.10)
ax1.set_ylim(-1.55, 1.55)
ax1.grid(True, alpha=0.2)

# ════════════════════════════════════════════════════════
#  ĐỒ THỊ 2 — Sai lệch từng mẫu
# ════════════════════════════════════════════════════════
ax2 = fig.add_subplot(gs[1])

colors = ["#E74C3C" if abs(d) > 0.1 else "#2ECC71" for d in diff]
ax2.bar(t_ms, diff, width=0.028, color=colors, alpha=0.85, zorder=3)
ax2.axhline(0,    color="black", linewidth=0.8)
ax2.axhline(+0.1, color="orange", linewidth=1.0,
            linestyle="--", alpha=0.8, label="Ngưỡng ±0.1")
ax2.axhline(-0.1, color="orange", linewidth=1.0,
            linestyle="--", alpha=0.8)

# Mũi tên chú thích mẫu lệch lớn nhất
worst_idx  = np.argmax(np.abs(diff))
worst_val  = diff[worst_idx]
txt_offset = 0.25 if worst_val > 0 else -0.25
# ax2.annotate(
#     f"Lệch max\nn={worst_idx} → {worst_val:+.3f}",
#     xy=(t_ms[worst_idx], worst_val),
#     xytext=(t_ms[worst_idx] + 0.35,
#             worst_val + txt_offset),
#     fontsize=7.5, color="darkred",
#     arrowprops=dict(arrowstyle="->", color="darkred", lw=0.9),
#     bbox=dict(boxstyle="round,pad=0.25",
#               fc="white", ec="darkred", alpha=0.85))

# Thống kê hiển thị góc trên trái
ax2.text(
    0.01, 0.97,
    f"RMS error = {rms_error:.4f}   Max error = {max_error:.4f}",
    transform=ax2.transAxes,
    fontsize=8.5, va="top", ha="left",
    color="black",
    bbox=dict(boxstyle="round,pad=0.3",
              fc="#FFF9C4", ec="goldenrod", alpha=0.9))

ax2.set_title("② Sai lệch từng mẫu = đo − lý thuyết  "
              "│  Xanh = OK (≤0.1)  │  Đỏ = lệch >0.1", pad=6)
ax2.set_xlabel("Thời gian (ms)")
ax2.set_ylabel("Sai lệch")
ax2.legend(loc="upper right", framealpha=0.85)
ax2.set_xlim(-0.06, t_ms[-1] + 0.10)
ax2.grid(True, alpha=0.2)

# ════════════════════════════════════════════════════════
#  ĐỒ THỊ 3 — Kiểm tra bước nhảy (200 mẫu)
# ════════════════════════════════════════════════════════
ax3 = fig.add_subplot(gs[2])

seg_long  = raw[START : START + 200]
steps     = np.diff(seg_long)
x_steps   = np.arange(len(steps))
threshold = 3 * np.std(steps)
gaps      = np.where(np.abs(steps) > threshold)[0]

ax3.plot(x_steps, steps,
         color="#8E44AD", linewidth=0.8, alpha=0.85, zorder=2)
ax3.axhline(0, color="gray", linewidth=0.5, linestyle=":")
ax3.axhline(+threshold, color="tomato", linewidth=0.8,
            linestyle="--", alpha=0.7, label=f"Ngưỡng ±3σ")
ax3.axhline(-threshold, color="tomato", linewidth=0.8,
            linestyle="--", alpha=0.7)

if len(gaps) == 0:
    status_txt  = "✓ Không phát hiện mẫu bị thiếu"
    status_col  = "darkgreen"
else:
    ax3.scatter(gaps, steps[gaps],
                color="red", s=45, zorder=5,
                label=f"Bất thường: {len(gaps)} vị trí")
    status_txt = f"⚠ Phát hiện {len(gaps)} vị trí bất thường"
    status_col = "darkred"

ax3.set_title(
    f"③ Bước nhảy biên độ giữa 2 mẫu liên tiếp (200 mẫu)  "
    f"│  {status_txt}",
    pad=6, color=status_col)
ax3.set_xlabel("Chỉ số mẫu trong đoạn")
ax3.set_ylabel("Δ biên độ\n(đơn vị raw)")
ax3.legend(loc="upper right", framealpha=0.85)
ax3.set_xlim(-2, len(steps) + 2)
ax3.yaxis.set_major_formatter(
    plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"
                      if abs(x) >= 1e6 else f"{x:.0f}"))
ax3.grid(True, alpha=0.2)

# ── Lưu ảnh ──────────────────────────────────────────────
out = latest.replace(".csv", "_discrete_compare.png")
plt.savefig(out, dpi=130, bbox_inches="tight")
print(f"\n[FILE] {out}")
plt.show()