from libs.app.config import load_config
from libs.driver.nextion import Nextion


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
        display_config = load_config().get("display", {})
        uart_num = int(display_config.get("uart_num", 1))
        tx_pin = int(display_config.get("tx_pin", 14))
        rx_pin = int(display_config.get("rx_pin", 27))
        reset_pin = int(display_config.get("reset_pin", 2))

        super().__init__(
            uart_num,
            tx_pin=tx_pin,
            rx_pin=rx_pin,
            baudrate=9600,
            reset_pin=reset_pin,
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
