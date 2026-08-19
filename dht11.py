import dht
import machine
import time

# Initialize DHT11 on GPIO4
sensor = dht.DHT11(machine.Pin(4))

time.sleep(2)

while True:
    try:
        sensor.measure()  # Trigger measurement
        temp = sensor.temperature()   # °C
        hum = sensor.humidity()       # %RH
        print(f"Temperature: {temp} °C | Humidity: {hum} %")
        
    except OSError as err:
        print("Sensor read error! Check wiring:", err)
        
    time.sleep(2)  # DHT11 minimum sampling interval = 1 second
