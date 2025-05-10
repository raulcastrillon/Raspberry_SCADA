from fastapi import FastAPI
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
        if "min" in rule and length < rule["min"]:
            return False, f"'{key}' is less than the allowed minimum"
        if "max" in rule and length > rule["max"]:
            return False, f"'{key}' exceeds the allowed maximum"
        if "regex" in rule:
            pattern = rule["regex"]
            if not re.match(pattern, value):
                return False, f"'{key}' does not match the required pattern"
    return True, "Valid data"


app = FastAPI(debug=True)


# Define a model for POST request body
class User(BaseModel):
    user: str
    password: str = None


@app.post("/api/user")
def user_password(item: User):
    if item.user == "admin" and item.password == "admin":
        return {"status": "OK"}
    return {"error": "Invalid credentials"}


@app.get("/api/config")
def get_config():
    example_config = {
        "model": "Device123",
        "addr_modbus": 10,
        "bluetooth": True,
        "ssid": "MyWiFi",
        "password": "password123",
        "time_zone": "UTC+0",
        "reporting_period": 60,
        "device_name": "MyDevice",
        "api_key": "abcdef123456",
        "dhcp": True,
        "local_ip": "192.168.1.100",
        "mask": "255.255.255.0",
        "dns": "8.8.8.8",
        "gateway": "192.168.1.1",
        "apn": "internet",
        "apn_user": "user123",
        "apn_password": "pass123",
        "records": [1, 2, 3, 4, 5, 6],
    }
    return example_config


@app.post("/api/config")
def create_item(data: dict):
    schema = {
        "model": {"type": str, "min": 0, "max": 10},
        "addr_modbus": {"type": int, "min": 0, "max": 120},
        "bluetooth": {"type": bool},
        "ssid": {"type": str, "min": 0, "max": 20},
        "password": {"type": str, "min": 0, "max": 20},
        "time_zone": {"type": str, "min": 0, "max": 20},
        "reporting_period": {"type": int, "min": 1, "max": 120},
        "device_name": {"type": str, "min": 4, "max": 50},
        "api_key": {"type": str, "min": 6, "max": 50},
        "dhcp": {"type": bool},
        "local_ip": {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"},
        "mask": {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"},
        "dns": {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"},
        "gateway": {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"},
        "apn": {"type": str, "min": 10, "max": 50, "regex": r"^[a-zA-Z0-9._-]+$"},
        "apn_user": {"type": str, "min": 0, "max": 50},
        "apn_password": {"type": str, "min": 0, "max": 50},
        "records": {"type": list, "min": 6, "max": 120},
    }
    return validate_dict(data, schema)
