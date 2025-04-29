from machine import I2C, Pin
from ads1x15 import ADS1015 as ADS1015Base


class ADS1015(ADS1015Base):
    user_value = None

    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        self.gain = 1
        self.offset = 0
        self.addr = addr
        i2c = I2C(
            i2c_number,
            scl=Pin(scl_pin),
            sda=Pin(sda_pin),
            freq=100000,
        )
        super().__init__(
            i2c,
            address=self.addr,
        )
        self.devices = i2c.scan()
        if self.addr in self.devices:
            print(f"ADS1015 detectado en addr: {self.addr}")
        else:
            self.devices = None

    async def read_async(self, channel):
        """
        Read values from the 4 channels and update the measurements.
        """
        try:
            raw = self.read(rate=1, channel1=channel)
            volts = self.raw_to_v(raw)
            if volts >= 2:
                volts = volts * 150
            return (volts * self.gain + self.offset) / 1000

        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
