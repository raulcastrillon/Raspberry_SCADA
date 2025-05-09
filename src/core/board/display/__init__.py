from .nextion import Nextion
from core.board import ShieldBase


# botones
BTN_FACTORY_HARD = "k"
BTN_OTA = "f"
BTN_SEND_DATA = "o"
BTN_RESET = "r"

PAGE_CONFIG = "conect"  # Error de pantalla
PAGE_EVENT_CONFIG = "connect"
PAGE_NETWORK = "network"
PAGE_MAIN = "main"


class _Display(Nextion):
    callback = {
        "page": [],
        "button": [],
        "load": None,
    }

    def __init__(self):
        baudrate = 9600
        config = ShieldBase.get_display_config(baudrate)
        super().__init__(
            uart=config["uart"],
            baudrate=baudrate,
            reset_pin=config["reset_pin"],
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


display = _Display()
