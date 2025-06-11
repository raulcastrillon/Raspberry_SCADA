import asyncio
import math
import time
import struct
import bluetooth
import aioble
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
        self.expected = {"x": 0, "y": 0, "z": 0}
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

            print("✅ Conectado al dispositivo")
            service_data = await self.conn.service(_DATA_UUID)

            self.chars = {}
            for axis, uuid in _DATA_SENSOR_UUIDS.items():
                self.chars[axis] = await service_data.characteristic(uuid)

            for axis in "xyz":
                await self.chars[axis].subscribe(notify=True)

            print("🔄 Suscrito a los datos del sensor")
            await self.read_config()
        except Exception as e:
            print(f"❌ Error durante la conexión: {e}")
        return self.conn

    async def disconnect(self):
        # Desconectar del dispositivo Bluetooth
        try:
            if not self.conn:
                print("❌ No hay conexión activa")
                return True

            await self.conn.disconnect()
            self.conn = None
            print("❌ Desconectado del dispositivo")
            return True
        except Exception as e:
            print(f"❌ Error durante la desconexión: {e}")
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
        read_period = struct.unpack("<H", data[2:6])[0]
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
        print("⏱️ Read Rate:", read_rate)
        print("📐 G Mode:", g_mode)
        print("📶 Freq Mode:", freq_mode)
        print("🔌 Coupling:", coupling)
        print("⏲️ Read Period:", read_period)
        print("🧪 Num Samples:", num_samples)
        print("⚖️ Calibrated FS:", calibrated_fs)
        print("🎯 Fmax:", fmax)

        self.device_info = config

    def process_packet(self, axis, data):
        page = struct.unpack("<H", data[0:2])[0]
        payload = data[2:]
        print(f"[{axis.upper()}] Página {page} - tamaño: {len(payload)}")

        if page != self.expected[axis]:
            print(f"[{axis.upper()}] Página fuera de orden. Esperada {self.expected[axis]}, recibida {page}")
            return

        self.buffers[axis].extend(payload)
        self.expected[axis] += 1

        # Verificar si hemos recibido todas las páginas
        if self.device_info["num_pages"] == page:
            num_samples = self.device_info["num_samples"]
            self.buffers[axis] = self.buffers[axis][: num_samples * 2]
            print(f"[{axis.upper()}] Última página detectada.")
            self.done[axis] = True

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

    async def start_reading(self):
        # Iniciar lectura
        if is_timed_out(self.last_read_rate, self.local_read_rate):
            print("!! Take an on demand reading...!!")
            self.last_read_rate = time.ticks_ms()
            service_status = await self.conn.service(_STATUS_UUID)
            que_char = await service_status.characteristic(_STATUS_QUE_UUID)
            await que_char.write(b"\x01")

    async def read_axis_loop(self, axis):
        self.done[axis] = False
        self.expected[axis] = 0
        while not self.done[axis]:
            try:
                await self.chars[f"{axis}_page"].write(struct.pack("<B", self.expected[axis]))
                data = await self.chars[axis].notified(timeout_ms=800)
                self.process_packet(axis, data)
            except asyncio.TimeoutError:
                await asyncio.sleep(0.1)

    async def process_notified(self):
        for axis in "xyz":
            try:
                data = await self.chars[axis].notified(timeout_ms=200)
                self.process_packet(axis, data)
            except asyncio.TimeoutError:
                await asyncio.sleep(0.1)

    async def read_async(self, channel=0, config=None):
        try:
            await self.start_reading()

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
                raise ValueError(f"Canal {channel} no válido. Debe ser 0, 1, 2 o 3.")
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
