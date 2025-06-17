"""
WS300 Configuration and Utility Functions
=========================================

This module provides configuration constants and utility functions
for working with the WS300 vibration sensor.
"""

from micropython import const

# WS300 Service UUIDs
WS300_PARAM_SERVICE = "90829500-5B49-42CB-9683-3A68B834786F"
WS300_STATUS_SERVICE = "90829700-5B49-42CB-9683-3A68B834786F"
WS300_DATA_SERVICE = "90829600-5B49-42CB-9683-3A68B834786F"

# WS300 Characteristic UUIDs
WS300_CHARACTERISTICS = {
    'param_config': "90829501-5B49-42CB-9683-3A68B834786F",
    'status_battery': "90829702-5B49-42CB-9683-3A68B834786F",
    'status_reading_queue': "90829703-5B49-42CB-9683-3A68B834786F",
    'data_x': "90829604-5B49-42CB-9683-3A68B834786F",
    'data_y': "90829606-5B49-42CB-9683-3A68B834786F",
    'data_z': "90829601-5B49-42CB-9683-3A68B834786F",
    'data_temperature': "90829602-5B49-42CB-9683-3A68B834786F",
    'data_x_page': "90829605-5B49-42CB-9683-3A68B834786F",
    'data_y_page': "90829607-5B49-42CB-9683-3A68B834786F",
    'data_z_page': "90829603-5B49-42CB-9683-3A68B834786F"
}

# Data interpretation constants
VIBRATION_SCALE = const(100)  # Scale factor for vibration data
TEMPERATURE_SCALE = const(100)  # Scale factor for temperature data

# Vibration thresholds (in scaled units)
VIBRATION_THRESHOLDS = {
    'low': 2.0,
    'medium': 5.0,
    'high': 10.0,
    'critical': 20.0
}

# Battery level thresholds
BATTERY_THRESHOLDS = {
    'critical': 10,  # %
    'low': 25,       # %
    'medium': 50,    # %
    'good': 75       # %
}


class WS300Config:
    """Configuration class for WS300 sensor."""
    
    def __init__(self):
        self.scan_duration = 5000  # ms
        self.connection_timeout = 10000  # ms
        self.read_interval = 1000  # ms
        self.notification_enabled = True
        self.auto_reconnect = True
        self.vibration_threshold = VIBRATION_THRESHOLDS['medium']
        self.battery_warning_level = BATTERY_THRESHOLDS['low']
    
    def set_vibration_threshold(self, level):
        """Set vibration threshold by level name or value."""
        if isinstance(level, str) and level in VIBRATION_THRESHOLDS:
            self.vibration_threshold = VIBRATION_THRESHOLDS[level]
        elif isinstance(level, (int, float)):
            self.vibration_threshold = float(level)
        else:
            raise ValueError(f"Invalid threshold level: {level}")
    
    def set_battery_warning_level(self, level):
        """Set battery warning level by level name or value."""
        if isinstance(level, str) and level in BATTERY_THRESHOLDS:
            self.battery_warning_level = BATTERY_THRESHOLDS[level]
        elif isinstance(level, int) and 0 <= level <= 100:
            self.battery_warning_level = level
        else:
            raise ValueError(f"Invalid battery level: {level}")


def calculate_vibration_magnitude(x, y, z):
    """Calculate the magnitude of vibration from X, Y, Z components."""
    if x is None or y is None or z is None:
        return None
    return (x**2 + y**2 + z**2)**0.5


def classify_vibration_level(magnitude, thresholds=None):
    """Classify vibration level based on magnitude."""
    if magnitude is None:
        return "unknown"
    
    if thresholds is None:
        thresholds = VIBRATION_THRESHOLDS
    
    if magnitude < thresholds['low']:
        return "minimal"
    elif magnitude < thresholds['medium']:
        return "low"
    elif magnitude < thresholds['high']:
        return "medium"
    elif magnitude < thresholds['critical']:
        return "high"
    else:
        return "critical"


def classify_battery_level(battery_percent, thresholds=None):
    """Classify battery level based on percentage."""
    if battery_percent is None:
        return "unknown"
    
    if thresholds is None:
        thresholds = BATTERY_THRESHOLDS
    
    if battery_percent <= thresholds['critical']:
        return "critical"
    elif battery_percent <= thresholds['low']:
        return "low"
    elif battery_percent <= thresholds['medium']:
        return "medium"
    elif battery_percent <= thresholds['good']:
        return "good"
    else:
        return "excellent"


def format_vibration_data(data):
    """Format vibration data for display."""
    if not data:
        return "No data available"
    
    x = data.get('x')
    y = data.get('y')
    z = data.get('z')
    temp = data.get('temperature')
    battery = data.get('battery')
    
    lines = []
    
    if x is not None and y is not None and z is not None:
        magnitude = calculate_vibration_magnitude(x, y, z)
        level = classify_vibration_level(magnitude)
        lines.append(f"Vibration: X={x:6.2f} Y={y:6.2f} Z={z:6.2f}")
        lines.append(f"Magnitude: {magnitude:6.2f} ({level})")
    
    if temp is not None:
        lines.append(f"Temperature: {temp:.1f}°C")
    
    if battery is not None:
        battery_level = classify_battery_level(battery)
        lines.append(f"Battery: {battery}% ({battery_level})")
    
    return "\n".join(lines) if lines else "No valid data"


def is_vibration_alert(data, threshold=None):
    """Check if vibration data triggers an alert."""
    if not data:
        return False
    
    x = data.get('x')
    y = data.get('y')
    z = data.get('z')
    
    if x is None or y is None or z is None:
        return False
    
    magnitude = calculate_vibration_magnitude(x, y, z)
    
    if threshold is None:
        threshold = VIBRATION_THRESHOLDS['medium']
    
    return magnitude > threshold


def is_battery_low(data, threshold=None):
    """Check if battery level is low."""
    if not data:
        return False
    
    battery = data.get('battery')
    if battery is None:
        return False
    
    if threshold is None:
        threshold = BATTERY_THRESHOLDS['low']
    
    return battery <= threshold


# Example usage and testing functions
def test_utility_functions():
    """Test the utility functions with sample data."""
    test_data = {
        'x': 3.5,
        'y': 2.1,
        'z': 4.8,
        'temperature': 23.5,
        'battery': 85
    }
    
    print("Testing utility functions:")
    print(f"Sample data: {test_data}")
    print()
    
    magnitude = calculate_vibration_magnitude(test_data['x'], test_data['y'], test_data['z'])
    print(f"Vibration magnitude: {magnitude:.2f}")
    
    vib_level = classify_vibration_level(magnitude)
    print(f"Vibration level: {vib_level}")
    
    battery_level = classify_battery_level(test_data['battery'])
    print(f"Battery level: {battery_level}")
    
    print()
    print("Formatted output:")
    print(format_vibration_data(test_data))
    
    print()
    print(f"Vibration alert: {is_vibration_alert(test_data)}")
    print(f"Battery low: {is_battery_low(test_data)}")


if __name__ == "__main__":
    test_utility_functions()
