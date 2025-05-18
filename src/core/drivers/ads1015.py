import time
from ads1x15 import ADS1015 as ADS1015Base
from core.libs import raw_to_value_scale, to_float


class ADS1015(ADS1015Base):
    user_value = None

    def __init__(self, i2c, addr=72, is_current=True):
        self.addr = addr
        self.is_current = is_current
        self.devices = None
        super().__init__(
            i2c,
            address=self.addr,
        )

    def detect(self):
        """
        Detect the ADS1015 device on the I2C bus.
        """
        try:
            self.devices = self.i2c.scan()
            if self.addr in self.devices:
                # Read a value from the first channel to check if the device is responding
                raw = self.read(rate=1, channel1=0)
                volts = self.raw_to_v(raw)
                if volts > -0.5 and volts < 5:
                    print(f"ADS1015 detected at address {self.addr}")
                    return True
            print("No se detectó el ADS1015")
            return False
        except Exception as e:
            print(f"Error detecting ADS1015: {e}")
            return False

    async def read_async(self, channel, config={}):
        """
        Read values from the 4 channels and update the measurements.
        """
        try:
            min_input = to_float(config.get("min_input"), 0)
            max_input = to_float(config.get("max_input"), 1)
            min_scale = to_float(config.get("min_scale"), 0)
            max_scale = to_float(config.get("max_scale"), 1)

            raw = self.read(rate=1, channel1=channel)
            volts = self.raw_to_v(raw)

            return raw_to_value_scale(volts, min_input, max_input, min_scale, max_scale)

        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
