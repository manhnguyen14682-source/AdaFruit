"""
IoT Gateway with AI Engine for Smart Irrigation System
Handles sensor data from YOLOBit via serial, applies fuzzy logic AI for irrigation decisions,
and publishes to Adafruit IO via MQTT.
"""

import serial
import time
import json
from datetime import datetime
from Adafruit_IO import MQTTClient
from database_manager import DatabaseManager


SERIAL_PORT = 'COM3'
BAUD_RATE = 115200
ADAFRUIT_IO_USERNAME = 'your_username'
ADAFRUIT_IO_KEY = 'your_key'

FEED_TEMPERATURE = 'temperature'
FEED_HUMIDITY = 'humidity'
FEED_SOIL_MOISTURE = 'soil-moisture'
FEED_LIGHT = 'light'
FEED_PUMP_STATUS = 'pump-status'
FEED_IRRIGATION_MODE = 'irrigation-mode'


class SmartIrrigationAI:
    """
    Fuzzy Logic AI Engine for Smart Irrigation Decisions
    Evaluates soil moisture, temperature, humidity, and light to determine optimal irrigation.
    """
    
    def __init__(self):
        self.thresholds = {
            'soil_moisture_low': 30,
            'soil_moisture_medium': 50,
            'soil_moisture_high': 70,
            'temp_low': 20,
            'temp_high': 30,
            'humidity_low': 40,
            'humidity_high': 70
        }
        
        self.irrigation_history = []
        self.max_history = 100
    
    def fuzzify_soil_moisture(self, value):
        """Convert soil moisture to fuzzy membership values."""
        fuzzy = {
            'dry': 0.0,
            'medium': 0.0,
            'wet': 0.0
        }
        
        if value <= self.thresholds['soil_moisture_low']:
            fuzzy['dry'] = 1.0
        elif value <= self.thresholds['soil_moisture_medium']:
            fuzzy['dry'] = (self.thresholds['soil_moisture_medium'] - value) / \
                          (self.thresholds['soil_moisture_medium'] - self.thresholds['soil_moisture_low'])
            fuzzy['medium'] = 1.0 - fuzzy['dry']
        elif value <= self.thresholds['soil_moisture_high']:
            fuzzy['medium'] = (self.thresholds['soil_moisture_high'] - value) / \
                             (self.thresholds['soil_moisture_high'] - self.thresholds['soil_moisture_medium'])
            fuzzy['wet'] = 1.0 - fuzzy['medium']
        else:
            fuzzy['wet'] = 1.0
        
        return fuzzy
    
    def fuzzify_temperature(self, value):
        """Convert temperature to fuzzy membership values."""
        fuzzy = {
            'cold': 0.0,
            'moderate': 0.0,
            'hot': 0.0
        }
        
        if value <= self.thresholds['temp_low']:
            fuzzy['cold'] = 1.0
        elif value <= self.thresholds['temp_high']:
            fuzzy['cold'] = (self.thresholds['temp_high'] - value) / \
                           (self.thresholds['temp_high'] - self.thresholds['temp_low'])
            fuzzy['moderate'] = 1.0 - fuzzy['cold']
        else:
            fuzzy['hot'] = 1.0
        
        return fuzzy
    
    def fuzzify_humidity(self, value):
        """Convert humidity to fuzzy membership values."""
        fuzzy = {
            'low': 0.0,
            'medium': 0.0,
            'high': 0.0
        }
        
        if value <= self.thresholds['humidity_low']:
            fuzzy['low'] = 1.0
        elif value <= self.thresholds['humidity_high']:
            fuzzy['low'] = (self.thresholds['humidity_high'] - value) / \
                          (self.thresholds['humidity_high'] - self.thresholds['humidity_low'])
            fuzzy['medium'] = 1.0 - fuzzy['low']
        else:
            fuzzy['high'] = 1.0
        
        return fuzzy
    
    def apply_fuzzy_rules(self, soil_fuzzy, temp_fuzzy, humidity_fuzzy, light_level):
        """
        Apply fuzzy logic rules to determine irrigation need.
        Returns irrigation strength (0.0 to 1.0).
        """
        rules_output = []
        
        if soil_fuzzy['dry'] > 0:
            rules_output.append(soil_fuzzy['dry'] * 1.0)
        
        if soil_fuzzy['medium'] > 0 and temp_fuzzy['hot'] > 0:
            rules_output.append(min(soil_fuzzy['medium'], temp_fuzzy['hot']) * 0.7)
        
        if soil_fuzzy['medium'] > 0 and humidity_fuzzy['low'] > 0:
            rules_output.append(min(soil_fuzzy['medium'], humidity_fuzzy['low']) * 0.6)
        
        if soil_fuzzy['wet'] > 0:
            rules_output.append(soil_fuzzy['wet'] * 0.0)
        
        if light_level > 50:
            light_factor = 1.2
        else:
            light_factor = 0.8
        
        if rules_output:
            irrigation_strength = max(rules_output) * light_factor
            return min(irrigation_strength, 1.0)
        
        return 0.0
    
    def decide_irrigation(self, sensor_data):
        """
        Main decision function for irrigation.
        Returns dict with decision and reasoning.
        """
        soil_moisture = sensor_data.get('soil_moisture', 50)
        temperature = sensor_data.get('temperature', 25)
        humidity = sensor_data.get('humidity', 50)
        light = sensor_data.get('light', 50)
        
        soil_fuzzy = self.fuzzify_soil_moisture(soil_moisture)
        temp_fuzzy = self.fuzzify_temperature(temperature)
        humidity_fuzzy = self.fuzzify_humidity(humidity)
        
        irrigation_strength = self.apply_fuzzy_rules(
            soil_fuzzy, temp_fuzzy, humidity_fuzzy, light
        )
        
        decision = {
            'timestamp': datetime.now().isoformat(),
            'sensor_data': sensor_data,
            'fuzzy_values': {
                'soil_moisture': soil_fuzzy,
                'temperature': temp_fuzzy,
                'humidity': humidity_fuzzy
            },
            'irrigation_strength': irrigation_strength,
            'should_irrigate': irrigation_strength > 0.5,
            'reasoning': self._generate_reasoning(
                soil_fuzzy, temp_fuzzy, humidity_fuzzy, irrigation_strength
            )
        }
        
        self.irrigation_history.append(decision)
        if len(self.irrigation_history) > self.max_history:
            self.irrigation_history.pop(0)
        
        return decision
    
    def _generate_reasoning(self, soil_fuzzy, temp_fuzzy, humidity_fuzzy, strength):
        """Generate human-readable reasoning for the decision."""
        reasons = []
        
        if soil_fuzzy['dry'] > 0.5:
            reasons.append("Soil is dry")
        elif soil_fuzzy['wet'] > 0.5:
            reasons.append("Soil is wet")
        else:
            reasons.append("Soil moisture is moderate")
        
        if temp_fuzzy['hot'] > 0.5:
            reasons.append("high temperature")
        elif temp_fuzzy['cold'] > 0.5:
            reasons.append("low temperature")
        
        if humidity_fuzzy['low'] > 0.5:
            reasons.append("low humidity")
        elif humidity_fuzzy['high'] > 0.5:
            reasons.append("high humidity")
        
        reasoning = ", ".join(reasons)
        
        if strength > 0.7:
            return f"Strong irrigation recommended: {reasoning}"
        elif strength > 0.5:
            return f"Moderate irrigation recommended: {reasoning}"
        else:
            return f"No irrigation needed: {reasoning}"


