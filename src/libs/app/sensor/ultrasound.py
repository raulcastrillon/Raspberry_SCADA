from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15 import ADS1015
from libs.app.measurement import Measurement


class Ultrasound(Sensor):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__()
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.addr = addr

        # Calibration constants
        self.config = {
            "offset": 0.25,  # Offset in meters
            "gain": 6.89,  # Gain factor
            "altura": 0,  # Tank height in meters
            "area": 0,  # Tank area in square meters
        }

        self.level_measurement = Measurement(1, "m")
        self.volume_measurement = Measurement(2, "m³")
        self.porcentage_measurement = Measurement(3, "%")
        self._add_measurement(self.level_measurement)
        self._add_measurement(self.volume_measurement)
        self._add_measurement(self.porcentage_measurement)

    def calculate_percentage(self, level):
        if self.config["altura"] == 0:
            return 0  # Avoid division by zero if the tank height is not configured
        percentage = (level / self.config["altura"]) * 100
        return min(
            max(percentage, 0), 100
        )  # Ensure the percentage is between 0 and 100

    def calculate_level(self, distance):
        if self.config["altura"] == 0 and self.config["area"] == 0:
            return distance  # If altura and area are 0, level equals distance
        return max(0, min(self.config["altura"], self.config["altura"] - distance))

    async def read_async(self):
        if not self.ads:
            return []

        try:
            raw = self.ads.read(rate=4, channel1=0)  # Read channel 0
            if raw is not None:
                voltage = self.ads.raw_to_v(raw)
                distance = (voltage * self.config["gain"]) + self.config["offset"]
                level = self.calculate_level(distance)
                volume = level * self.config["area"] if self.config["area"] > 0 else 0
                percentage = self.calculate_percentage(level)

                # Update measurements
                self.level_measurement.update(level)
                self.volume_measurement.update(volume)
                self.porcentage_measurement.update(percentage)

                print(
                    (
                        f"Raw: {raw}, V: {voltage:.3f}"
                        f"V -> Dist: {distance:.3f}m -> "
                        f"Level: {level:.3f}m -> "
                        f"Vol: {volume:.3f}m³ -> %: {percentage:.2f}%"
                    )
                )
            return self.get_measurements()
        except Exception as e:
            print(f"Error in read_async: {e}")
            return []

    async def config_async(self, settings=None):
        try:
            self.i2c = I2C(
                self.i2c_number,
                scl=Pin(self.scl_pin),
                sda=Pin(self.sda_pin),
                freq=100000,
            )
            self.ads = ADS1015(self.i2c, address=self.addr)

            if settings:
                self.config.update(settings)
            print("Ultrasound input configured")
            return True

        except OSError as e:
            print(f"Error initializing ultrasound: {e}")
            return False

    def get_measurements(self):
        return [
            self.level_measurement,
            self.volume_measurement,
            self.porcentage_measurement,
        ]
