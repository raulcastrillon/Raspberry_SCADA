import asyncio
import json
import network
import random

from core.board.utils import validate_dict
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


# Function to generate a random 15-digit cookie
def random_cookie():
    resultado = 0
    for _ in range(15):
        digito = random.getrandbits(4) % 10  # número entre 0 y 9
        resultado = resultado * 10 + digito
    if resultado < 10**14:  # asegurar que tiene 15 dígitos
        resultado += 10**14
    return resultado


async def index(_):
    return await server.send_file(f"{get_root_path()}www/index.html", gzip=True)


async def static(req):
    if ".." in req["path"]:
        # directory traversal is not allowed
        return await server._route_not_found(req)
    try:
        return await server.send_file(f"{get_root_path()}www" + req["path"], gzip=True, cache_control=True)
    except OSError:
        return await server._route_not_found(req)


async def user(request):
    config = load_config()
    data = json.loads(request["body"])
    if data["user"] == config["general"].get("user") and data["password"] == config["general"].get("password"):
        random_value = random_cookie()
        update_config("general", "session", random_value)
        cookie = server.create_cookie("session", random_value)
        await server.send_response({"status": "OK"}, extend_headers=cookie)
    else:
        await server.send_response({"detail": "Invalid credentials"}, 401)


async def wifi_scan(_):
    await server.send_response(networks, 200)


async def get_config(request):
    config = load_config()
    session = request["cookies"].get("session", None)
    if session is None or session != config["general"].get("session"):
        await server.send_response({"detail": "Invalid credentials"}, 401)
        return

    records = []
    for key in sorted(config):
        if key.startswith("record_"):
            records.append(config[key])

    records = sorted(records, key=lambda x: x["channel"])

    res = {
        "ssid": config["wifi"].get("ssid", ""),
        "password": config["wifi"].get("password", ""),
        "dns": config["general"].get("dns", ""),
        "gateway": config["general"].get("gateway", ""),
        "apn": config["lte_ppp"].get("apn", ""),
        "apn_user": config["lte_ppp"].get("user", ""),
        "apn_password": config["lte_ppp"].get("password", ""),
        "model": config["general"].get("model", "rh_temp"),
        "modbus_registers": config["general"].get("modbus_registers", 1),
        "addr_modbus": config["general"].get("addr_modbus", 1),
        "bluetooth": config["general"].get("bluetooth", False),
        "bluetooth_serials": config["general"].get("bluetooth_serials", ""),
        "time_zone": config["general"].get("time_zone"),
        "reporting_period": config["general"].get("reporting_period", 3600),
        "device_name": config["general"].get("device_name", ""),
        "api_key": config["general"].get("api_key", ""),
        "dhcp": config["general"].get("dhcp", True),
        "mac": config["general"].get("mac", ""),
        "local_ip": config["general"].get("local_ip", ""),
        "mask": config["general"].get("mask", ""),
        "records": records,
    }
    await server.send_response(res)


async def post_config(request):
    config = load_config()
    session = request["cookies"].get("session", None)
    if session is None or session != config["general"].get("session"):
        await server.send_response({"detail": "Invalid credentials"}, 401)
        return

    data = json.loads(request["body"])
    schema = {
        "ssid": {"type": str, "min": 4, "max": 20},
        "password": {"type": str, "min": 0, "max": 50},
        "dhcp": {"type": bool},
        "apn": {"type": str, "min": 4, "max": 50, "regex": r"^[a-zA-Z0-9._-]+$"},
        "apn_user": {"type": str, "min": 0, "max": 50},
        "apn_password": {"type": str, "min": 0, "max": 50},
        "model": {"type": str, "min": 4, "max": 30},
        "addr_modbus": {"type": int, "min": 0, "max": 120},
        "time_zone": {"type": str, "min": 4, "max": 50},
        "reporting_period": {"type": int, "min": 1, "max": 120},
        "device_name": {"type": str, "min": 4, "max": 50},
        "api_key": {"type": str, "min": 10, "max": 50},
        "bluetooth": {"type": bool},
        "records": {"type": list, "min": 1, "max": 120},
    }

    if data["bluetooth"]:
        schema["bluetooth_serials"] = {"type": str, "min": 4, "max": 120}

    if not data["dhcp"]:
        schema["local_ip"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["mask"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["gateway"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["dns"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}

    # Validar datos
    is_valid, info = validate_dict(data, schema)

    if not is_valid:
        await server.send_response({"detail": "Invalid data", "info": info}, 400)
        return

    # keys y valores seguros
    config["wifi"]["ssid"] = data["ssid"]
    config["wifi"]["password"] = data["password"]

    # lte_ppp
    config["lte_ppp"]["apn"] = data["apn"]
    config["lte_ppp"]["user"] = data["apn_user"]
    config["lte_ppp"]["password"] = data["apn_password"]

    # dhcp
    config["general"]["dhcp"] = data["dhcp"]
    config["general"]["local_ip"] = data["local_ip"]
    config["general"]["mask"] = data["mask"]
    config["general"]["gateway"] = data["gateway"]
    config["general"]["dns"] = data["dns"]

    config["general"]["time_zone"] = data["time_zone"]
    config["general"]["device_name"] = data["device_name"]
    config["general"]["api_key"] = data["api_key"]
    config["general"]["reporting_period"] = data["reporting_period"]
    config["general"]["addr_modbus"] = data["addr_modbus"]
    config["general"]["modbus_registers"] = data["modbus_registers"]
    config["general"]["bluetooth"] = data["bluetooth"]
    config["general"]["bluetooth_serials"] = data["bluetooth_serials"]

    if config["general"]["model"] == data["model"]:
        if "records" in data:
            for index, record in enumerate(data["records"]):
                config[f"record_{index}"] = record
    else:
        config["general"]["model"] = data["model"]
        for key in sorted(config):
            if key.startswith("record_"):
                del config[key]

    update_config(config)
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
