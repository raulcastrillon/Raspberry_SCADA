from ._ui import UIComponent, UIEvent, UIState, UIFactory, UIType
from .gui import GUI
from .mobile_ui import MobileUI

# ui = UIFactory.create_ui(UIType.MOBILE)
ui = UIFactory.create_ui(UIType.DISPLAY)
