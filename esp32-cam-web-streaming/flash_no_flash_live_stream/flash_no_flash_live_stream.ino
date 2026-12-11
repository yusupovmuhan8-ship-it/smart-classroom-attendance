#include "esp_camera.h"
#include "camera_pins.h"
#include <WiFi.h>
#include "esp_http_server.h"

// ==================== YOUR WIFI ====================
const char* ssid     = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
// ===================================================

#define FLASH_LED_PIN 4

httpd_handle_t server = NULL;
camera_fb_t* last_fb = NULL;

// ------- Forward declarations -------
void freeLastPhoto();
static esp_err_t normal_photo_handler(httpd_req_t *req);
static esp_err_t flash_photo_handler(httpd_req_t *req);
static esp_err_t show_photo_handler(httpd_req_t *req);
static esp_err_t last_photo_handler(httpd_req_t *req);
static esp_err_t index_handler(httpd_req_t *req);
static esp_err_t stream_handler(httpd_req_t *req);

void startWebServer();

#include "web_handlers.h"     // Must be included AFTER declaring handlers

// ----------------- freeLastPhoto -----------------
void freeLastPhoto() {
  if (last_fb) {
    esp_camera_fb_return(last_fb);
    last_fb = NULL;
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);

  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, LOW);

  // WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nCONNECTED!");
  Serial.println("Open this link: http://" + WiFi.localIP().toString());

  // Camera config
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;

  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;

  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;

  config.frame_size = FRAMESIZE_QVGA;  // fast + clear
  config.jpeg_quality = 20;            // clearer image
  config.fb_count = 2;

  if (psramFound()) config.fb_location = CAMERA_FB_IN_PSRAM;

  // Init camera
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed 0x%x\n", err);
    while (1);
  }

  // Start server
  startWebServer();
  Serial.println("Server ready!");
}

void loop() {
  delay(1000);
}
