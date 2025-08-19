import asyncio
import time
from core.board.pin_out import HardwarePins, supports_low_power_mode


def _check_reset_cause():
    from machine import  reset_cause, wake_reason, DEEPSLEEP_RESET, EXT1_WAKE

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


async def monitor_power_state():
    if not supports_low_power_mode():
        print("[PowerMonitor] Low power mode not supported on this hardware.")
        return

    _check_reset_cause()

    print("[PowerMonitor] Starting power state monitoring...")

    low_state_start_time = None

    while True:
        try:
            # Check if status pin is low
            if HardwarePins.status_pin.value() == 0:  # Pin is low
                if low_state_start_time is None:
                    # Start tracking low state time
                    low_state_start_time = time.ticks_ms()
                elif time.ticks_diff(time.ticks_ms(), low_state_start_time) > 60000:
                    print("[PowerMonitor] Status pin low for more than 60 seconds.")
                    print("[PowerMonitor] Enabling low power mode.")
                    HardwarePins.enable_low_power_mode()
                    low_state_start_time = None  # Reset after enabling low power mode
            else:
                # Pin is high, reset the timer
                low_state_start_time = None

        except Exception as e:
            print(f"[PowerMonitor] Error monitoring power state: {e}")
            low_state_start_time = None  # Reset on error

        await asyncio.sleep(1)
