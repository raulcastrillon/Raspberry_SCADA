from machine import Pin
import time
import math


class MAX31865:
    def __init__(self, spi, cs, ref_r=430, r0=100.0, wire3=False):
        """
        needs the initialzed SPI object, a CS pin
        ref_r is the reference resistor on the board (430ohms)
        r0 is the sensor resitance at 0C (100 for PT100)
        wire3: set to True only for 3-wire Pt100 connection
        """
        self.spi = spi
        cs.init(mode=Pin.OUT)
        cs.value(1)
        self.cs = cs
        self.RefR = ref_r
        self.r0 = r0

        # details : https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf
        config = 0b11000011
        if wire3:
            config = config | (1 << 4)  # set bit 4 of (0-7)
        buf = bytearray(2)
        buf[0] = 0x80  # configuration write addr
        buf[1] = config
        self._write(buf)

    def detect(self):
        try:
            "detects the sensor by reading the configuration register"
            buf = bytearray([0x00, 0x00])
            self.cs.value(0)
            time.sleep_us(10)
            self.spi.write(buf)
            self.cs.value(1)
            time.sleep_us(10)
            self.cs.value(0)
            buf = bytearray([0xff, 0xff])
            self.spi.readinto(buf)
            self.cs.value(1)
            # check if the sensor is connected
            if buf[0] == 0x00 and buf[1] == 0x00:
                print("MAX31865 not detected")
                return False
            else:
                print(f"MAX31865 detected, config: {buf[1]:08b}")
                return True
        except Exception as e:
            print(f"Error detecting MAX31865: {e}")
            return False

    def convert_res(self, raw):
        "converts raw sensor values to resistance in Ohm"
        return raw / 0x8000 * self.RefR

    def convert_temp(self, raw):
        "converts raw sensor values to temperature in C"
        r = self.convert_res(raw) / self.r0  # measured resistance devided by 0C R (100 for Pt100)
        #  Callendar Van Dusen equation
        a = 3.9083e-3
        b = -5.77500e-7
        # (1-r) + a*T + b*T**2 = 0
        # T**2 + a/b*T + (1-r)/b = 0
        p2 = a / b / 2
        q = (1 - r) / b
        return -p2 - math.sqrt(p2**2 - q)

    def read_sensor(self):
        "returns the raw 15bit sensor data"
        _, _, MSB, LSB = self._read(0x00, 4)
        fault = LSB & 0x01
        raw = ((MSB << 8) + LSB) >> 1
        return raw

    def _read(self, adr, num_bytes):
        self.cs.value(0)
        time.sleep_us(10)
        ret = self.spi.read(num_bytes, adr)
        self.cs.value(1)
        return ret

    def _write(self, buf):
        try:
            self.cs.value(0)
            self.spi.write(buf)
            self.cs.value(1)
        except Exception as e:
            print(f"Error write: {e}")

    async def read_async(self, config=None):
        "reads the sensor and returns temperature in C"
        try:
            return self.convert_temp(self.read_sensor())
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
