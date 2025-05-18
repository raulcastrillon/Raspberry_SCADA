import functools
import time

from .config import load_config
from .measurement import IoType, Slot, Measurement
from core.drivers import WS300Reader, scan_for_device
from core.board.pin_out import buzzer

config_txt = load_config()

general_config = config_txt.get("general", {})
bluetooth_serials = []
if general_config["bluetooth"]:
    bluetooth_serials = general_config["bluetooth_serials"].split(",")


class Main:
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
        self.last_buzz_time_ms = 0

    def set_model(self, model):
        self.model = model

    def add_measurement(self, mesurement: Measurement):
        mesurement.set_config("default_position", len(self.measurements))
        self.measurements.append(mesurement)

    def get_measurements(self) -> list[Measurement]:
        return self.measurements

    def on_alarm(self, callback):
        """
        Set the callback function to be called when an alarm is triggered.
        """
        for measurement in self.measurements:
            measurement.on_alarm(callback)

    def get_records(self, average=False) -> list:
        return [measurement.get_record(average) for measurement in self.measurements]

    async def config_async(self):
        raise NotImplementedError

    async def read_async(self) -> list[Measurement]:
        alarm = False

        if (
            len(bluetooth_serials) > len(self.bluetooth_connected)
            and time.ticks_diff(time.ticks_ms(), self.last_scan_time) > self.timeout_ms
        ):
            print("🔍 Buscando dispositivos Bluetooth...")
            await self.bluetooth_connect()

        for measurement in self.measurements:
            await measurement.update()
            if measurement.is_on_alarm():
                alarm = True

        if alarm and time.ticks_diff(time.ticks_ms(), self.last_buzz_time_ms) > 20000:
            self.last_buzz_time_ms = time.ticks_ms()
            buzzer.on()
            time.sleep(0.1)
            buzzer.off()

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
