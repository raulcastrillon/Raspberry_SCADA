from machine import Pin, I2C


class SHT30:
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__()
        self.addr = addr
        self.i2c = I2C(
            i2c_number,
            scl=Pin(scl_pin),
            sda=Pin(sda_pin),
            freq=100000,
        )
        self.devices = None

    def detect(self):
        self.devices = self.i2c.scan()
        if self.devices:
            print(f"SHT30 detectado en addr: {self.addr}")
        else:
            print("No se detectó el SHT30")

    async def read_async_all(self):
        self.i2c.writeto(self.addr, b"\x2c\x06")
        data = self.i2c.readfrom(self.addr, 6)

        # process temperature
        temp_raw = data[0] << 8 | data[1]
        temperature = -45 + (175 * (temp_raw / 65535.0))

        # process humidity
        hum_raw = data[3] << 8 | data[4]
        humidity = 100 * (hum_raw / 65535.0)

        return temperature, humidity

    async def read_async(self, channel=0):
        try:
            # send measurement command
            data = await self.read_async_all()
            return data[channel]
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
