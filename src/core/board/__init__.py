import functools
import json
import time

from core.board.config import load_config
from core.board.measurement import IoType, Measurement, Slot
from core.board.utils import get_utc_time
from core.drivers.ws_300 import WS300Reader, scan_for_device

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

    def add_measurement(self, mesurement: Measurement):
        mesurement.set_config("position", len(self.measurements))
        self.measurements.append(mesurement)

    def get_measurements(self) -> list[Measurement]:
        return self.measurements

    def to_json(self, average=False) -> dict:
        utc = get_utc_time()
        data = {
            "time": (f"{utc[0]:04d}-{utc[1]:02d}-{utc[2]:02d}T{utc[4]:02d}:{utc[5]:02d}:{utc[6]:02d}Z"),
            "records": [measurement.get_record(average) for measurement in self.measurements],
        }
        return json.dumps(data)

    async def config_async(self):
        raise NotImplementedError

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
                unit="Bty",
                slot=Slot.BLUETOOTH,
                channel=0,
                type=IoType.AI_PHYSICAL,
                params=str(serial),
            )

            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=1),
                unit="°C",
                max_value=125,
                min_value=-55,
                max_samples=100,
                io_samples=5,
                slot=Slot.BLUETOOTH,
                channel=1,
                type=IoType.AI_PHYSICAL,
                params=str(serial),
            )

            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=2),
                unit="x",
                slot=Slot.BLUETOOTH,
                channel=2,
                type=IoType.AI_PHYSICAL,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=3),
                unit="y",
                slot=Slot.BLUETOOTH,
                channel=3,
                type=IoType.AI_PHYSICAL,
                params=str(serial),
            )
            self.add_measurement(
                get_value=functools.partial(ws300.read_async, channel=4),
                unit="z",
                slot=Slot.BLUETOOTH,
                channel=4,
                type=IoType.AI_PHYSICAL,
                params=str(serial),
            )
            self.wait_for_bluetooth = False

        except Exception as e:
            print(f"❌ Error general: {e}")
            self.wait_for_bluetooth = False
