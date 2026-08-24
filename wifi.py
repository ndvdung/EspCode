import network
import time

SSID = "Dinh Khoi"
PASSWORD = "30102007"

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting to Wi-Fi...")

wifi.connect(SSID, PASSWORD)

timeout = 10

while not wifi.isconnected() and timeout > 0:
    print(".", end="")
    time.sleep(1)
    timeout -= 1

print()

if wifi.isconnected():
    print("Wi-Fi connected!")
    print("ESP32 IP address:", wifi.ifconfig()[0])
else:
    print("Wi-Fi connection failed!")