class OhStemParser:
    """
    Parser for YOLOBit OhStem serial data format.
    Handles both single-line and multi-line JSON formats.
    """
    
    def __init__(self):
        self.buffer = ""
        self.max_buffer_size = 2048
    
    def parse_line(self, line):
        """
        Parse a single line of serial data.
        Returns sensor data dict or None if invalid.
        """
        line = line.strip()
        
        if not line:
            return None
        
        try:
            data = json.loads(line)
            return self._validate_sensor_data(data)
        except json.JSONDecodeError:
            self.buffer += line
            
            if len(self.buffer) > self.max_buffer_size:
                self.buffer = ""
                return None
            
            try:
                data = json.loads(self.buffer)
                self.buffer = ""
                return self._validate_sensor_data(data)
            except json.JSONDecodeError:
                return None
    
    def _validate_sensor_data(self, data):
        """Validate and normalize sensor data."""
        if not isinstance(data, dict):
            return None
        
        required_fields = ['temperature', 'humidity', 'soil_moisture', 'light']
        
        if not all(field in data for field in required_fields):
            return None
        
        try:
            validated = {
                'temperature': float(data['temperature']),
                'humidity': float(data['humidity']),
                'soil_moisture': float(data['soil_moisture']),
                'light': float(data['light']),
                'timestamp': data.get('timestamp', datetime.now().isoformat())
            }
            
            if 'pump_status' in data:
                validated['pump_status'] = bool(data['pump_status'])
            
            return validated
        except (ValueError, TypeError):
            return None


