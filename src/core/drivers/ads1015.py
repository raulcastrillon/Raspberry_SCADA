import time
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
        self.devices = None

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
                    print(f"ADS1015 found on I2C at address: {self.addr}, config: {config}")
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
