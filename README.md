# Smart Classroom: Face-Recognition Attendance and Environment Monitoring

An IoT system for a classroom, built on a Raspberry Pi. When a PIR motion sensor detects someone, the Pi camera turns on, recognises students' faces and marks them present. Sensors measure temperature, humidity and air quality, and a web dashboard shows attendance and classroom conditions in real time.

Team project for the **Vertically Integrated Projects (VIP)** course at **Inha University**, supervised by Prof. Mehdi Pirahandeh, Prof. Vijay Kakani and Prof. Serrao Pruthvi Loy Rozario. Final presentation and demo: 11 December 2025.

**My role:** Mukhammed Yusupov, team of six students. I wrote the code for the hardware side: the mainboard code, connecting the sensors (PIR motion, DHT22 temperature/humidity, gas sensor) to the ESP32, and sending that data to the web dashboard.

## Problem

- Manual attendance is slow and inaccurate.
- Teachers cannot easily monitor the classroom environment (temperature, air quality, motion).
- Existing smart-classroom systems are expensive.

## Solution

- **Automated attendance** with face recognition (MTCNN face detection + FaceNet / InceptionResnetV1 embeddings + a trained classifier).
- **Environment sensors**: DHT22 (temperature and humidity), MQ-series gas sensor (air quality / fire), PIR motion sensor.
- **Real-time dashboard** (Flask + HTML/JS) for the teacher, with present/absent count, attendance percentage, temperature, humidity, air quality and weather (OpenWeather API).
- Lightweight: everything runs on a Raspberry Pi.

## Hardware

| Component | Purpose | Pin (BCM) |
|---|---|---|
| Raspberry Pi + Pi Camera | Face capture and processing | - |
| PIR motion sensor | Turns the camera on when someone enters | GPIO 27 |
| DHT22 | Temperature and humidity | GPIO 17 |
| MQ-2 / MQ-135 gas sensor (digital module) | Gas, smoke and air quality | GPIO 7 |
| 3D-printed sensor case | Holds the sensors, designed for airflow (110 x 90 x 60 mm) | - |

We first tried reading the gas sensor through an ADS1115 ADC, but removed it because of noise, inaccurate values, hard calibration and a slower system. The final version uses the sensor's digital output.

## How it works

1. All students start as **Absent**.
2. The PIR sensor detects motion and the camera turns on (10 s run time, 60 s cooldown per student).
3. Faces are detected and classified; a match above 0.7 confidence marks the student **Present**.
4. Attendance is saved to `face_recognition/attendance_data.json`.
5. The dashboard server reads attendance (Pi backend, then local file, then default roster) and refreshes every 5 seconds.

## Repository structure

```
server.py                       Flask dashboard server and API (/api/sensor, /api/attendance, /api/status)
index.html                      Dashboard UI
demo_attendance.py              Creates sample attendance data (no hardware needed)
test_sensors.py                 Interactive test menu for PIR, MQ-2 and DHT22
face_recognition/
  motion_recognition.py         PIR-triggered camera + face recognition + attendance
  requirements.txt              Python packages used on the Pi
temperature/dht22_sensor.py     DHT22 logging with averaging and CSV output
fire_detection/mq2_sensor.py    Gas / fire detection with alert threshold
```

## Run it

Demo mode (any computer, no hardware):

```bash
pip install -r requirements.txt
python3 demo_attendance.py
export OPENWEATHER_API_KEY=your_key   # optional, demo weather is used without it
python3 server.py
# open http://localhost:8080
```

On the Raspberry Pi:

```bash
cd face_recognition
sudo python3 motion_recognition.py     # needs your own trained model.pkl
# in another terminal
PI_BACKEND=http://<pi-ip>:8080 python3 server.py
```

## Notes on privacy

The trained face model (`model.pkl`) and the real class roster are **not** included, because they contain classmates' biometric and personal data. The code uses a placeholder roster; train your own classifier on consenting users' photos and put their names in the roster.

## Possible improvements

- Store attendance in a database instead of a JSON file.
- Better face-recognition accuracy with more training data.
- Cloud server for remote access.
- Notifications, for example when air quality gets too bad.

## Tech

Python, Flask, OpenCV, PyTorch, facenet-pytorch, scikit-learn, Raspberry Pi GPIO, HTML/CSS/JavaScript.
