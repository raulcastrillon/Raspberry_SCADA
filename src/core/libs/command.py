import asyncio
import time
from core.libs.rtc import is_timed_out


class Command:
    def __init__(self, uart):
        self.uart = uart

    def _flush(self):
        # Flush the UART buffer
        while self.uart.any():
            self.uart.read()
        print("Flushed UART buffer")
        return True

    def _read_raw(self, timeout_sec=0.4, expected=None):
        line = b""
        timeout_ms = timeout_sec * 1000
        start = time.ticks_ms()
        while not is_timed_out(start, timeout_ms):
            if self.uart.any():
                line += self.uart.read()
                if expected and expected in line:
                    break
        return line

    def _write_raw(self, command):
        self.uart.write(command)

    async def _execute_at_command(
        self,
        command,
        expected=None,
        timeout_sec=0.1,
        end_cmd="\r\n",
        error=None,
    ):
        # Execute the AT command
        self.uart.write(command)
        print("Send:", command)
        await asyncio.sleep_ms(100)
        response = await self._read_response(expected, timeout_sec, end_cmd, error)
        return response

    async def _read_response(self, expected, timeout_sec=1, end_cmd=None, error=None):
        timeout_ms = timeout_sec * 1000
        start = time.ticks_ms()
        line = b""
        line_str = ""

        if isinstance(expected, bytes):
            expected = expected.decode("utf-8")

        while not is_timed_out(start, timeout_ms):
            try:
                if self.uart.any():
                    line += self.uart.read()
                    # Convert line to string
                    line_str = line.decode("utf-8")

                # If we had a pre-end, do we have the expected end?
                if expected and line_str == f"{expected}{end_cmd if end_cmd else ''}":
                    print("Detected exact end")
                    break

                if error and error in line_str:
                    print("Detected ERROR")
                    break
                await asyncio.sleep_ms(10)  # Small delay to prevent busy waiting
            except Exception as e:
                print(f"Error reading UART: {e}")
                break
        print("Response:", line_str)
        return line_str
