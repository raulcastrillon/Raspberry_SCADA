import asyncio
import json
import random
import network
import machine

from core.drivers import DigitalInput
from core.board.config import get_flat_config, flat_config_update
from core.libs import HttpServer
from core.board import (
    display,
    PAGE_NETWORK,
    update_config,
    get_root_path,
    load_config,
)
from core.board.pin_out import mac

networks = list()
server = HttpServer(static_path=f"{get_root_path()}www")

# Manual network configuration
ip = "192.168.4.1"  # ESP32 IP address (DHCP server)
subnet_mask = "255.255.255.0"  # Subnet mask
gateway = "192.168.4.1"  # Default gateway
dns_server = "192.168.4.1"  # Local DNS
ssid = "Fracttal"


# Function to generate a random 15-digit cookie
def random_cookie():
    resultado = 0
    for _ in range(15):
        digito = random.getrandbits(4) % 10  # número entre 0 y 9
        resultado = resultado * 10 + digito
    if resultado < 10**14:  # asegurar que tiene 15 dígitos
        resultado += 10**14
    return resultado


@server.post("/api/user")
async def user(request):
    config_txt = load_config()

    user = config_txt["general"].get("user")
    password = config_txt["general"].get("password")
    data = json.loads(request["body"])

    if data["user"] == user and data["password"] == password:
        random_value = random_cookie()
        update_config("general", "session", random_value)
        cookie = server.create_cookie("session", random_value)
        return {"status": "OK"}, 200, None, cookie

    return {"detail": "Invalid credentials"}, 400, None


@server.get("/api/mac")
async def get_mac(_):
    return {"mac": mac}


@server.get("/api/scan")
async def wifi_scan(_):
    return networks


@server.get("/api/restart")
async def restart(_):
    async def _delayed_reset():
        await asyncio.sleep(1)
        machine.reset()

    asyncio.create_task(_delayed_reset())
    return {"status": "OK"}, 200


@server.get("/api/config")
async def get_config(request):
    config_txt = load_config()
    session = request["cookies"].get("session", None)

    if session is None or session != config_txt["general"].get("session"):
        return {"detail": "Invalid credentials"}, 401

    return get_flat_config()


@server.post("/api/config")
async def post_config(request):
    config_txt = load_config()
    session = request["cookies"].get("session", None)

    if session is None or session != config_txt["general"].get("session"):
        return {"detail": "Invalid credentials"}, 400

    data = json.loads(request["body"])
    info = flat_config_update(data)

    if not info[0]:
        return {"detail": info[1]}, 400
    return {"status": "OK"}, 200


@server.post("/api/counter")
async def set_counter(request):
    config_txt = load_config()
    session = request["cookies"].get("session", None)

    if session is None or session != config_txt["general"].get("session"):
        return {"detail": "Invalid credentials"}, 400

    counter = json.loads(request["body"])
    action = DigitalInput.delete_counter(counter["channel"], counter["value"])

    if action[0]:
        return {"status": action[1]}, 200
    return {"detail": action[1]}, 400


def scan_wifi():
    global networks

    # Configure ESP32 in Station mode
    sta = network.WLAN(network.STA_IF)
    sta.active(True)  # Activate station mode

    # Scan for available networks
    print("Scanning for networks...")
    scan = sta.scan()

    networks = list()
    print("Networks found:")
    for net in scan:
        ssid, _, channel, rssi, authmode, hidden = net
        ssid = ssid.decode("utf-8")

        if ssid != "":
            # if ssid != "" and rssi >= -80:
            networks.append(
                {
                    "ssid": ssid,
                    "channel": channel,
                    "rssi": rssi,
                    "authmode": authmode,
                    "hidden": hidden,
                }
            )
            print(f"SSID: {ssid}, RSSI: {rssi}, Channel: {channel},  Auth: {authmode}, Hidden: {hidden}")

    sta.disconnect()  # Disconnect from station mode
    sta.active(False)  # Deactivate station mode


def update_display():
    global ip, ssid
    display.page_network(
        mac,
        ip,
        ssid,
        "1.0",
        -50,
    )


def access_point():
    global ip, subnet_mask, gateway, dns_server, ssid

    config_txt = load_config()
    password = config_txt["general"].get("password", None)
    if password is None:
        password = mac.lower()[-5:]
        update_config("general", "password", password)

    print(f"Password: {password}")

    name = f"{ssid} {password}"
    ap = network.WLAN(network.AP_IF)
    ap.active(True)  # Activate access point
    ap.config(essid=name, password="")

    # Apply manual configuration
    ap.ifconfig((ip, subnet_mask, gateway, dns_server))

    # Verify if AP is active
    if ap.active():
        print("Access point activated")
        print(f"SSID: {name}")
        print(f"Password: {password}")
        print(f"http://{ip}")
    else:
        print("Error activating access point")


async def start_access_point():
    scan_wifi()
    await asyncio.sleep(1)
    access_point()
    display.on_page(PAGE_NETWORK, update_display)
    await server.start()
