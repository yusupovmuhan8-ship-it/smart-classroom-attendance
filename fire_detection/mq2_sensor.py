#!/usr/bin/env python3

import RPi.GPIO as GPIO
import time
import datetime
import logging
from threading import Thread
import signal
import sys

class MQ2FireDetector:
    def __init__(self, gpio_pin=7, detection_threshold=5):
        """
        Initialize MQ-2 Fire Detector
        gpio_pin: GPIO pin number (default: 4)
        detection_threshold: Number of consecutive detections before alert
        """
        self.gpio_pin = gpio_pin
        self.detection_threshold = detection_threshold
        self.detection_count = 0
        self.is_monitoring = False
        self.fire_detected = False
        self.last_detection_time = None
        self.total_detections = 0
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('fire_detection.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Setup GPIO with cleanup first
        self.setup_gpio()
        
        # Setup signal handler for clean exit
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def setup_gpio(self):
        """Setup GPIO configuration with proper cleanup"""
        try:
            # Clean up any existing GPIO setup first
            GPIO.cleanup()
            
            # Set warnings to False to avoid repetitive warnings
            GPIO.setwarnings(False)
            
            # Setup GPIO mode and pin
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.gpio_pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
            
            self.logger.info(f"GPIO {self.gpio_pin} configured successfully")
            
            # Test initial reading
            initial_reading = GPIO.input(self.gpio_pin)
            self.logger.info(f"Initial sensor reading: {initial_reading}")
            
        except Exception as e:
            self.logger.error(f"GPIO setup failed: {e}")
            self.logger.info("Attempting to reset GPIO...")
            try:
                GPIO.cleanup()
                time.sleep(1)
                GPIO.setmode(GPIO.BCM)
                GPIO.setup(self.gpio_pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
                self.logger.info(f"GPIO {self.gpio_pin} reset and configured successfully")
            except Exception as reset_error:
                self.logger.error(f"GPIO reset failed: {reset_error}")
                raise
    
    def read_sensor(self):
        """Read digital value from MQ-2 sensor"""
        try:
            return GPIO.input(self.gpio_pin)
        except Exception as e:
            self.logger.error(f"Error reading sensor: {e}")
            return 0
    
    def analyze_detection(self, sensor_value):
        """
        Analyze sensor reading and determine fire detection status
        Returns detailed analysis
        """
        current_time = datetime.datetime.now()
        
        analysis = {
            'timestamp': current_time.strftime('%Y-%m-%d %H:%M:%S'),
            'sensor_reading': sensor_value,
            'status': 'NORMAL',
            'alert_level': 'LOW',
            'detection_count': self.detection_count,
            'total_detections': self.total_detections,
            'recommendations': []
        }
        
        if sensor_value == 1:  # High signal indicates gas/smoke detection
            # Reset detection count if no detection
            if self.detection_count > 0:
                self.detection_count = max(0, self.detection_count - 1)
            
            if self.fire_detected and self.detection_count == 0:
                self.fire_detected = False
                analysis['status'] = 'ALL CLEAR'
                analysis['alert_level'] = 'LOW'
                analysis['recommendations'] = ['Environment returned to normal']
            
        else:
            self.detection_count += 1
            self.total_detections += 1
            self.last_detection_time = current_time
            
            # Determine alert level based on consecutive detections
            if self.detection_count >= self.detection_threshold:
                self.fire_detected = True
                analysis['status'] = 'FIRE/SMOKE DETECTED'
                analysis['alert_level'] = 'CRITICAL'
                analysis['recommendations'] = [
                    'Immediate evacuation required',
                    'Contact emergency services',
                    'Check for visible smoke or fire',
                    'Activate fire suppression systems'
                ]
            elif self.detection_count >= 2:
                analysis['status'] = 'POTENTIAL HAZARD'
                analysis['alert_level'] = 'HIGH'
                analysis['recommendations'] = [
                    'Investigate the area immediately',
                    'Check for gas leaks or burning smell',
                    'Prepare for possible evacuation'
                ]
            else:
                analysis['status'] = 'GAS/SMOKE DETECTED'
                analysis['alert_level'] = 'MEDIUM'
                analysis['recommendations'] = [
                    'Monitor closely',
                    'Check ventilation',
                    'Look for potential sources'
                ]
        
        return analysis
    
    def display_status(self, analysis):
        """Display detailed status information"""
        print("\n" + "="*60)
        print("🔥 SMART CLASSROOM FIRE DETECTION SYSTEM 🔥")
        print("="*60)
        print(f"⏰ Time: {analysis['timestamp']}")
        print(f"📊 Sensor Reading: {analysis['sensor_reading']} ({'HIGH' if analysis['sensor_reading'] else 'LOW'})")
        print(f"🚨 Status: {analysis['status']}")
        print(f"⚠️  Alert Level: {analysis['alert_level']}")
        print(f"🔢 Detection Count: {analysis['detection_count']}")
        print(f"📈 Total Detections: {analysis['total_detections']}")
        
        if self.last_detection_time:
            time_since_last = datetime.datetime.now() - self.last_detection_time
            print(f"⏱️  Last Detection: {time_since_last.seconds} seconds ago")
        
        if analysis['recommendations']:
            print("\n📋 RECOMMENDATIONS:")
            for i, rec in enumerate(analysis['recommendations'], 1):
                print(f"   {i}. {rec}")
        
        # Visual indicator
        if analysis['alert_level'] == 'CRITICAL':
            print("\n🚨🚨🚨 CRITICAL ALERT - IMMEDIATE ACTION REQUIRED 🚨🚨🚨")
        elif analysis['alert_level'] == 'HIGH':
            print("\n⚠️⚠️⚠️  HIGH ALERT - INVESTIGATION NEEDED ⚠️⚠️⚠️")
        elif analysis['alert_level'] == 'MEDIUM':
            print("\n⚠️  MEDIUM ALERT - MONITOR CLOSELY ⚠️")
        else:
            print("\n✅ SYSTEM NORMAL ✅")
        
        print("="*60)
    
    def log_detection(self, analysis):
        """Log detection data"""
        if analysis['sensor_reading'] == 1:
            self.logger.warning(f"Detection - Status: {analysis['status']}, "
                              f"Alert: {analysis['alert_level']}, "
                              f"Count: {analysis['detection_count']}")
        elif analysis['status'] == 'ALL CLEAR':
            self.logger.info("All clear - Environment returned to normal")
    
    def monitor_continuous(self, interval=1.0):
        """Continuous monitoring mode"""
        self.is_monitoring = True
        self.logger.info("Starting continuous fire detection monitoring...")
        
        try:
            while self.is_monitoring:
                sensor_value = self.read_sensor()
                analysis = self.analyze_detection(sensor_value)
                
                self.display_status(analysis)
                self.log_detection(analysis)
                
                # Beep simulation for critical alerts
                if analysis['alert_level'] == 'CRITICAL':
                    print("\a" * 3)  # System beep
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Monitoring error: {e}")
        finally:
            self.cleanup()
    
    def single_reading(self):
        """Take a single sensor reading"""
        sensor_value = self.read_sensor()
        analysis = self.analyze_detection(sensor_value)
        
        self.display_status(analysis)
        self.log_detection(analysis)
        
        return analysis
    
    def get_system_status(self):
        """Get current system status"""
        return {
            'gpio_pin': self.gpio_pin,
            'is_monitoring': self.is_monitoring,
            'fire_detected': self.fire_detected,
            'detection_count': self.detection_count,
            'total_detections': self.total_detections,
            'last_detection': self.last_detection_time.strftime('%Y-%m-%d %H:%M:%S') if self.last_detection_time else 'None'
        }
    
    def signal_handler(self, signum, frame):
        """Handle system signals for clean shutdown"""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.is_monitoring = False
        self.cleanup()
        sys.exit(0)
    
    def cleanup(self):
        """Clean up GPIO resources"""
        try:
            GPIO.cleanup()
            self.logger.info("GPIO cleanup completed")
        except Exception as e:
            self.logger.error(f"Cleanup error: {e}")

def main():
    """Main function with menu options"""
    print("🔥 Smart Classroom Fire Detection System 🔥")
    print("Initializing MQ-2 sensor on GPIO 7...")
    
    try:
        detector = MQ2FireDetector(gpio_pin=4, detection_threshold=3)
        
        while True:
            print("\n" + "="*40)
            print("FIRE DETECTION SYSTEM MENU")
            print("="*40)
            print("1. Single Reading")
            print("2. Continuous Monitoring")
            print("3. System Status")
            print("4. Exit")
            print("="*40)
            
            choice = input("Enter your choice (1-4): ").strip()
            
            if choice == '1':
                print("\nTaking single reading...")
                detector.single_reading()
                
            elif choice == '2':
                print("\nStarting continuous monitoring...")
                print("Press Ctrl+C to stop monitoring")
                detector.monitor_continuous(interval=2.0)
                
            elif choice == '3':
                status = detector.get_system_status()
                print("\nSYSTEM STATUS:")
                for key, value in status.items():
                    print(f"  {key}: {value}")
                    
            elif choice == '4':
                print("Shutting down fire detection system...")
                detector.cleanup()
                break
                
            else:
                print("Invalid choice. Please try again.")
                
    except Exception as e:
        print(f"Error: {e}")
        try:
            GPIO.cleanup()
        except:
            pass

if __name__ == "__main__":
    main()