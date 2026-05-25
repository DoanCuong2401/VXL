import serial
import csv
import os
import time
from datetime import datetime

PORT     = "COM4"
BAUD     = 460800
SAVE_DIR = "D:/VXL/VXL"

os.makedirs(SAVE_DIR, exist_ok=True)

ts       = datetime.now().strftime("%Y%m%d_%H%M%S")
filename = os.path.join(SAVE_DIR, f"inmp441_{ts}.csv")

print(f"[INFO] Mo cong {PORT}")
ser = serial.Serial(PORT, BAUD, timeout=10)
time.sleep(2)

# Mở file CSV NGAY — không chờ bất kỳ marker nào
f      = open(filename, "w", newline="")
writer = csv.writer(f)
writer.writerow(["index", "raw_24bit", "timestamp_ms"])
print(f"[INFO] Dang ghi vao: {filename}")

count = 0
while True:
    line = ser.readline().decode("utf-8", errors="ignore").strip()
    if not line:
        continue

    print(f"  ESP32: {line}")

    if line == "##END##":
        print(f"\n[OK] Hoan thanh — da luu {count} mau")
        break

    # Chỉ lưu dòng có đúng 3 cột số
    if "," in line:
        parts = line.split(",")
        if len(parts) == 3:
            try:
                int(parts[0])
                int(parts[1])
                int(parts[2])
                writer.writerow(parts)
                count += 1
            except ValueError:
                pass

f.close()
ser.close()
print(f"[FILE] {filename}")