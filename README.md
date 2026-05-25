# INMP441 Raw Reader — Hệ thống đo và phân tích tín hiệu âm thanh

Hệ thống gồm 3 thành phần hoạt động nối tiếp nhau: ESP32 thu tín hiệu từ microphone, Python nhận và lưu dữ liệu, Python vẽ đồ thị phân tích.

---

## Tổng quan kiến trúc

```
[INMP441 Mic] --I2S--> [ESP32] --Serial/USB--> [receiver.py] --CSV--> [plot_raw.py][spectrum_stft]
     Thu âm          Xử lý số          Truyền dữ liệu        Lưu file      Vẽ đồ thị, Vẽ quang phổ
```

---

## File 1 — `inmp441_raw_reader.cpp` (chạy trên ESP32)

### Nhiệm vụ

Thu 16.000 mẫu âm thanh từ INMP441 qua giao thức I2S rồi gửi toàn bộ ra cổng Serial dưới dạng CSV để Python tiếp nhận.

## File 2 — `receiver.py` (chạy trên máy tính)

### Nhiệm vụ

Từ cổng Serial, tách dữ liệu CSV khỏi các ký hiệu điều khiển, lưu thành file `.csv` trong thư mục `D:/VXL`.

---

## File 3 — `plot_raw.py` và `spectrum_stft.py`

### Nhiệm vụ

Đọc file CSV và vẽ đồ thị tín hiệu rời rạc thô — không qua bất kỳ bước lọc hay xử lý nào.
Vẽ phổ tổng của toàn bộ tín hiệu

## Luồng dữ liệu đầy đủ

```
Âm thanh (sóng áp suất liên tục)
        │
        ▼
Màng MEMS rung → thay đổi điện dung → tín hiệu analog
        │
        ▼
ADC Sigma-Delta bên trong INMP441
Lấy mẫu 16.000 lần/giây → 24-bit/mẫu
        │
        ▼
Xuất qua I2S: SCK (clock) + WS (kênh) + SD (dữ liệu)
        │
        ▼
ESP32 đọc DMA buffer 1024 mẫu × 32-bit
Dịch phải 8 bit + sign-extend → int32_t 24-bit
        │
        ▼
Gửi qua Serial 460800 baud dạng CSV
        │
        ▼
receiver.py nhận, lọc ký hiệu, lưu file CSV
        │
        ▼
plot_raw.py đọc CSV, vẽ stem plot tín hiệu rời rạc
spectrum_stft là phổ tổng toàn bộ tín hiệu 
```

