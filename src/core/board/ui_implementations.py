"""
Different UI implementations that inherit from UIComponent
"""

from .ui import UIComponent, UIType, UIFactory, UIState


class BasicUI(UIComponent):
    """Basic UI implementation for simple devices"""
    
    def __init__(self, device_name="Basic Device"):
        super().__init__()
        self.device_name = device_name
        self.version = "1.0.0"
    
    def hw_reset(self):
        """Reset hardware for basic UI"""
        print(f"[BasicUI] Hardware reset for {self.device_name}")
        # Implement basic reset logic here
    
    def wifi_status(self, rssi):
        """Display WiFi status in basic format"""
        if rssi > -50:
            status = "Excellent"
        elif rssi > -70:
            status = "Good"
        else:
            status = "Poor"
        print(f"[BasicUI] WiFi: {status} ({rssi} dBm)")
    
    def set_state(self, state):
        """Set UI state for basic interface"""
        self.state = state
        state_names = {
            UIState.MAIN: "MAIN",
            UIState.CONFIG: "CONFIG", 
            UIState.UPDATE: "UPDATE",
            UIState.NETWORK: "NETWORK"
        }
        print(f"[BasicUI] State changed to: {state_names.get(state, 'UNKNOWN')}")
    
    def get_version(self):
        """Get version for basic UI"""
        return self.version
    
    def on_load(self, callback):
        """Handle load event for basic UI"""
        print("[BasicUI] Loading basic interface...")
        callback()


class AdvancedUI(UIComponent):
    """Advanced UI implementation with more features"""
    
    def __init__(self, display_size=(320, 240), color_depth=16):
        super().__init__()
        self.display_size = display_size
        self.color_depth = color_depth
        self.version = "2.0.0"
        self.animations_enabled = True
    
    def hw_reset(self):
        """Reset hardware for advanced UI with animation"""
        print(f"[AdvancedUI] Performing advanced reset with display size {self.display_size}")
        if self.animations_enabled:
            print("[AdvancedUI] Playing reset animation...")
    
    def wifi_status(self, rssi):
        """Display WiFi status with graphical indicators"""
        bars = max(0, min(4, (rssi + 100) // 10))
        bar_display = "█" * bars + "░" * (4 - bars)
        print(f"[AdvancedUI] WiFi: {bar_display} {rssi} dBm")
    
    def set_state(self, state):
        """Set UI state with transition effects"""
        old_state = self.state
        self.state = state
        if self.animations_enabled:
            print(f"[AdvancedUI] Transitioning from state {old_state} to {state}")
        else:
            print(f"[AdvancedUI] State set to: {state}")
    
    def get_version(self):
        """Get version for advanced UI"""
        return f"{self.version} (Advanced)"
    
    def on_load(self, callback):
        """Handle load event for advanced UI with splash screen"""
        print("[AdvancedUI] Loading advanced interface with splash screen...")
        if self.animations_enabled:
            print("[AdvancedUI] Playing loading animation...")
        callback()
    
    def toggle_animations(self):
        """Toggle animation features"""
        self.animations_enabled = not self.animations_enabled
        print(f"[AdvancedUI] Animations {'enabled' if self.animations_enabled else 'disabled'}")


class MobileUI(UIComponent):
    """Mobile-optimized UI implementation"""
    
    def __init__(self, touch_enabled=True, orientation="portrait"):
        super().__init__()
        self.touch_enabled = touch_enabled
        self.orientation = orientation
        self.version = "1.5.0"
        self.gesture_callbacks = {}
    
    def hw_reset(self):
        """Reset hardware for mobile UI"""
        print(f"[MobileUI] Mobile reset - Touch: {self.touch_enabled}, Orientation: {self.orientation}")
    
    def wifi_status(self, rssi):
        """Display WiFi status optimized for mobile"""
        signal_strength = "●●●●○" if rssi > -60 else "●●●○○" if rssi > -70 else "●●○○○"
        print(f"[MobileUI] 📶 {signal_strength} ({rssi} dBm)")
    
    def set_state(self, state):
        """Set UI state with mobile-specific transitions"""
        self.state = state
        print(f"[MobileUI] 📱 State: {state} (Orientation: {self.orientation})")
    
    def get_version(self):
        """Get version for mobile UI"""
        return f"{self.version} Mobile"
    
    def on_load(self, callback):
        """Handle load event for mobile UI"""
        print("[MobileUI] 📱 Loading mobile interface...")
        if self.touch_enabled:
            print("[MobileUI] Touch gestures enabled")
        callback()
    
    def rotate_screen(self, orientation):
        """Rotate screen orientation"""
        self.orientation = orientation
        print(f"[MobileUI] Screen rotated to: {orientation}")
    
    def register_gesture(self, gesture, callback):
        """Register touch gesture callbacks"""
        self.gesture_callbacks[gesture] = callback
        print(f"[MobileUI] Gesture '{gesture}' registered")


# Register all UI implementations with the factory
UIFactory.register_ui(UIType.BASIC, BasicUI)
UIFactory.register_ui(UIType.ADVANCED, AdvancedUI)
UIFactory.register_ui(UIType.MOBILE, MobileUI)


def create_ui_manager():
    """
    Utility function to create a UI manager that can switch between different UIs
    """
    class UIManager:
        def __init__(self):
            self.current_ui = None
            self.current_type = None
        
        def switch_ui(self, ui_type, **kwargs):
            """Switch to a different UI implementation"""
            try:
                self.current_ui = UIFactory.create_ui(ui_type, **kwargs)
                self.current_type = ui_type
                print(f"[UIManager] Switched to {ui_type} UI")
                return self.current_ui
            except ValueError as e:
                print(f"[UIManager] Error: {e}")
                return None
        
        def get_current_ui(self):
            """Get the current UI instance"""
            return self.current_ui
        
        def get_available_types(self):
            """Get available UI types"""
            return UIFactory.get_available_types()
    
    return UIManager()
