"""
WS300 Vibration Sensor Usage Examples
=====================================

This file contains examples of how to use the WS300 vibration sensor
with the updated BLE driver.
"""

import asyncio
import time
from ble import WS300


class VibrationMonitor:
    """A class to monitor vibration data from WS300 sensor."""

    def __init__(self):
        self.ws300 = WS300()
        self.is_monitoring = False
        self.vibration_threshold = 5.0  # Threshold for vibration alerts

    async def connect(self):
        """Connect to the WS300 sensor."""
        print("Scanning for WS300 sensor...")
        addr_type, addr, name = await self.ws300.scan(duration_ms=5000)

        if addr_type is not None:
            print(f"Found sensor: {name} at {addr}")
            success = self.ws300.connect()
            if success:
                # Wait for connection
                while not self.ws300.is_connected():
                    await asyncio.sleep(0.1)
                print("Successfully connected to WS300!")
                return True
            else:
                print("Failed to connect to sensor")
                return False
        else:
            print("No WS300 sensor found.")
            return False

    def disconnect(self):
        """Disconnect from the sensor."""
        self.ws300.disconnect()
        print("Disconnected from sensor")

    async def continuous_monitoring(self, duration_seconds=60):
        """Continuously monitor vibrations for specified duration."""
        if not self.ws300.is_connected():
            print("Not connected to sensor")
            return

        print(f"Starting continuous monitoring for {duration_seconds} seconds...")
        self.is_monitoring = True

        # Set up notification callback
        def on_vibration_data(data):
            x, y, z = data.get("x", 0), data.get("y", 0), data.get("z", 0)
            temp = data.get("temperature")
            battery = data.get("battery")

            if x is not None and y is not None and z is not None:
                magnitude = (x**2 + y**2 + z**2) ** 0.5

                print(f"Vibration: X={x:6.2f} Y={y:6.2f} Z={z:6.2f} Magnitude={magnitude:6.2f}")

                if temp is not None:
                    print(f"Temperature: {temp:.1f}°C")
                if battery is not None:
                    print(f"Battery: {battery}%")

                # Alert if vibration exceeds threshold
                if magnitude > self.vibration_threshold:
                    print(f"⚠️  HIGH VIBRATION ALERT: {magnitude:.2f}")

                print("-" * 50)

        self.ws300.on_notify(on_vibration_data)

        # Monitor for specified duration
        start_time = time.ticks_ms()
        while self.is_monitoring and time.ticks_diff(time.ticks_ms(), start_time) < duration_seconds * 1000:
            # Periodically read all data
            self.ws300.read(on_vibration_data, "all")
            await asyncio.sleep(1)

        self.is_monitoring = False
        print("Monitoring stopped")

    async def read_specific_data(self):
        """Example of reading specific data types."""
        if not self.ws300.is_connected():
            print("Not connected to sensor")
            return

        print("Reading specific data types...")

        # Read X-axis only
        def x_callback(data):
            print(f"X-axis vibration: {data.get('x')}")

        # Read Y-axis only
        def y_callback(data):
            print(f"Y-axis vibration: {data.get('y')}")

        # Read Z-axis only
        def z_callback(data):
            print(f"Z-axis vibration: {data.get('z')}")

        # Read temperature only
        def temp_callback(data):
            print(f"Temperature: {data.get('temperature')}°C")

        # Read battery only
        def battery_callback(data):
            print(f"Battery level: {data.get('battery')}%")

        # Execute reads
        self.ws300.read(x_callback, "x")
        await asyncio.sleep(0.5)

        self.ws300.read(y_callback, "y")
        await asyncio.sleep(0.5)

        self.ws300.read(z_callback, "z")
        await asyncio.sleep(0.5)

        self.ws300.read(temp_callback, "temperature")
        await asyncio.sleep(0.5)

        self.ws300.read(battery_callback, "battery")
        await asyncio.sleep(0.5)

    def get_current_data(self):
        """Get current cached data."""
        return self.ws300.get_vibration_data()

    def stop_monitoring(self):
        """Stop the monitoring process."""
        self.is_monitoring = False


async def basic_example():
    """Basic usage example."""
    print("=== Basic WS300 Example ===")

    monitor = VibrationMonitor()

    # Connect to sensor
    if await monitor.connect():
        # Read some specific data
        await monitor.read_specific_data()

        # Get current cached data
        current_data = monitor.get_current_data()
        print(f"Current cached data: {current_data}")

        # Disconnect
        monitor.disconnect()


async def continuous_monitoring_example():
    """Continuous monitoring example."""
    print("=== Continuous Monitoring Example ===")

    monitor = VibrationMonitor()
    monitor.vibration_threshold = 3.0  # Set lower threshold for demo

    # Connect to sensor
    if await monitor.connect():
        try:
            # Monitor for 30 seconds
            await monitor.continuous_monitoring(30)
        except KeyboardInterrupt:
            print("Monitoring interrupted by user")
            monitor.stop_monitoring()
        finally:
            monitor.disconnect()


async def simple_direct_usage():
    """Simple direct usage without the wrapper class."""
    print("=== Simple Direct Usage ===")

    ws300 = WS300()

    # Scan and connect
    addr_type, addr, name = await ws300.scan()
    if addr_type is not None:
        print(f"Found WS300: {name}")
        ws300.connect()

        # Wait for connection
        while not ws300.is_connected():
            await asyncio.sleep(0.1)

        print("Connected! Reading data...")

        # Read data a few times
        for i in range(5):

            def print_data(data):
                x = data.get("x", "N/A")
                y = data.get("y", "N/A")
                z = data.get("z", "N/A")
                temp = data.get("temperature", "N/A")
                print(f"Reading {i + 1}: X={x} Y={y} Z={z} Temp={temp}°C")

            ws300.read(print_data, "all")
            await asyncio.sleep(2)

        # Use convenience methods
        print(f"X-axis: {ws300.get_x_axis()}")
        print(f"Y-axis: {ws300.get_y_axis()}")
        print(f"Z-axis: {ws300.get_z_axis()}")
        print(f"Temperature: {ws300.get_temperature()}°C")
        print(f"Battery: {ws300.get_battery_level()}%")

        ws300.disconnect()
    else:
        print("No WS300 sensor found")


if __name__ == "__main__":
    print("WS300 Vibration Sensor Examples")
    print("===============================")

    # Choose which example to run
    example_choice = 1  # Change this to run different examples

    if example_choice == 1:
        asyncio.run(basic_example())
    elif example_choice == 2:
        asyncio.run(continuous_monitoring_example())
    elif example_choice == 3:
        asyncio.run(simple_direct_usage())
    else:
        print("Invalid example choice")
