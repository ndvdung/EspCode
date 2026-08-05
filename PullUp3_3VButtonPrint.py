from machine import Pin
import time
time.sleep(2)

btn = Pin(18, Pin.IN, Pin.PULL_UP)
while True:
    print(btn.value())
    time.sleep(0.1)