import network
import time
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
CLIENT_ID = b"room_esp32_test"


# Connect Wi-Fi
wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting Wi-Fi...")

wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi connected!")
print("IP:", wifi.ifconfig()[0])


# TLS
ssl_context = ssl.SSLContext(
    ssl.PROTOCOL_TLS_CLIENT
)

ssl_context.verify_mode = ssl.CERT_NONE


# MQTT client
client = MQTTClient(
    client_id=CLIENT_ID,
    server=MQTT_BROKER,
    port=MQTT_PORT,
    user=MQTT_USER,
    password=MQTT_PASSWORD,
    keepalive=60,
    ssl=ssl_context
)


print("Connecting to HiveMQ...")

client.connect()

print("MQTT connected!")


# Send one test message
message = b'{"temperature":27,"humidity":60}'

client.publish(
    MQTT_TOPIC,
    message,
    retain=True
)

print("Message published!")


client.disconnect()

print("Done.")
