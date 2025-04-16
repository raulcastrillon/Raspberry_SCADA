# Instantiate the micropyGPS object
import machine
from micropyGPS import MicropyGPS


class Gps(MicropyGPS):
    def __init__(self):
        self.uart = machine.UART(
            2,
            baudrate=9600,
            tx=machine.Pin(20),
            rx=machine.Pin(30),
        )

    def get_data(self):
        self.update(
            chr(self.uart.readchar())
        )  # Note the conversion to to chr, UART outputs ints normally
        return self.gps
