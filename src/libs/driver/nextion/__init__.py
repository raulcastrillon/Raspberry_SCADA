# Instantiate the micropyGPS object
import machine
import time
from libs.driver.command import Command


class Nextion(Command):
    current_page = None

    version = "0.1.0"

    commands = {
        "start": {"string": "bkcmd=3" + "\xff\xff\xff", "timeout": 3, "end": "\x01"},
    }

    callback_page = []
    callback_button = []
    callback_load = None

    # Event types
    EVENT_PAGE = "page"
    EVENT_VERSION = "version"

    def __init__(
        self,
        uart_num,
        tx_pin,
        rx_pin,
        baudrate,
        reset_pin,
    ):
        self.reset_pin = machine.Pin(reset_pin, machine.Pin.OUT)
        self.reset_pin.value(1)
        super().__init__(
            uart_num,
            tx_pin=tx_pin,
            rx_pin=rx_pin,
            baudrate=baudrate,
        )

    def reset(self):
        self.reset_pin.value(0)
        time.sleep(0.5)
        self.reset_pin.value(1)

    def _text_to_ascii(self, text):
        return bytes([ord(char) for char in text])

    def write(self, data):
        self._write_raw(self._text_to_ascii(data))
        self._write_raw(b"\xff\xff\xff")

    def label(self, label, value):
        self.write(f'{label}.txt="{value}"')

    def pic(self, pic, value):
        self.write(f"{pic}.pic={value}")

    def goto_page(self, page):
        self.write(f"page {page}")

    def decode_safe(self, data):
        result = ""
        for byte in data:
            try:
                result += bytes([byte]).decode("utf-8")
            except UnicodeError:
                pass  # Ignorar bytes no válidos
        return result

    def filter_ascii(self, text):
        data = ""
        for c in text:
            if ord(c) > 32 and ord(c) < 127:
                data += c
        return data

    def read_event(self):
        data = self._read_raw()
        split_data = data.split(b"\xff\xff\xff")
        for cleaned_data in split_data:
            try:
                cleaned_data = cleaned_data.decode("utf-8")
            except UnicodeError:
                cleaned_data = self.decode_safe(cleaned_data)

            cleaned_data = self.filter_ascii(cleaned_data)

            if cleaned_data and len(cleaned_data) > 0:
                self.process_event(cleaned_data)

    def process_event(self, data):
        print(f"Event display: {data}")

        if self.EVENT_PAGE in data:
            self._handle_page_event(data.replace(f"{self.EVENT_PAGE}-", ""))
        elif self.EVENT_VERSION in data:
            self.version = data.replace("version-", "")
            self._on_load()
        else:
            self._handle_touch_event(data)

    def get_version(self):
        return self.version

    def on_load(self, callback):
        self.callback_load = callback

    def on_page(self, page, callback):
        self.callback_page.append({page: callback})

    def on_button(self, boton, callback):
        self.callback_button.append({boton: callback})

    def _on_load(self):
        if self.callback_load:
            self.callback_load()
            self.callback_load = None

    def _handle_page_event(self, new_page):
        self.current_page = new_page
        for page in self.callback_page:
            if new_page in page:
                page[new_page]()

    def _handle_touch_event(self, data):
        for button in self.callback_button:
            if data in button:
                button[data]()
