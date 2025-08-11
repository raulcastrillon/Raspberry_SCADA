import asyncio
from core.libs.utils import to_bool
import network
from network import PHY_W5500

from .config import load_config
from core.drivers import QuectelEC25
from core.libs import update_ntp_time, is_rtc_set
from core.board.pin_out import (
    mac,
    FracttalSensePins as HardwarePins,
    # MobilePins as HardwarePins,
)
from core.board.ui import ui, UIType


class _NetworkManager:
    lte = None
    ethernet = None
    wifi = None
    ppp = None
    last_interface = None

    ssid = None

    def __init__(self):
        print("Inicializando NetworkManager")
        config_txt = load_config()

        if ui.type != UIType.MOBILE:
            try:
                self.ethernet = network.LAN(
                    phy_type=PHY_W5500,
                    spi=HardwarePins.spi_2,
                    phy_addr=1,
                    cs=HardwarePins.W550_CS_PIN,
                    reset=HardwarePins.W550_RESET_PIN,
                    int=HardwarePins.W550_INT_PIN,
                )
            except Exception as e:
                print("Error inicializando Ethernet:", e)
                self.ethernet = None

        try:
            self.wifi = network.WLAN(network.STA_IF)
        except Exception as e:
            print("Error inicializando WiFi:", e)
            self.wifi = None

        try:
            lte = config_txt.get("lte_ppp")
            self.lte = QuectelEC25(
                uart=HardwarePins.modem_uart,
                reset_pin=HardwarePins.MODEM_RESET_PIN,
                apn=lte.get("apn", ""),
                user=lte.get("user", ""),
                password=lte.get("password", ""),
            )
            self.ppp = network.PPP(self.lte.uart)
        except Exception as e:
            print("Error inicializando PPP:", e)
            self.ppp = None

        self.current_interface = None
        general_config = config_txt.get("general")
        self.time_zone = general_config.get("time_zone", "Europe/London")
        # Prioridad: Ethernet > WiFi > PPP
        self.priorities = general_config.get(
            "network_priority", ["ethernet", "wifi", "ppp"]
        )

    def get_ssid(self):
        if self.wifi and self.wifi.isconnected():
            return self.ssid
        elif self.ethernet and self.ethernet.isconnected():
            return "Ethernet"
        else:
            return "Lte"

    def get_ip(self):
        if self.current_interface:
            return self.current_interface.ifconfig()[0]
        return None

    def get_mac(self):
        if self.wifi and self.wifi.isconnected():
            connection_mac = self.wifi.config("mac")
        elif self.ethernet and self.ethernet.isconnected():
            connection_mac = self.ethernet.config("mac")
        else:
            return mac
        return ":".join("%02x" % b for b in connection_mac)

    def get_gateway(self):
        if self.current_interface:
            return self.current_interface.ifconfig()[2]
        return None

    def get_netmask(self):
        if self.current_interface:
            return self.current_interface.ifconfig()[1]
        return None

    def get_dns(self):
        if self.current_interface:
            return self.current_interface.ifconfig()[3]
        return None

    def isconnected(self):
        if self.current_interface:
            return self.current_interface.isconnected()
        return False

    def get_interface(self):
        if self.current_interface:
            return self.current_interface
        return None

    def get_rssi(self):
        if self.wifi and self.wifi.isconnected():
            rssi = self.wifi.status("rssi")
            return rssi
        elif self.ethernet and self.ethernet.isconnected():
            return 0
        elif self.ppp and self.ppp.isconnected():
            return 0
        else:
            return -135

    async def connect_ethernet(self):
        try:
            if self.ethernet.active() and self.ethernet.isconnected():
                return True
            self.ethernet.active(False)
            await asyncio.sleep(1)
            self.ethernet.active(True)

            config_txt = load_config()
            general = config_txt.get("general", {})
            dhcp = to_bool(general.get("dhcp", True))

            if not dhcp:
                self.ethernet.ifconfig(
                    (
                        general.get("local_ip"),
                        general.get("mask"),
                        general.get("gateway"),
                        general.get("dns"),
                    )
                )

            print("Ethernet conectando")
            for _ in range(8):
                if self.ethernet.isconnected():
                    await asyncio.sleep(1)
                    print("Ethernet conectado")
                    # Sincronizar con el servidor NTP
                    update_ntp_time(self.time_zone)
                    return True
                await asyncio.sleep(1)
            print("No se pudo conectar al Ethernet")
            return False
        except Exception as e:
            print("Error conectando Ethernet:", e)
            return False

    async def connect_wifi(self):
        try:
            config_txt = load_config()
            wifi_config = config_txt.get("wifi", {})

            self.wifi.active(False)
            await asyncio.sleep(1)
            self.wifi.active(True)

            general = config_txt.get("general", {})
            dhcp = to_bool(general.get("dhcp", True))

            if not dhcp:
                self.wifi.ifconfig(
                    (
                        general.get("local_ip"),
                        general.get("mask"),
                        general.get("gateway"),
                        general.get("dns"),
                    )
                )

            self.ssid = wifi_config.get("ssid")
            self.wifi.connect(wifi_config.get("ssid"), wifi_config.get("password"))
            print("Wifi conectando")
            for _ in range(5):
                if self.wifi.isconnected():
                    await asyncio.sleep(1)
                    print("WiFi conectado")
                    # Sincronizar con el servidor NTP
                    update_ntp_time(self.time_zone)
                    return True
                await asyncio.sleep(1)
            print("No se pudo conectar al WiFi")
            return False
        except Exception as e:
            print("Error conectando WiFi:", e)
            return False

    async def connect_ppp(self):
        try:
            # Implementar lógica de conexión PPP según el hardware utilizado
            status = await self.lte.start_ppp()
            if not status:
                print("Error al iniciar PPP")
                return False
            self.ppp.active(False)
            await asyncio.sleep(1)
            self.ppp.active(True)
            self.ppp.connect()
            print("PPP conectando")
            for _ in range(50):
                if self.ppp.isconnected():
                    print("PPP conectado")
                    await asyncio.sleep(1)
                    # Sincronizar con el servidor NTP
                    update_ntp_time(self.time_zone)
                    return True
                await asyncio.sleep(1)
            print("No se pudo conectar al PPP")
            return False
        except Exception as e:
            print("Error conectando PPP:", e)
            return False

    def get_available_interfaces(self):
        available = []
        for iface in self.priorities:
            if iface == "ethernet" and self.ethernet:
                available.append({"interface": self.ethernet, "type": "ethernet"})
            elif iface == "wifi" and self.wifi:
                available.append({"interface": self.wifi, "type": "wifi"})
            elif iface == "ppp" and self.ppp:
                available.append({"interface": self.ppp, "type": "ppp"})
        return available

    async def try_connect_interface(self, interface):
        try:
            if interface["type"] == "ethernet":
                return await self.connect_ethernet()
            elif interface["type"] == "wifi":
                return await self.connect_wifi()
            elif interface["type"] == "ppp":
                return await self.connect_ppp()
        except Exception as e:
            print(f"Failed to connect to {interface['type']}: {str(e)}")
            return False

    async def manage_network(self):
        if self.current_interface and self.current_interface.isconnected():
            if not is_rtc_set():
                from core.libs.rtc import get_utc_time

                print("RTC no está configurado, actualizando hora NTP")
                print(get_utc_time())
                update_ntp_time(self.time_zone)
            return

        available_interfaces = self.get_available_interfaces()

        if not available_interfaces:
            self.current_interface = None
            print("No hay interfaces disponibles")
            return

        for interface in available_interfaces:
            if await self.try_connect_interface(interface):
                self.current_interface = interface["interface"]
                print(f"Conectado a través de: {interface['type']}")
                return

        self.current_interface = None
        print("No se pudo conectar a ninguna interfaz")


network_manager = _NetworkManager()
