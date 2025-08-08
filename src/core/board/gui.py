import io
from ._ui import UIComponent, UIEvent, UIState, UIFactory, UIType
from .display import (
    display,
    BTN_FACTORY_HARD,
    BTN_OTA,
    BTN_RESET,
    BTN_SEND_DATA,
    PAGE_CONFIG,
    PAGE_EVENT_CONFIG,
    PAGE_MAIN,
    PAGE_NETWORK,
)


class GUI(UIComponent):
    def __init__(self):
        super().__init__(UIType.DISPLAY)
        self.setup()

    def setup(self):
        display.on_page(PAGE_MAIN, self._on_page_main)
        display.on_page(PAGE_NETWORK, self._on_page_network)

        display.on_page(
            PAGE_EVENT_CONFIG, lambda: self.trigger_event(UIEvent.START_CONFIG)
        )
        display.on_button(
            BTN_FACTORY_HARD, lambda: self.trigger_event(UIEvent.FACTORY_RESET)
        )
        display.on_button(BTN_OTA, lambda: self.trigger_event(UIEvent.START_OTA))
        display.on_button(BTN_RESET, lambda: self.trigger_event(UIEvent.REBOOT))
        display.on_button(BTN_SEND_DATA, lambda: self.trigger_event(UIEvent.SEND_DATA))

    def wifi_status(self, rssi):
        display.wifi_status(rssi)

    def page_network(self, mac, ip, ssid, version, rssi):
        display.page_network(mac, ip, ssid, version, rssi)

    def set_label(self, key, value):
        display.label(key, value)

    def hw_reset(self):
        display.reset()

    def set_state(self, state):
        self.state = state
        if state == UIState.MAIN:
            display.goto_page(PAGE_MAIN)
        elif state == UIState.CONFIG:
            display.goto_page(PAGE_CONFIG)
        elif state == UIState.NETWORK:
            display.goto_page(PAGE_NETWORK)

    def get_version(self):
        # Return the version of the GUI
        return "0.0.0"

    def on_load(self, callback):
        return display.on_load(callback)

    def send_firmware(self, file: io.BufferedReader, file_size):
        return display.send_firmware(file, file_size)

    def _on_page_main(self):
        self.state = UIState.MAIN
        self.trigger_event(UIEvent.CHANGE_STATE)

    def _on_page_network(self):
        self.state = UIState.NETWORK
        self.trigger_event(UIEvent.CHANGE_STATE)


UIFactory.register_ui(UIType.DISPLAY, GUI)
