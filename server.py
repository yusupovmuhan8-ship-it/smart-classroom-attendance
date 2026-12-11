from flask import Flask, jsonify, send_from_directory
import json, os, random, requests

# ------------------------- CONFIG -------------------------

app = Flask(__name__)

# IP and port of backend on Raspberry Pi (IoT receiver + attendance)
PI_BACKEND = os.environ.get("PI_BACKEND", "http://raspberrypi.local:8080")

# OpenWeather API key (free at openweathermap.org). Never commit a real key.
OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")


# ------------------ HELPER FUNCTIONS ------------------

# Default student roster - all start as Absent
DEFAULT_STUDENTS = [
    # Replace with your own class roster. Names must match the labels
    # used when training the face-recognition model (model.pkl).
    {"id": "S01", "name": "Student One", "status": "Absent"},
    {"id": "S02", "name": "Student Two", "status": "Absent"},
    {"id": "S03", "name": "Student Three", "status": "Absent"},
    {"id": "S04", "name": "Student Four", "status": "Absent"},
    {"id": "S05", "name": "Student Five", "status": "Absent"},
    {"id": "S06", "name": "Student Six", "status": "Absent"},
]

def get_default_students():
    """Return default student roster (all absent initially)"""
    return [student.copy() for student in DEFAULT_STUDENTS]

def get_local_attendance():
    """Read attendance from local file created by face recognition system"""
    attendance_file = "face_recognition/attendance_data.json"
    if os.path.exists(attendance_file):
        try:
            with open(attendance_file, "r") as f:
                data = json.load(f)
                students = data.get("students", [])
                if students:
                    print(f"[INFO] Loaded {len(students)} students from local file")
                    return students
        except Exception as e:
            print(f"[INFO] Error reading local attendance: {e}")
    return None

def get_pi_attendance():
    """Fetch attendance data with priority: Pi backend > Local file > Default roster"""
    
    # Try Pi backend first
    try:
        r = requests.get(f"{PI_BACKEND}/api/attendance", timeout=2)
        r.raise_for_status()
        data = r.json()
        print(f"[INFO] Successfully fetched attendance from Pi")

        # Pi sometimes returns {"students":[...]} instead of {"attendance":...}
        value = data.get("value")
        att = value.get("students") or value.get("attendance")
        if not att:
            print("[INFO] No attendance data from Pi, trying local file")
            local_data = get_local_attendance()
            return local_data if local_data else get_default_students()

        # CASE: Pi returned simple direct list
        elif isinstance(att, list):
            print(f"[INFO] Found {len(att)} students from Pi")
            return att

        # CASE: Pi returned {"attendance":[...]}
        elif "attendance" in att and isinstance(att["attendance"], list):
            print(f"[INFO] Found {len(att['attendance'])} students from Pi")
            return att["attendance"]

        # CASE: Pi returned {"value":[...]}
        elif "value" in att and isinstance(att["value"], list):
            print(f"[INFO] Found {len(att['value'])} students from Pi")
            return att["value"]

        # CASE: Pi returned nested format {"value":{"attendance":[...]}}
        elif "value" in att and isinstance(att["value"], dict) and "attendance" in att["value"]:
            print(f"[INFO] Found {len(att['value']['attendance'])} students from Pi")
            return att["value"]["attendance"]

        print("[INFO] Could not parse Pi data, trying local file")
        local_data = get_local_attendance()
        return local_data if local_data else get_default_students()

    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
        print("[INFO] Pi not reachable - trying local file")
        local_data = get_local_attendance()
        return local_data if local_data else get_default_students()
    except Exception as e:
        print(f"[INFO] Pi error: {e} - trying local file")
        local_data = get_local_attendance()
        return local_data if local_data else get_default_students()


# ---------------------------- FRONTEND ----------------------------

@app.route("/")
def index():
    return send_from_directory(".", "index.html")


# ---------------------- API ENDPOINTS ----------------------

@app.route("/api/sensor")
def sensor_data():
    """Main endpoint for frontend.
       Collects: temperature, gas, weather and student list.
    """

    # -------- Temperature (demo data) --------
    temperature = round(20 + random.random() * 10, 1)
    temp_source = "demo"

    # -------- Gas (demo data) --------
    gas = round(300 + random.random() * 200)
    gas_source = "demo"

    # -------- Weather + Humidity (OpenWeather API) --------
    try:
        api_key = OPENWEATHER_API_KEY
        if not api_key:
            raise RuntimeError("OPENWEATHER_API_KEY not set")
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?q=Incheon&appid={api_key}&units=metric"
        )
        r = requests.get(url, timeout=3).json()
        weather = r["weather"][0]["description"].capitalize()
        humidity = r["main"]["humidity"]
        weather_source = "api"
    except Exception as e:
        print("[SERVER] OpenWeather error:", e)
        weather = "Clear"
        humidity = 65
        weather_source = "demo"

    # -------- Attendance from Raspberry Pi --------
    students = get_pi_attendance()
    present_count = sum(1 for s in students if s.get("status") == "Present")
    total_students = len(students)
    attendance_percentage = (
        round((present_count / total_students) * 100)
        if total_students > 0 else 0
    )

    return jsonify({
        "temperature": temperature,
        "gas": gas,
        "weather": weather,
        "humidity": humidity,
        "students": students,
        "attendance_percentage": attendance_percentage,
        "present_count": present_count,
        "total_students": total_students,
        "data_sources": {
            "temperature": temp_source,
            "gas": gas_source,
            "weather": weather_source,
            "humidity": weather_source
        }
    })


@app.route("/api/attendance")
def attendance_proxy():
    """Additional endpoint - returns student list from Pi."""
    students = get_pi_attendance()
    return jsonify({"students": students})


@app.route("/api/status")
def status_check():
    """Check if Pi backend is alive."""
    try:
        r = requests.get(f"{PI_BACKEND}/health", timeout=2)
        ok = r.ok
    except Exception as e:
        print("[SERVER] Health check error:", e)
        ok = False
    return jsonify({"status": "ok" if ok else "error"})


# --------------------------- START SERVER ---------------------------

if __name__ == "__main__":
    print("🌐 Dashboard Server Running...")
    print("📊 Open in browser:  http://localhost:8080")
    print(f"🔗 Connected to Raspberry Pi backend: {PI_BACKEND}")
    app.run(host="0.0.0.0", port=8080, debug=os.environ.get("FLASK_DEBUG") == "1")
