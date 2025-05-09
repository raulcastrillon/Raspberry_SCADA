from machine import Pin


class DigitalInput:
    def __init__(self, pin):
        super().__init__()
        self.pin = Pin(pin, Pin.IN)

    async def read_async(self, config=None):
        return self.pin.value()
