from libs.models.base_model import BaseModel
from libs.app.sensor import Sensor
from libs.app.measurement import Measurement
from random import random
from asyncio import sleep


class RandomSensor(Sensor):
    def __init__(self):
        super().__init__()
        self._measurements_ = {
            "V1": Measurement(1, "V1", Measurement.IoType.AI_PHYSICAL, 1),
            "V2": Measurement(2, "V2", Measurement.IoType.AI_PHYSICAL, 10),
            "V3": Measurement(3, "V3", Measurement.IoType.AI_PHYSICAL, 10),
        }

        for m in self._measurements_.values():
            self._add_measurement(m)

    async def config_async(self, settings=None):
        pass

    async def read_async(self) -> None:
        await sleep(0.5)
        for m in self.measurements:
            m.update(5.0 * random())


class Tester(BaseModel):
    def __init__(self):
        super().__init__()

    async def _setup_sensors_async(self, settings=None):
        s1 = RandomSensor()
        s2 = RandomSensor()
        s1.get_measurements()[0].channel = 1
        s2.get_measurements()[0].channel = 2
        s1.get_measurements()[1].channel = 3
        s2.get_measurements()[1].channel = 4
        s1.get_measurements()[2].channel = 5
        s2.get_measurements()[2].channel = 6

        self._add_sensor([s1, s2])
