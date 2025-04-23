from .base_model import BaseModel
from core.board.config import load_config
from core.sensor import Vibration, DS18X20


class PulsePro(BaseModel):
    def __init__(self):
        super().__init__()
        self.vibration = None

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} configuring sensors")
        io = load_config().get("io", {})

        # Configure Vibration Sensor
        self.vibration = Vibration(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 4)),
            int(io.get("sda_pin", 25)),
            int(io.get("i2c_address", "0x48"), 16),
        )
        ds18x20 = DS18X20(int(io.get("dat_pin", 26)))
        await ds18x20.config_async()

        try:
            # Configure the vibration sensor
            if not await self.vibration.config_async(settings=settings):
                print("Error configuring Vibration")
                return False
        except OSError as e:
            print(f"Error initializing Vibration: {e}")
            return False

        for i, m in enumerate(self.vibration.get_measurements()):
            m.channel = i + 1
        self._add_sensor(
            [
                ds18x20,
                self.vibration,
            ]
        )
        return True
