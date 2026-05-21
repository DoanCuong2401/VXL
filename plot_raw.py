import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import os
import glob

# ── Lấy file CSV mới nhất ──
files = glob.glob("D:/VXL/inmp441_*.csv")
if not files:
    print("[LOI] Khong tim thay file CSV trong D:/VXL")
    exit()

latest = max(files, key=os.path.getmtime)
print(f"[INFO] Doc file: {latest}")

# ── Đọc dữ liệu thô ──
df = pd.read_csv(latest)
index = df["index"].to_numpy()
raw   = df["raw_24bit"].to_numpy()
t_ms  = df["timestamp_ms"].to_numpy()

print(f"  Tong mau : {len(raw)}")
print(f"  Min      : {raw.min()}")
print(f"  Max      : {raw.max()}")
print(f"  Mean     : {raw.mean():.2f}")

# ════════════════════════════════════════════════
#  ĐỒ THỊ TÍN HIỆU RỜI RẠC TOÀN BỘ
# ════════════════════════════════════════════════
fig, axes = plt.subplots(2, 1, figsize=(16, 8),
                         gridspec_kw={"height_ratios": [2, 1]})
fig.suptitle("Tín hiệu thô INMP441 — Raw 24-bit (không qua xử lý)",
             fontsize=13, fontweight="bold")

# ── Đồ thị trên: toàn bộ 16000 mẫu dạng rời rạc ──
ax1 = axes[0]
ax1.vlines(index, 0, raw,
           colors="steelblue", linewidth=0.4, alpha=0.6)
ax1.scatter(index, raw,
            s=0.5, color="steelblue", zorder=3)
ax1.axhline(0, color="red", linewidth=0.8,
            linestyle="--", alpha=0.5, label="Zero line")
ax1.set_title("Toàn bộ 16000 mẫu — mỗi vạch đứng là 1 mẫu rời rạc",
              fontsize=11)
ax1.set_xlabel("Chỉ số mẫu (n)")
ax1.set_ylabel("Giá trị raw 24-bit")
ax1.set_xlim(index[0], index[-1])
ax1.yaxis.set_major_formatter(
    ticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax1.grid(True, alpha=0.25, linewidth=0.5)
ax1.legend(fontsize=9)

# Chú thích biên độ max/min
idx_max = np.argmax(raw)
idx_min = np.argmin(raw)
ax1.annotate(f"Max={raw[idx_max]:,}",
             xy=(index[idx_max], raw[idx_max]),
             xytext=(index[idx_max] + 200, raw[idx_max] * 0.85),
             fontsize=8, color="darkgreen",
             arrowprops=dict(arrowstyle="->", color="darkgreen",
                             lw=0.8))
ax1.annotate(f"Min={raw[idx_min]:,}",
             xy=(index[idx_min], raw[idx_min]),
             xytext=(index[idx_min] + 200, raw[idx_min] * 0.85),
             fontsize=8, color="darkred",
             arrowprops=dict(arrowstyle="->", color="darkred",
                             lw=0.8))

# ── Đồ thị dưới: zoom 200 mẫu để thấy rõ từng mẫu rời rạc ──
ax2 = axes[1]
ZOOM_START = 1000
ZOOM_END   = 1200
zi = index[ZOOM_START:ZOOM_END]
zy = raw[ZOOM_START:ZOOM_END]

ax2.vlines(zi, 0, zy,
           colors="darkorange", linewidth=1.0, alpha=0.8)
ax2.scatter(zi, zy,
            s=8, color="darkorange", zorder=3)
ax2.axhline(0, color="red", linewidth=0.8,
            linestyle="--", alpha=0.5)
ax2.set_title(f"Phóng to mẫu [{ZOOM_START} – {ZOOM_END}] "
              f"— thấy rõ tính rời rạc (mỗi chấm = 1 mẫu, "
              f"cách nhau 62.5 µs = 1/16000 s)",
              fontsize=11)
ax2.set_xlabel("Chỉ số mẫu (n)")
ax2.set_ylabel("Giá trị raw 24-bit")
ax2.set_xlim(zi[0], zi[-1])
ax2.yaxis.set_major_formatter(
    ticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax2.grid(True, alpha=0.3, linewidth=0.5)

# Thêm trục thời gian phụ phía trên
ax2b = ax2.twiny()
ax2b.set_xlim(t_ms[ZOOM_START], t_ms[ZOOM_END - 1])
ax2b.set_xlabel("Thời gian (ms)", fontsize=9)
ax2b.tick_params(labelsize=8)

plt.tight_layout()

# ── Lưu ảnh ──
out_png = latest.replace(".csv", "_raw_plot.png")
plt.savefig(out_png, dpi=150, bbox_inches="tight")
print(f"[INFO] Da luu: {out_png}")
plt.show()