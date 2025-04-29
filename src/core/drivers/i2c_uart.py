from machine import Pin, I2C
from sc16is752 import SC16IS752


class I2CUart(SC16IS752):
    """
    I2C UART class for SC16IS752 that emulates MicroPython's UART interface
    """

    def __init__(
        self,
        baudrate=9600,
        bits=8,
        parity=None,
        stop=1,
        timeout=0,
        i2c=None,
        address=72,
    ):
        """
        Initialize the I2C UART class with MicroPython UART-like parameters.

        :param baudrate: Communication baudrate
        :param i2c: I2C object, if None a default one will be created
        :param address: I2C address of the SC16IS752
        :param bits: Number of bits per character (5-8)
        :param parity: Parity: None (default), 0 (even) or 1 (odd)
        :param stop: Number of stop bits (1 or 2)
        :param timeout: Timeout in milliseconds for read operations
        """
        if i2c is None:
            i2c = I2C(
                0,
                scl=Pin(22, pull=Pin.PULL_UP),
                sda=Pin(21, pull=Pin.PULL_UP),
                freq=100000,
            )

        self.devices = i2c.scan()
        if address in self.devices:
            print(f"SC16IS752 detectado en addr: {address}")
        else:
            self.devices = None
            return

        # Crystal frequency is 14.7456 MHz (14745600 Hz)
        xtal = 14745600
        prescaler = 1
        divisor = int((xtal / prescaler) / (baudrate * 16))
        self.uart = SC16IS752(i2c, address, 0)
        self.uart.FIFOEnable(1)
        self.uart.SetBaudrate(divisor)

        self.uart.SetLine(bits, parity if parity else 0, stop)
        self.uart.flush()
        self.timeout = timeout

    # UART compatibility methods
    def read(self, nbytes=None):
        """Read characters. If nbytes is specified then read at most that many bytes."""
        if nbytes is None:
            nbytes = self.uart.available()
        data = bytearray()
        while nbytes > 0:
            char = self.uart.read_byte()
            if char:
                data.extend(char)
                nbytes -= 1
            else:
                break
        return data

    def readinto(self, buf, nbytes=None):
        """Read bytes into the buf. If nbytes is specified then read at most that many bytes."""
        data = self.read(nbytes or len(buf))
        if data:
            for i, b in enumerate(data):
                if i < len(buf):
                    buf[i] = b
            return len(data)
        return 0

    def readline(self):
        """Read a line, ending in a newline character."""
        result = bytearray()
        start_time = None
        if self.timeout > 0:
            import time

            start_time = time.ticks_ms()

        while True:
            if self.uart.available():
                char = self.uart.read_byte()
                if not char:
                    # Check timeout
                    if self.timeout > 0 and time.ticks_diff(time.ticks_ms(), start_time) >= self.timeout:
                        break
                    continue

                result.extend(char)
                if char == b"\n":
                    break

        return result

    def write(self, buf):
        """Write the buffer of bytes to the bus."""
        if isinstance(buf, bytearray):
            # If the data is a bytes object, convert it to a bytearray
            buf = bytes(buf)
        return self.uart.write(buf)

    def deinit(self):
        """Deinitialize the UART bus."""
        # No direct equivalent in SC16IS752, but we can reset
        self.uart.ResetDevice()

    def any(self):
        """Returns an integer counting the number of characters that can be read without blocking."""
        return self.uart.available()

    def flush(self):
        """Flush the transmit and receive buffers."""
        self.uart.flush()

    def sendbreak(self):
        """Send a break condition on the bus."""
        self.uart.SetBreak(1)
        import time

        time.sleep_ms(10)
        self.uart.SetBreak(0)
