import binascii
import requests
from core.board import load_config


def auth_basic(user, password):
    credentials = "{}:{}".format(user, password)
    return binascii.b2a_base64(credentials.encode()).strip().decode()


def publish(data):
    config_txt = load_config()

    rest = config_txt.get("rest", {})
    feed_url = rest.get("feed_url")

    general = config_txt.get("general", {})
    user = general.get("user")
    api_key = general.get("api_key")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Basic {auth_basic(user, api_key)}",
    }

    try:

        response = requests.post(feed_url, json=data, headers=headers)

        if response.status_code != 200:
            print("Error sending data to server")
            print("Status code:", response.status_code)
            print("Response:", response.text)
            return False

        return True
    except Exception as e:
        print("Error sending data to server:", e)
        return False
