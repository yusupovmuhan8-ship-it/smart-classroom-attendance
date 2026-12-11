#!/usr/bin/env python3
"""
Demo script to simulate face recognition attendance marking
This creates sample attendance data without needing the actual Pi hardware
"""

import json
import os
from datetime import datetime

# Student roster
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

def mark_student_present(students, student_name):
    """Mark a student as present"""
    for student in students:
        if student_name.lower() in student["name"].lower():
            student["status"] = "Present"
            print(f"✅ {student['name']} (ID: {student['id']}) marked PRESENT")
            return True
    print(f"❌ Student '{student_name}' not found in roster")
    return False

def save_attendance(students, filename="face_recognition/attendance_data.json"):
    """Save attendance to JSON file"""
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    data = {
        "timestamp": datetime.now().isoformat(),
        "students": students
    }
    
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    
    print(f"💾 Attendance saved to {filename}")

def main():
    print("🎯 Face Recognition Attendance Demo")
    print("=" * 60)
    
    # Start with all students absent
    current_attendance = [student.copy() for student in STUDENT_ROSTER]
    
    print("\n📋 Initial Student Roster (All Absent):")
    for student in current_attendance:
        print(f"   ❌ {student['name']} (ID: {student['id']}) - {student['status']}")
    
    print("\n" + "=" * 60)
    print("🎥 Simulating Face Recognition...")
    print("=" * 60 + "\n")
    
    # Simulate detecting some students
    detected_students = [
        "Kim Daesan",
        "Sharibbaev Jasurbek",
        "Imetov Daniiar",
        "Shukhratov Khamid"
    ]
    
    for student_name in detected_students:
        print(f"👤 Face detected: {student_name}")
        mark_student_present(current_attendance, student_name)
        print()
    
    # Save to file
    save_attendance(current_attendance)
    
    # Show final report
    print("\n" + "=" * 60)
    print("📊 Final Attendance Report:")
    print("=" * 60)
    
    for student in current_attendance:
        status_icon = "✅" if student["status"] == "Present" else "❌"
        print(f"{status_icon} {student['name']} (ID: {student['id']}) - {student['status']}")
    
    present_count = sum(1 for s in current_attendance if s["status"] == "Present")
    total_count = len(current_attendance)
    percentage = int((present_count / total_count) * 100)
    
    print("=" * 60)
    print(f"📈 Total: {present_count}/{total_count} present ({percentage}%)")
    print("=" * 60)
    
    print("\n✨ Demo complete! Check the dashboard to see the attendance.")
    print("   Run: python3 server.py")
    print("   Open: http://localhost:8080")

if __name__ == "__main__":
    main()
