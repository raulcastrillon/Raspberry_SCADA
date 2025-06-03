import binascii
import json

from .arequest import request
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

    async def publish(self, data):
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Basic {self.auth_basic()}",
            }

            response = await request(
                "POST",
                self.feed_url,
                data=json.dumps(data),
                headers=headers,
                timeout=20,
            )

            if response.status != 200:
                print("Error sending data to server")
                print("Status code:", response.status)
                return False

            return True
        except Exception as e:
            print("Error sending data to server:", e)
            return False

    async def polling(self):
        try:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Basic {self.auth_basic()}",
            }

            response = await request(
                "GET",
                self.queue_url,
                headers=headers,
                timeout=10,
            )

            if response.status == 204:
                return True

            if response.status != 200:
                print("Error fetching data from queue")
                return False

            data = await response.read()
            msg = json.loads(data)
            result = self.on_message(msg)

            if result:
                await request(
                    "POST",
                    self.queue_url,
                    data=json.dumps(
                        {
                            "id": msg["id_job_queue"],
                            "success": result["success"],
                            "log": result["log"],
                            "error": result["error"],
                        }
                    ),
                    headers=headers,
                    timeout=10,
                )
                print("Queue response sent successfully")
            return True
        except Exception as e:
            print("Error en polling:", e)
            return False
