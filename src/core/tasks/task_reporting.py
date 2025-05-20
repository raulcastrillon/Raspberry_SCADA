import asyncio
import functools
import os
import time

from core.libs.rtc import is_timed_out
import machine


from .task_base import TaskBase
from core.board import Main, display, load_config, update_config
from core.libs import get_utc_json
from core.libs.utils import to_int
from core.board.display import BTN_SEND_DATA
from core.libs.client_server import ClientServer
from core.board.pin_out import mac


class TaskReporting(TaskBase):
    def __init__(self, shield: Main | None = None):
        super().__init__("TaskReporting", "Handle Reporting")
        self.shield = shield
        self.shield.on_alarm(self.send_data)
        self.client_server = ClientServer(self.on_message)

        config_txt = load_config()
        general = config_txt.get("general", {})
        self.reporting_period_ms = to_int(general.get("reporting_period"), 3600) * 1000
        self.last_reporting_time_ms = 0

    def on_message(self, message):
        if message.get("PE") == 129:
            config_txt = load_config()
            if "general" in message:
                new_general = message["general"]
                config_txt["general"].update(new_general)
                self.reporting_period_ms = to_int(config_txt["general"].get("reporting_period"), 3600) * 1000
                update_config(config_txt)
                print("Configuration updated")

        return {"success": True, "error": None, "log": {}}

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
        success = self.client_server.publish(data)
        if success:
            print("Data sent successfully")
            self.last_reporting_time_ms = time.ticks_ms()

    def check_periodic_data(self):
        if is_timed_out(self.last_reporting_time_ms, self.reporting_period_ms):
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
            await asyncio.sleep(1)
            self.client_server.polling()
            await asyncio.sleep(1)
