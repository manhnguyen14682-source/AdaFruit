"""
Yolobit Test - Minimal Sensor Reading
Only DHT20 (temp/humidity) and Soil Moisture
For testing serial communication
"""

from yolobit import *
from aiot_dht20 import DHT20
from machine import Pin
import time

display.scroll("TEST")

dht = DHT20()
soil_pin = Pin(Pin.P13)

print("=== YOLOBIT SENSOR TEST ===")
print("Reading DHT20 + Soil Sensor")
print("Sending data every 2 seconds...")

while True:
    try:
        temp = dht.dht20_temperature()
        humi = dht.dht20_humidity()
        soil = soil_pin.read_analog()
        
        print("!:TEMP:" + str(temp) + "#")
        print("!:HUMI:" + str(humi) + "#")
        print("!:SOIL:" + str(soil) + "#")
        
        display.scroll(str(int(temp)))
        time.sleep(2)
        
    except Exception as e:
        print("!:ERROR:" + str(e) + "#")
        display.show(IMAGE_SAD)
        time.sleep(2)
