import network
import socket
import time
import dht
import ujson
import gc
import ssl

from umqtt.simple import MQTTClient


# Wi-Fi
SSID = "PHUNG 123"
PASSWORD = "Tuan1234"


# HiveMQ
MQTT_BROKER = "78939c7f204d49fa9767782e8efbb727.s1.eu.hivemq.cloud"
MQTT_PORT = 8883

MQTT_USER = "room_esp32"
MQTT_PASSWORD = "roomesp32"

MQTT_TOPIC = b"room/monitor/data"
MQTT_CLIENT_ID = b"room_esp32"


# Connect Wi-Fi
wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting Wi-Fi...")

wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi connected!")
print("IP:", wifi.ifconfig()[0])


# =========================================================
# MQTT CONNECTION
# =========================================================

mqtt_client = None


def connect_mqtt():

    global mqtt_client

    # MQTT needs Internet, so Wi-Fi must already work
    if not wifi.isconnected():

        print("MQTT: Wi-Fi not connected")

        return False


    try:

        print("Connecting to HiveMQ...")


        # Create TLS connection
        ssl_context = ssl.SSLContext(
            ssl.PROTOCOL_TLS_CLIENT
        )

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


        # Connect to HiveMQ
        mqtt_client.connect()


        print("MQTT connected!")


        return True


    except Exception as err:

        print(
            "MQTT connection error:",
            err
        )

        mqtt_client = None

        return False

# =========================================================
# CONNECT TO MQTT
# =========================================================

#connect_mqtt()

#if connect_mqtt():
#    print("Step 4E successful")
#else:
#    print("Step 4E failed")

def publish_mqtt(temp, hum):

    global mqtt_client

    data = {
        "temperature": temp,
        "humidity": hum
    }

    message = ujson.dumps(data)

    try:

        # If MQTT is disconnected, reconnect
        if mqtt_client is None:

            print("MQTT not connected. Reconnecting...")

            if not connect_mqtt():
                return False


        mqtt_client.publish(
            MQTT_TOPIC,
            message.encode(),
            retain=True
        )

        print("MQTT published:", message)

        return True


    except Exception as err:

        print("MQTT publish error:", err)

        mqtt_client = None

        return False


# =========================================================
# CONNECT TO MQTT
# =========================================================

if connect_mqtt():

    print("Step 4E successful")

    publish_mqtt(27, 60)

else:

    print("Step 4E failed")
