import ssl
import asyncio
import json
from time import time

from umqtt.robust import MQTTClient

from .task_base import TaskBase
from core.board import display, BTN_SEND_DATA, load_config, update_config, Main

GENERAL = "general"
API_KEY = "api_key"
MQTT = "mqtt"
SERVER = "server"
PORT = "port"
USER = "user"
PASSWORD = "password"
CLIENT_ID = "client_id"
REAL_TIME_TOPIC = "realtime_topic"
REPORTING_PERIOD = "reporting_period"
REPORT_TOPIC = "report_topic"
STATUS_TOPIC = "status_topic"
SUB_TOPIC = "sub_topic"
CREDENTIAL_SERVER = "credential_server"
UUID_API = "uuid_api"
CREDENTIALS_API = "credentials_api"


class RealtimeData:
    def __init__(self, channel: int, duration: int = 30):
        self.channel = channel
        self.duration = duration
        self.timestamp = time()

    def to_json(self):
        return json.dumps(self.__dict__)

    def is_active(self):
        return time() <= self.timestamp + self.duration

    def update_duration(self, duration):
        self.duration = duration
        self.timestamp = time()


class TaskMqtt(TaskBase):
    def __init__(self, shield: Main | None = None):
        super().__init__("TaskMqtt", "Handle MQTT connection")
        self.shield = shield
        self.mqttc = None
        self.pub_allowed = False
        self.pub_timer = 0
        self.report_topic = None
        self.realtime_topic = None
        self.status_topic = None
        self.sub_topic = None
        self.realtime_data = []
        self.reporting_timeout = time() + 60
        self.reporting_period = 3600
        self.last_realtime_send = None

    async def _setup_mqtt_(self):
        config_txt = load_config()
        api_key = config_txt.get(GENERAL, {}).get(API_KEY, "")
        mqtt_config = config_txt.get(MQTT, {})
        server = mqtt_config.get(SERVER)  # Change to suit
        client_id = mqtt_config.get(CLIENT_ID, f"esp32-{api_key}")
        mqtt_port = int(mqtt_config.get(PORT, 8883))
        user = mqtt_config.get(USER, "fracttal")
        password = mqtt_config.get(PASSWORD, "fracttal")

        self.reporting_period = int(config_txt.get(GENERAL, {}).get(REPORTING_PERIOD, 3600))

        self.realtime_topic = f"{mqtt_config.get(REAL_TIME_TOPIC, 'realtime')}/{api_key}"
        self.report_topic = f"{mqtt_config.get(REPORT_TOPIC, 'report')}/{api_key}"
        self.sub_topic = f"{mqtt_config.get(SUB_TOPIC, 'commands')}/{api_key}"
        self.status_topic = f"{mqtt_config.get(STATUS_TOPIC, 'status')}/{api_key}"

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.verify_mode = ssl.CERT_NONE

        self.mqttc = MQTTClient(
            client_id,
            server,
            user=user,
            password=password,
            port=mqtt_port,
            ssl=context,
            keepalive=60,
        )
        self.mqttc.set_callback(lambda t, m: self.cb_on_message(t, m))
        self.mqttc.set_last_will(self.status_topic, '{"status":"offline"}')

        display.on_button(BTN_SEND_DATA, lambda: self._report_data_(average=True))

    def _report_data_(self, average=False):
        data = self.shield.to_json(average=average)
        print("Sending data:", data)
        self.mqttc.publish(self.report_topic, data)

    def _send_periodic_data_(self):
        if time() >= self.reporting_timeout:
            self.reporting_timeout = time() + self.reporting_period
            self._report_data_()

    def _send_realtime_data_(self):
        # Track last time realtime data was sent
        current_time = time()
        if self.last_realtime_send is None or current_time - self.last_realtime_send >= 5:
            data = self.shield.to_json()
            print("Sending realtime data:", data)
            self.mqttc.publish(self.realtime_topic, data)

            # Update last send time
            self.last_realtime_send = current_time

    async def _setup_credentials_(self):
        config_txt = load_config()
        mqtt_config = config_txt.get(MQTT, {})
        uuid = None

        while USER not in mqtt_config or PASSWORD not in mqtt_config:
            from core.board.network import network_manager as network
            import requests

            await asyncio.sleep(2)

            if not network.isconnected():
                continue

            base_url = f"https://{mqtt_config.get(CREDENTIAL_SERVER, '')}"

            # Get UUID
            if not uuid:
                uuid_response = requests.get(f"{base_url}{mqtt_config.get(UUID_API, '')}")
                if uuid_response.status_code != 200:
                    print("Failed to get UUID")
                    continue

                uuid = uuid_response.json().get("uuid")

            # Get credentials using UUID
            cred_response = requests.get(f"{base_url}{mqtt_config.get(CREDENTIALS_API, '')}", json={"uuid": uuid})

            if cred_response.status_code == 200:
                creds = cred_response.json()
                if "username" in creds and "password" in creds:
                    update_config(MQTT, USER, creds["username"])
                    update_config(MQTT, PASSWORD, creds["password"])
                    break

            print("Failed to get credentials")

    def cb_on_message(self, tpc, msg):
        try:
            json_msg = json.loads(msg)
            if "action" in json_msg:
                if json_msg["action"] == "start":
                    duration = json_msg.get("duration", 30)
                    if "channel" in json_msg:
                        for data in self.realtime_data:
                            if data.channel == json_msg["channel"]:
                                data.update_duration(duration)
                                break
                        else:
                            self.realtime_data.append(
                                RealtimeData(
                                    json_msg["channel"],
                                    json_msg.get("duration", 30),
                                )
                            )
                    else:
                        for m in self.shield.get_measurements():
                            if m.get_config("channel") not in [d.channel for d in self.realtime_data]:
                                self.realtime_data.append(RealtimeData(m.get_config("channel"), duration))
                            else:
                                for d in self.realtime_data:
                                    if d.channel == m.get_config("channel"):
                                        d.update_duration(duration)
                                        break

                elif json_msg["action"] == "stop":
                    # TODO: Implement stop action
                    self.realtime_data.clear()
                    print("pub stopped")
                else:
                    print("Invalid action")

        except Exception as e:
            print("Error parsing json", e)

    def connect_mqtt(self):
        config_txt = load_config()
        general = config_txt.get(GENERAL, {})
        api_key = general.get(API_KEY, "")
        self.mqttc.connect()
        print("mqtt connected")
        self.mqttc.subscribe(self.sub_topic)
        print(f"mqtt subscribed to {self.sub_topic}")

        if api_key:
            self.mqttc.publish(self.status_topic, '{"status":"online"}')

    async def run(self):
        await self._setup_credentials_()
        await self._setup_mqtt_()

        self.last_realtime_send = time()

        while True:
            if self.is_suspend_requested():
                self.mqttc.disconnect()
                await self.acknowledge_suspend()
            if self.is_resume_requested():
                self.acknowledge_resume()

            if not self.is_connected():
                try:
                    self.connect_mqtt()
                except Exception as e:
                    print("mqtt connection error", e)
            else:
                try:
                    self.mqttc.check_msg()  # No bloqueante, verifica mensajes nuevos
                except Exception as e:
                    print("mqtt check_msg error", e)

                self._send_realtime_data_()
                self._send_periodic_data_()

            await asyncio.sleep(2)

    def is_connected(self):
        try:
            self.mqttc.ping()  # Send a ping to verify the connection
            return True
        except Exception:
            return False
