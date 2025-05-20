import asyncio
import os

from core.board import network_manager, PAGE_NETWORK, display


def update_display():
    os_name = os.uname()
    display.page_network(
        network_manager.get_mac(),
        network_manager.get_ip(),
        network_manager.get_ssid(),
        os_name.machine.split(" ")[1],
        network_manager.get_rssi(),
    )


async def internet_connection():
    ip = None
    display.on_page(PAGE_NETWORK, update_display)

    while True:
        await network_manager.manage_network()
        if network_manager.isconnected() and ip != network_manager.get_ip():
            ip = network_manager.get_ip()
        await asyncio.sleep(10)
