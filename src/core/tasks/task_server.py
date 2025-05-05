import asyncio
import json
import network
import random

from core.libs.httpserver import HttpServer
from core.board.display import PAGE_NETWORK, display
from core.board.config import update_config, get_root_path, load_config

networks = list()
server = HttpServer()

# Manual network configuration
ip = "192.168.4.1"  # ESP32 IP address (DHCP server)
subnet_mask = "255.255.255.0"  # Subnet mask
gateway = "192.168.4.1"  # Default gateway
dns_server = "192.168.4.1"  # Local DNS
ssid = "Fracttal IoT"
password = "12345678"
mac = "00:00:00:00:00:00"


async def index(_):
    return await server.send_file(f"{get_root_path()}www/index.html", gzip=True)


async def static(req):
    if ".." in req["path"]:
        # directory traversal is not allowed
        return await server._route_not_found(req)
    try:
        return await server.send_file(f"{get_root_path()}www" + req["path"], gzip=True)
    except OSError:
        return await server._route_not_found(req)


def random_cookie():
    resultado = 0
    for _ in range(15):
        digito = random.getrandbits(4) % 10  # número entre 0 y 9
        resultado = resultado * 10 + digito
    if resultado < 10**14:  # asegurar que tiene 15 dígitos
        resultado += 10**14
    return resultado


async def user(request):
    config = load_config()
    data = json.loads(request["body"])
    if data["user"] == config["general"].get("user") and data["password"] == config["general"].get("password"):
        random_value = random_cookie()
        update_config("general", "session", random_value)
        cookie = server.create_cookie("session", random_value)
        await server.send_response({"status": "OK"}, extend_headers=cookie)
    else:
        await server.send_response({"error": "Invalid credentials"}, 401)


async def wifi_scan(_):
    await server.send_response(networks, 200)


async def get_config(request):
    config = load_config()
    session = request["cookies"].get("session", None)
    if session is None and session != config["general"].get("cookie"):
        await server.send_response({"error": "Invalid credentials"}, 401)
        return

    res = {
        "wifi": {
            "ssid": config["wifi"].get("ssid", ""),
            "password": config["wifi"].get("password", ""),
        },
        "time_zone": 0,
        "sampling_time": config["general"].get("reporting_period", 3600),
        "device_name": config["general"].get("device_name", ""),
        "device_password": config["general"].get("api_key", ""),
        "auxmodem": "None",
        "ethernet": {
            "mac": config["ethernet"].get("mac", ""),
            "local_ip": config["ethernet"].get("local_ip", ""),
            "mask": config["ethernet"].get("mask", ""),
            "dns": config["ethernet"].get("dns", ""),
            "gateway": config["ethernet"].get("gateway", ""),
            "use_local_ip": (True if config["ethernet"].get("use_local_ip", False) is True else False),
        },
        "gsm": {
            "apn": config["lte_ppp"].get("apn", ""),
            "user": config["lte_ppp"].get("user", ""),
            "password": config["lte_ppp"].get("password", ""),
        },
        "records": [
            {"label": "Var 1", "alarmh": 100, "alarml": -1, "gain": 10, "offset": 0},
            {"label": "Var 2", "alarmh": 100, "alarml": -1, "gain": 10, "offset": 0},
            {"label": "Var 3", "alarmh": 100, "alarml": -1, "gain": 10, "offset": 0},
            {"label": "Var 4", "alarmh": 100, "alarml": -1, "gain": 10, "offset": 0},
        ],
    }
    await server.send_response(res)


async def post_config(request):
    config = load_config()
    session = request["cookies"].get("session", None)
    if session is None and session != config["general"].get("cookie"):
        await server.send_response({"error": "Invalid credentials"}, 401)
        return

    data = json.loads(request["body"])
    if "wifi" in data:
        update_config("wifi", "ssid", data["wifi"]["ssid"])
        update_config("wifi", "password", data["wifi"]["password"])

    if "gsm" in data:
        update_config("lte_ppp", "apn", data["gsm"]["apn"])
        update_config("lte_ppp", "user", data["gsm"]["user"])
        update_config("lte_ppp", "password", data["gsm"]["password"])

    if "ethernet" in data:
        update_config("ethernet", "mac", data["ethernet"]["mac"])
        update_config("ethernet", "local_ip", data["ethernet"]["local_ip"])
        update_config("ethernet", "mask", data["ethernet"]["mask"])
        update_config("ethernet", "dns", data["ethernet"]["dns"])
        update_config("ethernet", "gateway", data["ethernet"]["gateway"])
        update_config("ethernet", "use_local_ip", data["ethernet"]["use_local_ip"])

    update_config("general", "device_name", data.get("device_name", ""))
    update_config("general", "api_key", data.get("device_password", ""))
    update_config("general", "reporting_period", data.get("sampling_time", 3600))

    await server.send_response({"success": True})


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
    display.page_network(
        mac,
        ip,
        ssid,
        "1.0",
        -50,
    )


def access_point():
    global mac, ip, subnet_mask, gateway, dns_server, ssid, password

    ap = network.WLAN(network.AP_IF)
    ap.active(True)  # Activate access point
    ap.config(essid=ssid, password=password)  # Configure network name and password

    # Apply manual configuration
    ap.ifconfig((ip, subnet_mask, gateway, dns_server))

    # Verify if AP is active
    if ap.active():
        print("Access point activated")
        print(f"SSID: {ssid}")
        print(f"Password: {password}")
        print(f"http://{ip}")
    else:
        print("Error activating access point")

    mac = ":".join("{:02x}".format(x) for x in ap.config("mac"))


async def start_web_server(host="0.0.0.0", port=80, debug=False):
    scan_wifi()
    await asyncio.sleep(1)
    access_point()

    config = load_config()
    password = config["general"].get("password", None)
    if password is None:
        update_config("general", "password", mac.lower()[-5:])

    display.on_page(PAGE_NETWORK, update_display)

    server.add_route("/", index)
    server.add_route(".*\.(js|css|ico|svg|webp)", static)  # noqa: W605
    server.add_route("/api/user", user, method="POST")
    server.add_route("/api/scan", wifi_scan)
    server.add_route("/api/config", get_config)
    server.add_route("/api/config", post_config, method="POST")
    await server.start()
