import asyncio
from libs.driver.quectel import QuectelEC25

AF_INET = 2
SOCK_STREAM = 1
SOCK_DGRAM = 2

# Mapeo de constantes socket para QuectelEC25
SOCKET_FAMILY = {AF_INET: "IP"}

SOCKET_TYPE = {SOCK_STREAM: "TCP", SOCK_DGRAM: "UDP"}


class QuectelSocket:
    """Implementación de socket compatible con usocket pero usando el módem Quectel"""

    def __init__(self, family=AF_INET, type=SOCK_STREAM, proto=0, modem=None):
        """Inicializa un nuevo objeto socket para el módem Quectel.

        Args:
            family: Familia de socket (solo se soporta AF_INET)
            type: Tipo de socket (SOCK_STREAM para TCP, SOCK_DGRAM para UDP)
            proto: Protocolo (ignorado, para compatibilidad)
            modem: Instancia de QuectelEC25 a utilizar
        """
        if family != AF_INET:
            raise ValueError("Solo se soporta AF_INET")

        if type not in (SOCK_STREAM, SOCK_DGRAM):
            raise ValueError("Tipo de socket no soportado")

        self._family = family
        self._type = type
        self._socket_id = None
        self._connected = False
        self._peer_info = None
        self._modem = modem or QuectelEC25()
        self._service_type = SOCKET_TYPE[type]
        self._closed = False

    async def _ensure_pdp_active(self):
        """Asegura que el contexto PDP esté activo"""
        try:
            # Intentar obtener IP para ver si el contexto ya está activo
            ip_response = await self._modem.execute_at_command("get_ip")
            if "+QIACT:" not in ip_response:
                await self._modem.initialize_multi_socket()
        except:
            # Si hay error, inicializar el contexto PDP
            await self._modem.initialize_multi_socket()

    async def connect(self, address):
        """Conecta el socket a la dirección remota.

        Args:
            address: Tupla (host, port)
        """
        if self._connected:
            raise OSError("Socket ya conectado")

        host, port = address

        # Asegurar que el contexto PDP está activo
        await self._ensure_pdp_active()

        # Buscar un ID de socket libre
        for socket_id in range(16):  # Los módulos Quectel suelen soportar hasta 12 sockets
            if socket_id not in self._modem.active_sockets:
                self._socket_id = socket_id
                break
        else:
            raise OSError("No hay sockets disponibles")

        # Abrir el socket
        success = await self._modem.open_socket(
            socket_id=self._socket_id, service_type=self._service_type, remote_addr=host, remote_port=port
        )

        if not success:
            self._socket_id = None
            raise OSError("Error al conectar el socket")

        self._connected = True
        self._peer_info = address

    async def send(self, data):
        """Envía datos a través del socket.

        Args:
            data: Datos a enviar (bytes o str)

        Returns:
            int: Número de bytes enviados
        """
        if not self._connected or self._closed:
            raise OSError("Socket no conectado")

        if isinstance(data, str):
            data = data.encode()

        try:
            await self._modem.send_data(self._socket_id, data)
            return len(data)
        except Exception as e:
            raise OSError(f"Error al enviar datos: {str(e)}")

    async def recv(self, bufsize):
        """Recibe datos del socket.

        Args:
            bufsize: Tamaño máximo de bytes a recibir

        Returns:
            bytes: Datos recibidos
        """
        if not self._connected or self._closed:
            raise OSError("Socket no conectado")

        try:
            data = await self._modem.receive_data(self._socket_id, bufsize)
            return data.encode() if isinstance(data, str) else data
        except Exception as e:
            raise OSError(f"Error al recibir datos: {str(e)}")

    async def close(self):
        """Cierra el socket"""
        if self._closed:
            return

        if self._socket_id is not None:
            try:
                await self._modem.close_socket(self._socket_id)
            except:
                pass

        self._connected = False
        self._closed = True
        self._socket_id = None

    async def write(self, data):
        """Alias para send.

        Args:
            data: Datos a enviar (bytes o str)

        Returns:
            int: Número de bytes enviados
        """
        return await self.send(data)

    async def read(self, bufsize):
        """Alias para recv.

        Args:
            bufsize: Tamaño máximo de bytes a recibir

        Returns:
            bytes: Datos recibidos
        """
        return await self.recv(bufsize)

    async def readline(self, size=None):
        """Lee datos del socket hasta encontrar un salto de línea o alcanzar size bytes.

        Args:
            size: Tamaño máximo de bytes a recibir (opcional)

        Returns:
            bytes: Línea recibida (incluyendo el salto de línea)
        """
        if not self._connected or self._closed:
            raise OSError("Socket no conectado")

        print("Esperando datos del socket size: ", size)

        buffer = b""
        while size is None or len(buffer) < size:
            # Leer un byte a la vez para encontrar el salto de línea
            chunk = await self.recv(1)
            if not chunk:  # Conexión cerrada o timeout
                break

            buffer += chunk
            if buffer.endswith(b"\n"):
                break

        return buffer


