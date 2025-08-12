from ._ui import UIComponent, UIEvent, UIState, UIFactory, UIType
from .gui import GUI
from .mobile_ui import MobileUI
from .pin_out import HardwarePins, MobilePins

ui = None
if HardwarePins is MobilePins:
    ui = UIFactory.create_ui(UIType.MOBILE)
else:
    ui = UIFactory.create_ui(UIType.DISPLAY)
