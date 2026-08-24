import network
import socket
import time

SSID = "Dinh Khoi"
PASSWORD = "30102007"


# -------------------------
# Connect to Wi-Fi
# -------------------------

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

print("Connecting to Wi-Fi...")

wifi.connect(SSID, PASSWORD)

while not wifi.isconnected():
    time.sleep(1)

print("Wi-Fi connected!")

ip = wifi.ifconfig()[0]

print("ESP32 IP address:", ip)
print("Open this in your browser:")
print("http://" + ip)


# -------------------------
# Create webpage
# -------------------------

html = """
<!DOCTYPE html>

<html>

<head>
    <title>ESP32 Web Server</title>
</head>

<body>

    <h1>Hello from ESP32!</h1>

    <p>My first ESP32 webpage is working.</p>

</body>

</html>
"""


# -------------------------
# Create web server
# -------------------------

server = socket.socket()

server.bind(("0.0.0.0", 80))

server.listen(5)

print("Web server started!")


# -------------------------
# Wait for browser requests
# -------------------------

while True:

    client, address = server.accept()

    print("Connection from:", address)

    request = client.recv(1024)

    print(request)

    client.send(
        b"HTTP/1.1 200 OK\r\n"
        b"Content-Type: text/html\r\n"
        b"Connection: close\r\n"
        b"\r\n"
    )

    client.send(html)

    client.close()