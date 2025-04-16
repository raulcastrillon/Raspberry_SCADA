import asyncio
from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15  import ADS1015  # Import from the correct path

class Vibration(Sensor):
    """Vibration sensor using ADS1015 for 4-20mA measurements"""

    def __init__(self, i2c_number, scl_pin, sda_pin):
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.i2c = None
        self.ads = None
        
        # Sensor configuration
        self.config = {

            "gain": 1.5875,        # Default gain for current conversion
            "offset": -6.35,       # Default offset for current conversion
        }

    def voltage_current(self, volts):
        """Convert voltage to current in the 4-20mA range"""
        # Assuming a 150 ohm resistor for 4-20mA conversion
        current = volts / 150 * 1000  # Convert to mA
        return current
    
    def sensor_value(self, measurement_current):
        """Calculate the physical value using the corrected current"""
        value = measurement_current * self.config["gain"] + self.config["offset"]
        return value

    async def read_async(self):
        """Read sensor data asynchronously"""
        if not self.ads:
            return []
        
        values = []
        try:
            # Read raw value directly
            raw = self.ads.read(0)  # Single-ended reading from channel 0
            
            if raw is not None:
                # Convert to voltage
                voltage = self.ads.raw_to_v(raw)
                
                # Convert to current
                current = self.voltage_current(voltage)

                # Calculate physical value
                value = self.sensor_value(current)
                             
                # Record values
                values.append(self._build_measurement(value, "mm/s"))
                
                # Detailed debug log
                print(f"Raw: {raw}, Voltage: {voltage:.3f}V, Current: {current:.3f}mA, Value: {value:.3f}  mm/s")
            else:
                print("Error: Unable to read ADC")
                
            return values
        except Exception as e:
            print(f"Error in read_async: {e}")
            return []

    async def config_async(self, settings=None):
        """Configure the sensor asynchronously"""
        try:
            # Initialize I2C
            self.i2c = I2C(
                self.i2c_number,
                scl=Pin(self.scl_pin),
                sda=Pin(self.sda_pin),
                freq=100000
            )
            
            # Create ADS object with default settings
            self.ads = ADS1015(self.i2c)
            
            # Verify that the device responds
            devices = self.i2c.scan()
            if 0x48 not in devices:
                print("Error: ADS1015 not found at address 0x48")
                return False
                
            print(f"ADS1015 found at address 0x48. Devices on I2C: {devices}")
            
            # Update configuration if settings are provided
            if settings:
                self.config.update(settings)
                
            return True
        except Exception as e:
            print(f"Error initializing I2C: {e}")
            return False