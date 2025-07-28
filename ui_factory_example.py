#!/usr/bin/env python3
"""
Example usage of the UI Factory pattern
This file demonstrates how to use the UI factory to create and switch between different UI implementations
"""

# Import the UI system
from src.core.board.ui import UIType, UIEvent, UIState
from src.core.board.ui_implementations import create_ui_manager


def main():
    """Example usage of the UI factory system"""
    
    print("=== UI Factory Pattern Example ===\n")
    
    # Create a UI manager
    ui_manager = create_ui_manager()
    
    # Show available UI types
    print("Available UI types:", ui_manager.get_available_types())
    print()
    
    # Example 1: Create and use Basic UI
    print("1. Creating Basic UI...")
    basic_ui = ui_manager.switch_ui(UIType.BASIC, device_name="ESP32 Sensor")
    if basic_ui:
        basic_ui.wifi_status(-65)
        basic_ui.set_state(UIState.CONFIG)
        print(f"Version: {basic_ui.get_version()}")
        print()
    
    # Example 2: Switch to Advanced UI
    print("2. Switching to Advanced UI...")
    advanced_ui = ui_manager.switch_ui(UIType.ADVANCED, display_size=(480, 320), color_depth=24)
    if advanced_ui:
        advanced_ui.wifi_status(-55)
        advanced_ui.set_state(UIState.MAIN)
        advanced_ui.toggle_animations()
        print(f"Version: {advanced_ui.get_version()}")
        print()
    
    # Example 3: Switch to Mobile UI
    print("3. Switching to Mobile UI...")
    mobile_ui = ui_manager.switch_ui(UIType.MOBILE, touch_enabled=True, orientation="landscape")
    if mobile_ui:
        mobile_ui.wifi_status(-70)
        mobile_ui.rotate_screen("portrait")
        mobile_ui.register_gesture("swipe_left", lambda: print("Swipe left detected!"))
        print(f"Version: {mobile_ui.get_version()}")
        print()
    
    # Example 4: Event handling
    print("4. Testing event handling...")
    current_ui = ui_manager.get_current_ui()
    if current_ui:
        # Register event callbacks
        current_ui.on_event(UIEvent.SEND_DATA, lambda: print("Data send event triggered!"))
        current_ui.on_event(UIEvent.START_OTA, lambda: print("OTA update started!"))
        
        # Trigger events
        current_ui.trigger_event(UIEvent.SEND_DATA)
        current_ui.trigger_event(UIEvent.START_OTA)
        print()
    
    # Example 5: Error handling
    print("5. Testing error handling...")
    try:
        invalid_ui = ui_manager.switch_ui("invalid_type")
    except:
        print("Handled invalid UI type gracefully")
    
    print("\n=== Example completed ===")


def create_custom_ui_example():
    """Example of how to create a custom UI implementation"""
    
    from src.core.board.ui import UIComponent, UIFactory
    
    class CustomDisplayUI(UIComponent):
        """Custom UI for a specific display type"""
        
        def __init__(self, display_driver="SSD1306"):
            super().__init__()
            self.display_driver = display_driver
            self.version = "1.0.0-custom"
        
        def hw_reset(self):
            print(f"[CustomDisplayUI] Resetting {self.display_driver} display")
        
        def wifi_status(self, rssi):
            # Custom WiFi display for OLED
            dots = "●" * max(0, min(5, (rssi + 100) // 15))
            print(f"[CustomDisplayUI] WiFi: {dots}")
        
        def set_state(self, state):
            self.state = state
            print(f"[CustomDisplayUI] Display state: {state}")
        
        def get_version(self):
            return f"{self.version} ({self.display_driver})"
        
        def on_load(self, callback):
            print(f"[CustomDisplayUI] Initializing {self.display_driver}...")
            callback()
    
    # Register the custom UI
    UIFactory.register_ui("custom_display", CustomDisplayUI)
    
    # Use the custom UI
    ui_manager = create_ui_manager()
    custom_ui = ui_manager.switch_ui("custom_display", display_driver="SH1106")
    if custom_ui:
        custom_ui.wifi_status(-80)
        print(f"Custom UI Version: {custom_ui.get_version()}")


if __name__ == "__main__":
    main()
    print()
    create_custom_ui_example()
