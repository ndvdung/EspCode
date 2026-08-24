from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C

import network
import socket
import time
import dht
import ujson
import gc


# =========================================================
# SETTINGS
# =========================================================

SSID = ""
PASSWORD = ""

SENSOR_INTERVAL = 2000       # milliseconds
WIFI_CHECK_INTERVAL = 5000   # milliseconds
GC_INTERVAL = 60000          # milliseconds


# =========================================================
# DHT11
# =========================================================

sensor = dht.DHT11(Pin(4))

temp = None
hum = None

reading_number = 0
sensor_error_count = 0

last_sensor_read = None


# =========================================================
# OLED
# =========================================================

pin_sda = Pin(
    18,
    Pin.OPEN_DRAIN,
    Pin.PULL_UP
)

pin_scl = Pin(
    19,
    Pin.OPEN_DRAIN,
    Pin.PULL_UP
)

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

        oled.text(
            "Waiting sensor",
            5,
            25
        )

    oled.show()


# =========================================================
# SENSOR FUNCTION
# =========================================================

def update_sensor():

    global temp
    global hum

    global reading_number
    global sensor_error_count

    global last_sensor_read


    now = time.ticks_ms()


    # First measurement
    if last_sensor_read is None:

        should_read = True

    else:

        should_read = (
            time.ticks_diff(
                now,
                last_sensor_read
            )
            >= SENSOR_INTERVAL
        )


    if not should_read:
        return


    # Record the time BEFORE measuring
    last_sensor_read = now


    try:

        sensor.measure()

        new_temp = sensor.temperature()
        new_hum = sensor.humidity()


        # Only overwrite stored values
        # after a successful measurement
        temp = new_temp
        hum = new_hum

        reading_number += 1


        print(
            "Reading",
            reading_number,
            "| T:",
            temp,
            "C | H:",
            hum,
            "%"
        )


        # OLED uses exactly the same measurement
        update_oled()


    except OSError as err:

        sensor_error_count += 1

        print(
            "DHT error",
            sensor_error_count,
            ":",
            err
        )

        # IMPORTANT:
        # Keep displaying the last good
        # temperature and humidity.


# =========================================================
# WIFI
# =========================================================

wifi = network.WLAN(network.STA_IF)

wifi.active(True)

last_wifi_check = 0


def connect_wifi():

    if wifi.isconnected():
        return True


    print("Connecting to Wi-Fi...")

    try:
        wifi.connect(
            SSID,
            PASSWORD
        )
    except OSError:
        pass


    # Wait maximum ~15 seconds during startup
    timeout = 15

    while (
        not wifi.isconnected()
        and timeout > 0
    ):

        time.sleep(1)
        timeout -= 1


    if wifi.isconnected():

        ip = wifi.ifconfig()[0]

        print("Wi-Fi connected!")
        print("ESP32 IP:", ip)
        print("Open:")
        print("http://" + ip)

        return True


    print("Wi-Fi connection failed.")

    return False


connect_wifi()


# =========================================================
# WEBSITE
# =========================================================

html = """<!DOCTYPE html>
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
    box-shadow:
        0 3px 10px rgba(0,0,0,0.15);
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

.info {
    margin-top: 20px;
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


<div class="info">

    Sensor reading:
    <span id="reading">
        --
    </span>

</div>


<div class="info">

    Sensor errors:
    <span id="errors">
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
        ).textContent =
            data.temperature;

        document.getElementById(
            "humidity"
        ).textContent =
            data.humidity;

        document.getElementById(
            "reading"
        ).textContent =
            data.reading;

        document.getElementById(
            "errors"
        ).textContent =
            data.errors;

    })

    .catch(function(error) {

        console.log(
            "Connection error:",
            error
        );

    });

}


// Load immediately
updateData();


// Then every 2 seconds
setInterval(
    updateData,
    2000
);

</script>


</body>

</html>
"""


# =========================================================
# HTTP RESPONSE FUNCTION
# =========================================================

def send_response(
    client,
    body,
    content_type="text/html",
    status="200 OK"
):

    if isinstance(body, str):
        body = body.encode()


    header = (
        "HTTP/1.1 {}\r\n"
        "Content-Type: {}\r\n"
        "Content-Length: {}\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(
        status,
        content_type,
        len(body)
    )


    client.send(
        header.encode()
    )

    client.send(body)


# =========================================================
# WEB SERVER
# =========================================================

server = socket.socket()


# Useful when restarting the program
try:

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

except:
    pass


server.bind(
    ("0.0.0.0", 80)
)

server.listen(3)


# IMPORTANT:
# accept() cannot stop everything
server.settimeout(0.1)


print("Web server started.")


# =========================================================
# TIMERS
# =========================================================

last_wifi_check = time.ticks_ms()
last_gc = time.ticks_ms()


# =========================================================
# MAIN LOOP
# =========================================================

while True:


    # =====================================================
    # JOB 1
    # SENSOR + OLED
    # =====================================================

    update_sensor()


    now = time.ticks_ms()


    # =====================================================
    # JOB 2
    # CHECK WIFI
    # =====================================================

    if (
        time.ticks_diff(
            now,
            last_wifi_check
        )
        >= WIFI_CHECK_INTERVAL
    ):

        last_wifi_check = now


        if not wifi.isconnected():

            print(
                "Wi-Fi disconnected."
            )

            try:

                wifi.connect(
                    SSID,
                    PASSWORD
                )

            except OSError:

                pass


        else:

            # Wi-Fi is healthy
            pass


    # =====================================================
    # JOB 3
    # MEMORY CLEANUP
    # =====================================================

    if (
        time.ticks_diff(
            now,
            last_gc
        )
        >= GC_INTERVAL
    ):

        last_gc = now

        gc.collect()

        print(
            "Free memory:",
            gc.mem_free()
        )


    # =====================================================
    # JOB 4
    # WEB SERVER
    # =====================================================

    client = None


    try:

        client, address = server.accept()


        # Protect against a browser
        # connecting but never sending data
        client.settimeout(0.5)


    except OSError:

        # Nobody is requesting the webpage.
        client = None


    if client is not None:

        try:

            request = client.recv(1024)


            if not request:

                continue


            request = request.decode()


            # Get first HTTP line:
            #
            # GET /data HTTP/1.1

            first_line = request.split(
                "\r\n"
            )[0]


            parts = first_line.split(" ")


            if len(parts) >= 2:

                path = parts[1]

            else:

                path = "/"


            # ---------------------------------------------
            # /data
            # ---------------------------------------------

            if path == "/data":

                data = {
                    "temperature":
                        temp
                        if temp is not None
                        else "--",

                    "humidity":
                        hum
                        if hum is not None
                        else "--",

                    "reading":
                        reading_number,

                    "errors":
                        sensor_error_count
                }


                body = ujson.dumps(
                    data
                )


                send_response(
                    client,
                    body,
                    "application/json"
                )


            # ---------------------------------------------
            # favicon
            # ---------------------------------------------

            elif path == "/favicon.ico":

                send_response(
                    client,
                    "",
                    "text/plain",
                    "204 No Content"
                )


            # ---------------------------------------------
            # Main page
            # ---------------------------------------------

            else:

                send_response(
                    client,
                    html,
                    "text/html"
                )


        except OSError as err:

            print(
                "Client timeout/error:",
                err
            )


        except Exception as err:

            print(
                "Web error:",
                err
            )


        finally:

            try:
                client.close()
            except:
                pass


    # Tiny delay so ESP32 does not spin
    # at maximum CPU continuously
    time.sleep_ms(10)