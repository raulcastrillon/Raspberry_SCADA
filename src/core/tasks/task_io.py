import asyncio

from .task_base import TaskBase
from core.board.measurement import IoType
from core.drivers import MODBUS
from core.board.config import load_config
from core.board.utils import get_local_time
from core.board.display import PAGE_MAIN, display
from core.board.network import network_manager
from core.board import Board
from core.board.pin_out import (
    i2c_1,
    modem_modbus_uart,
    modbus_detect_pin,
)

GENERAL = "general"
REPORTING_PERIOD = "reporting_period"


class IoTask(TaskBase):
    def __init__(self, shield: Board):
        super().__init__("io", "Read sensors and update display")

        if not shield:
            raise Exception("Shield not set")

        self.allow_print_values = True
        self.last_print_time = 0
        self.shield = shield
        self.print_period = 10
        self.values = {}
        self.sampling_time = -1
        self.sampling_period = 60
        self.modbus = None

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

        for measure in measurements:
            if measure.get_value() is None:
                continue

            position = measure.get_config("position")
            label = measure.get_config("label")
            if measure.type == IoType.DI_LOGIC_STATUS:
                value = f"{int(measure.get_value())}" if measure.type != IoType.INVALID else "---"
            else:
                value = f"{measure.get_value():.1f}" if measure.type != IoType.INVALID else "---"

            self.values[f"lbl_{position}"] = label
            self.values[f"value_{position}"] = value

    async def run(self):
        await self.shield.config_async()
        display.on_page(PAGE_MAIN, self.update_display)
        config = load_config().get(GENERAL, {})

        measurements = self.shield.get_measurements()
        if len(measurements) > 0:
            max_samples = max([m._max_samples for m in measurements])
        else:
            max_samples = 1
        reporting_period = config.get(REPORTING_PERIOD) or 3600
        self.sampling_period = float(reporting_period) / max_samples

        if self.sampling_period < 3:
            self.sampling_period = 3

        print(f"Sampling period: {self.sampling_period}")

        if self.shield.model == "modbus_slave":
            self.modbus = MODBUS(
                uart=modem_modbus_uart,
                i2c=i2c_1,
                i2c_detect_pin=modbus_detect_pin,
            )

        while True:
            try:
                if self.is_suspend_requested():
                    await self.acknowledge_suspend()
                if self.is_resume_requested():
                    self.acknowledge_resume()

                display.read_event()
                await self.read_io()
                if display.current_page == PAGE_MAIN:
                    self.update_display()
            except Exception as e:
                print("Error reading sensors:", e)
            await asyncio.sleep_ms(50)
