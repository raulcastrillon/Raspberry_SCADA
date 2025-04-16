import asyncio
from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor.ultrasound import Ultrasound

class Level(BaseModel):
    def __init__(self):
        super().__init__()
        self.level = None

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} setup sensors")
        level_config = load_config().get("level_sensor", {})
     
        self.level = Ultrasound(
            i2c_number=1,
            scl_pin=int(level_config.get("scl_pin", 22)),
            sda_pin=int(level_config.get("sda_pin", 21))
        )
        if not await self.level.config_async():
            print("Error configuring level sensor")
            return False

        self._add_sensor([self.level])
        return True

    async def read_async(self):
        try:
            return await self.level.read_async() if self.level else []
        except Exception as e:
            print(f"Error reading level: {e}")
            return []
