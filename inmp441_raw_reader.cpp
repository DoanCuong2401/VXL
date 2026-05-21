#include <Arduino.h>
#include <driver/i2s.h>
#include <math.h>

// ═══════════════════════════════════════════════
//  CẤU HÌNH
// ═══════════════════════════════════════════════
#define I2S_WS       15
#define I2S_SD_PIN   32
#define I2S_SCK      14
#define I2S_PORT     I2S_NUM_0

#define SAMPLE_RATE  16000
#define N_SAMPLES    16000
#define DMA_BUF_COUNT 4
#define DMA_BUF_LEN  1024
#define INMP441_SHIFT 8

// ═══════════════════════════════════════════════
//  BIẾN TOÀN CỤC
// ═══════════════════════════════════════════════
static int32_t  dma_buf[DMA_BUF_LEN];
static uint32_t sample_count  = 0;
static uint32_t session_start = 0;
static bool     recording     = false;

// ═══════════════════════════════════════════════
//  KHỞI TẠO I2S
// ═══════════════════════════════════════════════
bool i2s_init() {
    i2s_config_t cfg = {
        .mode                 = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX),
        .sample_rate          = SAMPLE_RATE,
        .bits_per_sample      = I2S_BITS_PER_SAMPLE_32BIT,
        .channel_format       = I2S_CHANNEL_FMT_ONLY_RIGHT,
        .communication_format = I2S_COMM_FORMAT_STAND_I2S,
        .intr_alloc_flags     = ESP_INTR_FLAG_LEVEL1,
        .dma_buf_count        = DMA_BUF_COUNT,
        .dma_buf_len          = DMA_BUF_LEN,
        .use_apll             = true,
        .tx_desc_auto_clear   = false,
        .fixed_mclk           = 0
    };

    esp_err_t err = i2s_driver_install(I2S_PORT, &cfg, 0, NULL);
    if (err != ESP_OK) {
        Serial.printf("[I2S] driver_install loi: %d\n", err);
        return false;
    }

    i2s_pin_config_t pins = {
        .bck_io_num   = I2S_SCK,
        .ws_io_num    = I2S_WS,
        .data_out_num = I2S_PIN_NO_CHANGE,
        .data_in_num  = I2S_SD_PIN
    };

    err = i2s_set_pin(I2S_PORT, &pins);
    if (err != ESP_OK) {
        Serial.printf("[I2S] set_pin loi: %d\n", err);
        return false;
    }

    i2s_zero_dma_buffer(I2S_PORT);
    return true;
}

// ═══════════════════════════════════════════════
//  SETUP
// ═══════════════════════════════════════════════
void setup() {
    delay(2000);
    Serial.begin(460800);   // Tốc độ cao để truyền 16000 mẫu nhanh
    delay(500);

    // Handshake với Python
    Serial.println("##READY##");

    if (!i2s_init()) {
        Serial.println("##ERROR:I2S##");
        while (true) delay(1000);
    }

    // Warm-up
    size_t bytes_read = 0;
    for (int w = 0; w < 8; w++) {
        i2s_read(I2S_PORT, dma_buf, sizeof(dma_buf),
                 &bytes_read, portMAX_DELAY);
    }

    Serial.println("##START##");
    session_start = millis();
    recording     = true;
}

// ═══════════════════════════════════════════════
//  LOOP
// ═══════════════════════════════════════════════
void loop() {
    if (!recording) {
        delay(500);
        return;
    }

    size_t bytes_read = 0;
    esp_err_t err = i2s_read(I2S_PORT, dma_buf, sizeof(dma_buf),
                              &bytes_read, pdMS_TO_TICKS(200));
    if (err != ESP_OK || bytes_read == 0) return;

    size_t samples_got = bytes_read / sizeof(int32_t);

    for (size_t i = 0; i < samples_got && sample_count < N_SAMPLES; i++) {
        int32_t raw = dma_buf[i] >> INMP441_SHIFT;
        if (raw & 0x800000) raw |= 0xFF000000;

        uint32_t t_ms = (uint32_t)(sample_count * 1000ULL / SAMPLE_RATE);

        // Gửi từng dòng CSV qua Serial
        Serial.printf("%u,%ld,%u\n",
                      (unsigned)sample_count,
                      (long)raw,
                      (unsigned)t_ms);
        sample_count++;
    }

    if (sample_count >= N_SAMPLES) {
        recording = false;
        Serial.println("##END##");
    }
}

// ═══════════════════════════════════════════════
//  NHẬN LỆNH
// ═══════════════════════════════════════════════
void serialEvent() {
    while (Serial.available()) {
        char c = Serial.read();
        if ((c == 'r' || c == 'R') && !recording) {
            sample_count  = 0;
            session_start = millis();
            recording     = true;
            i2s_zero_dma_buffer(I2S_PORT);
            Serial.println("##START##");
        }
    }
}