# Clase para crear un adaptador compatible con usocket
class QuectelSocketAdapter:
    """Adaptador para usar la API de socket de MicroPython con el módem Quectel"""

    AF_INET = AF_INET
    SOCK_STREAM = SOCK_STREAM
    SOCK_DGRAM = SOCK_DGRAM

    def __init__(self, modem=None):
        """Inicializa el adaptador de sockets.

        Args:
            modem: Instancia de QuectelEC25 a utilizar
        """
        self._modem = modem or QuectelEC25()
        self._initialized = False
        self._event_loop = asyncio.get_event_loop()

    async def _initialize(self):
        """Inicializa el contexto PDP para los sockets"""
        if not self._initialized:
            await self._modem.initialize_multi_socket()
            self._initialized = True

    def socket(self, family=AF_INET, type=SOCK_STREAM, proto=0):
        """Crea un nuevo socket.

        Args:
            family: Familia de socket (solo AF_INET)
            type: Tipo de socket (SOCK_STREAM o SOCK_DGRAM)
            proto: Protocolo (ignorado)

        Returns:
            QuectelSocketWrapper: Objeto socket compatible con usocket
        """
        print("Conectando a QuectelSocket")
        # Asegurarse de que el contexto PDP está inicializado
        if not self._initialized:
            self._event_loop.run_until_complete(self._initialize())

        # Crear y devolver un wrapper compatible con la API síncrona de sockets
        return QuectelSocketWrapper(QuectelSocket(family, type, proto, self._modem), self._event_loop)

    def getaddrinfo(self, host, port, family=0, type=0, proto=0, flags=0):
        """Simula la función getaddrinfo para compatibilidad.

        Para el módem Quectel, podemos devolver directamente la información
        ya que la resolución DNS la hace el propio módem.
        """
        return [(self.AF_INET, self.SOCK_STREAM, 0, host, (host, port))]

    def close_all(self):
        """Cierra todos los sockets y desactiva el contexto PDP"""
        self._event_loop.run_until_complete(self._modem.deactivate_multi_socket())
        self._initialized = False


# Wrapper para proporcionar API síncrona compatible con usocket
class QuectelSocketWrapper:
    """Wrapper para convertir la API asíncrona a síncrona para compatibilidad con usocket"""

    def __init__(self, quectel_socket, event_loop):
        self._socket = quectel_socket
        self._loop = event_loop

    def connect(self, address):
        """Versión síncrona de connect"""
        self._loop.run_until_complete(self._socket.connect(address))

    def send(self, data):
        """Versión síncrona de send"""
        return self._loop.run_until_complete(self._socket.send(data))

    def recv(self, bufsize):
        """Versión síncrona de recv"""
        return self._loop.run_until_complete(self._socket.recv(bufsize))

    def close(self):
        """Versión síncrona de close"""
        self._loop.run_until_complete(self._socket.close())

        # Métodos adicionales para compatibilidad con otras APIs de socket

    def write(self, data):
        """Alias para send"""
        return self.send(data)

    def read(self, bufsize):
        """Alias para recv"""
        return self.recv(bufsize)

    def readline(self, size=None):
        """Versión síncrona de readline.
        Lee datos del socket hasta encontrar un salto de línea o alcanzar size bytes.
        """
        return self._loop.run_until_complete(self._socket.readline(size))
