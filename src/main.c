#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/i2s.h"
#include "driver/uart.h"
#include "esp_vfs_dev.h"
#include "esp_log.h"

/* ── Chân GPIO — đúng với phần cứng thực tế ── */
#define I2S_WS          15
#define I2S_SD          32
#define I2S_SCK         14
#define I2S_PORT        I2S_NUM_0

/* ── Cấu hình audio ── */
#define SAMPLE_RATE     16000
#define N_SAMPLES       16000
#define DMA_BUF_COUNT   4
#define DMA_BUF_LEN     1024
#define INMP441_SHIFT   8

/* ── UART ── */
#define UART_PORT       UART_NUM_0
#define UART_BAUD       460800

/* ── Biến toàn cục ── */
static int32_t  dma_buf[DMA_BUF_LEN];
static uint32_t sample_count = 0;
static bool     recording    = false;

/* ════════════════════════════════════════════
   uart_init
   Bắt buộc gọi trước printf() trong ESP-IDF
   ════════════════════════════════════════════ */
static void uart_init(void)
{
    uart_config_t cfg = {
        .baud_rate  = UART_BAUD,
        .data_bits  = UART_DATA_8_BITS,
        .parity     = UART_PARITY_DISABLE,
        .stop_bits  = UART_STOP_BITS_1,
        .flow_ctrl  = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_APB,
    };
    uart_driver_install(UART_PORT, 256, 0, 0, NULL, 0);
    uart_param_config(UART_PORT, &cfg);
    esp_vfs_dev_uart_use_driver(UART_PORT);
}

/* ════════════════════════════════════════════
   i2s_init
   ════════════════════════════════════════════ */
static bool i2s_init(void)
{
    i2s_config_t cfg = {
        .mode                 = I2S_MODE_MASTER | I2S_MODE_RX,
        .sample_rate          = SAMPLE_RATE,
        .bits_per_sample      = I2S_BITS_PER_SAMPLE_32BIT,
        .channel_format       = I2S_CHANNEL_FMT_ONLY_LEFT,  /* L/R nối GND */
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
        printf("[I2S] driver_install loi: %d\n", err);
        fflush(stdout);
        return false;
    }

    i2s_pin_config_t pins = {
        .bck_io_num   = I2S_SCK,
        .ws_io_num    = I2S_WS,
        .data_out_num = I2S_PIN_NO_CHANGE,
        .data_in_num  = I2S_SD
    };

    err = i2s_set_pin(I2S_PORT, &pins);
    if (err != ESP_OK) {
        printf("[I2S] set_pin loi: %d\n", err);
        fflush(stdout);
        return false;
    }

    i2s_zero_dma_buffer(I2S_PORT);
    return true;
}

/* ════════════════════════════════════════════
   recording_task — tương đương loop()
   ════════════════════════════════════════════ */
static void recording_task(void *arg)
{
    while (true)
    {
        if (!recording) {
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }

        size_t    bytes_read = 0;
        esp_err_t err = i2s_read(I2S_PORT, dma_buf, sizeof(dma_buf),
                                  &bytes_read, pdMS_TO_TICKS(200));

        if (err != ESP_OK || bytes_read == 0) continue;

        size_t samples_got = bytes_read / sizeof(int32_t);

        for (size_t i = 0; i < samples_got && sample_count < N_SAMPLES; i++)
        {
            int32_t raw = dma_buf[i] >> INMP441_SHIFT;
            if (raw & 0x800000) raw |= (int32_t)0xFF000000;

            uint32_t t_ms = (uint32_t)(sample_count * 1000ULL / SAMPLE_RATE);

            printf("%u,%ld,%u\n",
                   (unsigned)sample_count,
                   (long)raw,
                   (unsigned)t_ms);

            sample_count++;
        }

        if (sample_count >= N_SAMPLES) {
            recording = false;
            printf("##END##\n");
            fflush(stdout);
        }
    }
}

/* ════════════════════════════════════════════
   uart_rx_task — tương đương serialEvent()
   Nhận 'r' để đo lại
   ════════════════════════════════════════════ */
static void uart_rx_task(void *arg)
{
    uint8_t ch;
    while (true)
    {
        int len = uart_read_bytes(UART_PORT, &ch, 1, pdMS_TO_TICKS(100));
        if (len > 0 && (ch == 'r' || ch == 'R') && !recording) {
            sample_count = 0;
            i2s_zero_dma_buffer(I2S_PORT);
            recording = true;
            printf("##START##\n");
            fflush(stdout);
        }
    }
}

/* ════════════════════════════════════════════
   app_main — tương đương setup()
   ════════════════════════════════════════════ */
void app_main(void)
{
    esp_log_level_set("*", ESP_LOG_NONE);

    /* 1. UART trước tiên */
    uart_init();

    /* 2. Chờ ổn định */
    vTaskDelay(pdMS_TO_TICKS(2000));
    printf("##READY##\n");
    fflush(stdout);

    /* 3. Khởi tạo I2S */
    if (!i2s_init()) {
        printf("##ERROR:I2S##\n");
        fflush(stdout);
        while (true) vTaskDelay(pdMS_TO_TICKS(1000));
    }

    /* 4. Warm-up: đọc bỏ 8 buffer đầu */
    size_t bytes_read = 0;
    for (int w = 0; w < 8; w++) {
        i2s_read(I2S_PORT, dma_buf, sizeof(dma_buf),
                 &bytes_read, portMAX_DELAY);
    }

    /* 5. Bắt đầu ghi */
    printf("##START##\n");
    fflush(stdout);
    recording = true;

    /* 6. Tạo 2 task */
    xTaskCreatePinnedToCore(recording_task, "rec",  4096, NULL, 5, NULL, 1);
    xTaskCreatePinnedToCore(uart_rx_task,   "uart", 2048, NULL, 4, NULL, 0);
}