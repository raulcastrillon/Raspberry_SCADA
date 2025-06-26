import asyncio
from machine import Pin
from core.libs import Command


class QuectelEC25(Command):
    def __init__(self, uart, reset_pin, apn=None, user=None, password=None):
        self.uart = uart
        self.reset_pin = reset_pin
        self.apn = apn
        self.user = user
        self.password = password
        super().__init__(uart)

    async def execute_at_command(
        self,
        command,
        data=None,
        clean_output=True,
    ):
        commands = {
            # General commands
            "syncbaud": {"string": "AT", "timeout": 3, "end": "OK"},
            "modeminfo": {"string": "ATI", "timeout": 3, "end": "OK"},
            "fwrevision": {"string": "AT+CGMR", "timeout": 3, "end": "OK"},
            "battery": {"string": "AT+CBC", "timeout": 3, "end": "OK"},
            "scan": {"string": "AT+COPS=?", "timeout": 60, "end": "OK"},
            "network": {"string": "AT+COPS?", "timeout": 3, "end": "OK"},
            "signal": {"string": "AT+CSQ", "timeout": 3, "end": "OK"},
            "checkreg": {"string": "AT+CREG?", "timeout": 3, "end": None},
            "closebear": {"string": "AT+SAPBR=0,1", "timeout": 3, "end": "OK"},
            # PPPoS commands
            "reset": {"string": "ATZ", "timeout": 3, "end": "OK"},
            "disconnect": {
                "string": "ATH",
                "timeout": 20,
                "end": "OK",
            },  # Use "NO CARRIER" here?
            "checkpin": {"string": "AT+CPIN?", "timeout": 3, "end": "READY"},
            "nosms": {"string": "AT+CNMI=0,0,0,0,0", "timeout": 3, "end": "OK"},
            "ppp_setapn": {
                "string": 'AT+CGDCONT=1,"IP","{}"',
                "timeout": 3,
                "end": "OK",
                "requires_data": True,
            },
            "ppp_auth": {
                "string": 'AT+CGAUTH=1,1,"{}","{}"',
                "timeout": 3,
                "end": "OK",
                "requires_data": True,
            },
            "ppp_connect": {
                "string": 'AT+CGDATA="PPP",1',
                "timeout": 10,
                "end": "CONNECT",
            },
            "rfon": {"string": "AT+CFUN=1", "timeout": 3, "end": "OK"},
            "rfoff": {"string": "AT+CFUN=4", "timeout": 3, "end": "OK"},
            "echoon": {"string": "AT+ATE1", "timeout": 3, "end": "OK"},
            "echooff": {"string": "ATE0", "timeout": 3, "end": "OK"},
            "escape_ppp": {"string": "+++", "timeout": 2, "end": None},
        }

        # Sanity checks
        if command not in commands:
            raise Exception(f'Unknown command "{command}"')

        # Support vars
        command_config = commands[command]
        command_string_template = command_config["string"]

        # Handle data formatting for commands that require it
        if command_config.get("requires_data", False):
            if data is None:
                raise Exception(f'Command "{command}" requires data parameter')

            # Handle both single value and multiple values for format
            if isinstance(data, (list, tuple)):
                command_string = f"{command_string_template.format(*data)}\r\n"
            else:
                command_string = f"{command_string_template.format(data)}\r\n"
        else:
            command_string = f"{command_string_template}\r\n"

        expected = command_config["end"]
        timeout = command_config["timeout"]

        response = await self._execute_at_command(
            command=command_string,
            expected=expected,
            timeout_sec=timeout,
            end_cmd="\r\n",
            error="ERROR",
        )

        # Remove the command string from the output
        response = response.replace(command + "\r\r\n", "")

        # ..and remove the last \r\n added by the AT protocol
        if response.endswith("\r\n"):
            response = response[:-2]

        # Also, clean output if needed
        if clean_output:
            response = response.replace("\r", "")
            response = response.replace("\n\n", "")
            if response.startswith("\n"):
                response = response[1:]
            if response.endswith("\n"):
                response = response[:-1]

        return response

    async def power_on(self):
        self.reset_pin = Pin(self.reset_pin, Pin.OUT)
        self.uart.init(baudrate=115200)
        self.reset_pin.value(1)
        await asyncio.sleep(0.2)
        self.reset_pin.value(0)
        await asyncio.sleep(15)

    async def start_ppp(self):
        print("Starting PPP...")
        await self.power_on()

        # Try to sync baudrate multiple times
        for attempt in range(3):
            response = await self.execute_at_command("syncbaud")
            if "OK" in response:
                break
            print(f"Sync attempt {attempt + 1} failed, retrying...")
            await asyncio.sleep(1)

        if "OK" not in response:
            print("Failed to sync with modem")
            return None

        print("Modem is ready.")
        await self.execute_at_command("echooff")
        await self.execute_at_command("rfon")

        # Wait for network registration
        await asyncio.sleep(5)

        # Check PIN status
        pin_response = await self.execute_at_command("checkpin")
        if "READY" not in pin_response:
            print("SIM card not ready or PIN required")
            return None

        # Check network registration
        reg_response = await self.execute_at_command("checkreg")
        print(f"Network registration status: {reg_response}")

        # Wait a bit more for network registration
        await asyncio.sleep(2)

        await self.execute_at_command("nosms")
        await self.execute_at_command("ppp_setapn", self.apn)

        if self.user and self.password:
            await self.execute_at_command("ppp_auth", [self.user, self.password])

        # Start PPP connection
        await self.execute_at_command("ppp_connect")

    async def stop_ppp(self):
        print("Stopping PPP...")
        await self.execute_at_command("escape_ppp")
        await asyncio.sleep(1)  # Wait a moment after escape sequence
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("disconnect")
        await self.execute_at_command("rfoff")
        print("PPP disconnected.")
