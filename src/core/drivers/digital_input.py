import json
import os
import time
from pcnt import PCNT
from machine import Pin, Timer
from core.libs import params_to_array, PinTimer


class DiType:
    DIGITAL = 0
    COUNTER = 1
    TIMER = 2
    RPM = 3


class DigitalInput:
    # Atributos de clase para el Timer y las instancias de contadores
    _timer = None
    _counter_instances = []

    def __init__(
        self,
        channel,
        num_pin,
        pull_down=False,
        is_counter=False,
        is_rpm=False,
        max_files=5,
        save_interval_ms=10000,
        timer_id=3,
        di_type=DiType.DIGITAL,
    ):
        self.timer_id = timer_id
        self.num_pin = num_pin
        self.pull_down = pull_down
        self.is_counter = is_counter
        self.is_rpm = is_rpm
        self.di_type = di_type
        self.channel = channel
        self.folder = "logs"
        self.base_name = f"counter_{channel}_"
        self.max_files = max_files
        self.save_interval_ms = save_interval_ms
        self.saved_count = 0
        self.last_saved_count = 0
        self.last_time_read = time.ticks_ms()
        if self.di_type == DiType.COUNTER:
            self.config_as_counter()
        elif self.di_type == DiType.TIMER:
            self.config_as_timer()
        else:
            self.config_as_digital_input()

    def toggle_work_pin(self, di_type: int, invert=False, rpm=False, filtro_ns=1000):
        # Due the backward compatibility, we need to check the type of the pin and the rpm flag
        # TODO: remove rpm flag in the future
        if self.di_type != DiType.COUNTER and (di_type == DiType.COUNTER or rpm):
            self.di_type = DiType.COUNTER
            self.is_rpm = bool(rpm)
            self.last_time_read = time.ticks_ms()
            self.config_as_counter(filtro_ns)
            return

        if self.di_type != DiType.RPM and di_type == DiType.RPM:
            self.di_type = DiType.RPM
            self.is_rpm = True
            self.last_time_read = time.ticks_ms()
            self.config_as_counter(filtro_ns)
            return

        if self.di_type != DiType.DIGITAL and di_type == DiType.DIGITAL:
            self.di_type = DiType.DIGITAL
            self.is_rpm = False
            self.config_as_digital_input()
            return

        if self.di_type != DiType.TIMER and di_type == DiType.TIMER:
            self.di_type = DiType.TIMER
            self.is_rpm = False
            self.config_as_timer(invert)
            return

    def config_as_digital_input(self):
        self.stop_timer()
        self.pin = Pin(
            self.num_pin, Pin.IN, Pin.PULL_DOWN if self.pull_down else Pin.PULL_UP
        )

    def config_as_counter(self, filtro_ns=1000):
        self._ensure_folder()
        self.saved_count = self._load_counter()
        self.last_saved_count = self.saved_count
        self.pin = PCNT(self.num_pin, filter_ns=filtro_ns)
        self.pin.clear()
        if not self.is_rpm:
            self.last_time_read = time.ticks_ms()
            self._register_start_timer()

    def config_as_timer(self, invert=False, filter_ns=1000):
        self._ensure_folder()
        self.saved_count = self._load_counter()
        self.last_saved_count = self.saved_count
        self.pin = PinTimer(self.num_pin, not invert, offset_ms=self.saved_count)
        self._register_start_timer()

    def _register_start_timer(self):
        if self not in DigitalInput._counter_instances:
            DigitalInput._counter_instances.append(self)
        if DigitalInput._timer is None:
            DigitalInput._timer = Timer(self.timer_id)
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
            if instance.di_type == DiType.TIMER:
                instance._save_timer()
            else:
                instance._save_counter()

    def _get_file_names(self):
        return [
            f"{self.folder}/{self.base_name}{i}.json" for i in range(self.max_files)
        ]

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
        current = self.pin.value()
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
            diff = self.pin.value() - current
            self.pin.clear()
            self.saved_count = total + diff
            self.last_saved_count = total
        except Exception as e:
            print("Error al guardar:", e)

    def _save_timer(self):
        current_value = self.pin.value()
        if self.last_saved_count == current_value:
            return
        index = current_value % self.max_files
        filename = f"{self.folder}/{self.base_name}{index}.json"
        tempname = filename + ".tmp"
        try:
            with open(tempname, "w") as f:
                json.dump({"counter": current_value}, f)
            os.rename(tempname, filename)
            self.saved_count = current_value
            self.last_saved_count = current_value
        except Exception as e:
            print("Error al guardar:", e)

    def stop_timer(self):
        # Elimina la instancia de la lista y detiene el Timer si no quedan contadores
        if self in DigitalInput._counter_instances:
            DigitalInput._counter_instances.remove(self)
        if not DigitalInput._counter_instances and DigitalInput._timer:
            DigitalInput._timer.deinit()
            DigitalInput._timer = None

    def get_rpm(self):
        current_time = time.ticks_ms()
        time_diff = time.ticks_diff(current_time, self.last_time_read)

        if time_diff > 1000:
            value = self.pin.value()
            self.last_time_read = current_time
            self.pin.clear()
            # Calcular RPM basado en el tiempo real transcurrido
            # RPM = (pulsos / tiempo_en_segundos) * 60
            rpm = (value / (time_diff / 1000.0)) * 60
            return rpm

    def get_counter(self):
        return self.saved_count + self.pin.value()

    def get_timer(self):
        val = self.pin.value() / 3600000
        return val

    async def read_async(self, config={}):
        parameters = params_to_array(
            config.get("params", ""),
            [0, 0, 0, 1000],
        )
        # TODO: enhance the followind part
        di_type = DiType.DIGITAL
        if parameters[0] == "1":
            di_type = DiType.COUNTER
        elif parameters[0] == "2":
            di_type = DiType.TIMER
        elif parameters[0] == "3":
            di_type = DiType.RPM

        invert = bool(parameters[1] == "1")
        rpm = bool(parameters[2] == "1")
        filtro_ns = int(parameters[3])

        self.toggle_work_pin(di_type, invert, rpm, filtro_ns)

        # TODO: separate the logic for each type
        if self.di_type == DiType.COUNTER:
            if self.is_rpm:
                return self.get_rpm()
            else:
                return self.get_counter()
        elif self.di_type == DiType.TIMER:
            return self.get_timer()

        return (
            not self.pin.value()
            if invert and self.di_type == DiType.DIGITAL
            else self.pin.value()
        )
