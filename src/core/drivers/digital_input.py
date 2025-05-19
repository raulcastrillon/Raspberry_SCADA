import json
import os
from pcnt import PCNT
from machine import Pin, Timer
from core.libs import params_to_array


class DigitalInput:
    def __init__(self, num_pin, is_counter=False, max_files=5, save_interval_ms=10000):
        self.num_pin = num_pin
        self.is_counter = is_counter
        self.folder = "logs"
        self.base_name = f"counter_{num_pin}_"
        self.max_files = max_files
        self.save_interval_ms = save_interval_ms
        self._ensure_folder()
        self.saved_count = self._load_counter()
        self.last_saved_count = self.saved_count
        self.timer = None
        if is_counter:
            self.pin = PCNT(num_pin)
            self._start_timer()
        else:
            self.pin = Pin(num_pin, Pin.IN)

    def _ensure_folder(self):
        try:
            if self.folder not in os.listdir():
                os.mkdir(self.folder)
        except Exception as e:
            print("Error creando carpeta:", e)

    def _get_file_names(self):
        return [f"{self.folder}/{self.base_name}{i}.json" for i in range(self.max_files)]

    def _load_counter(self):
        max_value = -1
        for filename in self._get_file_names():
            try:
                with open(filename, "r") as f:
                    data = json.load(f)
                    value = data.get("counter", -1)
                    if value > max_value:
                        max_value = value
            except:
                pass
        return max_value if max_value >= 0 else 0

    def _save_counter(self, t=None):
        current = self.read_fn()
        total = self.saved_count + current

        if self.last_saved_count == total:
            return

        index = total % self.max_files
        filename = f"{self.folder}/{self.base_name}{index}.json"
        tempname = filename + ".tmp"
        try:
            with open(tempname, "w") as f:
                json.dump({"counter": total}, f)
            os.rename(tempname, filename)
            self.last_saved_count = total
        except Exception as e:
            print("Error al guardar:", e)

    def _start_timer(self):
        if self.timer is None:
            self.timer = Timer(3)
        self.timer.init(
            period=self.save_interval_ms,
            mode=Timer.PERIODIC,
            callback=self._save_counter,
        )

    def get_total(self):
        return self.saved_count + self.read_fn()

    def stop(self):
        self.timer.deinit()

    def set_work_pin(self, is_counter, invert=0):
        if is_counter:
            if not self.is_counter:
                self.is_counter = True
                self.pin = PCNT(self.num_pin)
                self._start_timer()
            return

        if self.is_counter:
            self.stop()
            self.is_counter = False
            self.pin = Pin(self.num_pin, Pin.IN)

    def read_fn(self):
        return self.pin.value()

    async def read_async(self, config={}):
        parameters = params_to_array(
            config.get("params", ""),
            [0, 0],
        )
        is_counter = bool(parameters[0])
        invert = bool(parameters[1])

        self.set_work_pin(is_counter, invert)

        if self.is_counter:
            # If the pin is configured as a counter, return the count
            return self.get_total()

        return not self.pin.value() if invert and not is_counter else self.pin.value()
