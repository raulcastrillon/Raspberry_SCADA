from ._ui import UIComponent, UIType, UIFactory
from .pin_out import MobileUIPins
from machine import Pin


class MobileUI(UIComponent):
    """Mobile-optimized UI implementation"""

    def __init__(self):
        super().__init__(UIType.MOBILE)
        self.version = "0.0.0"
        # self.led_b = Pin(MobileUIPins.LED_B_PIN, Pin.OUT)
        self.led_g = Pin(MobileUIPins.LED_G_PIN, Pin.OUT)
        self.led_r = Pin(MobileUIPins.LED_R_PIN, Pin.OUT)

    def hw_reset(self):
        pass

    def wifi_status(self, rssi):
        pass

    def set_state(self, state):
        self.state = state
        print(f"[MobileUI] State: {state}")

    def get_version(self):
        return f"{self.version} Mobile"

    def on_load(self, callback):
        # this UI is always loaded
        if callback:
            callback()


# Register all UI implementations with the factory
UIFactory.register_ui(UIType.MOBILE, MobileUI)
