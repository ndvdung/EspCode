from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C
import time
import dht

time.sleep(2)

pin_sda = Pin(18, Pin.OPEN_DRAIN, Pin.PULL_UP)
pin_scl = Pin(19, Pin.OPEN_DRAIN, Pin.PULL_UP)

# DHT11 GPIO4
sensor = dht.DHT11(Pin(4))

i2c = SoftI2C(
    sda=pin_sda,
    scl=pin_scl,
    freq=50000
)
print("I2C devices:", [hex(address) for address in i2c.scan()])

oled = SSD1306_I2C(
    width=128,
    height=64,
    i2c=i2c,
    addr=0x3C,
    external_vcc=False
)

while True:
    temp = None
    hum = None
    try:
        sensor.measure()
        temp = sensor.temperature()
        hum = sensor.humidity()
        print(f"Temperature: {temp} °C | Humidity: {hum} %")
    except OSError as err:
        print("Sensor read error! Check wiring:", err)

    # OLED update EVERY loop (even sensor read fail)
    oled.fill(0)  # clear whole screen
    if temp is not None and hum is not None:
        line1 = f"T: {temp} C"
        line2 = f"H: {hum} %"
        oled.text(line1, 10, 15)
        oled.text(line2, 10, 35)
    else:
        oled.text("Sensor error", 10, 25)

    oled.show()
    time.sleep(2)
