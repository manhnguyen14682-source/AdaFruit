"""
Yolobit Smart Irrigation - Sensor Module
Hardware: Yolobit ESP32, DHT20, Soil Sensor, Relay
Protocol: OhStem format (!:KEY:value#)
"""

from yolobit import *
from aiot_dht20 import DHT20
from machine import Pin
import time

display.scroll("IOT")

dht = DHT20()
soil_pin = Pin(Pin.P13)
pump_relay = Pin(Pin.P14, Pin.OUT)
pump_relay.write_digital(0)

pump_status = 0
auto_mode = 1

SOIL_THRESHOLD = 500
TEMP_HIGH = 30
HUMI_LOW = 50

def control_pump(status):
    """Control pump relay: 1=ON, 0=OFF"""
    global pump_status
    pump_status = status
    pump_relay.write_digital(status)
    if status == 1:
        display.show(IMAGE_HAPPY)
    else:
        display.show(IMAGE_HEART)

def decide_watering(temp, humi, soil):
    """AI decision engine for irrigation control"""
    if auto_mode == 0:
        return
    
    should_water = False
    
    if soil < SOIL_THRESHOLD:
        should_water = True
    
    if temp > TEMP_HIGH and humi < HUMI_LOW:
        if soil < SOIL_THRESHOLD + 100:
            should_water = True
    
    if should_water and pump_status == 0:
        control_pump(1)
    elif not should_water and pump_status == 1:
        control_pump(0)

def receive_command():
    """Receive commands from IoT Gateway via Serial"""
    global auto_mode
    pass

print("=== SMART IRRIGATION SYSTEM ===")
print("Starting...")

while True:
    try:
        temp = dht.dht20_temperature()
        humi = dht.dht20_humidity()
        soil = soil_pin.read_analog()
        
        print("!:TEMP:" + str(temp) + "#")
        print("!:HUMI:" + str(humi) + "#")
        print("!:SOIL:" + str(soil) + "#")
        print("!:PUMP:" + str(pump_status) + "#")
        print("!:AUTO:" + str(auto_mode) + "#")
        
        display.scroll(str(int(temp)) + "C")
        time.sleep(1)
        display.scroll(str(int(humi)) + "%")
        time.sleep(1)
        display.scroll("S:" + str(soil))
        time.sleep(1)
        
        decide_watering(temp, humi, soil)
        receive_command()
        time.sleep(5)
        
    except Exception as e:
        print("!:ERROR:" + str(e) + "#")
        display.show(IMAGE_SAD)
        time.sleep(5)