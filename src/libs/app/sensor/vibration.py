from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15 import ADS1015
from libs.app.measurement import Measurement


class Vibration(Sensor):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__()
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.addr = addr

        # Sensor configuration
        self.sensor = {
            "gain": 1.5875,  # Default gain for Sensor, 4-20 mA to 0-25.4 mm/s
            "offset": -6.35,  # Default offset for sensor, 0-25.4 mm/s
        }
        self.risk_failure = {"minValue": 0, "maxValue": 100}
        self.config_slave = {"minValue": 1, "maxValue": 115200}
        self.vibration_value_measurement = Measurement(2, "mm/s")
        self.risk_measurement = Measurement(3, "%")
        self._add_measurement(self.vibration_value_measurement)
        self._add_measurement(self.risk_measurement)

    def voltage_current(self, volts):
        current = volts / 150 * 1000  # Convert to mA
        return current

    def sensor_value(self, measurement_current):
        value = measurement_current * self.sensor["gain"] + self.sensor["offset"]
        return max(0, value)

    def calculate_risk(self, value):
        risk_range = self.risk_failure["maxValue"] - self.risk_failure["minValue"]
        risk = (
            max(0, value) / self.sensor["maxValue"]
        ) * risk_range + self.risk_failure["minValue"]
        return max(0, risk)

    async def read_async(self):
        if not self.ads:
            return []

        values = []
        try:
            raw = self.ads.read(0)  # Single-ended reading from channel 0
            voltage = self.ads.raw_to_v(raw)
            current = self.voltage_current(voltage)
            value = self.sensor_value(current)
            risk = self.calculate_risk(value)

            # Update measurements
            self.vibration_value_measurement.update(value)
            self.risk_measurement.update(risk)

            return values
        except Exception as e:
            print(f"Error in read_async: {e}")
            return []

    async def config_async(self, settings=None):
        try:
            # Initialize I2C
            self.i2c = I2C(
                self.i2c_number,
                scl=Pin(self.scl_pin),
                sda=Pin(self.sda_pin),
                freq=100000,
            )

            # Create ADS object with default settings
            self.ads = ADS1015(
                self.i2c, address=self.addr
            )  # Usar self.addr correctamente

            # Verify that the device responds
            devices = self.i2c.scan()
            if self.addr not in devices:
                print(f"Error: ADS1015 not found at address {hex(self.addr)}")
                return False

            print(
                f"ADS1015 found at address {hex(self.addr)}. Devices on I2C: {devices}"
            )

            # Update configuration if settings are provided
            if settings:
                self.config.update(settings)

            return True
        except Exception as e:
            print(f"Error initializing I2C: {e}")
            return False

    def get_measurements(self):
        return [
            self.vibration_value_measurement,
            self.risk_measurement,
        ]
