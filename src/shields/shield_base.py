from typing import Callable
import json
from machine import UART, SPI, Pin
from network import PHY_W5500

from core.board.config import load_config, update_config
from core.board.measurement import IoType, Measurement
from core.board.utils import get_utc_time


class ShieldBase:
    """
    Base class for all shields.
    """

    spi = None
    uart = None
    uart_display = None
    measurements: list[Measurement] = []

    def __init__(self):
        self.measurements = []
        self.spi = None
        self.model = None

    def set_model(self, model):
        self.model = model

    def get_config(self, channel, label, params=""):
        config = load_config()
        record = config.get(f"record_{channel}", None)
        if record is None:
            record = {
                "channel": channel,
                "label": label,
                "alarmt": 2,
                "alarmh": None,
                "alarml": None,
                "gain": 1,
                "offset": 0,
                "params": params,
            }
            update_config(f"record_{channel}", record)
        return record

    def add_measurement(
        self,
        get_value: Callable[[str], None],
        channel: int = "1",
        unit: str = "",
        type: IoType = IoType.AI_PHYSICAL,
        max_samples: int = 100,
        io_samples: int = 5,
        max_value: float | None = None,
        min_value: float | None = None,
        low_threshold: float | None = None,
        high_threshold: float | None = None,
        error_timeout=5,
    ) -> None:
        self.measurements.append(
            Measurement(
                get_value=get_value,
                channel=channel,
                unit=unit,
                type=type,
                max_samples=max_samples,
                io_samples=io_samples,
                max_value=max_value,
                min_value=min_value,
                low_threshold=low_threshold,
                high_threshold=high_threshold,
                error_timeout=error_timeout,
            )
        )

    def get_measurements(self) -> list[Measurement]:
        return self.measurements

    def to_json(self, is_manual=False) -> dict:
        utc = get_utc_time()
        data = {
            "time": (f"{utc[0]:04d}-{utc[1]:02d}-{utc[2]:02d}T{utc[4]:02d}:{utc[5]:02d}:{utc[6]:02d}Z"),
            "measurements": [
                [m.channel, m.type, m.value if is_manual else m.average()]
                for m in self.measurements
                if m.type is not IoType.INVALID
            ],
        }
        return json.dumps(data)

    async def config_async(self):
        raise NotImplementedError

    def raw_to_value(
        self,
        value,
        min_input=4,
        max_output=20,
        min_scale=0.0,
        max_scale=250.0,
    ):
        if value < min_input:
            return min_scale
        elif value > max_output:
            return max_scale
        else:
            return min_scale + (value - min_input) * ((max_scale - min_scale) / (max_output - min_input))

    async def read_async(self) -> list[Measurement]:
        for measurement in self.measurements:
            await measurement.update()
        return self.measurements

    @classmethod
    async def get_display_config(cls) -> None:
        """
        Get the display configuration.
        """
        display_config = load_config().get("display", {})
        uart_num = int(display_config.get("uart_num", 1))
        tx_pin = int(display_config.get("tx_pin", 14))
        rx_pin = int(display_config.get("rx_pin", 27))
        reset_pin = int(display_config.get("reset_pin", 2))

        cls.uart_display = UART(
            uart_num,
            tx_pin,
            rx_pin,
            baudrate=9600,
        )
        return {
            "uart": cls.uart_display,
            "reset": Pin(reset_pin, Pin.OUT),
        }

    @classmethod
    async def get_w5500_config(cls) -> None:
        """
        Get the W5500 configuration.
        """
        # W5500
        w5500 = load_config().get("w5500", {})
        sck_pin = int(w5500.get("sck_pin", 18))
        mosi_pin = int(w5500.get("mosi_pin", 23))
        miso_pin = int(w5500.get("miso_pin", 19))
        rst_pin = int(w5500.get("rst_pin", 0))
        cs_pin = int(w5500.get("cs_pin", 5))
        int_pin = int(w5500.get("int_pin", 35))

        cls.spi = SPI(
            int(w5500.get("spi_num", 2)),
            baudrate=5000000,
            polarity=0,
            phase=0,
            sck=Pin(sck_pin),
            mosi=Pin(mosi_pin),
            miso=Pin(miso_pin),
        )

        return {
            "phy_type": PHY_W5500,
            "spi": cls.spi,
            "phy_addr": 1,
            "cs": cs_pin,
            "reset": rst_pin,
            "int": int_pin,
        }

    @classmethod
    async def get_quectel_config(cls) -> None:
        """
        Get the UART configuration.
        """
        lte_config = load_config().get("lte_ppp")
        uart_num = int(lte_config.get("uart_num", 2))
        baudrate = int(lte_config.get("baudrate", 115200))
        tx_pin = int(lte_config.get("tx_pin", 33))
        rx_pin = int(lte_config.get("rx_pin", 32))
        rst_pin = int(lte_config.get("rst_pin", 15))

        cls.uart = UART(
            uart_num,
            tx_pin,
            rx_pin,
            baudrate,
        )

        return {
            "uart": cls.uart,
            "reset": Pin(rst_pin, Pin.OUT),
        }
