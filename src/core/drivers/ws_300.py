import asyncio
import math
import time
import struct
import bluetooth
import aioble
from core.libs.fft import compute_fft, plot_spectrum_ascii
from core.libs.rtc import is_timed_out

# UUIDs por el Excel
_PARAM_UUID = bluetooth.UUID("90829500-5B49-42CB-9683-3A68B834786F")
_PARAM_CONFIG_UUID = bluetooth.UUID("90829501-5B49-42CB-9683-3A68B834786F")

_STATUS_UUID = bluetooth.UUID("90829700-5B49-42CB-9683-3A68B834786F")
_STATUS_QUE_UUID = bluetooth.UUID("90829703-5B49-42CB-9683-3A68B834786F")

_DATA_UUID = bluetooth.UUID("90829600-5B49-42CB-9683-3A68B834786F")
_DATA_SENSOR_UUIDS = {
    "x": bluetooth.UUID("90829604-5B49-42CB-9683-3A68B834786F"),
    "y": bluetooth.UUID("90829606-5B49-42CB-9683-3A68B834786F"),
    "z": bluetooth.UUID("90829601-5B49-42CB-9683-3A68B834786F"),
    "x_page": bluetooth.UUID("90829605-5B49-42CB-9683-3A68B834786F"),
    "y_page": bluetooth.UUID("90829607-5B49-42CB-9683-3A68B834786F"),
    "z_page": bluetooth.UUID("90829603-5B49-42CB-9683-3A68B834786F"),
}


async def find_vibration_sensor(scan_time_ms=30000, device_type=None, serials=[]):
    """Busca dispositivos BLE con el nombre especificado"""
    print(f"🔍 Escaneando dispositivos BLE ({scan_time_ms / 1000}s)...")
    try:
        async with aioble.scan(scan_time_ms, interval_us=30000, window_us=30000, active=True) as scanner:
            async for result in scanner:
                services = list(result.services())
                if _PARAM_UUID in services:
                    if device_type is not None and result.name() != f"CTC WS{device_type}":
                        continue
                    mfg = list(result.manufacturer())
                    if mfg:
                        # Extraer el serial del Manufacturer Data
                        _, data = mfg[0]
                        serial_dec = str(struct.unpack("<I", data[0:4])[0])
                        if len(serials) == 0 or serial_dec in serials:
                            print(f"Dispositivo: {result.name()} - Serial DEC: {serial_dec}")
                            return result.device, serial_dec
                    else:
                        print(f"{result.name()} encontrado pero Manufacturer Data insuficiente")

        print(f"⚠️ No se encontró ningún dispositivo con nombre 'CTC WS{device_type}' - Serials: {serials}")
        return None, None
    except Exception as e:
        print(f"❌ Error durante el escaneo: {e}")
        return None, None


