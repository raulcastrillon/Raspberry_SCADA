import functools
import json
import time
from typing import Callable
from machine import Pin

from core.board.config import load_config
from core.board.measurement import IoType, Measurement, Source
from core.board.utils import get_utc_time
from core.drivers.ws_300 import WS300Reader, scan_for_device
from core.board.pin_out import modbus_detect_pin

config_txt = load_config()

general_config = config_txt.get("general", {})
bluetooth_serials = []
if general_config["bluetooth"]:
    bluetooth_serials = general_config["bluetooth_serials"].split(",")


class Board:
    """
    Base class for all shields.
    """

    def __init__(self):
        self.measurements: list[Measurement] = []
        self.wait_for_bluetooth = False
        self.bluetooth_connected = {}
        self.spi = None
        self.model = None
        timeout_sec = general_config.get("timeout_scan", 30)
        self.last_scan_time = 0
        self.timeout_ms = int(timeout_sec) * 1000

    def set_model(self, model):
        self.model = model

    def add_measurement(
        self,
        get_value: Callable[[str], None],
        unit: str = "",
        type: IoType = IoType.AI_PHYSICAL,
        max_samples: int = 100,
        io_samples: int = 5,
        max_value: float | None = None,
        min_value: float | None = None,
        low_threshold: float | None = None,
        high_threshold: float | None = None,
        error_timeout=5,
        source=0,
        params="",
    ) -> None:
        self.measurements.append(
            Measurement(
                get_value=get_value,
                channel=len(self.measurements),
                unit=unit,
                type=type,
                max_samples=max_samples,
                io_samples=io_samples,
                max_value=max_value,
                min_value=min_value,
                low_threshold=low_threshold,
                high_threshold=high_threshold,
                error_timeout=error_timeout,
                source=source,
                params=params,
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
        if (
            len(bluetooth_serials) > len(self.bluetooth_connected)
            and time.ticks_diff(time.ticks_ms(), self.last_scan_time) > self.timeout_ms
        ):
            print("🔍 Buscando dispositivos Bluetooth...")
            await self.bluetooth_connect()

        for measurement in self.measurements:
            await measurement.update()

        return self.measurements

    @classmethod
    def get_modbus_config(cls):
        is_i2c = Pin(modbus_detect_pin, Pin.IN)
        return {
            "uart": None if is_i2c else Board.get_uart_2_config(),
            "i2c": cls.get_i2c_1_config() if is_i2c.value() else None,
            "addr": 72,
            "slave_addr": None,
        }

    async def bluetooth_connect(self) -> dict:
        try:
            if self.wait_for_bluetooth:
                print("🔄 Esperando conexión Bluetooth...")
                return

            self.wait_for_bluetooth = True
            self.last_scan_time = time.ticks_ms()
            # Buscar y conectar al dispositivo
            device, serial = await scan_for_device(serials=bluetooth_serials)
            if not device:
                self.wait_for_bluetooth = False
                return

            if serial in self.bluetooth_connected:
                print(f"✅ Dispositivo ya conectado: {serial}")
                self.wait_for_bluetooth = False
                return

            ws300 = WS300Reader(device)
            if not await ws300.connect():
                self.wait_for_bluetooth = False
                return

            self.bluetooth_connected[serial] = True

            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=0),
                unit="°C",
                max_value=125,
                min_value=-55,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
                source=Source.BLUETOOTH,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=1),
                unit="Bty",
                type=IoType.AI_PHYSICAL,
                source=Source.BLUETOOTH,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=2),
                unit="x",
                type=IoType.AI_PHYSICAL,
                source=Source.BLUETOOTH,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=3),
                unit="y",
                type=IoType.AI_PHYSICAL,
                source=Source.BLUETOOTH,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=4),
                unit="z",
                type=IoType.AI_PHYSICAL,
                source=Source.BLUETOOTH,
                params=str(serial),
            )
            self.wait_for_bluetooth = False

        except Exception as e:
            print(f"❌ Error general: {e}")
            self.wait_for_bluetooth = False
