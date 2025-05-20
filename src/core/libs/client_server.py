import binascii
import requests
from core.board import load_config


class ClientServer:
    def __init__(self, on_message):
        config_txt = load_config()

        rest = config_txt.get("rest", {})
        self.feed_url = rest.get("feed_url")
        self.queue_url = rest.get("queue_url")

        general = config_txt.get("general", {})
        self.user = general.get("user")
        self.api_key = general.get("api_key")
        self.on_message = on_message

    def auth_basic(self):
        credentials = "{}:{}".format(self.user, self.api_key)
        return binascii.b2a_base64(credentials.encode()).strip().decode()

    def publish(self, data):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Basic {self.auth_basic()}",
        }

        try:
            response = requests.post(self.feed_url, json=data, headers=headers)

            if response.status_code != 200:
                print("Error sending data to server")
                print("Status code:", response.status_code)
                print("Response:", response.text)
                return False

            return True
        except Exception as e:
            print("Error sending data to server:", e)
            return False

    def polling(self):
        headers = {
            "Authorization": f"Basic {self.auth_basic()}",
        }

        try:
            response = requests.get(self.queue_url, headers=headers)

            if response.status_code != 200:
                response.close()
                return

            msg = response.json()
            result = self.on_message(msg)
            if result:
                print("Message processed successfully")
                response = requests.post(
                    self.queue_url,
                    json={
                        "id": msg["id_job_queue"],
                        "success": result["success"],
                        "log": result["log"],
                        "error": result["error"],
                    },
                    headers=headers,
                )
        except Exception as e:
            print("Error en la solicitud:", e)
