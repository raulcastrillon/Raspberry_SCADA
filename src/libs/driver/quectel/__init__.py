import machine
import asyncio

from libs.app.config import load_config
from libs.driver.command import Command


class QuectelEC25(Command):
    rst_pin = None
    apn = None
    active_sockets = {}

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
        self.active_sockets = {}

        super().__init__(
            uart_num,
            tx_pin,
            rx_pin,
            baudrate,
        )

    async def execute_at_command(
        self,
        command,
        data={},
        clean_output=True,
    ):
        commands = {
            # General commands
            "modeminfo": {
                "string": "ATI",
                "timeout": 3,
                "end": "OK",
            },
            "fwrevision": {
                "string": "AT+CGMR",
                "timeout": 3,
                "end": "OK",
            },
            "battery": {
                "string": "AT+CBC",
                "timeout": 3,
                "end": "OK",
            },
            "scan": {
                "string": "AT+COPS=?",
                "timeout": 60,
                "end": "OK",
            },
            "network": {
                "string": "AT+COPS?",
                "timeout": 3,
                "end": "OK",
            },
            "signal": {
                "string": "AT+CSQ",
                "timeout": 3,
                "end": "OK",
            },
            "checkreg": {"string": "AT+CREG?", "timeout": 3, "end": None},
            "closebear": {
                "string": "AT+SAPBR=0,1",
                "timeout": 3,
                "end": "OK",
            },
            # PPPoS commands
            "syncbaud": {
                "string": "AT",
                "timeout": 3,
                "end": "OK",
            },
            "reset": {
                "string": "ATZ",
                "timeout": 3,
                "end": "OK",
            },
            "disconnect": {
                "string": "ATH",
                "timeout": 20,
                "end": "OK",
            },  # Use "NO CARRIER" here?
            "checkpin": {
                "string": "AT+CPIN?",
                "timeout": 3,
                "end": "READY",
            },
            "nosms": {
                "string": "AT+CNMI=0,0,0,0,0",
                "timeout": 3,
                "end": "OK",
            },
            "ppp_setapn": {
                "string": 'AT+CGDCONT=1,"IP","{0}"'.format(data.get("apn", "internet.movistar.com.co")),
                "timeout": 3,
                "end": "OK",
            },
            "ppp_connect": {
                "string": 'AT+CGDATA="PPP",1',
                "timeout": 3,
                "end": "CONNECT",
            },
            "rfon": {
                "string": "AT+CFUN=1",
                "timeout": 3,
                "end": "OK",
            },
            "rfoff": {
                "string": "AT+CFUN=4",
                "timeout": 3,
                "end": "OK",
            },
            "echoon": {
                "string": "AT+ATE1",
                "timeout": 3,
                "end": "OK",
            },
            "echooff": {
                "string": "ATE0",
                "timeout": 3,
                "end": "OK",
            },
            # Socket commands
            "socket_open": {
                "string": 'AT+QIOPEN=1,{0},"{1}","{2}",{3},0,0'.format(
                    data.get("socket_id", 0),
                    data.get("service_type", "TCP"),
                    data.get("remote_addr", ""),
                    data.get("remote_port", 0),
                ),
                "timeout": 10,
                "end": "OK",
            },
            "socket_status": {
                "string": "AT+QISTATE=1,{0}".format(data.get("socket_id", 0)),
                "timeout": 3,
                "end": "OK",
            },
            "socket_send": {
                "string": "AT+QISEND={0},{1}".format(data.get("socket_id", 0), data.get("length", 0)),
                "timeout": 3,
                "end": ">",
            },
            "socket_close": {
                "string": "AT+QICLOSE={0}".format(data.get("socket_id", 0)),
                "timeout": 5,
                "end": "OK",
            },
            "socket_read": {
                "string": "AT+QIRD={},{}".format(data.get("socket_id", 0), data.get("length", 512)),
                "timeout": 5,
                "end": "OK",
            },
            "configure_pdp": {
                "string": 'AT+QICSGP=1,1,"{0}","","",0'.format(data.get("apn", "internet.movistar.com.co")),
                "timeout": 5,
                "end": "OK",
            },
            "activate_pdp": {
                "string": "AT+QIACT=1",
                "timeout": 150,
                "end": "OK",
            },
            "deactivate_pdp": {
                "string": "AT+QIDEACT=1",
                "timeout": 40,
                "end": "OK",
            },
            "get_ip": {
                "string": "AT+QIACT?",
                "timeout": 3,
                "end": "OK",
            },
        }

        # Sanity checks
        if command not in commands:
            raise Exception(f'Unknown command "{command}"')

        # Support vars
        command_string = f"{commands[command]['string']}\r\n"
        expected_end = commands[command]["end"]
        timeout = commands[command]["timeout"]

        response = await self._execute_at_command(
            command=command_string,
            expected_end=expected_end,
            timeout_sec=timeout,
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

    async def reset(self):
        print("Resetting modem...")
        self.rst_pin.value(0)
        await asyncio.sleep(1)
        self.rst_pin.value(1)
        await asyncio.sleep(2)
        self.rst_pin.value(0)

    async def start_ppp(self):
        print("Starting PPP...")

        await self.reset()
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("reset")
        await self.execute_at_command("echooff")
        await self.execute_at_command("rfon")
        await self.execute_at_command("checkpin")
        await self.execute_at_command("checkreg")
        await self.execute_at_command("nosms")
        await self.execute_at_command("ppp_setapn", {"apn": self.apn})
        await self.execute_at_command("ppp_connect")

        return self.uart

    async def stop_ppp(self):
        print("Stopping PPP...")
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("disconnect")
        await self.execute_at_command("rfoff")
        print("PPP disconnected.")

    async def initialize_multi_socket(self):
        """Inicializa el contexto PDP para múltiples conexiones de socket."""
        print("Inicializando soporte multi-socket...")

        # Configurar y activar el contexto PDP
        await self.reset()
        await self.execute_at_command("syncbaud")
        await self.execute_at_command("reset")
        await self.execute_at_command("echooff")
        await self.execute_at_command("configure_pdp", {"apn": self.apn})
        await self.execute_at_command("activate_pdp")

        # Obtener la dirección IP asignada
        ip_response = await self.execute_at_command("get_ip")
        print(f"Contexto PDP activado: {ip_response}")

        return True

    async def open_socket(self, socket_id, service_type="TCP", remote_addr="", remote_port=0):
        """Abre un socket con los parámetros especificados.

        Args:
            socket_id: ID del socket (0-11)
            service_type: "TCP", "UDP", etc.
            remote_addr: Dirección IP o hostname remoto
            remote_port: Puerto remoto

        Returns:
            bool: True si el socket se abrió correctamente
        """
        socket_params = {
            "socket_id": socket_id,
            "service_type": service_type,
            "remote_addr": remote_addr,
            "remote_port": remote_port,
        }

        await self.execute_at_command("socket_open", socket_params)

        # Esperar a que el socket se abra completamente (QIOPEN: <socket_id>,0)
        # Esto puede requerir una implementación adicional para capturar la respuesta URC
        await asyncio.sleep(2)

        # Verificar estado del socket
        status = await self.execute_at_command("socket_status", {"socket_id": socket_id})

        if "CONNECTED" in status or "SRVOPEN" in status or "OK" in status:
            self.active_sockets[socket_id] = socket_params
            return True
        return False

    async def send_data(self, socket_id, data):
        """Envía datos a través del socket especificado.

        Args:
            socket_id: ID del socket
            data: Datos a enviar (string o bytes)

        Returns:
            bool: True si los datos se enviaron correctamente
        """
        if socket_id not in self.active_sockets:
            raise Exception(f"Socket {socket_id} no está abierto")

        # Configurar el envío
        send_params = {"socket_id": socket_id, "length": len(data)}
        await self.execute_at_command("socket_send", send_params)

        await self._execute_at_command(
            command=data,
            expected_end="SEND OK",
            timeout_sec=10,
            end_cmd="\r\n",
        )

        return True

    async def receive_data(self, socket_id, length=1500):
        """Recibe datos del socket especificado.

        Args:
            socket_id: ID del socket
            length: Cantidad máxima de bytes a leer

        Returns:
            str: Datos recibidos
        """
        if socket_id not in self.active_sockets:
            raise Exception(f"Socket {socket_id} no está abierto")

        read_params = {"socket_id": socket_id, "length": length}

        response = await self.execute_at_command("socket_read", read_params, clean_output=False)

        # Extraer los datos de la respuesta
        # El formato típico es +QIRD: <length>\r\ndata
        if "+QIRD:" in response:
            parts = response.split("+QIRD: ", 1)
            if len(parts) > 1:
                # Procesar solo la parte después de +QIRD:
                qird_parts = parts[1].split("\r\n")
                if len(qird_parts) > 1:
                    return qird_parts[1]

        return ""

    async def close_socket(self, socket_id):
        """Cierra el socket especificado.

        Args:
            socket_id: ID del socket a cerrar

        Returns:
            bool: True si el socket se cerró correctamente
        """
        if socket_id not in self.active_sockets:
            return False

        await self.execute_at_command("socket_close", {"socket_id": socket_id})

        if socket_id in self.active_sockets:
            del self.active_sockets[socket_id]

        return True

    async def close_all_sockets(self):
        """Cierra todos los sockets activos."""
        for socket_id in list(self.active_sockets.keys()):
            await self.close_socket(socket_id)

    async def deactivate_multi_socket(self):
        """Desactiva el contexto PDP para el modo socket."""
        await self.close_all_sockets()
        await self.execute_at_command("deactivate_pdp")
        return True
