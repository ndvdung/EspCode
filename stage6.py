from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C
import network
import socket
import time
import dht
import ujson


# =========================================================
# WIFI SETTINGS
# =========================================================

SSID = "Dinh Khoi"
PASSWORD = "30102007"

# =========================================================
# DHT11
# =========================================================

sensor = dht.DHT11(Pin(4))

temp = None
hum = None

# Time of previous sensor reading
last_sensor_read = None

# Counts successful sensor measurements
reading_number = 0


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

print(
    "I2C devices:",
    [hex(address) for address in i2c.scan()]
)

oled = SSD1306_I2C(
    width=128,
    height=64,
    i2c=i2c,
    addr=0x3C,
    external_vcc=False
)


# =========================================================
# OLED FUNCTION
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
# SENSOR FUNCTION
# =========================================================

def update_sensor():

    global temp
    global hum
    global last_sensor_read
    global reading_number

    now = time.ticks_ms()

    # First reading OR 2 seconds have passed
    if (
        last_sensor_read is None
        or time.ticks_diff(now, last_sensor_read) >= 2000
    ):

        last_sensor_read = now

        try:

            sensor.measure()

            temp = sensor.temperature()
            hum = sensor.humidity()

            reading_number += 1

            print(
                "Reading",
                reading_number,
                "| Temperature:",
                temp,
                "C | Humidity:",
                hum,
                "%"
            )

        except OSError as err:

            print("DHT11 error:", err)

        # OLED always displays the latest stored values
        update_oled()


# =========================================================
# CONNECT TO WIFI
# =========================================================

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting to Wi-Fi...")

wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi connected!")

ip = wifi.ifconfig()[0]

print("ESP32 IP address:", ip)
print("Open in browser:")
print("http://" + ip)


# =========================================================
# WEBSITE
# =========================================================

html = """
<!DOCTYPE html>

<html>

<head>

<meta name="viewport"
      content="width=device-width, initial-scale=1">

<title>Room Monitor</title>


<style>

body {
    font-family: Arial, sans-serif;
    text-align: center;
    background-color: #eeeeee;
    margin: 0;
}


h1 {
    margin-top: 40px;
}


.container {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
}


.card {
    background-color: white;
    width: 260px;
    margin: 15px;
    padding: 30px;
    border-radius: 15px;
}


.title {
    font-size: 20px;
    color: #555555;
}


.value {
    font-size: 50px;
    font-weight: bold;
    margin-top: 15px;
}


.status {
    margin-top: 30px;
    color: #777777;
}

</style>

</head>


<body>


<h1>My Room Monitor</h1>


<div class="container">


    <div class="card">

        <div class="title">
            Temperature
        </div>

        <div class="value">

            <span id="temperature">
                --
            </span>

            &deg;C

        </div>

    </div>


    <div class="card">

        <div class="title">
            Humidity
        </div>

        <div class="value">

            <span id="humidity">
                --
            </span>

            %

        </div>

    </div>


</div>


<div class="status">

    Sensor reading:
    <span id="reading">
        --
    </span>

</div>


<script>


function updateData() {

    fetch("/data")

    .then(function(response) {

        return response.json();

    })

    .then(function(data) {

        document.getElementById(
            "temperature"
        ).innerHTML = data.temperature;

        document.getElementById(
            "humidity"
        ).innerHTML = data.humidity;

        document.getElementById(
            "reading"
        ).innerHTML = data.reading;

    })

    .catch(function(error) {

        console.log("Connection error:", error);

    });

}


// Get data immediately
updateData();


// Ask ESP32 for latest data every 1 second
setInterval(updateData, 1000);


</script>


</body>

</html>
"""


# =========================================================
# CREATE WEB SERVER
# =========================================================

server = socket.socket()

server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

server.bind(("0.0.0.0", 80))

server.listen(5)


# IMPORTANT:
# Do not let accept() stop the whole program
server.settimeout(0.2)


print("Web server started!")


# =========================================================
# MAIN LOOP
# =========================================================

while True:

    # -----------------------------------------------------
    # JOB 1
    # Read DHT11 every 2 seconds
    # -----------------------------------------------------

    update_sensor()


    # -----------------------------------------------------
    # JOB 2
    # Check if browser is requesting something
    # -----------------------------------------------------

    try:

        client, address = server.accept()

    except OSError:

        # Nobody connected.
        # Go back around loop so sensor can keep updating.
        continue


    try:

        request = client.recv(1024)

        request = request.decode()

        # Find requested path
        try:

            path = request.split(" ")[1]

        except:

            path = "/"


        # =================================================
        # /data
        # =================================================

        if path == "/data":

            data = {
                "temperature": temp,
                "humidity": hum,
                "reading": reading_number
            }

            response = ujson.dumps(data)

            header = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: application/json\r\n"
                "Cache-Control: no-store\r\n"
                "Connection: close\r\n"
                "\r\n"
            )

            client.send(header.encode())
            client.send(response.encode())


        # =================================================
        # Browser favicon request
        # =================================================

        elif path == "/favicon.ico":

            header = (
                "HTTP/1.1 204 No Content\r\n"
                "Connection: close\r\n"
                "\r\n"
            )

            client.send(header.encode())


        # =================================================
        # Main webpage
        # =================================================

        else:

            header = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/html\r\n"
                "Connection: close\r\n"
                "\r\n"
            )

            client.send(header.encode())
            client.send(html.encode())


    except Exception as err:

        print("Web server error:", err)


    finally:

        client.close()