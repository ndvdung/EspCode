from machine import Pin
import time

time.sleep(2)
# NO PULL_UP / PULL_DOWN
btn = Pin(18, Pin.IN)

while True:
    print(btn.value())
    time.sleep(0.1)