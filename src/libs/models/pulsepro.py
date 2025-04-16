import asyncio
from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor.ds18x20 import DS18X20
from libs.app.sensor.vibration import Vibration

class PulsePro(BaseModel):
    def __init__(self):
        super().__init__()
        self.ds18x20 = None
        self.vibration = None

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} setup sensors")
        io_pulse = load_config().get("io_pulse", {})
       
        # Configure DS18X20
        self.ds18x20 = DS18X20(int(io_pulse.get("dat_pin", 26)))
        if not await self.ds18x20.config_async():
            print("Error configurando DS18X20")
            return False
        
        # Configure Vibration (Current Measurement)
        self.vibration = Vibration(
            i2c_number=1,
            scl_pin=int(io_pulse.get("scl_pin", 4)),
            sda_pin=int(io_pulse.get("sda_pin", 25))
        )
        if not await self.vibration.config_async():
            print("Error configurando Vibration")
            return False

        # Add both sensors to the model
        self._add_sensor([self.ds18x20, self.vibration])
        return True