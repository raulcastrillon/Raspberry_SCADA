import functools
from core.board import Main, Measurement, Slot
from core.drivers.ais3624dq import AIS3624DQ
from core.board.pin_out import i2c_1


class ShieldMobile(Main):
    def __init__(self):
        super().__init__()
        self.ais3624dq = None

    async def config_async(self):
        """
        Configure the mobile shield.
        """
        try:
            self.ais3624dq = AIS3624DQ(i2c_1, address=AIS3624DQ.I2C_ADDR_DEFAULT)
            print("AIS3624DQ initialized successfully")

            # Add measurement for Z-axis acceleration
            self.add_measurement(
                Measurement(
                    get_read_value=functools.partial(self._read_z_acceleration),
                    label="g",
                    slot=Slot.IO_ANALOG,
                    channel=2,  # Z-axis channel
                    max_value=24.0,  # Maximum possible range
                    min_value=-24.0,  # Minimum possible range
                ),
            )
        except RuntimeError as e:
            print(f"Error initializing AIS3624DQ: {e}")
            self.ais3624dq = None

    async def _read_z_acceleration(self, **kwargs):
        """Read Z-axis acceleration value"""
        if self.ais3624dq is not None:
            x_g, y_g, z_g = self.ais3624dq.read_acceleration()
            return z_g
        return 0.0


shield_mobile = ShieldMobile()
