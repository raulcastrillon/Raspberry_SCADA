import asyncio
from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor.analog_input import Analog


class Analog_sensor(BaseModel):
    def __init__(self):
        super().__init__()
        self.Analog = None

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} setup sensors")
        io_4_20ma = load_config().get("io_4_20ma", {})
     
        # Configure  (Current Measurement)
        self.Analog = Analog(
            i2c_number=1,
            scl_pin=int(io_4_20ma.get("scl_pin", 22)),
            sda_pin=int(io_4_20ma.get("sda_pin", 21))
        )
        if not await self.Analog.config_async():
            print("Error configurando Analog")
            return False

        self._add_sensor([self.Analog])
        return True

    async def read_async(self):
        try:
            return await self.Analog.read_async() if self.Analog else []
        except Exception as e:
            print(f"Error reading Analog: {e}")
            return []