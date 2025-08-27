import asyncio
import time
from core.board.pin_out import HardwarePins, supports_low_power_mode
from core.tasks.task_base import TaskBase


def _check_reset_cause():
    from machine import reset_cause, wake_reason, DEEPSLEEP_RESET, EXT1_WAKE

    if not supports_low_power_mode():
        return

    if reset_cause() != DEEPSLEEP_RESET:
        return

    if wake_reason() == EXT1_WAKE:
        print("[PowerMonitor] External wake detected.")
        return

    print("[PowerMonitor] Wakeup from deep-sleep mode...")
    if HardwarePins.status_pin.value() == 0 and HardwarePins.button_pin.value() == 0:
        print("[PowerMonitor] Status pin is low.")
        print("[PowerMonitor] Enabling low power mode.")
        HardwarePins.enable_low_power_mode()


class TaskPowerStateMonitor(TaskBase):
    def __init__(self):
        super().__init__(
            name="PowerStateMonitor",
            description="Monitors hardware status pin and manages low power mode",
        )
        self.low_state_start_time = None

    async def run(self):
        if not supports_low_power_mode():
            print("[PowerMonitor] Low power mode not supported on this hardware.")
            return

        _check_reset_cause()

        print("[PowerMonitor] Starting power state monitoring...")

        while True:
            try:
                # Check for suspend request
                await self.is_suspend(self._on_suspend, self._on_resume)

                # Check if status pin is low
                if HardwarePins.status_pin.value() == 0:  # Pin is low
                    if self.low_state_start_time is None:
                        # Start tracking low state time
                        self.low_state_start_time = time.ticks_ms()
                    elif (
                        time.ticks_diff(time.ticks_ms(), self.low_state_start_time)
                        > 60000
                    ):
                        print("[PowerMonitor] Status pin low for more than 60 seconds.")
                        print("[PowerMonitor] Enabling low power mode.")
                        HardwarePins.enable_low_power_mode()
                        self.low_state_start_time = None
                else:
                    # Pin is high, reset the timer
                    self.low_state_start_time = None

            except Exception as e:
                print(f"[PowerMonitor] Error monitoring power state: {e}")
                self.low_state_start_time = None  # Reset on error

            await asyncio.sleep(1)

    def _on_suspend(self):
        """Called when task is being suspended"""
        print("[PowerMonitor] Suspending monitoring...")
        self.low_state_start_time = None

    def _on_resume(self):
        """Called when task is being resumed"""
        print("[PowerMonitor] Resuming monitoring...")
