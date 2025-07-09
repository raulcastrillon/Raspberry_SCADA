import time
import io

from machine import Pin, Timer
from core.libs import Command


class Nextion(Command):
    baudrate = 9600
    current_page = None
    version = None
    callback_page = []
    callback_button = []
    callback_load = None
    upgrading = False

    # Event types
    EVENT_PAGE = "page"
    EVENT_VERSION = "version"

    def __init__(
        self,
        uart,
        baudrate,
        reset_pin,
        display_timer,
    ):
        super().__init__(uart)
        self.baudrate = baudrate
        self.reset_pin = Pin(reset_pin, Pin.OUT)
        self.reset()
        self.baudrate_detect()
        self.display_timer = display_timer
        self.start_timer()

    def reset(self):
        self.reset_pin.value(0)
        time.sleep(0.5)
        self.reset_pin.value(1)
        time.sleep(1)

    def baudrate_detect(self):
        print("Detecting baudrate for Nextion display...")
        baudrates = [
            self.baudrate,
            2400,
            4800,
            9600,
            19200,
            38400,
            57600,
            115200,
            230400,
            250000,
            256000,
            512000,
            921600,
        ]
        for br in baudrates:
            self.uart.init(baudrate=br)
            self.uart.write(b"connect\xff\xff\xff")
            print(f"Trying {br}")
            time.sleep_ms(int(1000000 / br) + 30)

            if self.uart.any():
                data = self.uart.read()
                self.handler_data(data)
                if "comok" in data:
                    self.baudrate = br
                    print(f"✅ Display connected at {br} baud")
                    break

        return self.baudrate

    def start_timer(self):
        self.display_timer.init(
            period=500,
            mode=Timer.PERIODIC,
            callback=self.read_event,
        )
        print("✅ Timer iniciado Display")

    def stop_timer(self):
        self.display_timer.deinit()
        print("🛑 Timer detenido Display")

    def _text_to_ascii(self, text):
        return bytes([ord(char) for char in text])

    def write(self, data):
        if self.upgrading:
            return
        if not isinstance(data, bytes):
            self._write_raw(self._text_to_ascii(data))
        else:
            self._write_raw(data)
        self._write_raw(b"\xff\xff\xff")

    def read_event(self, _):
        if self.upgrading:
            return

        data = self._read_raw()
        self.handler_data(data)

    def send_firmware(self, file: io.BufferedReader, file_size):
        try:
            self.reset()
            time.sleep(1)
            self.upgrading = True
            self.stop_timer()
            self._flush()
            self._write_raw(b"DRAKJHSUYDGBNCJHGJKSHBDN\xff\xff\xff")
            self._flush()
            self._write_raw(b"")
            self._write_raw(b"baud=115200\xff\xff\xff")
            time.sleep(1)
            baudrate = self.baudrate_detect()

            self._flush()
            self._write_raw(b"")
            self._write_raw(f"whmi-wri {file_size},{baudrate},0")
            self._write_raw(b"\xff\xff\xff")
            res = self._read_raw(timeout_sec=1, expected=b"\x05")

            if res != b"\x05":
                raise Exception(f"Error start upload display: {res}")

            time.sleep(0.5)

            while True:
                chunk = file.read(4096)
                if not chunk:
                    break
                self._write_raw(chunk)
                res = self._read_raw(timeout_sec=1, expected=b"\x05")
                if res != b"\x05":
                    raise Exception(f"Error in chunk from display: {res}")

            time.sleep(0.5)
            self.upgrading = False
            self.start_timer()
            self.reset()
            return True

        except Exception as e:
            print(f"Error during firmware update: {e}")
            self.upgrading = False
            self.start_timer()
            self.reset()
            return False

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

    def process_event(self, data):
        if self.EVENT_PAGE in data:
            self._handle_page_event(data.replace(f"{self.EVENT_PAGE}-", ""))
        elif self.EVENT_VERSION in data:
            self.version = data.replace("version-", "")
            self._on_load()
        else:
            self._handle_touch_event(data)

    def handler_data(self, data):
        split_data = data.split(b"\xff\xff\xff")
        for cleaned_data in split_data:
            try:
                cleaned_data = cleaned_data.decode("utf-8")
            except UnicodeError:
                cleaned_data = self.decode_safe(cleaned_data)

            cleaned_data = self.filter_ascii(cleaned_data)

            if cleaned_data and len(cleaned_data) > 0:
                self.process_event(cleaned_data)

    def get_version(self):
        return self.version

    def on_load(self, callback):
        self.callback_load = callback
        if self.version:
            self._on_load()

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
