import serial
import serial.tools.list_ports
import os
import csv
from datetime import datetime

# ── Cấu hình ──────────────────────────────────
PORT      = "COM4"
BAUD      = 460800
SAVE_DIR  = "D:/VXL"
# ──────────────────────────────────────────────

os.makedirs(SAVE_DIR, exist_ok=True)

def get_filename():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(SAVE_DIR, f"inmp441_{ts}.csv")

print(f"[INFO] Ket noi {PORT} @ {BAUD}...")
ser = serial.Serial(PORT, BAUD, timeout=5)
print("[INFO] Dang cho ESP32 khoi dong...")

session = 0

while True:
    line = ser.readline().decode("utf-8", errors="ignore").strip()

    if line == "##READY##":
        print("[ESP32] San sang")

    elif line == "##ERROR:I2S##":
        print("[LOI] I2S khoi tao that bai!")
        break

    elif line == "##START##":
        session += 1
        filename = get_filename()
        f = open(filename, "w", newline="")
        writer = csv.writer(f)
        writer.writerow(["index", "raw_24bit", "timestamp_ms"])
        count = 0
        print(f"[Phien {session}] Dang ghi --> {filename}")

    elif line == "##END##":
        f.close()
        print(f"[Phien {session}] Hoan thanh! Da luu {count} mau")
        print(f"[INFO] Gui 'r' + Enter de ghi phien moi, Ctrl+C de thoat")
        cmd = input("> ").strip().lower()
        if cmd == 'r':
            ser.write(b'r')
        else:
            break

    elif "," in line:
        # Dòng dữ liệu CSV
        try:
            parts = line.split(",")
            if len(parts) == 3:
                writer.writerow(parts)
                count += 1
                if count % 1000 == 0:
                    print(f"  {count}/16000 mau...", end="\r")
        except Exception:
            pass

ser.close()
print("[INFO] Da dong ket noi.")