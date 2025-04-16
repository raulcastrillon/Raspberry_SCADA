import asyncio
from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15  import ADS1015  

class Ultrasound(Sensor):
    """Ultrasound sensor using ADS1015 for level measurement"""

    def __init__(self, i2c_number, scl_pin, sda_pin):
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.i2c = None
        self.ads = None
        
        # Calibration constants
        self.config = {
            "offset": 0.25,    # Offset in meters
            "gain": 6.89,      # Gain factor
            "altura": 7,       # Tank height in meters (default)
            "area": 14         # Tank area in square meters
        }

    async def read_async(self):
        if not self.ads:
            return []
        
        values = []
        try:
            raw = self.ads.read(rate=4, channel1=0)  # Read channel 0
            if raw is not None:
                voltage = self.ads.raw_to_v(raw)
                # Calculate distance from sensor to liquid
                distance = (voltage * self.config["gain"]) + self.config["offset"]
                
                # If no height configured, use direct distance
                if self.config["altura"] == 0:
                    level = distance
                else:
                    # Otherwise calculate level relative to height
                    level = max(0, min(self.config["altura"], 
                                     self.config["altura"] - distance))
                
                # Calculate volume with validated level
                volume = level * self.config["area"]
                
                values.append(self._build_measurement(level, "m"))
                values.append(self._build_measurement(volume, "m³"))
                
                print(f"Raw: {raw}, V: {voltage:.3f}V -> Dist: {distance:.3f}m -> "
                      f"Level: {level:.3f}m -> Vol: {volume:.3f}m³")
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