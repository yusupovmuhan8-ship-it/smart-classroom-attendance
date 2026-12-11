// ───────────────────────────────────────────────────────────
// LIVE STREAM HANDLER
// ───────────────────────────────────────────────────────────
static esp_err_t stream_handler(httpd_req_t *req) {
  camera_fb_t *fb = NULL;
  esp_err_t res = ESP_OK;
  size_t jpg_len = 0;
  uint8_t *jpg_buf = NULL;
  char buf[64];

  httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=frame");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

  while (true) {
    fb = esp_camera_fb_get();
    if (!fb) continue;

    if (fb->format != PIXFORMAT_JPEG) {
      bool ok = frame2jpg(fb, 85, &jpg_buf, &jpg_len);
      esp_camera_fb_return(fb);
      if (!ok) continue;
    } else {
      jpg_len = fb->len;
      jpg_buf = fb->buf;
    }

    size_t hlen = snprintf(buf, 64,
      "--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n",
      (uint32_t)jpg_len);

    if (httpd_resp_send_chunk(req, buf, hlen) != ESP_OK) break;
    if (httpd_resp_send_chunk(req, (const char*)jpg_buf, jpg_len) != ESP_OK) break;
    if (httpd_resp_send_chunk(req, "\r\n", 2) != ESP_OK) break;

    if (fb->format != PIXFORMAT_JPEG) free(jpg_buf);
    esp_camera_fb_return(fb);
  }
  return res;
}

// ───────────────────────────────────────────────────────────
// PHOTO WITHOUT FLASH
// ───────────────────────────────────────────────────────────
static esp_err_t normal_photo_handler(httpd_req_t *req) {
  freeLastPhoto();
  digitalWrite(FLASH_LED_PIN, LOW);
  last_fb = esp_camera_fb_get();

  if (!last_fb) return httpd_resp_send_500(req);
  return httpd_resp_sendstr(req,
    "<meta http-equiv='refresh' content='0;url=/showphoto'>");
}

// ───────────────────────────────────────────────────────────
// PHOTO WITH FLASH
// ───────────────────────────────────────────────────────────
static esp_err_t flash_photo_handler(httpd_req_t *req) {
  freeLastPhoto();
  digitalWrite(FLASH_LED_PIN, HIGH);
  delay(80);    // fast flash time
  last_fb = esp_camera_fb_get();
  digitalWrite(FLASH_LED_PIN, LOW);

  if (!last_fb) return httpd_resp_send_500(req);
  return httpd_resp_sendstr(req,
    "<meta http-equiv='refresh' content='0;url=/showphoto'>");
}

// ───────────────────────────────────────────────────────────
// PHOTO VIEWER PAGE
// ───────────────────────────────────────────────────────────
static esp_err_t show_photo_handler(httpd_req_t *req) {
  if (!last_fb) return httpd_resp_send_404(req);

  httpd_resp_set_type(req, "text/html");

  httpd_resp_sendstr_chunk(req,
    "<html><body style='background:black;color:#0f0;text-align:center'>"
    "<h1>Captured Photo</h1>"
    "<img style='max-width:95%;border:6px solid #0f0;border-radius:12px' src='/lastphoto'>"
    "<br><button style='font-size:28px;padding:15px' "
    "onclick=\"location.href='/'\">Back</button>"
    "</body></html>"
  );

  httpd_resp_sendstr_chunk(req, NULL);
  return ESP_OK;
}

// ───────────────────────────────────────────────────────────
// RAW JPEG OUTPUT
// ───────────────────────────────────────────────────────────
static esp_err_t last_photo_handler(httpd_req_t *req) {
  if (!last_fb) return httpd_resp_send_404(req);
  httpd_resp_set_type(req, "image/jpeg");
  return httpd_resp_send(req, (const char*)last_fb->buf, last_fb->len);
}

// ───────────────────────────────────────────────────────────
// MAIN PAGE
// ───────────────────────────────────────────────────────────
const char index_html[] PROGMEM = R"====(
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{background:black;color:#0f0;text-align:center;font-family:Arial;}
img{width:100%;max-width:720px;border:5px solid #0f0;border-radius:12px;}
button{padding:18px 35px;margin:10px;font-size:26px;border:none;border-radius:10px;}
.normal{background:#444;color:white;}
.flash{background:#0f0;color:black;font-weight:bold;}
</style>
</head><body>
<h1>ESP32-CAM Live</h1>
<img src="/stream">
<br>
<button class="normal" onclick="location.href='/photo'">Take Photo</button>
<button class="flash" onclick="location.href='/flash'">Flash Photo</button>
</body></html>
)====";

static esp_err_t index_handler(httpd_req_t *req) {
  return httpd_resp_send(req, index_html, strlen(index_html));
}

// ───────────────────────────────────────────────────────────
// WEB SERVER STARTER
// ───────────────────────────────────────────────────────────
void startWebServer() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = 80;
  config.max_uri_handlers = 15;   // avoid URI error

  httpd_start(&server, &config);

  httpd_uri_t routes[] = {
    { "/",          HTTP_GET, index_handler,        NULL },
    { "/stream",    HTTP_GET, stream_handler,       NULL },
    { "/photo",     HTTP_GET, normal_photo_handler, NULL },
    { "/flash",     HTTP_GET, flash_photo_handler,  NULL },
    { "/showphoto", HTTP_GET, show_photo_handler,   NULL },
    { "/lastphoto", HTTP_GET, last_photo_handler,   NULL }
  };

  for (int i = 0; i < 6; i++) {
    httpd_register_uri_handler(server, &routes[i]);
  }
}
