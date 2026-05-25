import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import glob
import os

# Lấy file CSV mới nhất
files = glob.glob("D:/VXL/VXL/inmp441_*.csv")
if not files:
    print("[LOI] Khong tim thay file CSV")
    exit()

latest = max(files, key=os.path.getmtime)
print(f"Doc file: {latest}")

# Đọc dữ liệu
df    = pd.read_csv(latest)
index = df["index"].to_numpy()
raw   = df["raw_24bit"].to_numpy()

# Vẽ tín hiệu rời rạc
fig, ax = plt.subplots(figsize=(16, 5))

ax.stem(index, raw,
        linefmt="steelblue",
        markerfmt="C0o",
        basefmt="k-")

ax.set_title("Tín hiệu thô INMP441 — rời rạc", fontsize=13)
ax.set_xlabel("Chỉ số mẫu (n)")
ax.set_ylabel("Giá trị raw 24-bit")
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()