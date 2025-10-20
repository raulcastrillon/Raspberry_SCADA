from .main import Main, ShieldType
from .config import get_root_path, write_config, load_config, update_config, load_records, save_records, delete_all_records
from .default_config import default_config
from .measurement import IoType, AlarmStatus, Slot, Measurement
import sys

# Detectar entorno: MicroPython o Python estándar
if "machine" in sys.modules:
    # Estamos en MicroPython (ESP32, LoPy, etc.)
    from .network import network_manager
else:
    # Estamos en Python estándar (Raspberry, PC, etc.)
    from .network_raspberry import network_manager
    
from .display import (
    PAGE_NETWORK,
    PAGE_MAIN,
    BTN_SEND_DATA,
    BTN_FACTORY_HARD,
    BTN_OTA,
    BTN_RESET,
    PAGE_EVENT_CONFIG,
    PAGE_CONFIG,
)
from .ui import UIState, UIEvent, UIComponent, UIType,ui

__all__ = [
    "Main",
    "ShieldType",
    "get_root_path",
    "write_config",
    "load_config",
    "update_config",
    "default_config",
    "load_records",
    "save_records",
    "delete_all_records",
    "PAGE_NETWORK",
    "PAGE_MAIN",
    "BTN_SEND_DATA",
    "BTN_FACTORY_HARD",
    "BTN_OTA",
    "BTN_RESET",
    "PAGE_CONFIG",
    "PAGE_EVENT_CONFIG",
    "IoType",
    "AlarmStatus",
    "Slot",
    "Measurement",
    "network_manager",
    "UIState",
    "UIEvent",
    "UIComponent",
    "UIType",
    "ui",
]
