from core.libs import raw_to_value_scale, to_float


class SHT30:
    def __init__(self, i2c, addr=68):
        super().__init__()
        self.addr = addr
        self.i2c = i2c
        self.devices = None

    def detect(self):
        self.devices = self.i2c.scan()
        if self.addr in self.devices:
            read_temp_hum = self.read_temp_hum()
            if read_temp_hum[0] > -40 and read_temp_hum[0] < 125:
                # Check if the temperature is within the valid range
                print(f"SHT30 detectado en addr: {self.addr}")
                return True
        print("No se detectó el SHT30")
        return False

    def read_temp_hum(self):
        self.i2c.writeto(self.addr, b"\x2c\x06")
        data = self.i2c.readfrom(self.addr, 6)

        # process temperature
        temp_raw = data[0] << 8 | data[1]
        temperature = -45 + (175 * (temp_raw / 65535.0))

        # process humidity
        hum_raw = data[3] << 8 | data[4]
        humidity = 100 * (hum_raw / 65535.0)

        return temperature, humidity

    async def read_async(self, channel=0, config=None):
        try:
            min_input = to_float(config.get("min_input"), 0)
            max_input = to_float(config.get("max_input"), 1)
            min_scale = to_float(config.get("min_scale"), 0)
            max_scale = to_float(config.get("max_scale"), 1)

            # send measurement command
            data = self.read_temp_hum()
            value = data[channel]
            value = raw_to_value_scale(
                value,
                min_input,
                max_input,
                min_scale,
                max_scale,
            )
            return value
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
