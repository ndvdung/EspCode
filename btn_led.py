from machine import Pin
import time
time.sleep(2)

led = Pin(2, Pin.OUT)
btn = Pin(18, Pin.IN)

# Button anti-shake function
def is_press():
    if btn.value() == 0:
        time.sleep_ms(20)
        if btn.value() == 0:
            while btn.value() == 0:
                time.sleep_ms(10)
            return True
    return False

while True:
    if is_press():
        led.toggle()
    time.sleep_ms(10)