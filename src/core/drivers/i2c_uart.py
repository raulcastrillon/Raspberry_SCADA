from machine import Pin, I2C
from sc16is752 import SC16IS752


class I2CUart(SC16IS752):
    """
    I2C UART class for SC16IS752 that emulates MicroPython's UART interface
    """

    def __init__(
        self,
        i2c_number,
        scl_pin,
        sda_pin,
        addr=72,
        baudrate=9600,
        bits=8,
        stop=1,
        parity=None,
        timeout=0,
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
        i2c = I2C(
            i2c_number,
            scl=scl_pin,
            sda=sda_pin,
            freq=100000,
        )

        self.devices = i2c.scan()
        print("SC16IS752 I2C devices found:", self.devices)
        if addr in self.devices:
            try:
                # El SC16IS752 requiere que los registros estén precedidos por una "canalización"
                # por defecto canal A (0x00 << 3 = 0x00)
                REG_ID = 0x0F
                channel = 0  # Canal A = 0, canal B = 1
                command_byte = ((REG_ID & 0x1F) << 3) | (channel << 1)

                # Escribir el byte de comando (registro a leer)
                i2c.writeto(addr, bytes([command_byte]))

                # Leer el valor del registro
                value = i2c.readfrom(addr, 1)[0]
                print("Valor del registro ID:", hex(value))

                if value == 0xFC:
                    print(f"SC16IS752 detectado en addr: {addr}")
                else:
                    self.devices = None
                    print("No se detectó el SC16IS752")
                    return
            except Exception:
                self.devices = None
                print("No se detectó el SC16IS752")
                return
        else:
            self.devices = None
            print("No se detectó el SC16IS752")
            return

        # Crystal frequency is 14.7456 MHz (14745600 Hz)
        xtal = 14745600
        prescaler = 1
        divisor = int((xtal / prescaler) / (baudrate * 16))
        self.uart = SC16IS752(i2c, addr, 0)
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
