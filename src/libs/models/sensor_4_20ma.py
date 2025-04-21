from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor.analog_input import Analog

class Analog_sensor(BaseModel):
    def __init__(self):
        super().__init__()
        self.analog_input = None  # Initialize the Analog sensor as None

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} setup sensors")
        io = load_config().get("io", {})
        
        # Configure the Analog sensor with I2C settings
        self.analog_input = Analog(
            int(io.get("i2c_number", 0)),  # I2C bus number
            int(io.get("scl_pin", 22)),   # I2C SCL pin
            int(io.get("sda_pin", 21)),   # I2C SDA pin
            int(io.get("i2c_address", "0x48"), 16),  # I2C address
        )
        try:
            if not await self.analog_input.config_async(settings=settings):
                print("Error configuring Analog sensor")
                return False
        except OSError as e:
            print(f"Error initializing Analog sensor: {e}")
            return False

        # Assign channels to the measurements of the Analog sensor
        for i, m in enumerate(self.analog_input.get_measurements()):
            m.channel = i + 1

        # Add the Analog sensor to the list of sensors
        self._add_sensor([self.analog_input])
        return True