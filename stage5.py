from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C
import network
import socket
import time
import dht


# =========================================================
# WIFI
# =========================================================

SSID = "Dinh Khoi"
PASSWORD = "30102007"


wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting to Wi-Fi...")

wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi connected!")

ip = wifi.ifconfig()[0]

print("ESP32 IP address:", ip)
print("Open in browser: http://" + ip)


# =========================================================
# DHT11
# =========================================================

sensor = dht.DHT11(Pin(4))


# =========================================================
# OLED
# =========================================================

pin_sda = Pin(18, Pin.OPEN_DRAIN, Pin.PULL_UP)
pin_scl = Pin(19, Pin.OPEN_DRAIN, Pin.PULL_UP)

i2c = SoftI2C(
    sda=pin_sda,
    scl=pin_scl,
    freq=50000
)

oled = SSD1306_I2C(
    width=128,
    height=64,
    i2c=i2c,
    addr=0x3C,
    external_vcc=False
)


# =========================================================
# SENSOR VARIABLES
# =========================================================

temp = None
hum = None


# =========================================================
# READ DHT11
# =========================================================

def read_sensor():

    global temp, hum

    try:

        sensor.measure()

        temp = sensor.temperature()
        hum = sensor.humidity()

        print(
            "Temperature:",
            temp,
            "C | Humidity:",
            hum,
            "%"
        )

    except OSError as err:

        print("Sensor read error:", err)


# =========================================================
# UPDATE OLED
# =========================================================

def update_oled():

    oled.fill(0)

    if temp is not None and hum is not None:

        line1 = "T: {} C".format(temp)
        line2 = "H: {} %".format(hum)

        oled.text(line1, 10, 15)
        oled.text(line2, 10, 35)

    else:

        oled.text("Sensor error", 10, 25)

    oled.show()


# =========================================================
# CREATE WEBSITE
# =========================================================

def create_html():

    if temp is not None and hum is not None:

        temperature_text = str(temp)
        humidity_text = str(hum)

    else:

        temperature_text = "--"
        humidity_text = "--"


    html = """
<!DOCTYPE html>

<html>

<head>

    <title>Room Monitor</title>

    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <style>

        body {
            font-family: Arial;
            text-align: center;
            background-color: #eeeeee;
        }

        h1 {
            margin-top: 40px;
        }

        .card {
            background-color: white;
            width: 280px;
            margin: 20px auto;
            padding: 25px;
            border-radius: 15px;
        }

        .value {
            font-size: 45px;
            font-weight: bold;
        }

    </style>

</head>


<body>

    <h1>My Room Monitor</h1>


    <div class="card">

        <h2>Temperature</h2>

        <div class="value">
            %s &deg;C
        </div>

    </div>


    <div class="card">

        <h2>Humidity</h2>

        <div class="value">
            %s %%
        </div>

    </div>


    <p>Refresh the page to get the latest value.</p>

</body>

</html>
""" % (temperature_text, humidity_text)

    return html


# =========================================================
# WEB SERVER
# =========================================================

server = socket.socket()

server.bind(("0.0.0.0", 80))

server.listen(5)

print("Web server started!")


# =========================================================
# MAIN LOOP
# =========================================================

while True:

    print("Waiting for browser...")

    client, address = server.accept()

    print("Connection from:", address)

    try:

        # Receive browser request
        request = client.recv(1024)

        print(request)


        # Read current sensor value
        read_sensor()


        # Show same value on OLED
        update_oled()


        # Build webpage using current values
        html = create_html()


        # Send HTTP header
        client.send(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/html\r\n"
            b"Connection: close\r\n"
            b"\r\n"
        )


        # Send webpage
        client.send(html.encode())


    except Exception as err:

        print("Error:", err)


    finally:

        client.close()