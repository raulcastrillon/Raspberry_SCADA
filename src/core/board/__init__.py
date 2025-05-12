import functools
import json
import time
import aioble
from typing import Callable
from machine import UART, SPI, Pin, I2C
from network import PHY_W5500

from core.board.config import load_config
from core.board.measurement import IoType, Measurement, Source
from core.board.utils import get_utc_time
from core.drivers.ws300 import WS300Device

config = load_config()

# UART configuration
ports = config.get("ports", {})

uart_1 = UART(
    int(ports.get("uart_num_1", 1)),
    baudrate=9600,
    tx=int(ports.get("tx_pin_1", 14)),
    rx=int(ports.get("rx_pin_1", 27)),
)

uart_2 = UART(
    int(ports.get("uart_num_2", 2)),
    baudrate=9600,
    tx=int(ports.get("tx_pin_2", 33)),
    rx=int(ports.get("rx_pin_2", 32)),
)

reset_pin_2 = int(ports.get("reset_pin_2", 2))
reset_pin_15 = int(ports.get("reset_pin_15", 15))

# SPI configuration
reset_pin_0 = int(ports.get("reset_pin_0", 0))
cs_pin_5 = int(ports.get("cs_pin_5", 5))
int_pin_35 = int(ports.get("int_pin_35", 35))

spi_2 = SPI(
    int(ports.get("spi_num_2", 2)),
    baudrate=5000000,
    polarity=0,
    phase=0,
    sck=Pin(int(ports.get("sck_pin_2", 18))),
    mosi=Pin(int(ports.get("mosi_pin_2", 23))),
    miso=Pin(int(ports.get("miso_pin_2", 19))),
)

# I2C configuration
i2c1 = I2C(
    int(ports.get("i2c_number_1", 0)),
    scl=Pin(int(ports.get("scl_pin_1", 22))),
    sda=Pin(int(ports.get("sda_pin_1", 21))),
    freq=100000,
)

i2c2 = I2C(
    int(ports.get("i2c_number_2", 1)),
    scl=Pin(int(ports.get("scl_pin_2", 4))),
    sda=Pin(int(ports.get("sda_pin_2", 25))),
    freq=100000,
)

general = config["general"]
bluetooth_serials = []
if general["bluetooth"]:
    bluetooth_serials = general["bluetooth_serials"].split(",")


class Board:
    """
    Base class for all shields.
    """

    def __init__(self):
        self.measurements: list[Measurement] = []
        self.bluetooth_connected = {}
        self.spi = None
        self.model = None
        timeout_sec = config.get("general", {}).get("timeout_scan", 30)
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
    def get_i2c_1_config(cls):
        return i2c1

    @classmethod
    def get_i2c_2_config(cls):
        return i2c2

    @classmethod
    def get_uart_2_config(cls):
        return uart_2

    @classmethod
    def get_display_config(cls, baudrate=9600, bits=8, parity=None, stop=1) -> dict:
        uart_1.init(baudrate, bits=bits, parity=parity, stop=stop)
        return {
            "uart": uart_1,
            "reset_pin": reset_pin_2,
        }

    @classmethod
    async def get_w5500_config(cls) -> dict:
        return {
            "phy_type": PHY_W5500,
            "spi": spi_2,
            "phy_addr": 1,
            "cs": cs_pin_5,
            "reset": reset_pin_0,
            "int": int_pin_35,
        }

    @classmethod
    async def get_quectel_config(cls) -> dict:
        return {
            "uart": uart_2,
            "reset_pin": reset_pin_15,
            "apn": config.get("lte").get("apn", ""),
            "user": config.get("lte").get("user", ""),
            "password": config.get("lte").get("password", ""),
        }

    async def scan_for_device(self, scan_time_ms=60000, device_name="WS300"):
        """Busca dispositivos BLE con el nombre especificado"""
        self.last_scan_time = time.ticks_ms()
        print(f"🔍 Escaneando dispositivos BLE ({scan_time_ms / 1000}s)...")
        try:
            async with aioble.scan(
                scan_time_ms,
                interval_us=30000,
                window_us=30000,
                active=True,
            ) as scanner:
                async for result in scanner:
                    name = result.name()
                    if name and device_name in name:
                        print(f"✨ Dispositivo encontrado: {name} ({result.device.addr_hex})")
                        return result.device

            print(f"⚠️ No se encontró ningún dispositivo con nombre '{device_name}'")
            return None
        except Exception as e:
            print(f"❌ Error durante el escaneo: {e}")
            return None

    async def bluetooth_connect(self) -> dict:
        try:
            # Buscar y conectar al dispositivo
            device = await self.scan_for_device()
            if not device:
                return

            if device.addr_hex in self.bluetooth_connected:
                print(f"✅ Dispositivo ya conectado: {device.addr_hex}")
                return

            ws300 = WS300Device(device)
            if not await ws300.connect():
                return

            read_config = await ws300.read_config()
            if str(read_config["serial_number"]) in bluetooth_serials:
                print(f"⚠️ Dispositivo autorizado: {read_config['serial_number']}")
                self.bluetooth_connected[device.addr_hex] = read_config["serial_number"]
                self.add_measurement(
                    get_value=functools.partial(ws300.read_async, channel=0),
                    unit="°C",
                    max_value=125,
                    min_value=-55,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                    source=Source.BLUETOOTH,
                    params=str(read_config["serial_number"]),
                )
                self.add_measurement(
                    get_value=functools.partial(ws300.read_async, channel=1),
                    unit="Bty",
                    type=IoType.AI_PHYSICAL,
                    source=Source.BLUETOOTH,
                    params=str(read_config["serial_number"]),
                )
                self.add_measurement(
                    get_value=functools.partial(ws300.read_async, channel=2),
                    unit="x",
                    type=IoType.AI_PHYSICAL,
                    source=Source.BLUETOOTH,
                    params=str(read_config["serial_number"]),
                )
                self.add_measurement(
                    get_value=functools.partial(ws300.read_async, channel=3),
                    unit="y",
                    type=IoType.AI_PHYSICAL,
                    source=Source.BLUETOOTH,
                    params=str(read_config["serial_number"]),
                )
                self.add_measurement(
                    get_value=functools.partial(ws300.read_async, channel=4),
                    unit="z",
                    type=IoType.AI_PHYSICAL,
                    source=Source.BLUETOOTH,
                    params=str(read_config["serial_number"]),
                )
                await ws300.subscribe_notifications(["x", "y", "z"])
            else:
                await ws300.disconnect()
                print(f"✅ Dispositivo no autorizado: {read_config['serial_number']}")

        except Exception as e:
            print(f"❌ Error general: {e}")
