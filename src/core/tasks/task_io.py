import asyncio
import functools
import sys

from .task_base import TaskBase
from core.board.config import load_config
from core.libs.utils import to_bool, to_int
from core.drivers import MODBUS, WS300
from core.libs import get_local_time
from core.board import Main, IoType, Measurement, Slot, network_manager, ui
from core.board.gui import GUI, UIState, UIEvent
from core.board.pin_out import (
    i2c_1,
    FracttalSensePins as HardwarePins,
)

GENERAL = "general"
REPORTING_PERIOD = "reporting_period"


class IoTask(TaskBase):
    def __init__(self, shield: Main, bluetooth_serials: list[str] = None):
        super().__init__("io", "Read sensors and update display")

        if not shield:
            raise Exception("Shield not set")

        self.last_print_time = 0
        self.shield = shield
        self.values = {}
        self.modbus = None
        self.bluetooth_serials = bluetooth_serials
        self.ws300 = None

    def update_display_hour():
        current_time = get_local_time()
        ui.set_label(
            "date", f"{current_time[0]:04d}-{current_time[1]:02d}-{current_time[2]:02d}"
        )
        ui.set_label("hour", f"{current_time[4]:02d}:{current_time[5]:02d}")

    def update_ui(self):
        if not isinstance(ui, GUI) or ui.state != UIState.MAIN:
            return

        for key, value in self.values.items():
            ui.set_label(key, value)
        rssi = network_manager.get_rssi()
        ui.wifi_status(rssi)
        IoTask.update_display_hour()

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
            position = to_int(measure.get_config("position", default_position))
            label = measure.get_config("label")

            if measure.type in {IoType.FFT_DATA} and to_int(
                measure.get_config("channel")
            ) not in {0, 1}:
                value = measure.get_value()
                value = f"{value[0]:.2f}" if measure.type != IoType.INVALID else "---"
            elif measure.type in {IoType.DI_LOGIC_STATUS, IoType.DI_COUNTER_VALUE}:
                value = (
                    f"{int(measure.get_value())}"
                    if measure.type != IoType.INVALID
                    else "---"
                )
            else:
                value = (
                    f"{measure.get_value():.1f}"
                    if measure.type != IoType.INVALID
                    else "---"
                )

            self.values[f"lbl_{position}"] = label
            self.values[f"value_{position}"] = value

    async def run(self, is_modbus_slave: bool = False):
        print("Starting IO task, configurando shield")
        ui.on_event(UIEvent.CHANGE_STATE, self.update_ui)

        await self.shield.config_async()

        if is_modbus_slave:
            config_txt = load_config()
            modbus_baudrate = int(config_txt["general"].get("modbus_baudrate", 9600))
            self.modbus = MODBUS(
                uart=HardwarePins.modbus_uart,
                i2c=i2c_1,
                i2c_detect_pin=HardwarePins.MODBUS_DETECT_PIN,
                baudrate=modbus_baudrate,
            )

        if len(self.bluetooth_serials) > 0:
            self.ws300 = {}
            for index, serial in enumerate(self.bluetooth_serials):
                self.ws300[index] = WS300()
                for channel, label in enumerate(["batt %", "°C", "x", "y", "z"]):
                    self.shield.add_measurement(
                        Measurement(
                            get_read_value=functools.partial(
                                self.ws300[index].read_async, channel=channel
                            ),
                            label=label,
                            slot=Slot.BLUETOOTH,
                            channel=channel,
                            params=str(serial),
                            max_samples=1,
                            index=(
                                IoType.AI_PHYSICAL_VALUE_F
                                if channel == 0 or channel == 1
                                else IoType.FFT_DATA
                            ),
                        ),
                    )
        else:
            print("No Bluetooth serials configured, skipping WS300 measurements")

        while True:
            try:
                if self.is_suspend_requested():
                    await self.acknowledge_suspend()
                if self.is_resume_requested():
                    self.acknowledge_resume()

                await self.read_io()
                self.update_ui()
            except Exception as e:
                sys.print_exception(e)
                print("Error reading sensors:", e)
            await asyncio.sleep_ms(50)