class IoTGateway:
    """
    Main IoT Gateway class.
    Coordinates serial communication, AI processing, MQTT publishing, and database storage.
    """
    
    def __init__(self):
        self.db = DatabaseManager()
        self.ai = SmartIrrigationAI()
        self.parser = OhStemParser()
        
        self.serial_conn = None
        self.mqtt_client = None
        
        self.auto_mode = True
        self.running = False
        
        self.last_sensor_data = None
        self.last_ai_decision = None
    
    def setup_serial(self):
        """Initialize serial connection to YOLOBit."""
        try:
            self.serial_conn = serial.Serial(
                port=SERIAL_PORT,
                baudrate=BAUD_RATE,
                timeout=1
            )
            time.sleep(2)
            print(f"Serial connected on {SERIAL_PORT}")
            return True
        except Exception as e:
            print(f"Serial connection failed: {e}")
            return False
    
    def setup_mqtt(self):
        """Initialize MQTT client for Adafruit IO."""
        try:
            self.mqtt_client = MQTTClient(ADAFRUIT_IO_USERNAME, ADAFRUIT_IO_KEY)
            
            self.mqtt_client.on_connect = self._on_mqtt_connect
            self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
            self.mqtt_client.on_message = self._on_mqtt_message
            
            self.mqtt_client.connect()
            
            self.mqtt_client.loop_background()
            
            print("MQTT connected to Adafruit IO")
            return True
        except Exception as e:
            print(f"MQTT connection failed: {e}")
            return False
    
    def _on_mqtt_connect(self, client):
        """Callback when MQTT connects."""
        print("MQTT connected successfully")
        
        client.subscribe(FEED_PUMP_STATUS)
        client.subscribe(FEED_IRRIGATION_MODE)
    
    def _on_mqtt_disconnect(self, client):
        """Callback when MQTT disconnects."""
        print("MQTT disconnected")
    
    def _on_mqtt_message(self, client, feed_id, payload):
        """Callback when MQTT message received."""
        print(f"Received from {feed_id}: {payload}")
        
        if feed_id == FEED_PUMP_STATUS:
            self._handle_pump_command(payload)
        elif feed_id == FEED_IRRIGATION_MODE:
            self._handle_mode_change(payload)
    
    def _handle_pump_command(self, payload):
        """Handle pump control command from Adafruit IO."""
        try:
            command = payload.lower()
            
            if command in ['on', '1', 'true']:
                self._send_pump_command(True)
            elif command in ['off', '0', 'false']:
                self._send_pump_command(False)
        except Exception as e:
            print(f"Error handling pump command: {e}")
    
    def _handle_mode_change(self, payload):
        """Handle irrigation mode change."""
        try:
            mode = payload.lower()
            
            if mode == 'auto':
                self.auto_mode = True
                print("Switched to AUTO mode")
            elif mode == 'manual':
                self.auto_mode = False
                print("Switched to MANUAL mode")
        except Exception as e:
            print(f"Error handling mode change: {e}")
    
    def _send_pump_command(self, turn_on):
        """Send pump control command via serial to YOLOBit."""
        if not self.serial_conn:
            return
        
        try:
            command = {"pump": 1 if turn_on else 0}
            command_str = json.dumps(command) + '\n'
            
            self.serial_conn.write(command_str.encode('utf-8'))
            
            print(f"Pump command sent: {'ON' if turn_on else 'OFF'}")
            
            if self.mqtt_client:
                self.mqtt_client.publish(
                    FEED_PUMP_STATUS,
                    1 if turn_on else 0
                )
        except Exception as e:
            print(f"Error sending pump command: {e}")
    
    def publish_sensor_data(self, sensor_data):
        """Publish sensor data to Adafruit IO."""
        if not self.mqtt_client:
            return
        
        try:
            self.mqtt_client.publish(FEED_TEMPERATURE, sensor_data['temperature'])
            self.mqtt_client.publish(FEED_HUMIDITY, sensor_data['humidity'])
            self.mqtt_client.publish(FEED_SOIL_MOISTURE, sensor_data['soil_moisture'])
            self.mqtt_client.publish(FEED_LIGHT, sensor_data['light'])
            
            print(f"Published sensor data to Adafruit IO")
        except Exception as e:
            print(f"Error publishing sensor data: {e}")
    
    def process_sensor_data(self, sensor_data):
        """Process sensor data through AI and store in database."""
        self.last_sensor_data = sensor_data
        
        self.db.save_sensor_data(sensor_data)
        
        self.publish_sensor_data(sensor_data)
        
        if self.auto_mode:
            decision = self.ai.decide_irrigation(sensor_data)
            self.last_ai_decision = decision
            
            print(f"AI Decision: {decision['reasoning']}")
            print(f"Irrigation strength: {decision['irrigation_strength']:.2f}")
            
            if decision['should_irrigate']:
                self._send_pump_command(True)
            else:
                self._send_pump_command(False)
    
    def read_serial_data(self):
        """Read and parse data from serial connection."""
        if not self.serial_conn or not self.serial_conn.is_open:
            return None
        
        try:
            if self.serial_conn.in_waiting > 0:
                line = self.serial_conn.readline().decode('utf-8', errors='ignore')
                
                sensor_data = self.parser.parse_line(line)
                
                if sensor_data:
                    return sensor_data
        except Exception as e:
            print(f"Error reading serial data: {e}")
        
        return None
    
    def run(self):
        """Main run loop."""
        if not self.setup_serial():
            print("Failed to setup serial connection")
            return
        
        if not self.setup_mqtt():
            print("Failed to setup MQTT connection")
            return
        
        self.running = True
        print("IoT Gateway started")
        
        try:
            while self.running:
                sensor_data = self.read_serial_data()
                
                if sensor_data:
                    print(f"Sensor data: {sensor_data}")
                    self.process_sensor_data(sensor_data)
                
                time.sleep(0.1)
        
        except KeyboardInterrupt:
            print("\nShutting down gracefully...")
        
        finally:
            self.stop()
    
    def stop(self):
        """Stop the gateway and cleanup resources."""
        self.running = False
        
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("Serial connection closed")
        
        if self.mqtt_client:
            self.mqtt_client.disconnect()
            print("MQTT disconnected")
        
        self.db.close()
        print("Database connection closed")


if __name__ == '__main__':
    gateway = IoTGateway()
    gateway.run()
