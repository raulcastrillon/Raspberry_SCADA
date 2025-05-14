import math
import uasyncio as asyncio
import aioble
import bluetooth
import struct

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


class WS300Reader:
    def __init__(self):
        self.buffers = {"x": bytearray(32000), "y": bytearray(32000), "z": bytearray(32000)}
        self.expected = {"x": 0, "y": 0, "z": 0}
        self.done = {"x": False, "y": False, "z": False}
        self.device_info = {}

    async def read_config(self, data):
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

    def next_page(self, axis):
        return struct.pack("<B", self.expected[axis])


async def read_axis_loop(char, char_page, axis, reader):
    while not reader.done[axis]:
        try:
            await char_page.write(reader.next_page(axis))
            data = await char.notified(timeout_ms=500)
            reader.process_packet(axis, data)
        except asyncio.TimeoutError:
            await asyncio.sleep(0.1)


async def main():
    reader = WS300Reader()

    print("Escaneando dispositivo...")
    device = None
    async with aioble.scan(35000) as scanner:
        async for result in scanner:
            if result.name() == "CTC WS300":
                device = result.device
                print("Dispositivo encontrado.")
                break

    if not device:
        print("No se encontró el dispositivo.")
        return

    is_connected = False
    while not is_connected:
        try:
            print("Conectando al dispositivo...")
            conn = await device.connect(timeout_ms=2000)
            is_connected = True
        except Exception as e:  # pylint: disable=broad-except
            print(f"Error al conectar: {e}")

    print("Conectado. Suscribiéndose a características...")

    service_data = await conn.service(_DATA_UUID)

    chars = {}
    for axis, uuid in _DATA_SENSOR_UUIDS.items():
        chars[axis] = await service_data.characteristic(uuid)

    for axis in "xyz":
        await chars[axis].subscribe(notify=True)

    service_params = await conn.service(_PARAM_UUID)
    config_char = await service_params.characteristic(_PARAM_CONFIG_UUID)
    data = await config_char.read()
    await reader.read_config(data)

    # Iniciar lectura
    service_status = await conn.service(_STATUS_UUID)
    que_char = await service_status.characteristic(_STATUS_QUE_UUID)
    await que_char.write(b"\x01")

    # Esperar los 3 ejes en paralelo
    await asyncio.gather(*[read_axis_loop(chars[axis], chars[f"{axis}_page"], axis, reader) for axis in "xyz"])

    # Decodificar resultados
    for axis in "xyz":
        samples = reader.parse_axis(axis)
        print(f"\n{axis.upper()} total muestras: {len(samples)}")
        for i in range(min(5, len(samples))):
            print(f"  {axis.upper()}[{i}] = {samples[i]}")
    print("\nLectura completa de X, Y, Z.")


asyncio.run(main())
