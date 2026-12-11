#!/usr/bin/env python3
"""
Comprehensive Sensor Test Suite for Smart Classroom
Tests: DHT22 (Temperature/Humidity), MQ2 (Fire Detection), PIR (Motion Detection)
"""

import RPi.GPIO as GPIO
import time
import board
import adafruit_dht
from datetime import datetime
import sys

# ==================== CONFIGURATION ====================
# GPIO Pin Configuration
PIR_PIN = 27        # PIR Motion Sensor
MQ2_PIN = 7         # MQ2 Fire/Gas Sensor
DHT22_PIN = board.D17  # DHT22 Temperature/Humidity Sensor

# Test Parameters
TEST_DURATION = 30  # seconds for each continuous test
SAMPLE_INTERVAL = 2  # seconds between readings

# ==================== COLOR CODES ====================
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    """Print formatted header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{Colors.ENDC}\n")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

# ==================== SETUP ====================
def setup_gpio():
    """Initialize GPIO settings"""
    try:
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup(PIR_PIN, GPIO.IN)
        GPIO.setup(MQ2_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
        print_success("GPIO initialized successfully")
        return True
    except Exception as e:
        print_error(f"GPIO setup failed: {e}")
        return False

def setup_dht22():
    """Initialize DHT22 sensor"""
    try:
        dht = adafruit_dht.DHT22(DHT22_PIN, use_pulseio=False)
        print_success("DHT22 sensor initialized successfully")
        return dht
    except Exception as e:
        print_error(f"DHT22 setup failed: {e}")
        return None

# ==================== TEST FUNCTIONS ====================

def test_pir_sensor(duration=TEST_DURATION):
    """Test PIR Motion Sensor"""
    print_header("Testing PIR Motion Sensor")
    print_info(f"GPIO Pin: {PIR_PIN}")
    print_info(f"Test Duration: {duration} seconds")
    print_info("Wave your hand in front of the sensor to trigger motion detection\n")
    
    motion_count = 0
    start_time = time.time()
    last_state = False
    
    try:
        while time.time() - start_time < duration:
            current_state = GPIO.input(PIR_PIN)
            
            if current_state and not last_state:
                motion_count += 1
                timestamp = datetime.now().strftime('%H:%M:%S')
                print_success(f"[{timestamp}] Motion Detected! (Count: {motion_count})")
                last_state = True
            elif not current_state and last_state:
                timestamp = datetime.now().strftime('%H:%M:%S')
                print_info(f"[{timestamp}] Motion Stopped")
                last_state = False
            
            time.sleep(0.1)
        
        print(f"\n{Colors.BOLD}PIR Test Summary:{Colors.ENDC}")
        print(f"  Total Motion Events: {motion_count}")
        
        if motion_count > 0:
            print_success("PIR sensor is working correctly!")
            return True
        else:
            print_warning("No motion detected. Check sensor connection or try moving in front of it.")
            return False
            
    except Exception as e:
        print_error(f"PIR test failed: {e}")
        return False

def test_mq2_sensor(duration=TEST_DURATION):
    """Test MQ2 Fire/Gas Sensor"""
    print_header("Testing MQ2 Fire/Gas Sensor")
    print_info(f"GPIO Pin: {MQ2_PIN}")
    print_info(f"Test Duration: {duration} seconds")
    print_warning("To test: bring lighter/match near sensor (be careful!)\n")
    
    detection_count = 0
    start_time = time.time()
    last_state = False
    
    try:
        while time.time() - start_time < duration:
            sensor_value = GPIO.input(MQ2_PIN)
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            if sensor_value == 1 and not last_state:
                detection_count += 1
                print_error(f"[{timestamp}] 🔥 FIRE/GAS DETECTED! (Count: {detection_count})")
                last_state = True
            elif sensor_value == 0 and last_state:
                print_success(f"[{timestamp}] Air quality normal")
                last_state = False
            
            time.sleep(0.5)
        
        print(f"\n{Colors.BOLD}MQ2 Test Summary:{Colors.ENDC}")
        print(f"  Total Detection Events: {detection_count}")
        
        if detection_count > 0:
            print_success("MQ2 sensor is working correctly!")
            return True
        else:
            print_info("No fire/gas detected during test (sensor may need warm-up time).")
            return False
            
    except Exception as e:
        print_error(f"MQ2 test failed: {e}")
        return False

def test_dht22_sensor(dht, samples=10):
    """Test DHT22 Temperature and Humidity Sensor"""
    print_header("Testing DHT22 Temperature & Humidity Sensor")
    print_info(f"GPIO Pin: D17 (Board Pin)")
    print_info(f"Number of Samples: {samples}")
    print_info("Reading sensor data...\n")
    
    successful_readings = 0
    temp_readings = []
    humid_readings = []
    
    for i in range(samples):
        try:
            temperature = dht.temperature
            humidity = dht.humidity
            
            if temperature is not None and humidity is not None:
                successful_readings += 1
                temp_readings.append(temperature)
                humid_readings.append(humidity)
                
                timestamp = datetime.now().strftime('%H:%M:%S')
                print_success(f"[{timestamp}] Reading {i+1}/{samples}: "
                            f"Temp: {temperature:.1f}°C | Humidity: {humidity:.1f}%")
            else:
                print_warning(f"Reading {i+1}/{samples}: Failed to get valid data")
                
        except RuntimeError as e:
            print_warning(f"Reading {i+1}/{samples}: {e}")
        except Exception as e:
            print_error(f"Reading {i+1}/{samples}: Unexpected error - {e}")
        
        if i < samples - 1:
            time.sleep(SAMPLE_INTERVAL)
    
    # Calculate statistics
    if temp_readings:
        avg_temp = sum(temp_readings) / len(temp_readings)
        avg_humid = sum(humid_readings) / len(humid_readings)
        
        print(f"\n{Colors.BOLD}DHT22 Test Summary:{Colors.ENDC}")
        print(f"  Successful Readings: {successful_readings}/{samples}")
        print(f"  Average Temperature: {avg_temp:.1f}°C")
        print(f"  Average Humidity: {avg_humid:.1f}%")
        print(f"  Temperature Range: {min(temp_readings):.1f}°C - {max(temp_readings):.1f}°C")
        print(f"  Humidity Range: {min(humid_readings):.1f}% - {max(humid_readings):.1f}%")
        
        if successful_readings >= samples * 0.7:  # 70% success rate
            print_success("DHT22 sensor is working correctly!")
            return True
        else:
            print_warning("DHT22 sensor has low success rate. Check connections.")
            return False
    else:
        print_error("No successful readings from DHT22 sensor.")
        return False

def test_individual_sensor():
    """Menu for testing individual sensors"""
    print_header("Individual Sensor Test Menu")
    print("1. Test PIR Motion Sensor")
    print("2. Test MQ2 Fire/Gas Sensor")
    print("3. Test DHT22 Temperature/Humidity Sensor")
    print("4. Run All Tests")
    print("5. Exit")
    
    choice = input(f"\n{Colors.OKCYAN}Enter your choice (1-5): {Colors.ENDC}")
    return choice

# ==================== MAIN PROGRAM ====================

def main():
    print_header("SMART CLASSROOM SENSOR TEST SUITE")
    print_info(f"Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize GPIO
    if not setup_gpio():
        print_error("Failed to initialize GPIO. Exiting.")
        return
    
    # Initialize DHT22
    dht = setup_dht22()
    if dht is None:
        print_error("Failed to initialize DHT22. Will skip DHT22 tests.")
    
    results = {
        'PIR': None,
        'MQ2': None,
        'DHT22': None
    }
    
    try:
        while True:
            choice = test_individual_sensor()
            
            if choice == '1':
                results['PIR'] = test_pir_sensor()
                input(f"\n{Colors.OKCYAN}Press Enter to continue...{Colors.ENDC}")
                
            elif choice == '2':
                results['MQ2'] = test_mq2_sensor()
                input(f"\n{Colors.OKCYAN}Press Enter to continue...{Colors.ENDC}")
                
            elif choice == '3':
                if dht:
                    results['DHT22'] = test_dht22_sensor(dht)
                else:
                    print_error("DHT22 sensor not initialized!")
                input(f"\n{Colors.OKCYAN}Press Enter to continue...{Colors.ENDC}")
                
            elif choice == '4':
                print_header("RUNNING ALL TESTS")
                
                # Test PIR
                results['PIR'] = test_pir_sensor()
                time.sleep(2)
                
                # Test MQ2
                results['MQ2'] = test_mq2_sensor()
                time.sleep(2)
                
                # Test DHT22
                if dht:
                    results['DHT22'] = test_dht22_sensor(dht)
                
                # Final Summary
                print_header("FINAL TEST SUMMARY")
                for sensor, result in results.items():
                    if result is True:
                        print_success(f"{sensor}: PASSED")
                    elif result is False:
                        print_error(f"{sensor}: FAILED")
                    else:
                        print_info(f"{sensor}: NOT TESTED")
                
                input(f"\n{Colors.OKCYAN}Press Enter to continue...{Colors.ENDC}")
                
            elif choice == '5':
                print_info("Exiting test suite...")
                break
                
            else:
                print_warning("Invalid choice. Please enter 1-5.")
    
    except KeyboardInterrupt:
        print_warning("\n\nTest interrupted by user (Ctrl+C)")
    
    finally:
        # Cleanup
        if dht:
            dht.exit()
        GPIO.cleanup()
        print_success("\nGPIO cleaned up. Goodbye!")

if __name__ == "__main__":
    main()
