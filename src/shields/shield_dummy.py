from random import random

from core.board import Main
from core.board import IoType, Measurement


class RandomSensor:
    def __init__(self):
        super().__init__()

    async def read_async(self, config: None) -> None:
        return 5 * random()


class ShieldDummy(Main):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"!! {self.__class__.__name__} !! setup sensors")

        for channel in range(0, 4):
            sensor = RandomSensor()
            self.add_measurement(
                Measurement(
                    get_read_value=sensor.read_async,
                    label=f"V{channel}",
                    max_value=5,
                    min_value=0,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                    save_config=False,
                ),
            )


shield_dummy = ShieldDummy()
