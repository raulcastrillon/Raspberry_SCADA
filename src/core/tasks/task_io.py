import asyncio
import functools
import sys

from .task_base import TaskBase
from core.board.config import load_config
from core.libs.utils import to_bool, to_int
from core.drivers import MODBUS, WS300
from core.libs import get_local_time
from core.board import Main, IoType, PAGE_MAIN, Measurement, Slot, display, network_manager
from core.board.pin_out import (
    i2c_1,
    modem_modbus_uart,
    modbus_detect_pin,
)

GENERAL = "general"
REPORTING_PERIOD = "reporting_period"


class IoTask(TaskBase):
    def __init__(self, shield: Main, bluetooth_serials: list[str] = None):
        super().__init__("io", "Read sensors and update display")

        if not shield:
            raise Exception("Shield not set")

        self.allow_print_values = True
        self.last_print_time = 0
        self.shield = shield
        self.values = {}
        self.modbus = None
        self.bluetooth_connected = []
        self.bluetooth_serials = bluetooth_serials
        self.ws300 = WS300()

    def update_display_hour():
        current_time = get_local_time()
        display.label("date", f"{current_time[0]:04d}-{current_time[1]:02d}-{current_time[2]:02d}")
        display.label("hour", f"{current_time[4]:02d}:{current_time[5]:02d}")

    def update_display(self):
        for key, value in self.values.items():
            display.label(key, value)
        rssi = network_manager.get_rssi()
        display.wifi_status(rssi)
        IoTask.update_display_hour()

    def print_values(self):
        if self.allow_print_values:
            from time import time

            current_time = time()
            if current_time >= self.last_print_time + self.print_period:
                self.last_print_time = current_time + self.print_period
                for key, value in self.values.items():
                    print(f"{key}: {value}", end=" ")
                print("")

    async def modbus_slave_send(self, measurements):
        iregister_definitions = {}
        for channel, measure in enumerate(measurements):
            if measure.type == IoType.INVALID:
                continue
            iregister_definitions[f"channel_{channel}"] = {
                "register": channel,
                "len": 1,
                "val": int(measure.value * 100),  # Inicializar con 0
            }
        self.modbus.send_data({"IREGS": iregister_definitions})

    async def read_io(self):
        self.values = {}
        measurements = await self.shield.read_async()

        if self.modbus:
            self.modbus_slave_send(measurements)

        for index, measure in enumerate(measurements):
            if measure.get_value() is None:
                continue

            if not to_bool(measure.get_config("show"), True):
                continue

            default_position = measure.get_config("default_position", index)
            position = measure.get_config("position", default_position)
            position = to_int(position)
            label = measure.get_config("label")

            if measure.type in {IoType.FFT_DATA}:
                value = measure.get_value()
                value = f"{value[0]:.2f}" if measure.type != IoType.INVALID else "---"
            elif measure.type in {IoType.DI_LOGIC_STATUS, IoType.DI_COUNTER_VALUE}:
                value = f"{int(measure.get_value())}" if measure.type != IoType.INVALID else "---"
            else:
                value = f"{measure.get_value():.1f}" if measure.type != IoType.INVALID else "---"

            self.values[f"lbl_{position}"] = label
            self.values[f"value_{position}"] = value

    def ble_scan_done(self, addr_type, addr, name):
        if not addr_type:
            print("❌ No se encontró el dispositivo WS300 ")
            return
        self.ws300.connect(addr_type, addr, self.ble_connection_ready, long_term=True)

    def ble_connection_ready(self) -> dict:
        try:
            print("Configurando WS300...")

            def print_data(label, data):
                print(f"WS300 {label} -> data: {data}")

            self.ws300.setup_for_battery_optimized_connection(print_data)

            for channel, label in enumerate(["bty", "°C", "x", "y", "z"]):
                self.shield.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(self.ws300.read_async, channel=channel),
                        label=label,
                        slot=Slot.BLUETOOTH,
                        channel=channel,
                        params=str("ws300"),
                        max_samples=1,
                    ),
                )

        except Exception as e:
            sys.print_exception(e)
            print(f"❌ Error bluetooth: {e}")

    async def run(self, is_modbus_slave: bool = False):
        print("Starting IO task, configurando shield")
        display.on_page(PAGE_MAIN, self.update_display)

        await self.shield.config_async()

        if is_modbus_slave:
            config_txt = load_config()
            modbus_baudrate = int(config_txt["general"].get("modbus_baudrate", 9600))

            self.modbus = MODBUS(
                uart=modem_modbus_uart,
                i2c=i2c_1,
                i2c_detect_pin=modbus_detect_pin,
                baudrate=modbus_baudrate,
            )

        while True:
            try:
                if self.is_suspend_requested():
                    await self.acknowledge_suspend()
                if self.is_resume_requested():
                    self.acknowledge_resume()

                status = self.ws300.get_connection_status()
                if not status["connected"]:
                    self.ws300.scan(scan_callback=self.ble_scan_done)

                await self.read_io()
                if display.current_page == PAGE_MAIN:
                    self.update_display()
            except Exception as e:
                sys.print_exception(e)
                print("Error reading sensors:", e)
            await asyncio.sleep_ms(50)
