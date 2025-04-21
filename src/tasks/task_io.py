import asyncio
from time import time
from libs.app.config import load_config
from libs.app.utils import get_local_time
from libs.app.display import PAGE_MAIN, display
from libs.app.network import network_manager
from libs.models import BaseModel
from .Task_Base import Task_Base

GENERAL = "general"
REPORTING_PERIOD = "reporting_period"


class IoTask(Task_Base):
    def __init__(self, model: BaseModel):
        super().__init__("io", "Read sensors and update display")

        if not model:
            raise Exception("Model not set")

        self.allow_print_values = True
        self.last_print_time = 0
        self.model = model
        self.print_period = 10
        self.values = {}
        self.sampling_time = -1
        self.sampling_period = 60

    def update_display_hour():
        current_time = get_local_time()
        display.label(
            "date", f"{current_time[0]:04d}-{current_time[1]:02d}-{current_time[2]:02d}"
        )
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

    async def read_io(self):
        self.values = {}
        measurements = await self.model.read_async()

        update_average = self.sampling_time < 0 or time() >= self.sampling_time
        if update_average:
            self.sampling_time = time() + self.sampling_period

        for i, m in enumerate(measurements):
            if update_average:
                self.sampling_time = time() + self.sampling_period
                m.update_average()
            self.values[f"lbl_{i}"] = m.unit
            self.values[f"value_{i}"] = (
                f"{m.value:.1f}" if m.type != m.IoType.INVALID else "---"
            )

    async def io_scan(self):
        try:
            display.read_event()
            await self.read_io()
            if display.current_page == PAGE_MAIN:
                self.update_display()

        except Exception as e:
            print("Error reading sensors:", e)

    async def _set_up_(self):
        await self.model.config_async()
        display.on_page(PAGE_MAIN, self.update_display)

        max_samples = max([m.max_samples for m in self.model.get_measurements()])
        self.sampling_period = (
            float(load_config().get(GENERAL, {}).get(REPORTING_PERIOD, 3600))
            / max_samples
        )
        if self.sampling_period < 3:
            self.sampling_period = 3
        print(f"Sampling period: {self.sampling_period}")

    async def execute(self):
        await self._set_up_()
        while True:
            if self.is_suspend_requested():
                await self.acknowledge_suspend()
            if self.is_resume_requested():
                self.acknowledge_resume()

            await self.io_scan()
            await asyncio.sleep(1)
