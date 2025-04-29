from random import random

from .shield_base import ShieldBase
from core.board.measurement import IoType


class RandomSensor:
    def __init__(self):
        super().__init__()

    async def read_async(self) -> None:
        return 5 * random()


class ShieldDummy(ShieldBase):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        for channel in range(0, 4):
            sensor = RandomSensor()
            self.add_measurement(
                get_value=sensor.read_async,
                channel=channel,
                unit=f"V{channel}",
                max_value=5,
                min_value=0,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
            )


shield_dummy = ShieldDummy()
