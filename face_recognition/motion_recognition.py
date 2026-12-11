import RPi.GPIO as GPIO
from picamera2 import Picamera2
import cv2
import time
import torch
import numpy as np
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1
import joblib
from datetime import datetime
import json
import os

# --- GPIO SETUP ---
PIR_PIN = 27
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(PIR_PIN, GPIO.IN)

# --- FACE RECOGNITION SETUP ---
device = torch.device("cpu")
mtcnn = MTCNN(image_size=160, margin=0, device=device, keep_all=True)
resnet = InceptionResnetV1(pretrained="vggface2").eval().to(device)
clf = joblib.load("model.pkl")

# --- SYSTEM FLAGS ---
MOTION_TIMEOUT = 5          # seconds to turn off camera after no motion
CAMERA_RUNTIME = 10         # seconds camera stays on
ATTENDANCE_TIMEOUT = 60     # seconds before re-logging a returning student
CONFIDENCE_THRESHOLD = 0.7  # face recog probability threshold

# --- STUDENT ROSTER ---
STUDENT_ROSTER = [
    # Replace with your own class roster. Names must match the labels
    # used when training the face-recognition model (model.pkl).
    {"id": "S01", "name": "Student One", "status": "Absent"},
    {"id": "S02", "name": "Student Two", "status": "Absent"},
    {"id": "S03", "name": "Student Three", "status": "Absent"},
    {"id": "S04", "name": "Student Four", "status": "Absent"},
    {"id": "S05", "name": "Student Five", "status": "Absent"},
    {"id": "S06", "name": "Student Six", "status": "Absent"},
]

# Create name mapping for quick lookup
STUDENT_NAME_MAP = {student["name"]: student for student in STUDENT_ROSTER}

# --- STATE TRACKING ---
last_motion_time = 0
camera_active = False
attendance_log = {}  # name -> last seen timestamp
current_attendance = [student.copy() for student in STUDENT_ROSTER]  # Working copy

def save_attendance_to_file():
    """Save current attendance state to JSON file"""
    try:
        with open("attendance_data.json", "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "students": current_attendance
            }, f, indent=2)
        print("💾 Attendance saved to file")
    except Exception as e:
        print(f"❌ Error saving attendance: {e}")

def mark_student_present(student_name):
    """Mark a student as present in the attendance list"""
    for student in current_attendance:
        if student["name"].lower() == student_name.lower() or \
           student_name.lower() in student["name"].lower():
            if student["status"] != "Present":
                student["status"] = "Present"
                print(f"✅ {student['name']} (ID: {student['id']}) marked PRESENT")
                save_attendance_to_file()
                return True
            else:
                print(f"ℹ️ {student['name']} already marked present")
                return False
    
    # If student name doesn't match roster, still log it
    print(f"⚠️ Recognized '{student_name}' but not in roster")
    return False

def recognize_and_classify_faces(frame):
    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    boxes, _ = mtcnn.detect(img)

    if boxes is not None:
        faces = mtcnn(img)
        if faces is None:
            return []

        recognized = []
        for i, face in enumerate(faces):
            if face is None:
                continue
            face = face.unsqueeze(0).to(device)
            embedding = resnet(face).detach().cpu().numpy()
            pred = clf.predict(embedding)[0]
            prob = np.max(clf.predict_proba(embedding))

            if prob < CONFIDENCE_THRESHOLD:
                print(f"❌ Low confidence ({prob:.2f}) for: {pred}")
                continue

            now = datetime.now()

            if pred in attendance_log:
                delta = (now - attendance_log[pred]).total_seconds()
                if delta < ATTENDANCE_TIMEOUT:
                    print(f"⚠️ {pred} seen again after {delta:.1f}s — not re-logged.")
                    continue
                else:
                    print(f"🔄 {pred} returned after {delta:.1f}s.")
            
            # Mark student as present
            mark_student_present(pred)
            attendance_log[pred] = now
            recognized.append(pred)
            
        return recognized
    else:
        print("❌ No face detected.")
        return []

def start_camera_and_check():
    # Initialize Raspberry Pi Camera
    picam2 = Picamera2()
    config = picam2.create_preview_configuration(main={"size": (640, 480), "format": "RGB888"})
    picam2.configure(config)
    
    try:
        picam2.start()
        print("📷 Camera ON.")
        time.sleep(2)  # Camera warm-up time
        start_time = time.time()

        while time.time() - start_time < CAMERA_RUNTIME:
            frame = picam2.capture_array()
            # Convert RGB to BGR for OpenCV compatibility
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            recognize_and_classify_faces(frame_bgr)
            time.sleep(0.1)  # Small delay between captures

    except Exception as e:
        print(f"❌ Camera error: {e}")
    finally:
        picam2.stop()
        print("📷 Camera OFF.")

try:
    print("🎯 Motion-triggered Face Recognition System Started")
    print("=" * 60)
    print("📋 Student Roster:")
    for student in STUDENT_ROSTER:
        print(f"   - {student['name']} (ID: {student['id']})")
    print("=" * 60)
    print("⏳ Waiting for motion...")
    
    while True:
        if GPIO.input(PIR_PIN):
            print("🕴️ Motion detected.")
            last_motion_time = time.time()
            if not camera_active:
                camera_active = True
                start_camera_and_check()
                camera_active = False
                
                # Print current attendance summary
                present_count = sum(1 for s in current_attendance if s["status"] == "Present")
                print(f"\n📊 Current Attendance: {present_count}/{len(current_attendance)} present")
        else:
            if camera_active and (time.time() - last_motion_time > MOTION_TIMEOUT):
                print("🕸️ No motion. Timing out camera.")
                camera_active = False
        time.sleep(0.2)

except KeyboardInterrupt:
    print("\n🛑 System stopped by user.")
    print("\n📊 Final Attendance Report:")
    print("=" * 60)
    for student in current_attendance:
        status_icon = "✅" if student["status"] == "Present" else "❌"
        print(f"{status_icon} {student['name']} (ID: {student['id']}) - {student['status']}")
    print("=" * 60)
    present_count = sum(1 for s in current_attendance if s["status"] == "Present")
    print(f"Total: {present_count}/{len(current_attendance)} present ({int(present_count/len(current_attendance)*100)}%)")
    save_attendance_to_file()

finally:
    GPIO.cleanup()
    print("🧹 GPIO cleaned up.")
