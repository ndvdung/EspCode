from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C
import time

time.sleep(2)

pin_sda = Pin(18, Pin.OPEN_DRAIN, Pin.PULL_UP)
pin_scl = Pin(19, Pin.OPEN_DRAIN, Pin.PULL_UP)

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


oled.fill(0)

text = "Hello World"
x = (oled.width - len(text) * 8) // 2
y = (oled.height - 8) // 2
oled.text(text, x, y)

oled.show()

