import asyncio
from .sensor import Sensor
from libs.app.measurement import Measurement

try:
    import machine
    import onewire as ow
    import ds18x20 as ds
except ImportError:
    import unix.machine as machine
    import mock.onewire as ow
    import mock.ds18x20 as ds


class DS18X20(Sensor):
    def __init__(self, data_pin):
        super().__init__()
        self.data_pin = data_pin
        self.roms = []

    async def read_async(self):
        if not self.ds:
            return []
        
        try:
            self.ds.convert_temp()
        
            # this delay is necessary for the conversion to take place
            await asyncio.sleep(0.75)
            if self.roms:
                self.measurements[0].update(self.ds.read_temp(self.roms[0]))
        except Exception as e:
            if self.roms:
                self.measurements[0].update(None)



    async def config_async(self, settings=None):
        dat = machine.Pin(self.data_pin)
        self.ds = ds.DS18X20(ow.OneWire(dat))
        self._add_measurement(Measurement(1, f"°C"))
        self.roms = self.ds.scan()
        print("found devices:", self.roms)
        return True if self.roms else False