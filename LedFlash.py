from machine import Pin
import time
time.sleep(2)
led = Pin(2, Pin.OUT)
while True:
    led.off()
    time.sleep(0.4)
    led.on()
    time.sleep(0.4)
    
#problem: dead loop