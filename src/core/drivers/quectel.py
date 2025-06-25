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
                "string": 'AT+CGDCONT=1,"IP","{}"'.format(data),
                "timeout": 3,
                "end": "OK",
            },
            "ppp_connect": {
                "string": 'AT+CGDATA="PPP",1',
                "timeout": 3,
                "end": "CONNECT",
            },
            "rfon": {"string": "AT+CFUN=1", "timeout": 3, "end": "OK"},
            "rfoff": {"string": "AT+CFUN=4", "timeout": 3, "end": "OK"},
            "echoon": {"string": "AT+ATE1", "timeout": 3, "end": "OK"},
            "echooff": {"string": "ATE0", "timeout": 3, "end": "OK"},
        }

        # Sanity checks
        if command not in commands:
            raise Exception(f'Unknown command "{command}"')

        # Support vars
        command_string = f"{commands[command]['string']}\r\n"
        expected = commands[command]["end"]
        timeout = commands[command]["timeout"]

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

        for _ in range(3):
            response = await self.execute_at_command("syncbaud")
            if response == "OK":
                break

        if response != "OK":
            return None

        await self.execute_at_command("syncbaud")
        await self.execute_at_command("reset")
        await self.execute_at_command("echooff")
        await self.execute_at_command("rfon")
        await self.execute_at_command("checkpin")
        await self.execute_at_command("checkreg")
        await self.execute_at_command("nosms")
        await self.execute_at_command("ppp_setapn", self.apn)
        await self.execute_at_command("ppp_connect")

        return True

    async def stop_ppp(self):
        print("Stopping PPP...")
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("disconnect")
        await self.execute_at_command("rfoff")
        print("PPP disconnected.")
