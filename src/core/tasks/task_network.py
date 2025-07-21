import asyncio
import os

from core.board import network_manager, gui, UIState, UIEvent


def update_display():
    os_name = os.uname()
    gui.page_network(
        network_manager.get_mac(),
        network_manager.get_ip(),
        network_manager.get_ssid(),
        os_name.machine.split(" ")[1],
        network_manager.get_rssi(),
    )

def _change_state(state):
    if gui.state == UIState.NETWORK:
        update_display()

async def internet_connection():
    ip = None
    gui.on_event(UIEvent.CHANGE_STATE, _change_state)

    while True:
        await network_manager.manage_network()
        if network_manager.isconnected() and ip != network_manager.get_ip():
            ip = network_manager.get_ip()
        await asyncio.sleep(10)
