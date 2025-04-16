from .sensor import Sensor
from libs.app.measurement import Measurement

try:
    from machine import Pin, I2C
except ModuleNotFoundError:
    from unix.machine import Pin, I2C


class SHT30(Sensor):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__()
        self.i2c = I2C(
            i2c_number,
            scl=Pin(scl_pin),
            sda=Pin(sda_pin),
            freq=100000,
        )
        self.addr = addr
        self.tem_measurement = Measurement(1, "°C")
        self.hum_measurement = Measurement(2, "%")
        self._add_measurement(self.tem_measurement)
        self._add_measurement(self.hum_measurement)

    async def read_async(self):
        # send measurement command
        try:
            self.i2c.writeto(self.addr, b"\x2c\x06")
            data = self.i2c.readfrom(self.addr, 6)

            # process temperature
            temp_raw = data[0] << 8 | data[1]
            temperature = -45 + (175 * (temp_raw / 65535.0))

            # process humidity
            hum_raw = data[3] << 8 | data[4]
            humidity = 100 * (hum_raw / 65535.0)
        except OSError:
            temperature = None
            humidity = None

        self.tem_measurement.update(temperature)
        self.hum_measurement.update(humidity)


    async def config_async(self, settings=None):
        return True
