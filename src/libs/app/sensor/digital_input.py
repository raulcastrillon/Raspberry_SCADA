from .sensor import Sensor
from libs.app.measurement import Measurement

try:
    from machine import Pin
except ModuleNotFoundError:
    from unix.machine import Pin


class DigitalInput(Sensor):
    def __init__(self, pin):
        super().__init__()
        self.pin = Pin(pin, Pin.IN)
        self._pin_measurement = Measurement(1, "DI", max_samples=1, io_samples=1)
        self._add_measurement(self._pin_measurement)

    async def read_async(self):
        self._pin_measurement.update(self._read())

    def _read(self):
        return self.pin.value()

    async def config_async(self, settings=None):
        return True
