import time
import board
import adafruit_dht
import statistics
import logging
import csv
from datetime import datetime
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("dht22_log.txt"),
        logging.StreamHandler()
    ]
)

# DHT22 Sensor setup
pin = board.D17  # GPIO15
dht = adafruit_dht.DHT22(pin, use_pulseio=False)  # use_pulseio=False can help with errors

# Configuration
SAMPLE_INTERVAL = 2      # Time between readings in seconds
LOGGING_INTERVAL = 60    # Time between logging to CSV in seconds
SAMPLES_TO_AVERAGE = 5   # Number of readings to average for smoothing
MAX_RETRIES = 3          # Maximum retry attempts for failed readings
DATA_DIR = "sensor_data"  # Directory to store data files

# Create data directory if it doesn't exist
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# File setup
def get_current_csv_filename():
    """Returns filename based on current date"""
    return os.path.join(DATA_DIR, f"dht22_data_{datetime.now().strftime('%Y-%m-%d')}.csv")

def ensure_csv_exists(filename):
    """Create CSV file with headers if it doesn't exist"""
    if not os.path.exists(filename):
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp', 'Temperature (°C)', 'Humidity (%)', 'Raw/Averaged'])

# Data collection function
def get_sensor_reading():
    """Get reading from DHT22 with retry logic"""
    for attempt in range(MAX_RETRIES):
        try:
            temperature = dht.temperature
            humidity = dht.humidity
            return temperature, humidity
        except RuntimeError as e:
            if "Checksum" in str(e):
                logging.debug(f"Checksum error (attempt {attempt+1}/{MAX_RETRIES})")
            elif "Timed out" in str(e):
                logging.debug(f"Timeout error (attempt {attempt+1}/{MAX_RETRIES})")
            else:
                logging.warning(f"Error reading sensor: {e}")
            
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)  # Wait before retrying
            else:
                logging.error(f"Failed after {MAX_RETRIES} attempts")
                return None, None
        except Exception as e:
            logging.error(f"Unexpected error: {e}")
            return None, None

# Main program
def main():
    try:
        temp_buffer = []
        humid_buffer = []
        last_log_time = 0
        
        logging.info("DHT22 Monitoring System Started")
        print("\nDHT22 Enhanced Monitoring")
        print("Press CTRL+C to exit")
        print("---------------------------------------")
        print("Time            | Temperature | Humidity | Status")
        print("---------------------------------------")
        
        while True:
            current_time = time.time()
            temp, humid = get_sensor_reading()
            
            # Format current timestamp
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            if temp is not None and humid is not None:
                # Add to buffer for averaging
                temp_buffer.append(temp)
                humid_buffer.append(humid)
                
                # Keep buffer at desired size
                if len(temp_buffer) > SAMPLES_TO_AVERAGE:
                    temp_buffer.pop(0)
                    humid_buffer.pop(0)
                
                # Calculate averages
                avg_temp = statistics.mean(temp_buffer)
                avg_humid = statistics.mean(humid_buffer)
                
                # Print reading
                print(f"{timestamp} | {avg_temp:.1f}°C     | {avg_humid:.1f}%    | {'Averaged' if len(temp_buffer) > 1 else 'Raw'}")
                
                # Log to CSV at specified interval
                if current_time - last_log_time >= LOGGING_INTERVAL:
                    csv_filename = get_current_csv_filename()
                    ensure_csv_exists(csv_filename)
                    
                    with open(csv_filename, 'a', newline='') as f:
                        writer = csv.writer(f)
                        writer.writerow([
                            datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 
                            f"{avg_temp:.1f}", 
                            f"{avg_humid:.1f}", 
                            'Averaged' if len(temp_buffer) > 1 else 'Raw'
                        ])
                    
                    last_log_time = current_time
                    logging.info(f"Data logged: Temp={avg_temp:.1f}°C, Humidity={avg_humid:.1f}%")
            else:
                print(f"{timestamp} | ---        | ---      | Read Error")
            
            # Wait before next reading
            time.sleep(SAMPLE_INTERVAL)
            
    except KeyboardInterrupt:
        print("\nMonitoring stopped by user")
    finally:
        # Clean up
        dht.exit()
        logging.info("DHT22 Monitoring System Stopped")

if __name__ == "__main__":
    main()
