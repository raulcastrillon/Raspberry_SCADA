class UIState:
    MAIN = 1
    CONFIG = 2
    UPDATE = 3
    NETWORK = 4


class UIEvent:
    SEND_DATA = 1
    START_OTA = 2
    START_CONFIG = 3
    REBOOT = 4
    FACTORY_RESET = 5
    CHANGE_STATE = 6


# Base class for all UI components
class UIComponent:

    def __init__(self):
        self.state = UIState.MAIN
        self.event_callbacks = {
            UIEvent.SEND_DATA: [],
            UIEvent.START_OTA: [],
            UIEvent.START_CONFIG: [],
            UIEvent.REBOOT: [],
            UIEvent.FACTORY_RESET: [],
            UIEvent.CHANGE_STATE: [],
        }

    def hw_reset(self):
        raise NotImplementedError("hw_reset method must be implemented by subclasses")

    def wifi_status(self, rssi):
        raise NotImplementedError(
            "wifi_status method must be implemented by subclasses"
        )

    def set_state(self, state):
        raise NotImplementedError("set_state method must be implemented by subclasses")

    def get_version(self):
        raise NotImplementedError(
            "get_version method must be implemented by subclasses"
        )

    def on_event(self, event, callback):
        if event in self.event_callbacks:
            self.event_callbacks[event].append(callback)

    def on_load(self, callback):
        raise NotImplementedError("on_load method must be implemented by subclasses")

    def trigger_event(self, event):
        if event not in self.event_callbacks:
            return

        for callback in self.event_callbacks[event]:
            callback()
