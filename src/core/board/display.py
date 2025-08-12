from .pin_out import FracttalSensePins as HardwarePins
from core.drivers import Nextion

# botones
BTN_FACTORY_HARD = "k"
BTN_OTA = "f"
BTN_SEND_DATA = "o"
BTN_RESET = "r"

PAGE_CONFIG = "conect"  # Error de pantalla
PAGE_EVENT_CONFIG = "connect"
PAGE_NETWORK = "network"
PAGE_MAIN = "main"


class Display(Nextion):
    _instance = None
    callback = {
        "page": [],
        "button": [],
        "load": None,
    }

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        baudrate = 9600
        super().__init__(
            uart=HardwarePins.display_uart,
            baudrate=baudrate,
            reset_pin=HardwarePins.DISPLAY_RESET_PIN,
            display_timer=HardwarePins.DISPLAY_TIMER,
        )

    def wifi_status(self, rssi):
        if rssi >= -50:
            self.pic("wifi", 24)  # full señal
        elif rssi < -50 and rssi >= -60:
            self.pic("wifi", 23)  # 3 señal
        elif rssi < -60 and rssi >= -70:
            self.pic("wifi", 22)  # 2 señal
        elif rssi < -70 and rssi >= -100:
            self.pic("wifi", 21)  # 1 señal
        else:
            self.pic("wifi", 20)  # sin señal

    def page_network(
        self,
        mac,
        ip,
        ssid,
        version,
        rssi,
    ):
        self.label("mac_txt", mac)
        self.label("ip_txt", ip)
        self.label("ssid_txt", ssid)
        self.label("version_txt", version)
        self.label("v_display", self.get_version())
        self.wifi_status(rssi)
