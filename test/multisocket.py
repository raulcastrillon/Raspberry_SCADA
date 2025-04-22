import json
import ssl
import network
import time
import asyncio
import requests
from umqtt.simple import MQTTClient
from libs.driver.quectel import QuectelEC25

ec25 = QuectelEC25()

asyncio.run(ec25.start_ppp())

ppp = network.PPP(ec25.uart)
ppp.active(True)
ppp.connect()

# --- Esperar conexión PPP ---
while not ppp.isconnected():
    print("Esperando conexión PPP...")
    time.sleep(1)

print("Conectado a Internet vía PPP")
print("IP:", ppp.ifconfig())


# --- Función MQTT ---
def mqtt_callback(topic, msg):
    print("Mensaje MQTT:", topic, msg)


async def mqtt_loop():

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.verify_mode = ssl.CERT_NONE

    client = MQTTClient(
        "c203825e-9756-431e-95b8-760e9f331d54",
        "mqtt.fracttal.com",
        user="iot-devices:sLDBdeViCmdGJ",
        password="sLDBdeViCmdGJ",
        port=8883,
        ssl=context,
        keepalive=60,
    )

    client.set_callback(mqtt_callback)
    client.connect()
    client.subscribe("realtime/sLDBdeViCmdGJ")

    while True:
        data = {
            "time": "2022-03-04T08:00:000Z",
            "measurements": [],
        }
        data = json.dumps(data)

        client.check_msg()  # Verifica si hay mensajes nuevos
        client.publish("realtime/sLDBdeViCmdGJ", data)
        await asyncio.sleep(1)


# --- Función HTTP ---
async def http_loop():
    while True:
        try:
            r = requests.get("http://ip-api.com/json")
            print("Timezone:", r.json()["timezone"])
            r.close()
        except Exception as e:
            print("Error HTTP:", e)
        await asyncio.sleep(10)


# --- Función HTTP ---
async def http_loop2():
    while True:
        try:
            r = requests.get("https://fota.fracttal.io/fota/FRACTTAL_IOT/TESTER/micropython.bin")
            print("Version:", r.status_code)
            r.close()
        except Exception as e:
            print("Error HTTP:", e)
        await asyncio.sleep(10)


# --- Loop principal ---
async def main():
    await asyncio.gather(
        mqtt_loop(),
        http_loop(),
        http_loop2(),
    )


asyncio.run(main())
