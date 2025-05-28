import json
import os
from pcnt import PCNT
from machine import Pin, Timer
from core.libs import params_to_array


class DigitalInput:
    # Atributos de clase para el Timer y las instancias de contadores
    _timer = None
    _counter_instances = []

    def __init__(self, channel, num_pin, is_counter=False, max_files=5, save_interval_ms=10000):
        self.num_pin = num_pin
        self.is_counter = is_counter
        self.channel = channel
        self.folder = "logs"
        self.base_name = f"counter_{channel}_"
        self.max_files = max_files
        self.save_interval_ms = save_interval_ms
        self._ensure_folder()
        self.saved_count = self._load_counter()
        self.last_saved_count = self.saved_count
        if is_counter:
            self.pin = PCNT(num_pin)
            self._register_counter_instance()
        else:
            self.pin = Pin(num_pin, Pin.IN)

    def _register_counter_instance(self):
        if self not in DigitalInput._counter_instances:
            DigitalInput._counter_instances.append(self)
        if DigitalInput._timer is None:
            DigitalInput._timer = Timer(3)
            DigitalInput._timer.init(
                period=self.save_interval_ms,
                mode=Timer.PERIODIC,
                callback=DigitalInput._save_all_counters,
            )

    def _ensure_folder(self):
        try:
            if self.folder not in os.listdir():
                os.mkdir(self.folder)
        except Exception as e:
            print("Error creando carpeta:", e)

    @classmethod
    def delete_counter(cls, channel, value):
        counter = None
        for instance in DigitalInput._counter_instances:
            if instance.channel == channel:
                counter = instance
                break

        if counter is None:
            print(f"Counter {channel} not found")
            return False, "Counter not found"

        counter.pin.clear()
        counter.saved_count = value
        counter.last_saved_count = value
        counter._ensure_folder()

        try:
            start_with = f"counter_{channel}_"
            paths = [f for f in os.listdir(counter.folder) if f.startswith(start_with)]
            for path in paths:
                os.remove(f"{counter.folder}/{path}")
                print(f"Deleted: {path}")
        except Exception as e:
            print(f"Error Editing {channel}: {e}")

        with open(f"{counter.folder}/{start_with}0.json", "w") as f:
            json.dump({"counter": value}, f)
        return True, "Counter reset"

    @classmethod
    def _save_all_counters(cls, t=None):
        for instance in cls._counter_instances:
            instance._save_counter()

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
            self.pin.clear()
            self.saved_count = total
            self.last_saved_count = total
        except Exception as e:
            print("Error al guardar:", e)

    def stop(self):
        # Elimina la instancia de la lista y detiene el Timer si no quedan contadores
        if self in DigitalInput._counter_instances:
            DigitalInput._counter_instances.remove(self)
        if not DigitalInput._counter_instances and DigitalInput._timer:
            DigitalInput._timer.deinit()
            DigitalInput._timer = None

    def set_work_pin(self, is_counter, invert=0):
        if is_counter:
            if not self.is_counter:
                self.is_counter = True
                self.pin = PCNT(self.num_pin)
                self._register_counter_instance()
            return

        if self.is_counter:
            self.stop()
            self.is_counter = False
            self.pin = Pin(self.num_pin, Pin.IN)

    def read_fn(self):
        return self.pin.value()

    def get_total(self):
        return self.saved_count + self.read_fn()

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
