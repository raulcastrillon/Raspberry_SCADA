# This module is responsible for sending AT commands to the modem
try:
    import machine
    import asyncio
    import time
except ImportError:
    import unix.machine as machine
    import unix.micropython as micropython  # for @micropython.native stub

    asyncio = micropython.patch_asyncio()
    time = micropython.patch_time()

    ticks_ms = time.ticks_ms
    ticks_diff = time.ticks_diff


class Command:
    def __init__(self, uart_num, tx_pin, rx_pin, baudrate):
        self.uart = machine.UART(
            uart_num,
            baudrate=baudrate,
            tx=machine.Pin(tx_pin),
            rx=machine.Pin(rx_pin),
        )
        self.uart.init(baudrate, bits=8, parity=None, stop=1)

    async def _execute_at_command(
        self,
        command,
        excpected_end,
        timeout=0.1,
        end_cmd="\r\n",
    ):
        # Execute the AT command
        self.uart.write(command)

        print("Send:", command)
        await asyncio.sleep_ms(100)
        response = await self._read_response(excpected_end, timeout, end_cmd)
        return response

    async def _read_response(self, excpected_end, timeout_sec, end_cmd="\r\n"):
        timeout_ms = timeout_sec * 1000
        start = time.ticks_ms()
        line = b""
        line_str = ""
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            if self.uart.any():
                line += self.uart.read()
                # Convert line to string
                line_str = line.decode("utf-8")

            # If we had a pre-end, do we have the expected end?
            if excpected_end and line_str == f"{excpected_end}{end_cmd}":
                print("Detected exact end")
                break

            await asyncio.sleep_ms(10)  # Small delay to prevent busy waiting
        print("Response:", line_str)
        return line_str

    def _read_raw(self, timeout_sec=0.4):
        line = b""
        timeout_ms = timeout_sec * 1000
        start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            if self.uart.any():
                line += self.uart.read()
        return line

    def _write_raw(self, command):
        self.uart.write(command)
