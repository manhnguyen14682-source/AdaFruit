"""
Serial Test - Read data from Yolobit continuously
Check if PC receives sensor data from Yolobit
"""

import serial
import time
import re

SERIAL_PORT = 'COM3'
BAUD_RATE = 115200

def parse_ohstem_format(line):
    """Parse OhStem format: !:KEY:value#"""
    pattern = r'!:(\w+):([^#]+)#'
    match = re.search(pattern, line)
    if match:
        key = match.group(1)
        value = match.group(2)
        try:
            if '.' in value:
                value = float(value)
            else:
                value = int(value)
        except:
            pass
        return key, value
    return None, None

def test_serial_connection():
    """Test serial communication with Yolobit"""
    print("=" * 60)
    print("YOLOBIT SERIAL TEST")
    print("=" * 60)
    print(f"Port: {SERIAL_PORT}")
    print(f"Baud Rate: {BAUD_RATE}")
    print("-" * 60)
    
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)
        print("✓ Serial port opened successfully")
        print("✓ Waiting for data from Yolobit...")
        print("-" * 60)
        
        data_count = 0
        sensor_data = {}
        
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8').strip()
                
                if line:
                    print(f"RAW: {line}")
                    
                    key, value = parse_ohstem_format(line)
                    
                    if key:
                        sensor_data[key] = value
                        data_count += 1
                        print(f"  ✓ {key} = {value}")
                        
                        if key == 'SOIL':
                            print("\n" + "=" * 60)
                            print(f"DATA SET #{data_count // 3}:")
                            print(f"  Temperature: {sensor_data.get('TEMP', 'N/A')} °C")
                            print(f"  Humidity: {sensor_data.get('HUMI', 'N/A')} %")
                            print(f"  Soil Moisture: {sensor_data.get('SOIL', 'N/A')} (0-1023)")
                            print("=" * 60 + "\n")
                    else:
                        print(f"  ℹ INFO: {line}")
            
            time.sleep(0.1)
    
    except serial.SerialException as e:
        print(f"\n✗ Serial Error: {e}")
        print("\nTroubleshooting:")
        print("  1. Check if Yolobit is connected via USB")
        print("  2. Verify COM port in Device Manager")
        print("  3. Close other programs using serial port")
        print(f"  4. Try changing SERIAL_PORT from '{SERIAL_PORT}' to another COM port")
    
    except KeyboardInterrupt:
        print("\n\n⏹ Test stopped by user")
        if 'ser' in locals() and ser.is_open:
            ser.close()
            print("✓ Serial port closed")
    
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}")

if __name__ == '__main__':
    test_serial_connection()
