# ESP32-CAM Web Camera: Live Stream, Controls and Flash / No-Flash Capture

Two Arduino sketches for the **ESP32-CAM** (AI-Thinker, OV2640 camera) that turn the board into a Wi-Fi web camera you open in any browser.

Team project (Team A) for the **IoT Applications** course at **Inha University**, final demo in December 2025.

**My role:** team member (Mukhammed Yusupov) in a team of six students.

## Features

### 1. `camera_web_server_with_toggle_control/` - live stream with controls
Web page served by the ESP32-CAM with:
- streaming on/off toggle
- resolution / image quality
- brightness, contrast, saturation
- effects and filters
- zoom in/out
- save a picture to your device

Based on Espressif's `CameraWebServer` example (Apache License 2.0, see file headers), adapted by our team.

### 2. `flash_no_flash_live_stream/` - flash and no-flash capture
A smaller custom web server (`web_handlers.h`) with:
- MJPEG live stream (`/stream`)
- take a photo **without** flash or **with** the on-board flash LED (GPIO 4)
- view the last photo in the browser

## Hardware

| Part | Purpose |
|---|---|
| ESP32-CAM (AI-Thinker) | Wi-Fi + Bluetooth microcontroller, runs the web server |
| OV2640 camera (2 MP) | Capturing and streaming |
| ESP32-CAM-MB programmer board | USB upload and power |
| USB cable | Power supply |

## Software

- Arduino IDE with the ESP32 board package (Espressif)
- Libraries: `esp_camera.h` (camera), `camera_pins.h` (GPIO map), `esp_http_server.h` (web server), `img_converters.h` (frame and colour conversion)

## How to run

1. Open one of the two folders in Arduino IDE.
2. Put your own Wi-Fi name and password in the `.ino` file (`YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`). Do not commit real credentials.
3. Board: **AI Thinker ESP32-CAM**, PSRAM enabled. Upload through the ESP32-CAM-MB.
4. Open the Serial Monitor at 115200 baud and open the IP address it prints in your browser.

## Tech

C++ (Arduino), ESP-IDF HTTP server, OV2640, MJPEG streaming, HTML/JS.
