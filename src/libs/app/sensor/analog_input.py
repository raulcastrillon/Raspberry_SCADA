from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15 import ADS1015
from libs.app.measurement import Measurement


class Analog(Sensor):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__()
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.addr = addr

        # Default sensor configuration
        self.sensor = {
            "gain": 1,  # Gain:
            "offset": 0,  # Offset
        }
        # Create measurements for 4 channels
        self.channel1_measurement = Measurement(1, "mA")
        self.channel2_measurement = Measurement(2, "mA")
        self.channel3_measurement = Measurement(3, "mA")
        self.channel4_measurement = Measurement(4, "mA")
        self._add_measurement(self.channel1_measurement)
        self._add_measurement(self.channel2_measurement)
        self._add_measurement(self.channel3_measurement)
        self._add_measurement(self.channel4_measurement)

    def voltage_current(self, volts):
        current = volts / 150 * 1000  # Convert voltage to mA
        return current

    def sensor_value(self, measurement_current):
        value = measurement_current * self.sensor["gain"] + self.sensor["offset"]
        return value

    async def read_async(self):
        """
        Read values from the 4 channels and update the measurements.
        """
        if not self.ads:
            return []
        try:
            for channel, measurement in enumerate(self.get_measurements()):
                raw = self.ads.read(rate=1, channel1=channel)
                volts = self.ads.raw_to_v(raw)
                current = self.voltage_current(volts)  # Convert voltage to current
                value = self.sensor_value(current)  # Calculate the physical value
                measurement.update(value)
                print(
                    f"Channel {channel + 1}: Raw: {raw}, V: {volts:.3f}V -> "
                    f"Current: {current:.3f}mA -> Value: {value:.3f}"
                )
            return self.get_measurements()

        except OSError as e:
            print(f"Error reading channels: {e}")
            return []

    async def config_async(self, settings=None):
        """
        Configure the Analog sensor and update gain/offset if provided.
        """
        try:
            self.i2c = I2C(
                self.i2c_number,
                scl=Pin(self.scl_pin),
                sda=Pin(self.sda_pin),
                freq=100000,
            )
            self.ads = ADS1015(self.i2c, address=self.addr)

            if settings:
                self.sensor.update(settings)
                print(f"Configuration updated: {self.sensor}")
            print("Analog input configured")
            return True

        except OSError as e:
            print(f"Error initializing Analog: {e}")
            return False

    def get_measurements(self):
        return [
            self.channel1_measurement,
            self.channel2_measurement,
            self.channel3_measurement,
            self.channel4_measurement,
        ]
