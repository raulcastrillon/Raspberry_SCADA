from libs.app.sensor.sensor import Sensor
from libs.app.measurement import Measurement


class BaseModel:
    def __init__(self) -> None:
        self.sensors: list[Sensor] = []

    async def read_async(self) -> list[Measurement]:
        measurements = []

        for s in self.sensors:
            await s.read_async()
            measurements.extend(s.get_measurements())

        return measurements

    def get_measurements(self):
        measurements = []
        for s in self.sensors:
            measurements.extend(s.get_measurements())
        return measurements

    async def config_async(self, settings=None):
        await self._setup_sensors_async(settings)

    def _add_sensor(self, sensors: list[Sensor]):
        self.sensors.extend(sensors)

    async def _setup_sensors_async(self, settings=None):
        raise NotImplementedError
