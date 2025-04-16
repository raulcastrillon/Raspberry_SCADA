from libs.app.config import load_config
from libs.driver.command import Command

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


class QuectelEC25(Command):
    rst_pin = None
    apn = None

    def __init__(
        self,
        apn="internet.movistar.com.co",
        uart_num=1,
        tx_pin=14,
        rx_pin=27,
        baudrate=115200,
    ):
        lte_config = load_config().get("lte_ppp")

        uart_num = int(lte_config.get("uart_num", uart_num))
        baudrate = int(lte_config.get("baudrate", baudrate))
        tx_pin = int(lte_config.get("tx_pin", tx_pin))
        rx_pin = int(lte_config.get("rx_pin", rx_pin))
        rst_pin = int(lte_config.get("rst_pin", 15))

        self.apn = lte_config.get("apn", apn)
        self.rst_pin = machine.Pin(rst_pin, machine.Pin.OUT)

        super().__init__(
            uart_num,
            tx_pin,
            rx_pin,
            baudrate,
        )

    async def execute_at_command(
        self,
        command,
        data=None,
        clean_output=True,
    ):
        commands = {
            # General commands
            "modeminfo": {"string": "ATI", "timeout": 3, "end": "OK"},
            "fwrevision": {"string": "AT+CGMR", "timeout": 3, "end": "OK"},
            "battery": {"string": "AT+CBC", "timeout": 3, "end": "OK"},
            "scan": {"string": "AT+COPS=?", "timeout": 60, "end": "OK"},
            "network": {"string": "AT+COPS?", "timeout": 3, "end": "OK"},
            "signal": {"string": "AT+CSQ", "timeout": 3, "end": "OK"},
            "checkreg": {"string": "AT+CREG?", "timeout": 3, "end": None},
            "closebear": {"string": "AT+SAPBR=0,1", "timeout": 3, "end": "OK"},
            # PPPoS commands
            "syncbaud": {"string": "AT", "timeout": 3, "end": "OK"},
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
        command_string = f"{commands[command]["string"]}\r\n"
        excpected_end = commands[command]["end"]
        timeout = commands[command]["timeout"]

        response = await self._execute_at_command(
            command=command_string,
            excpected_end=excpected_end,
            timeout=timeout,
            end_cmd="\r\n",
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

    async def start_ppp(self):
        print("Starting PPP...")

        self.rst_pin.value(0)
        await asyncio.sleep(1)
        self.rst_pin.value(1)
        await asyncio.sleep(2)
        self.rst_pin.value(0)

        await self.execute_at_command("syncbaud")
        await self.execute_at_command("reset")
        await self.execute_at_command("echooff")
        await self.execute_at_command("rfon")
        await self.execute_at_command("checkpin")
        await self.execute_at_command("checkreg")
        await self.execute_at_command("nosms")
        await self.execute_at_command("ppp_setapn", self.apn)
        await self.execute_at_command("ppp_connect")

        return self.uart

    async def stop_ppp(self):
        print("Stopping PPP...")
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("disconnect")
        await self.execute_at_command("rfoff")
        print("PPP disconnected.")
