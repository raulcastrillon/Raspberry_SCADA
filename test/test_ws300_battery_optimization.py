"""
Test script for WS300 battery optimization features.

This script demonstrates how to use the enhanced WS300 driver for optimal battery life
in long-term connections according to the sensor specifications.
"""

import asyncio
import time
from unittest.mock import Mock, MagicMock

# Mock the MicroPython modules for testing
import sys
sys.modules['bluetooth'] = Mock()
sys.modules['micropython'] = Mock()
sys.modules['core.libs.fft'] = Mock()

# Create mock constants
from unittest.mock import patch
with patch('micropython.const', side_effect=lambda x: x):
    from src.core.drivers.ws_300 import WS300


class TestWS300BatteryOptimization:
    def __init__(self):
        self.ws300 = None
        
    async def test_long_term_connection(self):
        """Test long-term connection with battery optimization."""
        print("Testing long-term connection with battery optimization...")
        
        # Mock BLE
        mock_ble = Mock()
        
        with patch('bluetooth.BLE', return_value=mock_ble):
            self.ws300 = WS300()
            
            # Test connection with long_term=True
            connection_ready_called = False
            
            def connection_ready():
                nonlocal connection_ready_called
                connection_ready_called = True
                print("Connection ready - setting up for battery optimization")
                
                # This should enable notifications and prepare for param update
                success = self.ws300.setup_for_battery_optimized_connection(self.data_received)
                assert success, "Battery optimization setup should succeed when connected"
            
            # Simulate connection
            self.ws300._addr_type = 0
            self.ws300._addr = b'\x01\x02\x03\x04\x05\x06'
            self.ws300._conn_handle = 1
            self.ws300._connection_start_time = time.ticks_ms()
            self.ws300._long_term_connection = True
            self.ws300._services_discovered = 3
            self.ws300._characteristics_discovered = 8
            
            # Setup mock handles
            self.ws300._data_x_handle = 10
            self.ws300._data_y_handle = 12
            self.ws300._data_z_handle = 14
            
            # Test connection status
            status = self.ws300.get_connection_status()
            print(f"Connection status: {status}")
            
            assert status['connected'], "Should be connected"
            assert status['long_term_mode'], "Should be in long-term mode"
            assert not status['param_update_requested'], "Param update not yet requested"
            assert not status['battery_optimized'], "Not yet battery optimized"
            
            # Test battery optimization setup
            success = self.ws300.setup_for_battery_optimized_connection(self.data_received)
            assert success, "Battery optimization setup should succeed"
            
            print("✓ Long-term connection test passed")
    
    async def test_short_term_connection(self):
        """Test short-term connection without battery optimization."""
        print("Testing short-term connection...")
        
        mock_ble = Mock()
        
        with patch('bluetooth.BLE', return_value=mock_ble):
            ws300 = WS300()
            
            # Simulate short-term connection (default)
            ws300._addr_type = 0
            ws300._addr = b'\x01\x02\x03\x04\x05\x06'
            ws300._conn_handle = 1
            ws300._connection_start_time = time.ticks_ms()
            ws300._long_term_connection = False  # Default for short-term
            ws300._services_discovered = 3
            ws300._characteristics_discovered = 8
            
            status = ws300.get_connection_status()
            print(f"Short-term connection status: {status}")
            
            assert status['connected'], "Should be connected"
            assert not status['long_term_mode'], "Should not be in long-term mode"
            
            print("✓ Short-term connection test passed")
    
    def data_received(self, data):
        """Mock data callback."""
        print(f"Data received: {data}")
    
    async def test_connection_parameter_timing(self):
        """Test that connection parameter updates are properly timed."""
        print("Testing connection parameter timing...")
        
        mock_ble = Mock()
        
        with patch('bluetooth.BLE', return_value=mock_ble):
            ws300 = WS300()
            
            # Simulate connection
            ws300._addr_type = 0
            ws300._addr = b'\x01\x02\x03\x04\x05\x06'
            ws300._conn_handle = 1
            ws300._connection_start_time = time.ticks_ms()
            ws300._long_term_connection = True
            ws300._services_discovered = 3
            ws300._characteristics_discovered = 8
            
            # Test that parameter update is scheduled
            ws300._schedule_connection_param_update()
            
            # Verify the async task was created (would happen in real scenario)
            print("✓ Connection parameter timing test setup completed")
    
    async def run_all_tests(self):
        """Run all battery optimization tests."""
        print("Starting WS300 Battery Optimization Tests...")
        print("=" * 50)
        
        await self.test_long_term_connection()
        await self.test_short_term_connection()
        await self.test_connection_parameter_timing()
        
        print("=" * 50)
        print("All tests completed successfully!")


async def main():
    """Main test function."""
    tester = TestWS300BatteryOptimization()
    await tester.run_all_tests()
    
    print("\nBattery Optimization Features Summary:")
    print("• Long-term connections use battery-optimized parameters")
    print("• 5-second window for GATT discovery and notifications")
    print("• Automatic parameter update request after 5 seconds")
    print("• Connection monitoring and status reporting")
    print("• Automatic disconnection if parameters not accepted")
    print("• Separate handling for short-term mobile connections")


if __name__ == "__main__":
    # Run the test
    asyncio.run(main())
