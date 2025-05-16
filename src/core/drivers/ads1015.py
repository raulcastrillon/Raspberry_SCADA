import time
from ads1x15 import ADS1015 as ADS1015Base
from core.board.utils import raw_to_value_scale, to_float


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
        self.devices = self.i2c.scan()
        print("ADS1015 I2C devices found:", self.devices)
        if self.addr in self.devices:
            try:
                # Escribir configuración válida: MUX = AIN0-GND, single-shot, 1600 SPS, etc.
                config = bytearray([0x01, 0xC2, 0x83])  # config MSB, LSB
                self.i2c.writeto(self.addr, config)

                time.sleep(0.01)

                # Leer del registro de conversión
                self.i2c.writeto(self.addr, b"\x00")
                result = self.i2c.readfrom(self.addr, 2)
                raw = (result[0] << 8) | result[1]
                if raw != 0x0000 and raw != 0xFFFF:
                    print(f"ADS1015 found on I2C at address: {self.addr}, result: {result}")
                    return True
                else:
                    print("No se detectó el ADS1015")
                    return False
            except Exception:
                print("No se detectó el ADS1015")
                return False
        else:
            print("No se detectó el ADS1015")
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
