from pcnt import PCNT
from machine import Pin
from core.libs import params_to_array


class DigitalInput:
    def __init__(self, num_pin, is_counter=False):
        super().__init__()
        self.num_pin = num_pin
        self.is_counter = is_counter
        if is_counter:
            self.pin = PCNT(num_pin)
        else:
            self.pin = Pin(num_pin, Pin.IN)

    def set_work_pin(self, is_counter, invert=0):
        if is_counter:
            if not self.is_counter:
                self.is_counter = True
                self.pin = PCNT(self.num_pin)
            return

        if self.is_counter:
            self.is_counter = False
            self.pin = Pin(self.num_pin, Pin.IN)

    async def read_async(self, config={}):
        parameters = params_to_array(
            config.get("params", ""),
            [0, 0],
        )
        is_counter = bool(parameters[0])
        invert = bool(parameters[1])

        self.set_work_pin(is_counter, invert)

        if self.is_counter:
            # If the pin is configured as a counter, return the count
            return self.pin.value()

        return not self.pin.value() if invert and not is_counter else self.pin.value()

