import asyncio
from libs.app.sensor.sensor import Sensor
from machine import I2C, Pin
from ads1x15 import ADS1015

class Analog(Sensor):
    def __init__(self, i2c_number, scl_pin, sda_pin):
        self.i2c_number = i2c_number
        self.scl_pin = scl_pin
        self.sda_pin = sda_pin
        self.i2c = None
        self.ads = None
        self.channels = {
            0: {"gain": 1, "offset": 0, "unit": "unit"},
            1: {"gain": 1, "offset": 0, "unit": "unit"},
            2: {"gain": 1, "offset": 0, "unit": "unit"},
            3: {"gain": 1, "offset": 0, "unit": "unit"}
        }

    def voltage_to_current(self, volts):
        return volts / 150 * 1000  # Convert to mA

    async def read_async(self):
        if not self.ads:
            return []
        
        values = []
        try:
            for channel in range(4):
                raw = self.ads.read(rate=4, channel1=channel)
                volts = self.ads.raw_to_v(raw)
                current = self.voltage_to_current(volts)
                values.append({
                    'value': current,
                    'unit': self.channels[channel]["unit"]
                })
            return values
        except Exception as e:
            print(f"Error reading channels: {e}")
            return []

    async def config_async(self, settings=None):
        try:
            self.i2c = I2C(
                self.i2c_number,
                scl=Pin(self.scl_pin),
                sda=Pin(self.sda_pin),
                freq=100000
            )
            self.ads = ADS1015(self.i2c)
            
            if settings and 'channels' in settings:
                for channel, config in settings['channels'].items():
                    if channel in self.channels:
                        self.channels[channel].update(config)
            
            print("Analog input configured")
            return True
            
        except Exception as e:
            print(f"Error initializing I2C: {e}")
            return False