from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
# uvicorn server:app --host 0.0.0.0 --reload

import re


def validate_dict(data, schema):
    for key, rule in schema.items():
        if key not in data:
            return False, f"Missing key '{key}'"
        value = data[key]
        expected_type = rule.get("type")
        if expected_type and not isinstance(value, expected_type):
            return False, f"'{key}' is not of the expected type"
        if isinstance(value, str):
            length = len(value)
        elif isinstance(value, list):
            length = len(value)
        else:
            length = value
        if "min" in rule:
            if rule["min"] == 0 and length == 0:
                return True, "Valid data"
            if length < rule["min"]:
                return False, f"'{key}' is less than the allowed minimum"
        if "max" in rule and length > rule["max"]:
            return False, f"'{key}' exceeds the allowed maximum"
        if "regex" in rule:
            pattern = rule["regex"]
            if not re.match(pattern, value):
                return False, f"'{key}' does not match the required pattern"
    return True, "Valid data"


app = FastAPI(debug=True)

config = {
    "ssid": "MyWiFi",
    "password": "password123",
    "dhcp": True,
    "local_ip": "192.168.1.100",
    "mask": "255.255.255.0",
    "dns": "8.8.8.8",
    "gateway": "192.168.1.1",
    "apn": "internet",
    "apn_user": "user123",
    "apn_password": "pass123",
    "model": "rh_temp",
    "modbus_registers": 1,
    "addr_modbus": 1,
    "bluetooth": True,
    "bluetooth_serials": "",
    "time_zone": "America/Bogota",
    "reporting_period": 60,
    "device_name": "MyDevice",
    "api_key": "abcdef123456",
    "records": [],
    "display_num_vars": 6,
}


# Define a model for POST request body
class User(BaseModel):
    user: str
    password: str = None


# @app.get("/api/mac")
# def user_password():
#     return {"mac": "00:00:00:00:00:00"}


@app.post("/api/user")
def user_password(item: User):
    if item.user == "admin" and item.password == "admin":
        return {"status": "OK"}
    raise HTTPException(status_code=400, detail="Invalid credentials")


@app.get("/api/scan")
def scan():
    return [{"ssid": "MyWiFi"}, {"ssid": "AnotherWiFi"}]


@app.get("/api/config")
def get_config():
    return config


@app.post("/api/config")
def create_item(data: dict):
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
        "display_num_vars": {"type": int, "min": 4, "max": 20},
        "records": {"type": list, "min": 0, "max": 120},
    }

    if data["bluetooth"]:
        schema["bluetooth_serials"] = {"type": str, "min": 4, "max": 120}

    if not data["dhcp"]:
        schema["local_ip"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["mask"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["gateway"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["dns"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}

    valid, message = validate_dict(data, schema)
    if not valid:
        raise HTTPException(status_code=400, detail=message)

    config.update(data)
    return {"status": "OK"}
