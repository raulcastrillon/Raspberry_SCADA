import asyncio
import socket
import uuid
import psutil  # asegúrate de tenerlo instalado
from core.board.interfaces.network_interface import NetworkInterface


class NetworkManagerRaspberry(NetworkInterface):
    """Implementación de red para entorno Raspberry Pi (Python estándar)."""

    def __init__(self):
        print("[Raspberry] Inicializando NetworkManager simulado")
        self.current_interface = "eth0"  # o wlan0 si es WiFi

    def get_mac(self):
        mac = uuid.getnode()
        return ":".join(f"{(mac >> i) & 0xFF:02x}" for i in reversed(range(0, 48, 8)))

    def get_ip(self):
        addrs = psutil.net_if_addrs().get(self.current_interface, [])
        for addr in addrs:
            if addr.family == socket.AF_INET:
                return addr.address
        return "0.0.0.0"

    def get_ssid(self):
        # Solo muestra una etiqueta de interfaz
        return self.current_interface

    def get_rssi(self):
        # No hay RSSI en Ethernet, devolvemos 0 o un valor simulado
        return 0

    def isconnected(self):
        stats = psutil.net_if_stats().get(self.current_interface)
        return stats.isup if stats else False

    async def manage_network(self):
        # Aquí solo verificamos cada 10 segundos si hay conexión
        if self.isconnected():
            print(f"[Raspberry] Red activa en {self.current_interface}")
        else:
            print("[Raspberry] Sin conexión detectada")
        await asyncio.sleep(10)


# Instancia global (idéntica al ESP32)
network_manager = NetworkManagerRaspberry()