class WS300Reader:
    def __init__(self, device):
        self.temp = None
        self.battery = None
        self.buffers = {"x": bytearray(32000), "y": bytearray(32000), "z": bytearray(32000)}
        self.page_expected = {"x": 0, "y": 0, "z": 0}
        self.done = {"x": False, "y": False, "z": False}
        self.chars = {}
        self.device_info = {}
        self.device = device
        self.conn = None
        self.last_read_rate = 0
        self.local_read_rate = 120000

    async def connect(self):
        try:
            if self.conn and self.conn.is_connected():
                return self.conn

            self.conn = await self.device.connect(
                timeout_ms=5000,
                scan_duration_ms=5000,
            )

            await asyncio.sleep(0.1)

            print("✅ Connected to device")

            await self.read_config()
            service_data = await self.conn.service(_DATA_UUID)

            self.chars = {}
            for axis, uuid in _DATA_SENSOR_UUIDS.items():
                self.chars[axis] = await service_data.characteristic(uuid)
                await self.chars[axis].subscribe(notify=True)

            print("🔄 Subscribed to sensor data")

        except Exception as e:
            print(f"❌ Error during connection: {e}")
        return self.conn

    async def disconnect(self):
        # Disconnect from the Bluetooth device
        try:
            if not self.conn:
                print("❌ No active connection")
                return True

            await self.conn.disconnect()
            self.conn = None
            print("❌ Disconnected from device")
            return True
        except Exception as e:
            print(f"❌ Error during disconnection: {e}")
            return False

    async def write_config(
        self,
        read_rate=1,  # in hours, 0 = Never
        g_mode=2,  # 0: 8g, 1: 16g, 2: 32g, 3: 64g
        freq_mode=5,  # 0: 400hz, 1: 800hz, 2: 1600hz, 3: 3200hz, 4: 6400hz, 5: 12800hz, 6: 25600hz
        coupling=0,  # 0: AC, 1: DC
        num_samples=12800,  # Num of samples in a reading (1600, 3200, 6400, 12800, 25600, 51200, 64000)
    ):
        service_params = await self.conn.service(_PARAM_UUID)
        config_char = await service_params.characteristic(_PARAM_CONFIG_UUID)

        read_rate = struct.pack("<B", read_rate)
        g_mode = struct.pack("<B", g_mode)
        freq_mode = struct.pack("<B", freq_mode)
        coupling = struct.pack("<B", coupling)
        num_samples = struct.pack("<I", num_samples)

        await config_char.write(read_rate + g_mode + freq_mode + coupling + num_samples)

    async def read_config(self):
        service_params = await self.conn.service(_PARAM_UUID)
        config_char = await service_params.characteristic(_PARAM_CONFIG_UUID)
        data = await config_char.read()

        # Parseo estructurado de datos usando struct
        serial_number = struct.unpack("<I", data[0:4])[0]
        read_rate = data[4]
        g_mode = data[5]
        freq_mode = data[6]
        coupling = data[7]
        read_period = struct.unpack("<H", data[8:10])[0]
        num_samples = struct.unpack("<H", data[10:14])[0]
        calibrated_fs = struct.unpack("<H", data[14:16])[0]
        fmax = struct.unpack("<H", data[16:18])[0]

        config = {
            "serial_number": serial_number,
            "read_rate": read_rate,
            "g_mode": g_mode,
            "freq_mode": freq_mode,
            "coupling": coupling,
            "read_period": read_period,
            "num_samples": num_samples,
            "num_pages": math.ceil(num_samples / 121) - 1,
            "calibrated_fs": calibrated_fs,
            "fmax": fmax,
        }

        print("🔢 Serial Number:", serial_number)
        print("⏱️ Read Rate (h):", read_rate)
        print("📐 G Mode:", g_mode)
        print("📶 Freq Mode:", freq_mode)
        print("🔌 Coupling:", coupling)
        print("⏲️ Read Period (ms):", read_period)
        print("🧪 Num Samples:", num_samples)
        print("⚖️ Calibrated FS:", calibrated_fs)
        print("🎯 Fmax:", fmax)

        self.device_info = config

    def process_packet(self, axis, buffer):
        self.buffers[axis].clear()
        for data in buffer:
            payload = data[2:]
            self.buffers[axis].extend(payload)

    def q_to_float(self, q_val):
        # Convierte un valor Qm.n a float
        # Determina el número de bits y la posición del punto decimal
        if self.device_info["g_mode"] == 0:
            n = 12
        elif self.device_info["g_mode"] == 1:
            n = 11
        elif self.device_info["g_mode"] == 2:
            n = 10
        elif self.device_info["g_mode"] == 3:
            n = 9
        # Asumimos que q_val ya es entero con signo (gracias a struct.unpack)
        return q_val / (1 << n)

    def parse_axis(self, axis):
        raw = self.buffers[axis]
        count = len(raw) // 2
        return [self.q_to_float(sample) for sample in struct.unpack(f"<{count}h", raw)]

    async def on_demand_reading(self):
        # Iniciar lectura
        if is_timed_out(self.last_read_rate, self.local_read_rate):
            print("!! Take an on demand reading... !!")
            self.last_read_rate = time.ticks_ms()
            service_status = await self.conn.service(_STATUS_UUID)
            que_char = await service_status.characteristic(_STATUS_QUE_UUID)
            await que_char.write(b"\x01")

    async def read_axis_loop(self, axes=["x", "y", "z"]):
        for axis in axes:
            print(f"🔄 Starting manual paging read of {axis} axis...")

            self.done[axis] = False
            self.page_expected[axis] = 0
            num_pages = self.device_info["num_pages"]
            buffer = []

            while not self.done[axis]:
                try:
                    await self.chars[f"{axis}_page"].write(struct.pack("<B", self.page_expected[axis]))
                    data = await self.chars[axis].notified(timeout_ms=1000)
                    page = struct.unpack("<H", data[0:2])[0]
                    if page != self.page_expected[axis]:
                        print(f"⚠️ Page out of order. Expected {self.page_expected[axis]}, received {page}")
                        continue
                    print(f"📥 Received page: {page}")
                    buffer.append(data)
                    self.page_expected[axis] += 1
                    if self.page_expected[axis] >= num_pages:
                        self.done[axis] = True
                except asyncio.TimeoutError:
                    print(f"Timeout waiting for data from {axis}. Expected page: {self.page_expected[axis]}")
                    self.done[axis] = True

            if len(buffer) >= num_pages:
                print(f"📦 Received {len(buffer)} packets from {axis} axis. Processing...")
                self.process_packet(axis, buffer)
                freq_bins, magnitude = compute_fft(self.parse_axis(axis), fs=self.device_info["calibrated_fs"])
                plot_spectrum_ascii(freq_bins, magnitude, max_freq=400, num_lines=15, width=60)
            else:
                print(f"⚠️ Incomplete reading from {axis} axis, received {len(buffer)} packets.")

    async def process_notified(self, axes=["x", "y", "z"]):
        for axis in axes:
            try:
                print(f"⏱️ Waiting for notification of automatic transmission start for {axis} axis...")

                read_period = int(self.device_info["read_period"]) * 3
                data = await self.chars[f"{axis}_page"].notified(timeout_ms=read_period)
                page = struct.unpack("<B", data)[0]
                if page == 0:
                    print(f"🔄 Reading transmission started for {axis} axis.")

                    self.done[axis] = False
                    self.page_expected[axis] = 0
                    num_pages = self.device_info["num_pages"]
                    buffer = []

                    while not self.done[axis]:
                        try:
                            data = await self.chars[axis].notified(timeout_ms=800)
                            page = struct.unpack("<H", data[0:2])[0]
                            if page != self.page_expected[axis]:
                                print(f"⚠️ Page out of order. Expected {self.page_expected[axis]}, received {page}")
                                continue
                            print(f"📥 Received page: {page}")
                            buffer.append(data)
                            self.page_expected[axis] += 1
                            if self.page_expected[axis] >= num_pages:
                                self.done[axis] = True
                        except asyncio.TimeoutError:
                            self.done[axis] = True

                    if len(buffer) >= num_pages:
                        print(f"📦 Received {len(buffer)} packets from {axis} axis. Processing...")
                        self.process_packet(axis, buffer)
                        freq_bins, magnitude = compute_fft(self.parse_axis(axis), fs=self.device_info["calibrated_fs"])
                        plot_spectrum_ascii(freq_bins, magnitude, max_freq=400, num_lines=15, width=60)
                    else:
                        print(f"⚠️ Incomplete reading from {axis} axis, received {len(buffer)} packets.")

            except asyncio.TimeoutError:
                print(f"⚠️ Timeout waiting for data from {axis}. notified")
                asyncio.sleep(1)

    async def read_async(self, channel=0, config=None):
        try:
            await self.on_demand_reading()

            if channel == 0:
                return self.battery
            elif channel == 1:
                return self.temp
            elif channel == 2:
                return self.parse_axis("x")
            elif channel == 3:
                return self.parse_axis("y")
            elif channel == 4:
                return self.parse_axis("z")
            else:
                raise ValueError(f"Channel {channel} not valid. Must be 0, 1, 2, 3, or 4.")
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
