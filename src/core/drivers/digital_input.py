import json
import os
import time
from pcnt import PCNT
from machine import Pin
from core.board.utils import params_to_array


class DigitalInput:
    SAVE_INTERVAL = 60  # segundos entre guardados (ajusta según necesidad)

    def __init__(self, num_pin, is_counter=False):
        super().__init__()
        self.num_pin = num_pin
        self.pin = Pin(num_pin, Pin.IN)
        self.is_counter = is_counter
        self.counter_value = 0
        self._last_save_time = time.time()
        self._last_saved_value = self.counter_value
        self._load_counter_from_flash()  # Solo carga desde flash al iniciar

    def _load_counter_from_flash(self):
        # Carga el valor del contador desde la flash
        try:
            if not os.path.exists("counter.json"):
                return
            with open("counter.json", "r") as f:
                data = json.load(f)
                if isinstance(data, dict) and str(self.num_pin) in data:
                    self.counter_value = data[str(self.num_pin)]
        except Exception:
            pass

    def _save_counter_to_flash(self, force=False):
        # Guarda el valor del contador en la flash solo si ha pasado el intervalo o si se fuerza
        try:
            now = time.time()
            if (
                not force
                and now - self._last_save_time < self.SAVE_INTERVAL
                and self.counter_value == self._last_saved_value
            ):
                return  # No guardar si no ha pasado el tiempo o no hay cambio
            data = {}
            if os.path.exists("counter.json"):
                with open("counter.json", "r") as f:
                    data = json.load(f)
            if not isinstance(data, dict):
                data = {}
            if data.get(str(self.num_pin)) != self.counter_value or force:
                data[str(self.num_pin)] = self.counter_value
                with open("counter.json", "w") as f:
                    json.dump(data, f)
                self._last_save_time = now
                self._last_saved_value = self.counter_value
        except Exception:
            pass

    def persist_counter(self, force=False):
        # Método público para guardar el contador en la flash
        self._save_counter_to_flash(force=force)

    def restore_counter(self):
        # Método público para restaurar el contador desde la flash
        self._load_counter_from_flash()

    async def read_async(self, config=None):
        parameters = params_to_array(
            config.get("params", ""),
            [0, 0],
        )
        is_counter = bool(parameters[0])
        invert = bool(parameters[1])

        if is_counter and not self.is_counter:
            # If the pin is configured as a counter, return the count
            self.pin = PCNT(self.num_pin)
            # Leer el valor del contador y actualizar el valor persistente
            self.counter_value = self.pin.value()
            self._save_counter_to_flash()  # Ahora solo guarda si corresponde
            return self.counter_value

        return not self.pin.value() if invert and not is_counter else self.pin.value()
