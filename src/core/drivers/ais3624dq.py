import time
from machine import I2C


class AIS3624DQ:
    """Driver for STMicroelectronics AIS3624DQ accelerometer"""

    # Possible I2C addresses
    I2C_ADDR_DEFAULT = 0x19
    I2C_ADDR_ALT = 0x18

    # Main registers
    WHO_AM_I = 0x0F
    CTRL_REG1 = 0x20
    CTRL_REG2 = 0x21
    CTRL_REG3 = 0x22
    CTRL_REG4 = 0x23
    STATUS_REG = 0x27
    OUT_X_L = 0x28
    OUT_X_H = 0x29
    OUT_Y_L = 0x2A
    OUT_Y_H = 0x2B
    OUT_Z_L = 0x2C
    OUT_Z_H = 0x2D

    # Interrupt registers
    INT1_CFG = 0x30
    INT1_SRC = 0x31
    INT1_THS = 0x32
    INT1_DURATION = 0x33

    # Range configurations
    RANGE_6G = 0x00  # ±6g
    RANGE_12G = 0x10  # ±12g
    RANGE_24G = 0x30  # ±24g

    # Sampling frequencies
    FREQ_POWER_DOWN = 0x00
    FREQ_1HZ = 0x10
    FREQ_10HZ = 0x20
    FREQ_25HZ = 0x30
    FREQ_50HZ = 0x40
    FREQ_100HZ = 0x50
    FREQ_200HZ = 0x60
    FREQ_400HZ = 0x70

    def __init__(self, i2c, address=I2C_ADDR_DEFAULT):
        """
        Initialize the AIS3624DQ driver

        Args:
            i2c: MicroPython I2C object
            address: I2C address of the sensor (default 0x19)
        """
        self.i2c = i2c
        self.address = address
        self.range_scale = 6.0  # Default scale factor for ±6g

        # Check connection
        if not self._check_device():
            raise RuntimeError("AIS3624DQ not found")

        # Initial configuration
        self._initialize()

    def _check_device(self):
        """Verify if the device is connected"""
        try:
            who_am_i = self._read_register(self.WHO_AM_I)
            return who_am_i == 0x32  # Expected AIS3624DQ ID
        except:
            return False

    def _initialize(self):
        """Basic sensor initialization"""
        # Enable sensor at 100Hz, all axes
        self._write_register(self.CTRL_REG1, 0x57)  # 100Hz, XYZ enabled
        # Configure range to ±6g by default
        self._write_register(self.CTRL_REG4, 0x00)
        time.sleep_ms(10)

    def _read_register(self, reg):
        """Read a register from the sensor"""
        return self.i2c.readfrom_mem(self.address, reg, 1)[0]

    def _write_register(self, reg, value):
        """Write a value to a sensor register"""
        self.i2c.writeto_mem(self.address, reg, bytes([value]))

    def _read_16bit(self, reg_low, reg_high):
        """Read a 16-bit value from two consecutive registers"""
        low = self._read_register(reg_low)
        high = self._read_register(reg_high)
        value = (high << 8) | low
        # Convert to two's complement if necessary
        if value > 32767:
            value -= 65536
        return value

    def set_range(self, range_setting):
        """
        Configure the measurement range

        Args:
            range_setting: RANGE_6G, RANGE_12G, or RANGE_24G
        """
        ctrl_reg4 = self._read_register(self.CTRL_REG4)
        ctrl_reg4 = (ctrl_reg4 & 0xCF) | range_setting
        self._write_register(self.CTRL_REG4, ctrl_reg4)

        # Update scale factor
        if range_setting == self.RANGE_6G:
            self.range_scale = 6.0
        elif range_setting == self.RANGE_12G:
            self.range_scale = 12.0
        elif range_setting == self.RANGE_24G:
            self.range_scale = 24.0

    def set_frequency(self, freq_setting):
        """
        Configure the sampling frequency

        Args:
            freq_setting: One of the FREQ_* constants
        """
        ctrl_reg1 = self._read_register(self.CTRL_REG1)
        ctrl_reg1 = (ctrl_reg1 & 0x0F) | freq_setting
        self._write_register(self.CTRL_REG1, ctrl_reg1)

    def read_raw_acceleration(self):
        """
        Read raw acceleration values from all 3 axes

        Returns:
            tuple: (x_raw, y_raw, z_raw) raw integer values
        """
        x_raw = self._read_16bit(self.OUT_X_L, self.OUT_X_H)
        y_raw = self._read_16bit(self.OUT_Y_L, self.OUT_Y_H)
        z_raw = self._read_16bit(self.OUT_Z_L, self.OUT_Z_H)
        return (x_raw, y_raw, z_raw)

    def read_acceleration(self):
        """
        Read acceleration in g for all 3 axes

        Returns:
            tuple: (x_g, y_g, z_g) acceleration in g
        """
        x_raw, y_raw, z_raw = self.read_raw_acceleration()

        # Convert to g using scale factor
        scale_factor = self.range_scale / 32768.0
        x_g = x_raw * scale_factor
        y_g = y_raw * scale_factor
        z_g = z_raw * scale_factor

        return (x_g, y_g, z_g)

    def is_data_ready(self):
        """
        Check if new data is available

        Returns:
            bool: True if new data is available
        """
        status = self._read_register(self.STATUS_REG)
        return bool(status & 0x08)  # ZYXDA bit

    def power_down(self):
        """Put the sensor in low power mode"""
        self._write_register(self.CTRL_REG1, 0x00)

    def wake_up(self):
        """Wake up the sensor from low power mode"""
        self._write_register(self.CTRL_REG1, 0x57)  # 100Hz, XYZ enabled
        time.sleep_ms(10)

    def get_device_id(self):
        """
        Get the device ID

        Returns:
            int: Device ID (should be 0x32)
        """
        return self._read_register(self.WHO_AM_I)

    def setup_z_high_interrupt(
        self, threshold_g=1.0, duration_ms=10, enable_int1_pin=True
    ):
        """
        Configure interrupt for high event on Z axis

        Args:
            threshold_g: Threshold in g to trigger interrupt (default: 1.0g)
            duration_ms: Minimum event duration in ms (default: 10ms)
            enable_int1_pin: Enable output on INT1 pin (default: True)
        """
        # Calculate threshold value based on current range
        threshold_lsb = int((threshold_g / self.range_scale) * 127)
        threshold_lsb = max(0, min(127, threshold_lsb))  # Limit to valid range

        # Calculate duration based on sampling frequency (approximate)
        # Assuming 100Hz by default, each step = 10ms
        duration_steps = max(1, int(duration_ms / 10))
        duration_steps = min(127, duration_steps)  # Limit to valid range

        # Configure threshold
        self._write_register(self.INT1_THS, threshold_lsb)

        # Configure duration
        self._write_register(self.INT1_DURATION, duration_steps)

        # Configure detection: enable Z axis high (bit 5 = ZHIE)
        self._write_register(self.INT1_CFG, 0x20)

        if enable_int1_pin:
            # Enable interrupt on INT1 pin
            ctrl_reg3 = self._read_register(self.CTRL_REG3)
            ctrl_reg3 |= 0x40  # I1_INT1 bit
            self._write_register(self.CTRL_REG3, ctrl_reg3)

    def clear_interrupt(self):
        """
        Clear interrupt status by reading source register

        Returns:
            int: Value of INT1_SRC register
        """
        return self._read_register(self.INT1_SRC)

    def is_z_high_interrupt(self):
        """
        Check if interrupt was caused by Z axis high event

        Returns:
            bool: True if there's an active Z high interrupt
        """
        int_src = self._read_register(self.INT1_SRC)
        return bool(int_src & 0x20)  # ZH bit

    def disable_interrupts(self):
        """Disable all interrupts"""
        # Clear interrupt configuration
        self._write_register(self.INT1_CFG, 0x00)

        # Disable output on INT1 pin
        ctrl_reg3 = self._read_register(self.CTRL_REG3)
        ctrl_reg3 &= 0xBF  # Clear I1_INT1 bit
        self._write_register(self.CTRL_REG3, ctrl_reg3)
        ctrl_reg3 = self._read_register(self.CTRL_REG3)
        ctrl_reg3 &= 0xBF  # Clear I1_INT1 bit
        self._write_register(self.CTRL_REG3, ctrl_reg3)
