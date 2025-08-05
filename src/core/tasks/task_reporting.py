import asyncio
import os
import time
import machine

from .task_base import TaskBase
from core.drivers import DigitalInput
from core.libs.rtc import (
    is_timed_out,
    update_ntp_time,
    get_utc_json,
    get_timestamp,
    datetime_str_from_timestamp,
    is_rtc_set,
    get_elapsed_until_rtc_set,
)

from core.board import Main, display, load_config
from core.libs import PersistentQueue, PersistentData
from core.libs.utils import to_int
from core.board.display import BTN_SEND_DATA
from core.libs.client_server import ClientServer
from core.board.pin_out import mac
from core.board.config import flat_config_update, get_flat_config


class TaskReporting(TaskBase):
    HEATBEAT_TIME_MS = 1800000  # 30 minutes
    QUEUE_TIMEOUT_MS = 120000  # 2 minutes
    ELAPSED_TIME_STORE_INTERVAL_MS = 300000  # 5 minutes

    def __init__(self, shield: Main | None = None):
        super().__init__("TaskReporting", "Handle Reporting")
        self.queue = PersistentQueue("reporting")
        self.elapsed_time_before_rtc_set = PersistentData("time_before_rtc_set")
        self.queue_rtc_data = PersistentQueue("rtc_data")
        self.is_rtc_data_updated = False
        self.remove_rtc_data_in_next_valid_data = True
        self.offset_elapsed_time = None

        self.shield = shield
        self.shield.on_alarm(self.on_publish)
        self.client_server = ClientServer(self.on_message)

        config_txt = load_config()
        general = config_txt.get("general", {})
        self.reporting_period_ms = to_int(general.get("reporting_period"), 3600) * 1000
        self.last_heartbeat_time_ms = time.ticks_ms()
        self.last_reporting_time_ms = (
            self.reporting_period_ms - 120000
        ) * -1  # 2 minutes before the next reporting period
        self._on_start_update_process = None  # Callback para actualizar el firmware
        self.queue_non_empty_start_time = None  # Track when queue became non-empty
        self.last_elapsed_time_store_ms = (
            time.ticks_ms()
        )  # track last elapsed time store

        # Initialize the offset elapsed time
        offset = self.elapsed_time_before_rtc_set.get_latest()
        self.offset_elapsed_time = 0 if offset is None else offset["time"]

    def on_message(self, message):
        try:
            print("Received message (PE): ", message.get("PE"))

            if message.get("PE") == 0:

                async def _delayed_reset():
                    await asyncio.sleep(1)
                    machine.reset()

                asyncio.create_task(_delayed_reset())
                return {
                    "success": True,
                    "error": False,
                    "log": {"info": "Device will reset in 1 second"},
                }

            if message.get("PE") == 129:
                config = message["config"]
                valid, info = flat_config_update(config)
                if config.get("reporting_period") is not None:
                    print("Updating reporting period: ", config.get("reporting_period"))
                    self.reporting_period_ms = (
                        to_int(config.get("reporting_period"), 3600) * 1000
                    )
                if config.get("time_zone") is not None:
                    update_ntp_time(config.get("time_zone"))
                return {
                    "success": valid,
                    "error": not valid,
                    "log": {"info": info},
                }

            if message.get("PE") == 130:
                return {
                    "success": True,
                    "error": None,
                    "log": get_flat_config(),
                }

            if message.get("PE") == 131:
                self.manual_send_data()
                return {
                    "success": True,
                    "error": None,
                    "log": {"info": "Manual reporting time cleared"},
                }

            if message.get("PE") == 132:
                if self._on_start_update_process:

                    async def _start_update_process():
                        await asyncio.sleep(2)
                        self._on_start_update_process()

                    asyncio.create_task(_start_update_process())

                    return {
                        "success": True,
                        "error": None,
                        "log": {"info": "OTA Update started"},
                    }
                else:
                    return {
                        "success": False,
                        "error": True,
                        "log": {"info": "OTA Process can't be started"},
                    }

            if message.get("PE") == 133:
                counter = message.get("counter")
                action = DigitalInput.delete_counter(
                    counter["channel"], counter["value"]
                )
                return {
                    "success": action[0],
                    "error": not action[0],
                    "log": {"info": action[1]},
                }

            return {
                "success": False,
                "error": True,
                "log": {"info": "Invalid command", "PE": message.get("PE")},
            }
        except Exception as e:
            print("Error in on_message: ", e)
            return {
                "success": False,
                "error": True,
                "log": {"info": "Error in on_message", "PE": message.get("PE")},
            }

    def _check_for_queue_timeout(self):
        # Track when queue becomes non-empty
        if not self.queue.is_empty():
            if self.queue_non_empty_start_time is None:
                self.queue_non_empty_start_time = time.ticks_ms()

            # Check if queue has been non-empty for more than 2 minutes
            if is_timed_out(self.queue_non_empty_start_time, self.QUEUE_TIMEOUT_MS):
                print("Queue timeout reached, flushing queue")
                self.queue.flush()
                self.queue_non_empty_start_time = None
                return
        else:
            # Reset timer when queue becomes empty
            self.queue_non_empty_start_time = None

    def _set_correct_time_for_reporting(self, data):
        if "RTC_NOT_SET" in data and data["RTC_NOT_SET"]:
            print("RTC not set, adjusting time for reporting")

            rtc_set_data = self.queue_rtc_data.peek()
            data_timestamp = rtc_set_data["timestamp"] - (
                rtc_set_data["uptime"] - data["TIME"]
            )
            data["TIME"] = datetime_str_from_timestamp(data_timestamp)
            data.pop("RTC_NOT_SET", None)
            self.remove_rtc_data_in_next_valid_data = True
        elif self.remove_rtc_data_in_next_valid_data:
            # Remove RTC data if it was previously set
            self.queue_rtc_data.drop()
            self.remove_rtc_data_in_next_valid_data = False

    def _handle_rtc_data(self):
        if not self.is_rtc_data_updated and is_rtc_set():
            self.is_rtc_data_updated = True

            # store the moment when RTC was set
            rct_data = {
                "timestamp": get_timestamp(),
                "uptime": get_elapsed_until_rtc_set(),
            }

            if self.offset_elapsed_time is not None:
                rct_data["uptime"] += self.offset_elapsed_time

            self.queue_rtc_data.enqueue(rct_data)
            self.queue_rtc_data.flush()

            # Reset the elapsed time before RTC was set
            self.elapsed_time_before_rtc_set.clear()
            self.offset_elapsed_time = None

    async def _send_queue_data(self):
        if not is_rtc_set():
            return

        self._handle_rtc_data()

        overall_timeout_ms = 60000  # Overall timeout for sending data
        t_start = time.ticks_ms()

        while not self.queue.is_empty():
            if is_timed_out(t_start, overall_timeout_ms):
                break

            data = self.queue.peek()
            if data:
                self._set_correct_time_for_reporting(data)
                success = await self.client_server.publish(data)
                if success:
                    print("Data sent successfully: ", data)
                    self.queue.drop()
                else:
                    print("Failed to send data")

            await asyncio.sleep(0.1)

        if self.queue.is_empty():
            self.elapsed_time_before_rtc_set.clear()
            self.queue_rtc_data.clear()
            self.offset_elapsed_time = None

        self._check_for_queue_timeout()

    def on_publish(self, average=False, event=128):

        chip_id = machine.unique_id()
        name = os.uname().machine.replace(" with ESP32", "")
        data = {
            "PE": event,
            "MAC": mac,
            "UID": f"{name}/{chip_id.hex()}",
            "TIME": get_utc_json(),
            "Record": self.shield.get_records(average),
        }

        if not is_rtc_set():
            if self.offset_elapsed_time is None:
                # offset = self.elapsed_time_before_rtc_set.get_latest()
                # self.offset_elapsed_time = 0 if offset is None else offset["time"]
                self.offset_elapsed_time = 0

            data["RTC_NOT_SET"] = True
            data["TIME"] = get_elapsed_until_rtc_set() + self.offset_elapsed_time
            self.elapsed_time_before_rtc_set.store({"time": data["TIME"]})

        self.queue.enqueue(data)

    def check_periodic_data(self):
        if is_timed_out(self.last_reporting_time_ms, self.reporting_period_ms):
            self.on_publish(average=True)
            self.last_reporting_time_ms = time.ticks_ms()

    def manual_send_data(self):
        print("Starting manual reporting...")
        self.on_publish()

    def _store_elapsed_time_periodically(self):
        """Store elapsed time before RTC set every 5 minutes when RTC is not set"""
        if is_rtc_set():
            return

        if not is_timed_out(
            self.last_elapsed_time_store_ms, self.ELAPSED_TIME_STORE_INTERVAL_MS
        ):
            return

        if self.offset_elapsed_time is None:
            self.offset_elapsed_time = 0

        elapsed_time = get_elapsed_until_rtc_set() + self.offset_elapsed_time
        self.elapsed_time_before_rtc_set.store({"time": elapsed_time})
        self.last_elapsed_time_store_ms = time.ticks_ms()

    async def run(self, on_start_update=None):
        if on_start_update is None:
            print("No se ha definido una función de actualización")
            self._on_start_update_process = lambda: None
        else:
            print("Se ha definido una función de actualización")
            self._on_start_update_process = on_start_update

        self.shield.on_alarm(self.on_publish)
        display.on_button(
            BTN_SEND_DATA,
            self.manual_send_data,
        )

        while True:
            if self.is_suspend_requested():
                await self.acknowledge_suspend()
            if self.is_resume_requested():
                self.acknowledge_resume()

            self.check_periodic_data()
            self._store_elapsed_time_periodically()
            await self._send_queue_data()
            await asyncio.sleep(1)

            polling = await self.client_server.polling()
            if polling:
                self.last_heartbeat_time_ms = time.ticks_ms()

            await asyncio.sleep(1)
            if is_timed_out(self.last_heartbeat_time_ms, self.HEATBEAT_TIME_MS):
                print("Heartbeat timeout, resetting device")
                self.queue.flush()
                machine.reset()
