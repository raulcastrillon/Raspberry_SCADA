import asyncio
import json
import random
import network

from core.libs import HttpServer, validate_dict
from core.board import (
    display,
    PAGE_NETWORK,
    update_config,
    get_root_path,
    load_config,
    load_records,
    save_records,
    delete_all_records,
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
    else:
        return {"detail": "Invalid credentials"}, 400, None


@server.get("/api/mac")
async def get_mac(_):
    return {"mac": mac}


@server.get("/api/scan")
async def wifi_scan(_):
    return networks


@server.get("/api/config")
async def get_config(request):
    config_txt = load_config()

    session = request["cookies"].get("session", None)

    if session is None or session != config_txt["general"].get("session"):
        await server.send_response({"detail": "Invalid credentials"}, 401)
        return

    records = load_records()

    position_records = []
    for index, key in enumerate(records):
        record = records[key]["record"]
        position = record.get("position", record.get("default_position", index))
        record["position"] = position
        position_records.append(record)

    position_records = sorted(
        position_records,
        key=lambda x: int(x["position"]),
    )

    data = {
        "display_num_vars": int(config_txt["general"].get("display_num_vars", 6)),
        "ssid": config_txt["wifi"].get("ssid", ""),
        "password": config_txt["wifi"].get("password", ""),
        "dns": config_txt["general"].get("dns", ""),
        "gateway": config_txt["general"].get("gateway", ""),
        "apn": config_txt["lte_ppp"].get("apn", ""),
        "apn_user": config_txt["lte_ppp"].get("user", ""),
        "apn_password": config_txt["lte_ppp"].get("password", ""),
        "model": config_txt["general"].get("model", "rh_temp"),
        "modbus_slave": bool(config_txt["general"].get("modbus_slave", False)),
        "modbus_baudrate": int(config_txt["general"].get("modbus_baudrate", 9600)),
        "modbus_id": int(config_txt["general"].get("modbus_id", 1)),
        "bluetooth": bool(config_txt["general"].get("bluetooth", False)),
        "bluetooth_serials": config_txt["general"].get("bluetooth_serials", ""),
        "time_zone": config_txt["general"].get("time_zone", "UTC"),
        "reporting_period": int(config_txt["general"].get("reporting_period", 3600)),
        "device_name": config_txt["general"].get("device_name", ""),
        "api_key": config_txt["general"].get("api_key", ""),
        "dhcp": bool(config_txt["general"].get("dhcp", True)),
        "mac": mac,
        "local_ip": config_txt["general"].get("local_ip", ""),
        "mask": config_txt["general"].get("mask", ""),
        "records": position_records,
    }
    return data


@server.post("/api/config")
async def post_config(request):
    config_txt = load_config()
    session = request["cookies"].get("session", None)
    if session is None or session != config_txt["general"].get("session"):
        return {"detail": "Invalid credentials"}, 400

    data = json.loads(request["body"])

    schema = {
        "display_num_vars": {"type": int, "min": 1, "max": 20},
        "ssid": {"type": str, "min": 0, "max": 20},
        "password": {"type": str, "min": 0, "max": 50},
        "dhcp": {"type": bool},
        "apn": {"type": str, "min": 0, "max": 50, "regex": r"^[a-zA-Z0-9._-]+$"},
        "apn_user": {"type": str, "min": 0, "max": 50},
        "apn_password": {"type": str, "min": 0, "max": 50},
        "model": {"type": str, "min": 4, "max": 30},
        "time_zone": {"type": str, "min": 0, "max": 50},
        "reporting_period": {"type": int, "min": 1, "max": 172800},
        "device_name": {"type": str, "min": 0, "max": 50},
        "api_key": {"type": str, "min": 0, "max": 50},
        "bluetooth": {"type": bool},
        "modbus_slave": {"type": bool},
        "modbus_baudrate": {"type": int, "min": 0, "max": 115200},
        "records": {"type": list, "min": 1, "max": 120},
    }

    if data["bluetooth"]:
        schema["bluetooth_serials"] = {"type": str, "min": 4, "max": 120}

    if data["modbus_slave"]:
        schema["modbus_id"] = {"type": str, "min": 1, "max": 120}

    if not data["dhcp"]:
        schema["local_ip"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["mask"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["gateway"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["dns"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}

    data["reporting_period"] = int(data["reporting_period"])

    # Validar datos
    is_valid, info = validate_dict(data, schema)

    if not is_valid:
        return {"detail": info}, 400

    # keys y valores seguros

    config_txt["wifi"]["ssid"] = data["ssid"]
    config_txt["wifi"]["password"] = data["password"]

    # lte_ppp
    config_txt["lte_ppp"]["apn"] = data["apn"]
    config_txt["lte_ppp"]["user"] = data["apn_user"]
    config_txt["lte_ppp"]["password"] = data["apn_password"]

    # dhcp
    config_txt["general"]["dhcp"] = data["dhcp"]
    config_txt["general"]["local_ip"] = data["local_ip"]
    config_txt["general"]["mask"] = data["mask"]
    config_txt["general"]["gateway"] = data["gateway"]
    config_txt["general"]["dns"] = data["dns"]

    config_txt["general"]["display_num_vars"] = data["display_num_vars"]
    config_txt["general"]["time_zone"] = data["time_zone"]
    config_txt["general"]["device_name"] = data["device_name"]
    config_txt["general"]["api_key"] = data["api_key"]
    config_txt["general"]["reporting_period"] = data["reporting_period"]
    config_txt["general"]["modbus_slave"] = data["modbus_slave"]
    config_txt["general"]["modbus_id"] = data["modbus_id"]
    config_txt["general"]["modbus_baudrate"] = data["modbus_baudrate"]
    config_txt["general"]["bluetooth"] = data["bluetooth"]
    config_txt["general"]["bluetooth_serials"] = data["bluetooth_serials"]

    if config_txt["general"]["model"] == data["model"]:
        if "records" in data:
            records = {}
            for record in data["records"]:
                records[f"record_{record['slot']}_{record['channel']}.txt"] = {"record": record}
            save_records(records)
    else:
        config_txt["general"]["model"] = data["model"]
        delete_all_records()

    update_config(config_txt)
    return {"success": True}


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
