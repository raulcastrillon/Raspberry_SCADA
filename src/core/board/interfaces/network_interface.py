import abc
import asyncio

class NetworkInterface(abc.ABC):
    """Interfaz abstracta para gestión de red (compatible con MicroPython y Python)."""

    @abc.abstractmethod
    async def manage_network(self):
        """Debe manejar la conexión y reconexión de red."""
        pass

    @abc.abstractmethod
    def get_mac(self):
        pass

    @abc.abstractmethod
    def get_ip(self):
        pass

    @abc.abstractmethod
    def get_ssid(self):
        pass

    @abc.abstractmethod
    def get_rssi(self):
        pass

    @abc.abstractmethod
    def isconnected(self):
        pass
