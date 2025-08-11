import asyncio
import time

from .measurement import Measurement
from .pin_out import FracttalSensePins as HardwarePins
# from .pin_out import MobilePins as HardwarePins
from core.libs.rtc import is_timed_out


class ShieldType:
    Shield1 = "shield_1"
    Shield2 = "shield_2"
    Shield3 = "shield_3"
    ShieldMobile = "mobile"
    ShieldDummy = "dummy"


class Main:
    """
    Base class for all shields.
    """

    def __init__(self):
        self.measurements: list[Measurement] = []
        self.spi = None

        self.last_buzz_time_ms = 0
        self.last_index_scanned = 0
        self.alarm = False

    def add_measurement(self, mesurement: Measurement):
        mesurement.set_config("default_position", len(self.measurements))
        self.measurements.append(mesurement)

    def get_measurements(self) -> list[Measurement]:
        return self.measurements

    def on_alarm(self, callback):
        """
        Set the callback function to be called when an alarm is triggered.
        """
        for measurement in self.measurements:
            measurement.on_alarm(callback)

    def get_records(self, average=False) -> list:
        return [measurement.get_record(average) for measurement in self.measurements]

    async def config_async(self):
        raise NotImplementedError

    async def read_async(self) -> list[Measurement]:
        max_index = self.last_index_scanned + 4

        if max_index > len(self.measurements):
            max_index = len(self.measurements)

        # Actualizar los valores de las mediciones de 4 en 4
        for index in range(self.last_index_scanned, max_index):
            await self.measurements[index].update()
            if self.measurements[index].is_on_alarm():
                self.alarm = True

        # Si hay una alarma, activar el zumbador
        if self.alarm and is_timed_out(self.last_buzz_time_ms, 20000):
            HardwarePins.buzzer.on()
            await asyncio.sleep(0.1)
            HardwarePins.buzzer.off()
            self.last_buzz_time_ms = time.ticks_ms()

        # Si no hay más mediciones, reiniciar el índice
        if max_index >= len(self.measurements):
            self.last_index_scanned = 0
            self.alarm = False
        else:
            self.last_index_scanned = max_index

        return self.measurements
