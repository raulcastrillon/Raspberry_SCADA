import socket
import sys
from libs.driver.quectel.socket import QuectelSocketAdapter


class SocketManager:
    """Administrador para intercambiar entre el socket estándar de MicroPython
    y el socket del módem Quectel según sea necesario."""

    def __init__(self):
        self._original_socket = socket
        self._quectel_adapter = None
        self._using_quectel = False

    def use_quectel(self, modem=None):
        """Configura MicroPython para usar sockets a través del módem Quectel.

        Args:
            modem: Instancia opcional de QuectelEC25
        """
        if self._using_quectel:
            return

        # Guardar referencias originales si aún no se ha hecho
        self._original_socket = socket

        # Crear el adaptador de socket Quectel
        self._quectel_adapter = QuectelSocketAdapter(modem)

        sys.modules["socket"] = self._quectel_adapter

        self._using_quectel = True

    def use_standard(self):
        """Restaura el uso de los sockets estándar de MicroPython."""
        if not self._using_quectel:
            return

        # Restaurar las funciones originales
        sys.modules["socket"] = self._original_socket

        # Cerrar todos los sockets Quectel
        if self._quectel_adapter:
            self._quectel_adapter.close_all()

        self._using_quectel = False


# Instancia global
socket_manager = SocketManager()
