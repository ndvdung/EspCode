from machine import Pin, SoftI2C
from ssd1306 import SSD1306_I2C

import network
import time
import dht
import ujson
import gc
import ssl

from umqtt.simple import MQTTClient


# =========================================================
# SETTINGS
# =========================================================

# Wi-Fi
SSID = "PHUNG 123"
PASSWORD = "Tuan1234"

# Sensor reading interval
SENSOR_INTERVAL = 2000       # 2 seconds

# Check Wi-Fi every 5 seconds
WIFI_CHECK_INTERVAL = 5000

# Garbage collection every 60 seconds
GC_INTERVAL = 60000


# =========================================================
# MQTT SETTINGS
# =========================================================

MQTT_BROKER = "78939c7f204d49fa9767782e8efbb727.s1.eu.hivemq.cloud"
MQTT_PORT = 8883

MQTT_USER = "room_esp32"
MQTT_PASSWORD = "roomesp32"

MQTT_TOPIC = b"room/monitor/data"
MQTT_CLIENT_ID = b"room_esp32"

mqtt_client = None


# =========================================================
# DHT11
# =========================================================

sensor = dht.DHT11(
    Pin(4)
)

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

        oled.text(
            line1,
            10,
            15
        )

        oled.text(
            line2,
            10,
            35
        )

    else:

        oled.text(
            "Waiting sensor",
            5,
            25
        )

    oled.show()


# Show waiting message at startup
update_oled()


# =========================================================
# WIFI
# =========================================================

wifi = network.WLAN(
    network.STA_IF
)

wifi.active(True)


def connect_wifi():

    if wifi.isconnected():

        return True


    print("Connecting to Wi-Fi...")


    try:

        wifi.connect(
            SSID,
            PASSWORD
        )

    except OSError as err:

        print(
            "Wi-Fi connect error:",
            err
        )


    # Wait maximum 15 seconds
    timeout = 15


    while (
        not wifi.isconnected()
        and timeout > 0
    ):

        time.sleep(1)

        timeout -= 1


    if wifi.isconnected():

        print("Wi-Fi connected!")

        print(
            "ESP32 IP:",
            wifi.ifconfig()[0]
        )

        return True


    print("Wi-Fi connection failed.")

    return False


# =========================================================
# MQTT CONNECTION
# =========================================================

def connect_mqtt():

    global mqtt_client


    if not wifi.isconnected():

        print(
            "MQTT: Wi-Fi not connected"
        )

        return False


    try:

        print(
            "Connecting to HiveMQ..."
        )


        # TLS
        ssl_context = ssl.SSLContext(
            ssl.PROTOCOL_TLS_CLIENT
        )

        # Works for our current test setup
        ssl_context.verify_mode = ssl.CERT_NONE


        # Create MQTT client
        mqtt_client = MQTTClient(
            client_id=MQTT_CLIENT_ID,
            server=MQTT_BROKER,
            port=MQTT_PORT,
            user=MQTT_USER,
            password=MQTT_PASSWORD,
            keepalive=60,
            ssl=ssl_context
        )


        # Actual MQTT connection
        mqtt_client.connect()


        print(
            "MQTT connected!"
        )


        return True


    except Exception as err:

        print(
            "MQTT connection error:",
            err
        )

        mqtt_client = None

        return False


# =========================================================
# MQTT PUBLISH
# =========================================================

def publish_mqtt():

    global mqtt_client


    # Don't publish until sensor
    # has a successful reading
    if temp is None or hum is None:

        return False


    # Use exactly the same data
    # that OLED is displaying
    data = {

        "temperature": temp,

        "humidity": hum,

        "reading": reading_number,

        "errors": sensor_error_count
    }


    # Convert dictionary -> JSON
    message = ujson.dumps(
        data
    )


    try:

        # Reconnect MQTT when necessary
        if mqtt_client is None:

            print(
                "MQTT disconnected. Reconnecting..."
            )

            if not connect_mqtt():

                return False


        # Publish to HiveMQ
        mqtt_client.publish(
            MQTT_TOPIC,
            message.encode(),
            retain=True
        )


        print(
            "MQTT published:",
            message
        )


        return True


    except Exception as err:

        print(
            "MQTT publish error:",
            err
        )


        # Existing MQTT socket
        # is probably no longer usable
        try:

            mqtt_client.disconnect()

        except:

            pass


        mqtt_client = None

        return False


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


    # Less than 2 seconds
    if not should_read:

        return


    # Remember measurement time
    last_sensor_read = now


    try:

        # -------------------------
        # READ DHT11
        # -------------------------

        sensor.measure()

        new_temp = (
            sensor.temperature()
        )

        new_hum = (
            sensor.humidity()
        )


        # -------------------------
        # STORE LATEST GOOD DATA
        # -------------------------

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


        # -------------------------
        # OUTPUT 1:
        # OLED
        # -------------------------

        update_oled()


        # -------------------------
        # OUTPUT 2:
        # HIVEMQ CLOUD
        # -------------------------

        publish_mqtt()


    except OSError as err:

        sensor_error_count += 1


        print(
            "DHT error",
            sensor_error_count,
            ":",
            err
        )


        # Keep the last valid temp/hum.
        # Do NOT replace them with None.


# =========================================================
# START WIFI
# =========================================================

connect_wifi()


# =========================================================
# START MQTT
# =========================================================

if connect_mqtt():

    print(
        "MQTT startup successful"
    )

else:

    print(
        "MQTT startup failed"
    )


# =========================================================
# TIMERS
# =========================================================

last_wifi_check = (
    time.ticks_ms()
)

last_gc = (
    time.ticks_ms()
)


# =========================================================
# MAIN LOOP
# =========================================================

while True:


    # =====================================================
    # JOB 1
    # DHT11 -> OLED + MQTT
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


            # Existing MQTT connection
            # is no longer trustworthy
            try:

                if mqtt_client is not None:

                    mqtt_client.disconnect()

            except:

                pass


            mqtt_client = None


            # Try Wi-Fi again
            connect_wifi()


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


    # Small delay only.
    # Sensor timing is controlled separately.
    time.sleep_ms(10)