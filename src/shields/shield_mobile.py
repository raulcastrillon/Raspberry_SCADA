import functools
from core.board import Main, Measurement, Slot
from core.drivers.ais3624dq import AIS3624DQ
from core.drivers.time_driver import TimeDriver
from core.board.pin_out import i2c_1, MobilePins


class ShieldMobile(Main):
    def __init__(self):
        super().__init__()
        self.ais3624dq = None
        self.time_driver = None

    async def config_async(self):
        """
        Configure the mobile shield.
        """
        try:
            self.ais3624dq = AIS3624DQ(i2c_1, address=AIS3624DQ.I2C_ADDR_DEFAULT)
            print("AIS3624DQ initialized successfully")
        except Exception as e:
            print(f"Error initializing AIS3624DQ: {e}")
            self.ais3624dq = None

        try:
            self.status_pin = MobilePins.status_pin

            # Create TimeDriver wrapper to track elapsed time when status pin is high
            self.time_driver = TimeDriver(
                wrapped_driver=self,  # Wrap self to use read method
                threshold_value=0.5,  # For a digital input any threshold lesser than 1 works
                storage_path="shield_mobile_timing",
                save_interval_ms=30000,  # Save every 30 seconds during active sessions
            )
            print("TimeDriver wrapper initialized successfully")

            if self.ais3624dq:
                # Add measurement for Z-axis acceleration
                self.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(self._read_z_acceleration),
                        label="g",
                        slot=Slot.IO_ANALOG,
                        channel=0,  # Z-axis channel
                        max_value=24.0,  # Maximum possible range
                        min_value=-24.0,  # Minimum possible range
                    ),
                )

            # Add measurement for elapsed time above threshold
            self.add_measurement(
                Measurement(
                    get_read_value=functools.partial(self._read_elapsed_time),
                    label="s",  # seconds
                    slot=Slot.IO_ANALOG,
                    channel=1,
                    min_value=0.0,
                ),
            )
        except RuntimeError as e:
            print(f"Error initializing: {e}")
            self.ais3624dq = None
            self.time_driver = None

    def read(self):
        """Read method for TimeDriver to wrap - returns status_pin value"""
        return self.status_pin.value()

    async def _read_z_acceleration(self, **kwargs):
        """Read Z-axis acceleration value"""
        if self.ais3624dq is not None:
            x_g, y_g, z_g = self.ais3624dq.read_acceleration()
            return z_g
        return 0.0

    async def _read_elapsed_time(self, **kwargs):
        """Read elapsed time above threshold from TimeDriver"""
        if self.time_driver is not None:
            # Call read() to update the TimeDriver state
            self.time_driver.read()
            # Return elapsed time in hours
            return self.time_driver.get_elapsed_time() / 3600
        return 0.0


shield_mobile = ShieldMobile()
