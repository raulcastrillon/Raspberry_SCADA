import ssl
import asyncio
import ujson
from umqtt.simple import MQTTClient
from libs.app.config import load_config, update_config
from libs.app.display import display, BTN_SEND_DATA
from libs.app.measurement import Measurement
from libs.app.utils import get_utc_time
from libs.models import BaseModel
from tasks.TaskBase import TaskBase
from time import time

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
        return ujson.dumps(self.__dict__)

    def is_active(self):
        return time() <= self.timestamp + self.duration

    def update_duration(self, duration):
        self.duration = duration
        self.timestamp = time()


class TaskMqtt(TaskBase):
    def __init__(self, model: BaseModel | None = None):
        super().__init__("TaskMqtt", "Handle MQTT connection")
        self.model = model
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

    async def _setup_mqtt_(self):
        config = load_config()
        api_key = config.get(GENERAL, {}).get(API_KEY, "")
        mqtt_config = config.get(MQTT, {})
        server = mqtt_config.get(SERVER)  # Change to suit
        client_id = mqtt_config.get(CLIENT_ID, f"esp32-{api_key}")
        mqtt_port = int(mqtt_config.get(PORT, 8883))
        user = mqtt_config.get(USER, "fracttal")
        password = mqtt_config.get(PASSWORD, "fracttal")

        self.reporting_period = int(config.get(GENERAL, {}).get(REPORTING_PERIOD, 3600))

        self.realtime_topic = (
            f"{mqtt_config.get(REAL_TIME_TOPIC, 'realtime')}/{api_key}"
        )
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

        display.on_button(BTN_SEND_DATA, lambda: self._report_data_(is_manual=True))

    def _report_data_(self, is_manual=False):
        utc = get_utc_time()
        measurements = self.model.get_measurements()
        data = {
            "time": (
                f"{utc[0]:04d}-{utc[1]:02d}-{utc[2]:02d}"
                f"T{utc[4]:02d}:{utc[5]:02d}:{utc[6]:02d}Z"
            ),
            "measurements": [
                [m.channel, m.type, m.value if is_manual else m.average()]
                for m in measurements
                if m.type is not Measurement.IoType.INVALID
            ],
        }
        data = ujson.dumps(data)
        print("Sending data:", data)
        self.mqttc.publish(self.report_topic, data)

    def _send_periodic_data_(self):
        if time() >= self.reporting_timeout:
            self.reporting_timeout = time() + self.reporting_period
            self._report_data_()

    def _send_realtime_data_(self):
        # # Remove inactive data
        # self.realtime_data = [data for data in self.realtime_data if data.is_active()]

        # if not self.realtime_data:
        #     return

        # measurements_by_channel = {m.channel: m for m in self.model.get_measurements()}
        # message_list = [
        #     {
        #         "channel": data.channel,
        #         "value": measurements_by_channel[data.channel].value,
        #     }
        #     for data in self.realtime_data
        #     if data.channel in measurements_by_channel
        # ]

        # if message_list:
        #     self.mqttc.publish(self.realtime_topic, ujson.dumps(message_list))

        # Track last time realtime data was sent
        current_time = time()
        if (
            not hasattr(self, "last_realtime_send")
            or current_time - self.last_realtime_send >= 5
        ):
            message_list = [
                {
                    "channel": m.channel,
                    "value": m.value,
                }
                for m in self.model.get_measurements()
            ]

            if message_list:
                print("Sending realtime data:", message_list)
                self.mqttc.publish(self.realtime_topic, ujson.dumps(message_list))

            # Update last send time
            self.last_realtime_send = current_time

    async def _setup_credentials_(self):
        config = load_config().get(MQTT, {})
        uuid = None

        while USER not in config or PASSWORD not in config:
            from libs.app.network import network_manager as network
            import requests

            await asyncio.sleep(2)

            if not network.isconnected():
                continue

            base_url = f"https://{config.get(CREDENTIAL_SERVER, '')}"

            # Get UUID
            if not uuid:
                uuid_response = requests.get(f"{base_url}{config.get(UUID_API, '')}")
                if uuid_response.status_code != 200:
                    print("Failed to get UUID")
                    continue

                uuid = uuid_response.json().get("uuid")

            # Get credentials using UUID
            cred_response = requests.get(
                f"{base_url}{config.get(CREDENTIALS_API, '')}", json={"uuid": uuid}
            )

            if cred_response.status_code == 200:
                creds = cred_response.json()
                if "username" in creds and "password" in creds:
                    update_config(MQTT, USER, creds["username"])
                    update_config(MQTT, PASSWORD, creds["password"])
                    break

            print("Failed to get credentials")

    def cb_on_message(self, tpc, msg):
        try:
            json_msg = ujson.loads(msg)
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
                        for m in self.model.get_measurements():
                            if m.channel not in [d.channel for d in self.realtime_data]:
                                self.realtime_data.append(
                                    RealtimeData(m.channel, duration)
                                )
                            else:
                                for d in self.realtime_data:
                                    if d.channel == m.channel:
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
        api_key = load_config().get(GENERAL, {}).get(API_KEY, "")
        self.mqttc.connect()
        print("mqtt connected")
        self.mqttc.subscribe(self.sub_topic)
        print(f"mqtt subscribed to {self.sub_topic}")

        if api_key:
            self.mqttc.publish(self.status_topic, '{"status":"online"}')

    async def execute(self):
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
