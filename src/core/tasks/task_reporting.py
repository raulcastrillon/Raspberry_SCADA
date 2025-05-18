import asyncio
import functools
import json
import os
import time
from core.libs.utils import to_int
import machine

from core.libs import get_utc_json
from .task_base import TaskBase
from core.board import Main, display, load_config
from core.board.display import BTN_SEND_DATA
from core.libs.client_server import publish
from core.board.pin_out import mac


class TaskReporting(TaskBase):
    def __init__(self, shield: Main | None = None):
        super().__init__("TaskReporting", "Handle Reporting")
        self.shield = shield
        self.shield.on_alarm(self.send_data)

        config_txt = load_config()

        general = config_txt.get("general", {})
        self.reporting_period = to_int(general.get("reporting_period", 60)) * 1000
        self.last_reporting_time_ms = 0

    def send_data(self, average=False, event=128):
        chip_id = machine.unique_id()
        os_name = os.uname()
        data = {
            "PE": event,
            "MAC": mac,
            "UID": f"{os_name.machine}/{chip_id.hex()}",
            "TIME": get_utc_json(),
            "Record": self.shield.get_records(average),
        }
        print("send: ", data)
        success = publish(data)
        if success:
            self.last_reporting_time_ms = time.ticks_ms()

    def check_periodic_data(self):
        if time.ticks_diff(time.ticks_ms(), self.last_reporting_time_ms) > self.reporting_period:
            self.send_data(average=True)

    async def run(self):
        self.shield.on_alarm(self.send_data)
        display.on_button(
            BTN_SEND_DATA,
            functools.partial(self.send_data, average=True),
        )

        while True:
            if self.is_suspend_requested():
                await self.acknowledge_suspend()
            if self.is_resume_requested():
                self.acknowledge_resume()

            self.check_periodic_data()
            await asyncio.sleep(2)
