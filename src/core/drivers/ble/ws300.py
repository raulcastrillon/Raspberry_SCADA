import asyncio
import bluetooth
import struct
import time

from micropython import const
from core.libs.fft import compute_fft, plot_spectrum_ascii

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

_ADV_TYPE_NAME = const(0x09)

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


class WS300:
    def __init__(self):
        self._ble = bluetooth.BLE()
        self._ble.active(True)
        self._ble.irq(self._irq)

        self._reset()

    def _reset(self):
        self._is_scanning = False
        self._char_discovery_queue = []

        # Cached name and address from a successful scan.
        self._name = None
        self._addr_type = None
        self._addr = None

        # Cached values for vibration data
        self._vibration_data = {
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

        # Callbacks for completion of various operations.
        # These reset back to None after being invoked.
        self._scan_callback = None
        self._conn_callback = None
        self._read_callback = None

        # Persistent callback for when new data is notified from the device.
        self._notify_callback = None

        # Connected device.
        self._conn_handle = None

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
            name = decode_name(adv_data) or "?"
            if "WS300" in name:
                # Found a potential device, remember it and stop scanning.
                self._addr_type = addr_type
                self._addr = bytes(addr)  # Note: addr buffer is owned by caller so need to copy it.
                self._name = name
                self._ble.gap_scan(None)

        elif event == _IRQ_SCAN_DONE:
            self._is_scanning = False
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
                self._ble.gattc_discover_services(self._conn_handle)

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            # Disconnect (either initiated by us or the remote end).
            conn_handle, _, _ = data
            if conn_handle == self._conn_handle:
                # If it was initiated by us, it'll already be reset.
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
                    self._char_discovery_queue.append(("param", self._param_start_handle, self._param_end_handle))

                if self._status_start_handle and self._status_end_handle:
                    self._char_discovery_queue.append(("status", self._status_start_handle, self._status_end_handle))

                if self._data_start_handle and self._data_end_handle:
                    self._char_discovery_queue.append(("data", self._data_start_handle, self._data_end_handle))

                self.discover_next_characteristic_set()

            else:
                print("Failed to find WS300 services.")

        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            # Connected device returned a characteristic.
            conn_handle, def_handle, value_handle, properties, uuid = data
            print(f"Characteristic found: {uuid}, handle: {value_handle}, properties: {properties}")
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
            if self._characteristics_discovered > 0:
                # We've finished connecting and discovering device, fire the connect callback.
                self.discover_next_characteristic_set()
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
                if self._notify_callback:
                    self._notify_callback(self._vibration_data)

    def discover_next_characteristic_set(self):
        if not self._char_discovery_queue:
            print("All characteristics discovered.")
            return

        label, start_handle, end_handle = self._char_discovery_queue.pop(0)
        print(f"Discovering characteristics for {label}...")
        self._ble.gattc_discover_characteristics(self._conn_handle, start_handle, end_handle)

    # Returns true if we've successfully connected and discovered characteristics.
    def is_connected(self):
        return self._conn_handle is not None and len(self._char_discovery_queue) == 0

    # Find a device advertising the environmental sensor service.
    async def scan(self, duration_ms=30000):
        self._addr_type = None
        self._addr = None
        self._ble.gap_scan(duration_ms, 30000, 30000)
        start = time.ticks_ms()
        self._is_scanning = True
        while self._is_scanning and time.ticks_diff(time.ticks_ms(), start) < duration_ms:
            # Wait for the scan to complete or a device to be found.
            await asyncio.sleep(0.1)
        self._is_scanning = False
        return self._addr_type, self._addr, self._name

    # Connect to the specified device (otherwise use cached address from a scan).
    def connect(self, addr_type=None, addr=None, callback=None):
        self._addr_type = addr_type or self._addr_type
        self._addr = addr or self._addr
        self._conn_callback = callback
        if self._addr_type is None or self._addr is None:
            return False
        self._ble.gap_connect(self._addr_type, self._addr)
        return True

    # Disconnect from current device.
    def disconnect(self):
        if self._conn_handle is None:
            return
        self._ble.gap_disconnect(self._conn_handle)
        self._reset()

    def start_reading(self):
        if not self.is_connected():
            print("Not connected to a device.")
            return False

        # Read all available characteristics.
        if self._data_x_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._status_reading_que_handle, struct.pack("<B", 1))
            except Exception as e:
                print(f"Failed to write config: {e}")
                return False
        return True

    async def read_config(self):
        """Read the configuration of the device."""
        if not self.is_connected():
            print("Not connected to a device.")
            return False

        if self._param_config_handle:
            try:
                self._ble.gattc_read(self._conn_handle, self._param_config_handle)
            except Exception as e:
                print(f"Failed to read config: {e}")
                return None
        else:
            print("Parameter config handle not found.")
            return None

        self._vibration_data["config"] = None

        start = time.ticks_ms()
        while self._vibration_data["config"] is None and time.ticks_diff(time.ticks_ms(), start) < 5000:
            # Wait for the read to complete.
            await asyncio.sleep(0.1)

        if self._vibration_data["config"] is None:
            print("Read config timed out.")
            return None
        return self._vibration_data["config"]

    # Sets a callback to be invoked when the device notifies us.
    def on_notify(self, callback=None):
        self._notify_callback = callback

        # Enable notifications for all available characteristics
        if self._data_x_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_x_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass
        if self._data_x_page_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_x_page_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass
        if self._data_y_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_y_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass
        if self._data_y_page_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_y_page_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass
        if self._data_z_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_z_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass
        if self._data_z_page_handle:
            try:
                self._ble.gattc_write(self._conn_handle, self._data_z_page_handle + 1, struct.pack("<H", 1))
            except Exception:
                pass

    def _q_to_float(self, q_val):
        # Convierte un valor Qm.n a float
        # Determina el número de bits y la posición del punto decimal
        config = self._vibration_data.get("config", {"g_mode": 0})
        if config["g_mode"] == 0:
            n = 12
        elif config["g_mode"] == 1:
            n = 11
        elif config["g_mode"] == 2:
            n = 10
        elif config["g_mode"] == 3:
            n = 9
        # Asumimos que q_val ya es entero con signo (gracias a struct.unpack)
        return q_val / (1 << n)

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
            elif value_handle == self._data_x_page_handle:
                page = struct.unpack("<B", data[:1])[0]
                if page == 0:
                    self._vibration_data["x_buffer"] = bytearray()  # Reset buffer for x-axis data
                elif len(self._vibration_data["x_buffer"]) >= page * 242:
                    count = len(self._vibration_data["x_buffer"]) // 2
                    raw = [
                        self._q_to_float(sample)
                        for sample in struct.unpack(f"<{count}h", self._vibration_data["x_buffer"])
                    ]
                    self._vibration_data["x"] = compute_fft(raw, self._vibration_data["config"]["fmax"])
                    print("X-axis vibration data computed.")
                    plot_spectrum_ascii(self._vibration_data["x"][0], self._vibration_data["x"][1])
            elif value_handle == self._data_x_handle:
                self._vibration_data["x_buffer"].extend(data[2:])
            elif value_handle == self._data_y_page_handle:
                page = struct.unpack("<B", data[:1])[0]
                print("Resetting Y-axis buffer: ", page)
                if page == 0:
                    self._vibration_data["y_buffer"] = bytearray()  # Reset buffer for Y-axis data
                elif len(self._vibration_data["y_buffer"]) >= page * 242:
                    count = len(self._vibration_data["y_buffer"]) // 2
                    raw = [
                        self._q_to_float(sample)
                        for sample in struct.unpack(f"<{count}h", self._vibration_data["y_buffer"])
                    ]
                    self._vibration_data["y"] = compute_fft(raw, self._vibration_data["config"]["fmax"])
                    print("Y-axis vibration data computed.")
                    plot_spectrum_ascii(self._vibration_data["y"][0], self._vibration_data["y"][1])
            elif value_handle == self._data_y_handle:
                # Y-axis vibration data
                self._vibration_data["y_buffer"].extend(data[2:])
            elif value_handle == self._data_z_page_handle:
                page = struct.unpack("<B", data[:1])[0]
                if page == 0:
                    self._vibration_data["z_buffer"] = bytearray()  # Reset buffer for Z-axis data
                elif len(self._vibration_data["z_buffer"]) >= page * 242:
                    count = len(self._vibration_data["z_buffer"]) // 2
                    raw = [
                        self._q_to_float(sample)
                        for sample in struct.unpack(f"<{count}h", self._vibration_data["z_buffer"])
                    ]
                    self._vibration_data["z"] = compute_fft(raw, self._vibration_data["config"]["fmax"])
                    print("Z-axis vibration data computed.")
                    plot_spectrum_ascii(self._vibration_data["z"][0], self._vibration_data["z"][1])
            elif value_handle == self._data_z_handle:
                # Z-axis vibration data
                self._vibration_data["z_buffer"].extend(data[2:])
            elif value_handle == self._data_temp_handle:
                # Temperature data in degrees Celsius
                self._vibration_data["temperature"] = struct.unpack("<h", data[:2])[0] / 100.0
            elif value_handle == self._status_battery_handle:
                # Battery level (percentage)
                self._vibration_data["battery"] = struct.unpack("<B", data[:1])[0]

        except Exception as e:
            print(f"Error updating value for handle {value_handle}: {e}")
