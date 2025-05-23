# tca9539.py
class TCA9539:
    REG_INPUT_PORT_0 = 0x00
    REG_INPUT_PORT_1 = 0x01
    REG_OUTPUT_PORT_0 = 0x02
    REG_OUTPUT_PORT_1 = 0x03
    REG_POL_INV_PORT_0 = 0x04
    REG_POL_INV_PORT_1 = 0x05
    REG_CONFIG_PORT_0 = 0x06
    REG_CONFIG_PORT_1 = 0x07

    def __init__(self, i2c, address=0x74):
        self.i2c = i2c
        self.address = address

    def detect(self):
        try:
            self.i2c.readfrom_mem(self.address, 0x00, 1)
            print("TCA9539 responde correctamente.")
            return True
        except OSError:
            print("No se puede comunicar con el TCA9539.")
            return False

    def _read_u8(self, reg):
        return self.i2c.readfrom_mem(self.address, reg, 1)[0]

    def _write_u8(self, reg, val):
        self.i2c.writeto_mem(self.address, reg, bytes([val]))

    def read_input(self):
        """Return a 16-bit value representing input states."""
        low = self._read_u8(self.REG_INPUT_PORT_0)
        high = self._read_u8(self.REG_INPUT_PORT_1)
        return (high << 8) | low

    def read_output(self):
        """Return a 16-bit value representing output states."""
        low = self._read_u8(self.REG_OUTPUT_PORT_0)
        high = self._read_u8(self.REG_OUTPUT_PORT_1)
        return (high << 8) | low

    def write_output(self, value):
        """Set the output state of all 16 pins."""
        self._write_u8(self.REG_OUTPUT_PORT_0, value & 0xFF)
        self._write_u8(self.REG_OUTPUT_PORT_1, (value >> 8) & 0xFF)

    def set_pin(self, pin, value):
        """Set a single pin (0-15) to high (1) or low (0)."""
        if not 0 <= pin <= 15:
            raise ValueError("Pin must be 0-15")
        current = self.read_output()
        if value:
            current |= 1 << pin
        else:
            current &= ~(1 << pin)
        self.write_output(current)

    def configure_pin(self, pin, mode):
        """Configure a pin as input (1) or output (0)."""
        if not 0 <= pin <= 15:
            raise ValueError("Pin must be 0-15")
        reg = self.REG_CONFIG_PORT_0 if pin < 8 else self.REG_CONFIG_PORT_1
        shift = pin % 8
        current = self._read_u8(reg)
        if mode:
            current |= 1 << shift
        else:
            current &= ~(1 << shift)
        self._write_u8(reg, current)

    def get_input_pin(self, pin):
        """Return the value (0 or 1) of the specified input pin (0-15)."""
        if not 0 <= pin <= 15:
            raise ValueError("Pin must be 0-15")
        if pin == 8 or pin == 9:
            raise ValueError("Pin 8 and 9 are not available for input")

        if pin > 9:
            pin -= 2

        inputs = self.read_input()
        return (inputs >> pin) & 1
