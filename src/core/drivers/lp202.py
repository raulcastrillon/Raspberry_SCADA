from .ads1015 import ADS1015


class LP202(ADS1015):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__(i2c_number, scl_pin, sda_pin, addr)
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.addr = addr

        self.sensor = {
            "gain": 1.5875,  # Default gain for Sensor, 4-20 mA to 0-25.4 mm/s
            "offset": -6.35,  # Default offset for sensor, 0-25.4 mm/s
            "maxValue": 25.4,  # Maximum value for the sensor in mm/s
        }
        self.risk_failure = {"minValue": 0, "maxValue": 100}

    def calculate_risk(self, value):
        risk_range = self.risk_failure["maxValue"] - self.risk_failure["minValue"]
        risk = (max(0, value) / self.sensor["maxValue"]) * risk_range + self.risk_failure["minValue"]
        return max(0, risk)

    async def read_async(self, config=None):
        try:
            value = super().read_async()
            return self.calculate_risk(value)
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
