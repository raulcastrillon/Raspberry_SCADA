import asyncio
import gc
import sys
import bluetooth
import struct
import time

from micropython import const
from core.libs.fft import compute_fft, rms_global, find_top_peaks
from core.libs.utils import params_to_array

# Bluetooth IRQ event constants
_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)
_IRQ_GATTC_SERVICE_RESULT = const(9)
_IRQ_GATTC_SERVICE_DONE = const(10)
_IRQ_GATTC_CHARACTERISTIC_RESULT = const(11)
_IRQ_GATTC_CHARACTERISTIC_DONE = const(12)
_IRQ_GATTC_READ_RESULT = const(15)
_IRQ_GATTC_READ_DONE = const(16)
_IRQ_GATTC_NOTIFY = const(18)

# Connection parameter constants for battery life optimization
_CONN_INTERVAL_MIN_US = const(30000)  # 30ms (30 * 1000us)
_CONN_INTERVAL_MAX_US = const(800000)  # 800ms (800 * 1000us)

_ADV_IND = const(0x00)  # Advertising Indication
_ADV_DIRECT_IND = const(0x01)  # Directed Advertising Indication
_SCAN_RSP = const(0x04)  # Scan Response

_ADV_TYPE_NAME = const(0x09)
_ADV_TYPE_MANUFACTURER = const(0xFF)

_PARAM_UUID = bluetooth.UUID("90829500-5B49-42CB-9683-3A68B834786F")
_PARAM_CONFIG_UUID = bluetooth.UUID("90829501-5B49-42CB-9683-3A68B834786F")

_STATUS_UUID = bluetooth.UUID("90829700-5B49-42CB-9683-3A68B834786F")
_STATUS_BATTERY_UUID = bluetooth.UUID("90829702-5B49-42CB-9683-3A68B834786F")
_STATUS_READING_QUE_UUID = bluetooth.UUID("90829703-5B49-42CB-9683-3A68B834786F")

_DATA_UUID = bluetooth.UUID("90829600-5B49-42CB-9683-3A68B834786F")
_DATA_Z_UUID = bluetooth.UUID("90829601-5B49-42CB-9683-3A68B834786F")
_DATA_Z_PAGE_UUID = bluetooth.UUID("90829603-5B49-42CB-9683-3A68B834786F")

_DATA_TEMP_UUID = bluetooth.UUID("90829602-5B49-42CB-9683-3A68B834786F")

_DATA_X_UUID = bluetooth.UUID("90829604-5B49-42CB-9683-3A68B834786F")
_DATA_X_PAGE_UUID = bluetooth.UUID("90829605-5B49-42CB-9683-3A68B834786F")

_DATA_Y_UUID = bluetooth.UUID("90829606-5B49-42CB-9683-3A68B834786F")
_DATA_Y_PAGE_UUID = bluetooth.UUID("90829607-5B49-42CB-9683-3A68B834786F")

_TIME_READ_RATE = const(3600000)  # 1 hour in milliseconds
# _TIME_READ_RATE = const(600000)  # 10 minutes in milliseconds test only!!


def decode_field(payload, adv_type):
    i = 0
    result = []
    while i + 1 < len(payload):
        if payload[i + 1] == adv_type:
            result.append(payload[i + 2 : i + payload[i] + 1])
        i += 1 + payload[i]
    return result


def decode_name(payload):
    n = decode_field(payload, _ADV_TYPE_NAME)
    return str(n[0], "utf-8") if n else ""


def decode_manufacturer_data(payload):
    fields = decode_field(bytes(payload), _ADV_TYPE_MANUFACTURER)
    if len(fields) == 0:
        return None
    data = fields[0]
    if len(data) < 12:
        return None

    return {
        "cic": struct.unpack("<H", data[:2])[0],
        "serial_number": struct.unpack("<L", data[2:6])[0],
        "data_ready_flag": data[6],
        "error_code": data[7],
        "adv_count": struct.unpack("<I", data[8:12])[0],
    }


