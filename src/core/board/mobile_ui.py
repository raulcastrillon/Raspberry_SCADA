from ._ui import UIComponent, UIType, UIFactory, UIEvent
from .pin_out import MobilePins
from .config import load_config
from machine import Pin
import time


class MobileUI(UIComponent):
    """Mobile-optimized UI implementation"""

    def __init__(self):
        super().__init__(UIType.MOBILE)
        self.version = "0.0.0"
        # self.led_b = Pin(MobilePins.LED_B_PIN, Pin.OUT)
        self.led_g = Pin(MobilePins.LED_G_PIN, Pin.OUT)
        self.led_r = Pin(MobilePins.LED_R_PIN, Pin.OUT)
        self.led_g.off()
        self.led_r.off()
        self.button = Pin(
            MobilePins.BUTTON_PIN, Pin.IN
        )  # No pull-up, using external pull-down
        self.timer = MobilePins.UI_TIMER

        # LED management system
        self.led_configs = (
            {}
        )  # LED configurations {led_name: {'pin': pin, 'period': ms, 'counter': 0, 'state': bool}}
        self.timer_running = False
        self.timer_tick_ms = 100  # Base timer resolution

        # Button management
        self.button_pressed = False
        self.button_press_start = 0
        self.button_last_state = 0  # Pull-down, so default is 0 (not pressed)

        # WiFi status for LED restoration
        self.last_rssi = None

        # Start timer immediately to handle button and LEDs
        self._start_timer()

    def hw_reset(self):
        pass

    def wifi_status(self, rssi):
        self.last_rssi = rssi  # Store RSSI for LED restoration
        if rssi < -100:
            self._stop_led_blink("led_g")
            self.led_g.off()
        else:
            # Set blink period based on signal strength
            if rssi > -50:
                period = 400  # Fast blink for strong signal
            elif rssi > -70:
                period = 1000  # Medium blink for good signal
            else:
                period = 2000  # Slow blink for weak signal

            self._start_led_blink("led_g", self.led_g, period)

    def set_state(self, state):
        self.state = state
        print(f"[MobileUI] State: {state}")

    def get_version(self):
        return f"{self.version} Mobile"

    def on_load(self, callback):
        # this UI is always loaded
        if callback:
            callback()

    def _start_timer(self):
        if not self.timer_running:
            self.timer.init(
                period=self.timer_tick_ms,
                mode=self.timer.PERIODIC,
                callback=self._timer_callback,
            )
            self.timer_running = True

    def _timer_callback(self, _):
        # Handle LED blinking
        for led_name, config in self.led_configs.items():
            config["counter"] += self.timer_tick_ms
            if config["counter"] >= config["period"]:
                config["counter"] = 0
                config["state"] = not config["state"]
                if config["state"]:
                    config["pin"].on()
                else:
                    config["pin"].off()

        # Handle button press detection
        self._handle_button_press()

        # Handle LED control during button press
        if self.button_pressed:
            self._handle_button_led_control()

    def _handle_button_press(self):
        current_button_state = self.button.value()

        # Button pressed (transition from 0 to 1 due to pull-down)
        if self.button_last_state == 0 and current_button_state == 1:
            self.button_pressed = True
            self.button_press_start = time.ticks_ms()
            print("[MobileUI] Button pressed")

            # Stop green LED blinking when button is pressed
            self._stop_led_blink("led_g")
            self.led_g.off()
            self.led_r.off()

        # Button released (transition from 1 to 0)
        elif self.button_last_state == 1 and current_button_state == 0:
            if self.button_pressed:
                press_duration = time.ticks_diff(
                    time.ticks_ms(), self.button_press_start
                )
                print(f"[MobileUI] Button released after {press_duration}ms")

                if self._is_in_config():
                    self.trigger_event(UIEvent.REBOOT)
                if press_duration >= 10000:
                    self._factory_reset()
                elif press_duration >= 5000:
                    self._start_ota()
                elif press_duration > 2000:
                    self._config()
                else:
                    self._send_data()

                self.button_pressed = False

                # Restart green LED blinking when button is released
                self._restart_green_led_blinking()

        self.button_last_state = current_button_state

    def _is_in_config(self):
        config = load_config().get("general", {"mode": "connect"})
        config_mode = config.get("mode", "connect")
        return config_mode == "connect"

    def _handle_button_led_control(self):
        """Control LEDs based on button press duration"""
        if not self.button_pressed:
            return

        elapsed_time = time.ticks_diff(time.ticks_ms(), self.button_press_start)

        if elapsed_time >= 10000:
            self.led_g.off()
            self.led_r.on()
        elif elapsed_time >= 5000:
            self.led_g.on()
            self.led_r.off()
        elif elapsed_time >= 2000:
            self.led_g.on()
            self.led_r.on()
        else:
            self.led_g.on()
            self.led_r.off()

    def _restart_green_led_blinking(self):
        """Restart green LED blinking based on last known WiFi status"""
        # Turn off both LEDs first
        self.led_g.off()
        self.led_r.off()

        # Restart green LED blinking if we have WiFi status
        if self.last_rssi is not None:
            self.wifi_status(self.last_rssi)

    def _start_led_blink(self, led_name, pin, period):
        if (
            led_name in self.led_configs
            and self.led_configs[led_name]["period"] == period
        ):
            return

        self.led_configs[led_name] = {
            "pin": pin,
            "period": period,
            "counter": 0,
            "state": False,
        }

    def _stop_led_blink(self, led_name):
        if led_name in self.led_configs:
            del self.led_configs[led_name]

    def _send_data(self):
        self.trigger_event(UIEvent.SEND_DATA)

    def _config(self):
        self.trigger_event(UIEvent.START_CONFIG)

    def _factory_reset(self):
        self.trigger_event(UIEvent.FACTORY_RESET)

    def _start_ota(self):
        self.trigger_event(UIEvent.START_OTA)


# Register UI implementation with the factory
UIFactory.register_ui(UIType.MOBILE, MobileUI)
