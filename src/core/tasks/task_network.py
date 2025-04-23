import asyncio

from core.board.display import PAGE_NETWORK, display
from core.board.network import network_manager


def update_display():
    display.page_network(
        network_manager.get_mac(),
        network_manager.get_ip(),
        network_manager.get_ssid(),
        "1.0",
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