class WS300:
    _ble: bluetooth.BLE = None
    _instances: list = []
    _is_scanning = False
    _is_connecting = False

    def __init__(self):
        # Last read rate in milliseconds (initialized to negative to force first read)
        self.last_read_rate = _TIME_READ_RATE * -1
        self.local_read_rate = _TIME_READ_RATE  # Local read rate in milliseconds (2 minutes)
        WS300._instances.append(self)
        self._reset()
        # Cached values for vibration data
        self._update_values = False
        self._vibration_data = {
            # Factory Default Configs
            "config": None,
            "x": None,
            "x_buffer": bytearray(),
            "y": None,
            "y_buffer": bytearray(),
            "z": None,
            "z_buffer": bytearray(),
            "temperature": None,
            "battery": None,
        }

    def __del__(self):
        if self in WS300._instances:
            WS300._instances.remove(self)
        if not WS300._instances:
            WS300._ble.active(False)
            WS300._ble = None

    @staticmethod
    def ble_irq(event, data):
        for instance in WS300._instances:
            result = instance._irq(event, data)
            if result is not None:
                return result

    @staticmethod
    def ensure_active():
        if WS300._ble is None:
            WS300._ble = bluetooth.BLE()
            WS300._ble.irq(WS300.ble_irq)
        if not WS300._ble.active():
            WS300._ble.active(True)

    def _reset(self):
        self._char_discovery_queue = []
        self._wait_for_notify = []

        # Cached name and address from a successful scan.
        self._name = None
        self._addr_type = None
        self._addr = None
        self._serial = None  # Serial number of the WS300 device

        # Callbacks for completion of various operations.
        # These reset back to None after being invoked.
        self._scan_callback = None
        self._conn_callback = None
        self._read_callback = None

        # Persistent callback for when new data is notified from the device.
        self._notify_callback = None

        # Connected device.
        self._conn_handle = None

        # Connection parameter management
        self._conn_start_time = None

        # Service handles
        self._param_start_handle = None
        self._param_end_handle = None
        self._status_start_handle = None
        self._status_end_handle = None
        self._data_start_handle = None
        self._data_end_handle = None

        # Characteristic handles
        self._param_config_handle = None
        self._status_battery_handle = None
        self._status_reading_que_handle = None
        self._data_x_handle = None
        self._data_x_page_handle = None
        self._data_y_handle = None
        self._data_y_page_handle = None
        self._data_z_handle = None
        self._data_z_page_handle = None
        self._data_temp_handle = None

        # Services discovered flags
        self._services_discovered = 0
        self._characteristics_discovered = 0

    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            addr_type, addr, adv_type, rssi, adv_data = data
            if adv_type in (_ADV_IND, _ADV_DIRECT_IND, _SCAN_RSP):
                name = decode_name(adv_data)
                if name and "WS300" in name:
                    manuf = decode_manufacturer_data(adv_data)
                    if manuf and manuf["serial_number"] == self._serial:
                        print(f"Found WS300 device: {name}")
                        self._addr_type = addr_type
                        self._addr = bytes(addr)  # Note: addr buffer is owned by caller so need to copy it.
                        self._name = name
                        self._ble.gap_scan(None)

        elif event == _IRQ_SCAN_DONE:
            WS300._is_scanning = False
            print("Scan completed.")
            if self._scan_callback:
                if self._addr:
                    # Found a device during the scan (and the scan was explicitly stopped).
                    self._scan_callback(self._addr_type, self._addr, self._name)
                    self._scan_callback = None
                else:
                    # Scan timed out.
                    self._scan_callback(None, None, None)

        elif event == _IRQ_PERIPHERAL_CONNECT:
            # Connect successful.
            conn_handle, addr_type, addr = data
            if addr_type == self._addr_type and addr == self._addr:
                self._conn_handle = conn_handle
                self._conn_start_time = time.ticks_ms()
                print("Connected to WS300 device. Starting GATT discovery phase.")
                self._ble.gattc_discover_services(self._conn_handle)

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            # Disconnect (either initiated by us or the remote end).
            conn_handle, addr_type, addr = data
            if conn_handle == self._conn_handle and addr_type == self._addr_type and addr == self._addr:
                # If it was initiated by us, it'll already be reset.
                print("Disconnected from WS300 device.")
                self._reset()

        elif event == _IRQ_GATTC_SERVICE_RESULT:
            # Connected device returned a service.
            conn_handle, start_handle, end_handle, uuid = data
            if conn_handle == self._conn_handle:
                if uuid == _PARAM_UUID:
                    self._param_start_handle, self._param_end_handle = start_handle, end_handle
                    self._services_discovered += 1
                elif uuid == _STATUS_UUID:
                    self._status_start_handle, self._status_end_handle = start_handle, end_handle
                    self._services_discovered += 1
                elif uuid == _DATA_UUID:
                    self._data_start_handle, self._data_end_handle = start_handle, end_handle
                    self._services_discovered += 1

        elif event == _IRQ_GATTC_SERVICE_DONE:
            # Service query complete.
            if self._services_discovered > 0:
                if self._param_start_handle and self._param_end_handle:
                    self._char_discovery_queue.append((self._param_start_handle, self._param_end_handle))

                if self._status_start_handle and self._status_end_handle:
                    self._char_discovery_queue.append((self._status_start_handle, self._status_end_handle))

                if self._data_start_handle and self._data_end_handle:
                    self._char_discovery_queue.append((self._data_start_handle, self._data_end_handle))

                self._discover_next_characteristic_set()

            else:
                print("Failed to find WS300 services.")

        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            # Connected device returned a characteristic.
            conn_handle, def_handle, value_handle, properties, uuid = data
            if conn_handle == self._conn_handle:
                if uuid == _PARAM_CONFIG_UUID:
                    self._param_config_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _STATUS_BATTERY_UUID:
                    self._status_battery_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _STATUS_READING_QUE_UUID:
                    self._status_reading_que_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_X_UUID:
                    self._data_x_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_X_PAGE_UUID:
                    self._data_x_page_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_Y_UUID:
                    self._data_y_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_Y_PAGE_UUID:
                    self._data_y_page_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_Z_UUID:
                    self._data_z_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_Z_PAGE_UUID:
                    self._data_z_page_handle = value_handle
                    self._characteristics_discovered += 1
                elif uuid == _DATA_TEMP_UUID:
                    self._data_temp_handle = value_handle
                    self._characteristics_discovered += 1

        elif event == _IRQ_GATTC_CHARACTERISTIC_DONE:
            # Characteristic query complete.
            if self._services_discovered > 0:
                # We've finished connecting and discovering device, fire the connect callback.
                action = self._discover_next_characteristic_set()
                if not action:
                    print("GATT discovery complete. Setting up notifications...")
                    WS300._is_connecting = False
                    if self._conn_callback:
                        self._conn_callback()

            else:
                print("Failed to find WS300 characteristics.")

        elif event == _IRQ_GATTC_READ_RESULT:
            # A read completed successfully.
            conn_handle, value_handle, char_data = data
            if conn_handle == self._conn_handle:
                self._update_value(value_handle, char_data)
                if self._read_callback:
                    self._read_callback(self._vibration_data)
                    self._read_callback = None

        elif event == _IRQ_GATTC_READ_DONE:
            # Read completed (no-op).
            conn_handle, value_handle, status = data

        elif event == _IRQ_GATTC_NOTIFY:
            # Handle notifications from the device.
            conn_handle, value_handle, notify_data = data
            if conn_handle == self._conn_handle:
                self._update_value(value_handle, notify_data)

    def _discover_next_characteristic_set(self):
        if not self._char_discovery_queue:
            return False

        start_handle, end_handle = self._char_discovery_queue.pop(0)
        self._ble.gattc_discover_characteristics(self._conn_handle, start_handle, end_handle)
        return True

    def _ensure_buffer_type(self, axis):
        """Ensure the buffer for the given axis is a bytearray."""
        buffer_key = f"{axis}_buffer"
        if not isinstance(self._vibration_data[buffer_key], bytearray):
            print(f"Warning: {buffer_key} is not bytearray, reinitializing...")
            self._vibration_data[buffer_key] = bytearray()
        return self._vibration_data[buffer_key]

    def _q_to_float(self, q_val):
        # Convierte un valor Qm.n a float
        # Determina el número de bits y la posición del punto decimal
        config = self._vibration_data.get("config", {})
        if config.get("g_mode", 0) == 0:
            n = 12
        elif config["g_mode"] == 1:
            n = 11
        elif config["g_mode"] == 2:
            n = 10
        elif config["g_mode"] == 3:
            n = 9
        # Asumimos que q_val ya es entero con signo (gracias a struct.unpack)
        return q_val / (1 << n)

    def _raw_data_to_acceleration(self, raw_data):
        """
        Convierte los datos crudos de vibración a aceleración en mm/s².

        Args:
            raw_data: Lista de aceleraciones en unidades g

        Returns:
            Lista de aceleraciones en mm/s²
        """
        # Conversión de g a mm/s²
        # 1g = 9806.65 mm/s²
        g_to_mm_per_s2 = 9806.65

        # Convertir cada valor de g a mm/s²
        for i in range(len(raw_data)):
            raw_data[i] = raw_data[i] * g_to_mm_per_s2

        return raw_data

    async def update_axis(self):
        if self.is_connected():
            print("Disconnecting to preserve sensor battery life")
            self.disconnect()

        print("All data pages received, processing peaks...")
        for axis in ["x", "y", "z"]:
            buffer = self._ensure_buffer_type(axis)
            count = len(buffer) // 2
            raw = [self._q_to_float(sample) for sample in struct.unpack(f"<{count}h", buffer)]
            calibrated_fs = self._vibration_data["config"]["calibrated_fs"]
            freq_bins, magnitude = compute_fft(raw, calibrated_fs)
            peaks = find_top_peaks(freq_bins, magnitude, 20)
            self._raw_data_to_acceleration(raw)
            rms = rms_global(raw, calibrated_fs)
            print(f"RMS {axis}: {rms:.4f} mm/s²")
            self._vibration_data[axis] = [rms] + peaks
            if self._notify_callback:
                self._notify_callback(axis, self._vibration_data[axis])
            self._vibration_data[f"{axis}_buffer"] = bytearray()
            gc.collect()
            await asyncio.sleep(0.2)  # Yield control to the event loop

        self._update_values = False

    def _update_value(self, value_handle, data):
        """Update the appropriate value based on the characteristic handle."""
        try:
            if value_handle == self._param_config_handle:
                # Configuration data
                self._vibration_data["config"] = {
                    "serial_number": struct.unpack("<I", data[:4])[0],
                    "read_rate": data[4],
                    "g_mode": data[5],
                    "freq_mode": data[6],
                    "coupling": data[7],
                    "read_period": struct.unpack("<H", data[8:10])[0],
                    "num_samples": struct.unpack("<H", data[10:14])[0],
                    "calibrated_fs": struct.unpack("<H", data[14:16])[0],
                    "fmax": struct.unpack("<H", data[16:18])[0],
                }
                print(f"Ws300: {self._vibration_data['config']}")
                if self._notify_callback:
                    self._notify_callback("config", self._vibration_data["config"])
            elif value_handle == self._status_battery_handle:
                # Battery level (percentage)
                self._vibration_data["battery"] = int(struct.unpack("<B", data[:1])[0])
                print(f"Battery level data received: {self._vibration_data['battery']}")
                if self._notify_callback:
                    self._notify_callback("battery", self._vibration_data["battery"])
            elif value_handle == self._data_temp_handle:
                # Temperature data in degrees Celsius
                self._vibration_data["temperature"] = int(struct.unpack("<B", data[:1])[0])
                print(f"Temperature data received: {self._vibration_data['temperature']}")
                if self._notify_callback:
                    self._notify_callback("temperature", self._vibration_data["temperature"])
                self._wait_for_notify.remove(self._data_temp_handle)
            elif value_handle == self._data_x_page_handle:
                # X-axis page data
                page = struct.unpack("<B", data[:1])[0]
                if page == 0:
                    self._vibration_data["x_buffer"] = bytearray()  # Reset buffer for x-axis data
                elif len(self._ensure_buffer_type("x")) >= page * 242:
                    print(f"X-axis page {page} complete, processing data...")
                    self._wait_for_notify.remove(self._data_x_handle)
            elif value_handle == self._data_x_handle:
                # X-axis vibration data
                self._ensure_buffer_type("x").extend(data[2:])
            elif value_handle == self._data_y_page_handle:
                # Y-axis page data
                page = struct.unpack("<B", data[:1])[0]
                if page == 0:
                    self._vibration_data["y_buffer"] = bytearray()  # Reset buffer for Y-axis data
                elif len(self._ensure_buffer_type("y")) >= page * 242:
                    print(f"y-axis page {page} complete, processing data...")
                    self._wait_for_notify.remove(self._data_y_handle)
            elif value_handle == self._data_y_handle:
                # Y-axis vibration data
                self._ensure_buffer_type("y").extend(data[2:])
            elif value_handle == self._data_z_page_handle:
                # Z-axis page data
                page = struct.unpack("<B", data[:1])[0]
                if page == 0:
                    self._vibration_data["z_buffer"] = bytearray()  # Reset buffer for Z-axis data
                elif len(self._ensure_buffer_type("z")) >= page * 242:
                    print(f"z-axis page {page} complete, processing data...")
                    self._wait_for_notify.remove(self._data_z_handle)
            elif value_handle == self._data_z_handle:
                # Z-axis vibration data
                self._ensure_buffer_type("z").extend(data[2:])

            if not self._wait_for_notify:
                self._update_values = True

        except Exception as e:
            sys.print_exception(e)
            print(f"Error updating value for handle {value_handle}: {e}")

    # Returns true if we've successfully connected and discovered characteristics.
    def is_connected(self):
        return self._conn_handle is not None and len(self._char_discovery_queue) == 0

    # Find a device advertising the environmental sensor service.
    def scan(self, duration_ms=0, scan_callback=None):
        print("Bluetoth scanning for devices...")
        WS300.ensure_active()
        self._scan_callback = scan_callback
        WS300._is_scanning = True
        self._addr_type = None
        self._addr = None
        self._name = None
        scan_window_us = 100_000
        scan_interval_us = scan_window_us
        self._ble.gap_scan(duration_ms, scan_interval_us, scan_window_us, True)

    # Connect to the specified device (otherwise use cached address from a scan).
    def connect(self, addr_type=None, addr=None, callback=None):
        """
        Connect to WS300 device.

        Args:
            addr_type: Address type
            addr: Device address
            callback: Connection completion callback
        """
        self._addr_type = addr_type or self._addr_type
        self._addr = addr or self._addr
        self._conn_callback = callback
        if self._addr_type is None or self._addr is None:
            return False
        WS300._is_connecting = True
        print("Connecting to WS300 (short-term)...")
        self._ble.gap_connect(
            self._addr_type,
            self._addr,
            30000,  # scan_duration_ms
            _CONN_INTERVAL_MIN_US,  # min_conn_interval_us
            _CONN_INTERVAL_MAX_US,  # max_conn_interval_us
        )

        async def timeout_handler():
            """Handle connection timeout."""
            print("Waiting for connection to complete...")
            await asyncio.sleep(60)  # Wait for 60 seconds before timing out
            if not self.is_connected() and WS300._is_connecting:
                print("Connection timed out. Disconnecting if connected...")
                self.disconnect()

        asyncio.create_task(timeout_handler())
        return True

    # Disconnect from current device.
    def disconnect(self):
        if self._conn_handle is None:
            return
        try:
            self._ble.gap_disconnect(self._conn_handle)
        except OSError as e:
            print("Disconnect", e)
        self._reset()

    def start_reading(self):
        if not self.is_connected():
            print("Not connected to a device.")
            return False

        print("!! Take an on demand reading... !!")
        self.last_read_rate = time.ticks_ms()
        # Read all available characteristics.
        if self._data_x_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._status_reading_que_handle, struct.pack("<B", 1))
            except Exception as e:
                print(f"Failed to write config: {e}")
                return False
        return True

    def read_char(self, char_handle):
        """Read the configuration of the device."""
        if not self.is_connected():
            print("Not connected to a device.")
            return False

        if self._param_config_handle:
            try:
                self._ble.gattc_read(self._conn_handle, char_handle)
            except Exception as e:
                print(f"Failed to read config: {e}")
                return None
        else:
            print("Parameter config handle not found.")
            return None

        self._vibration_data["config"] = None

    # Sets a callback to be invoked when the device notifies us.
    def on_notify(self, callback=None):
        """
        Enable notifications and set callback.

        Note: For battery optimization, this should be called within the first 5 seconds
        of connection before connection parameters are updated.
        """
        self._notify_callback = callback
        self._wait_for_notify = [
            self._data_x_handle,
            self._data_y_handle,
            self._data_z_handle,
            self._data_temp_handle,
        ]

        # Enable notifications for all available characteristics
        for handle in [
            self._data_x_handle,
            self._data_x_page_handle,
            self._data_y_handle,
            self._data_y_page_handle,
            self._data_z_handle,
            self._data_z_page_handle,
            self._data_temp_handle,
        ]:
            try:
                self._ble.gattc_write(self._conn_handle, handle + 1, struct.pack("<H", 1))
            except Exception as e:
                print(f"Failed to enable notifications for handle {handle}: {e}")

        for axis in ["x", "y", "z"]:
            self._vibration_data[f"{axis}_buffer"] = bytearray()

    def setup_for_optimized_connection(self, notify_callback=None):
        """
        Setup the connection for optimal battery life according to WS300 specifications.

        This method should be called immediately after connection to:
        1. Enable notifications within the 5-second window
        2. Prepare for automatic connection parameter updates

        Args:
            notify_callback: Callback function for data notifications
        """
        if not self.is_connected():
            print("Error: Not connected to device")
            return False

        # Enable notifications immediately
        self.on_notify(notify_callback)
        self.read_char(self._param_config_handle)
        self.read_char(self._status_battery_handle)
        self.start_reading()

        return True

    def scan_device_done(self, addr_type, addr, name):
        if not addr_type or not addr:
            print("❌ No se encontró el dispositivo WS300 ")
            return
        self.connect(addr_type, addr, self.setup_for_optimized_connection)

    async def take_reading(self, serial):
        if self._update_values:
            await self.update_axis()

        time_diff = time.ticks_diff(time.ticks_ms(), self.last_read_rate)
        self._serial = serial
        if time_diff > self.local_read_rate:
            if not WS300._is_scanning and not WS300._is_connecting:
                if self.is_connected():
                    self.start_reading()
                else:
                    self.scan(duration_ms=35000, scan_callback=self.scan_device_done)

    async def read_async(self, channel=0, config={}):
        try:
            parameters = params_to_array(
                config.get("params", ""),
                [""],
            )
            serial = int(parameters[0])  # Serial number of the WS300 device

            await self.take_reading(serial)

            if channel == 0:
                return self._vibration_data["battery"]
            elif channel == 1:
                return self._vibration_data["temperature"]
            elif channel == 2:
                return self._vibration_data["x"]
            elif channel == 3:
                return self._vibration_data["y"]
            elif channel == 4:
                return self._vibration_data["z"]
            else:
                raise ValueError(f"Channel {channel} not valid. Must be 0, 1, 2, 3, or 4.")
        except Exception as e:
            sys.print_exception(e)
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
