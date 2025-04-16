import asyncio
import aioble
from bluetooth import UUID
import struct
import math
from fft.fft import compute_fft, plot_spectrum_ascii, rms_global, guardar_csv
from ulab import numpy as np


# UUIDs del servicio y características
class BLEUUIDs:
    SERVICE_PARAMETRICS = UUID("90829500-5B49-42CB-9683-3A68B834786F")
    CHARACTERISTIC_CONFIG = UUID("90829501-5B49-42CB-9683-3A68B834786F")

    SERVICE_STATUS = UUID("90829700-5B49-42CB-9683-3A68B834786F")
    CHARACTERISTIC_QUE_READING = UUID("90829703-5B49-42CB-9683-3A68B834786F")

    SERVICE_DATA = UUID("90829600-5B49-42CB-9683-3A68B834786F")
    CHARACTERISTIC_AXIS_R = {
        "z": UUID("90829601-5B49-42CB-9683-3A68B834786F"),
        "x": UUID("90829604-5B49-42CB-9683-3A68B834786F"),
        "y": UUID("90829606-5B49-42CB-9683-3A68B834786F"),
    }
    CHARACTERISTIC_AXIS_W = {
        "z": UUID("90829603-5B49-42CB-9683-3A68B834786F"),
        "x": UUID("90829605-5B49-42CB-9683-3A68B834786F"),
        "y": UUID("90829607-5B49-42CB-9683-3A68B834786F"),
    }


class WS300Device:
    char_axis = {
        "z": None,
        "x": None,
        "y": None,
    }

    samples = {
        "z": [],
        "x": [],
        "y": [],
    }

    def __init__(self, device=None, connection=None):
        self.device = device
        self.connection = connection
        self.device_info = {}

    async def connect(self):
        """Establece conexión con el dispositivo"""
        try:
            if not self.device:
                print("❌ No se ha especificado un dispositivo")
                return False

            print(f"🔗 Conectando a {self.device.addr_hex}...")
            self.connection = await self.device.connect()
            print("✅ Conectado exitosamente")
            return True
        except Exception as e:
            print(f"❌ Error al conectar: {e}")
            return False

    async def disconnect(self):
        """Desconecta del dispositivo"""
        if self.connection:
            await self.connection.disconnect()
            print("🔌 Desconectado correctamente")

    async def read_config(self):
        """Lee y parsea la configuración del dispositivo"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_PARAMETRICS)
            if not service:
                raise Exception("Servicio de parámetros no encontrado")

            config_char = await service.characteristic(BLEUUIDs.CHARACTERISTIC_CONFIG)
            if not config_char:
                raise Exception("Característica de configuración no encontrada")

            # Escribir la configuración
            read_rate = struct.pack("<B", 1)  # in hours, 0 = Never
            g_mode = struct.pack("<B", 2)  # 0: 8g, 1: 16g, 2: 32g, 3: 64g
            freq_mode = struct.pack(
                "<B", 5
            )  # 0: 400hz, 1: 800hz, 2: 1600hz, 3: 3200hz, 4: 6400hz, 5: 12800hz, 6: 25600hz
            coupling = struct.pack("<B", 0)  # 0: AC, 1: DC
            num_samples = struct.pack(
                "<I", 12800
            )  # Number of samples in a reading (1600, 3200, 6400, 12800, 25600, 51200, 64000)

            await config_char.write(
                read_rate + g_mode + freq_mode + coupling + num_samples
            )

            # Leer la configuración
            config_char = await service.characteristic(BLEUUIDs.CHARACTERISTIC_CONFIG)
            if not config_char:
                raise Exception("Característica de configuración no encontrada")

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
                "samples_by_page": math.ceil(num_samples / 121),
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
            return config
        except Exception as e:
            print(f"❌ Error al leer configuración: {e}")
            return {}

    async def read_temperature(self):
        """Lee la temperatura del sensor"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_DATA)
            if not service:
                raise Exception("Servicio de datos no encontrado")

            temp_char = await service.characteristic(
                BLEUUIDs.CHARACTERISTIC_SERVICE_DATA["temp"]
            )
            if not temp_char:
                raise Exception("Característica de temperatura no encontrada")

            data = await temp_char.read()
            temperature = data[0] if len(data) > 0 else None

            return temperature
        except Exception as e:
            print(f"❌ Error al leer temperatura: {e}")
            return None

    async def read_battery(self):
        """Lee el estado de la batería"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_DATA)
            if not service:
                raise Exception("Servicio de datos no encontrado")

            battery_char = await service.characteristic(
                BLEUUIDs.CHARACTERISTIC_SERVICE_DATA["battery"]
            )
            if not battery_char:
                raise Exception("Característica de batería no encontrada")

            data = await battery_char.read()
            battery_level = data[0] if len(data) > 0 else None

            return battery_level
        except Exception as e:
            print(f"❌ Error al leer batería: {e}")
            return None

    async def queue_reading(self):
        """Lee datos de vibración de un eje específico"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_STATUS)
            if not service:
                raise Exception("Servicio de status no encontrado")

            que_reading = await service.characteristic(
                BLEUUIDs.CHARACTERISTIC_QUE_READING
            )
            if not que_reading:
                raise Exception("Característica de lectura de cola no encontrada")

            # Leer la página de vibración
            await que_reading.write(struct.pack("<B", 1))
            print("📥 Take an on demand reading ....")
        except Exception as e:
            print(f"❌ Error al escribir la cola de lectura: {e}")

    async def start_transmission(self, axis_name, page=0):
        """Lee datos de vibración de un eje específico"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_DATA)
            if not service:
                raise Exception("Servicio de status no encontrado")

            char_page = await service.characteristic(
                BLEUUIDs.CHARACTERISTIC_AXIS_W[axis_name]
            )
            if not char_page:
                raise Exception("Característica de pagina no encontrada")

            # Leer la página de vibración
            await char_page.write(struct.pack("<B", page))
        except Exception as e:
            print(f"❌ Error escribiendo la pagina: {axis_name}, {e}")

    async def subscribe_notifications(self, axis_names=["z", "x", "y"]):
        """Suscribe a notificaciones de datos de vibración"""
        try:
            service = await self.connection.service(BLEUUIDs.SERVICE_DATA)
            if not service:
                raise Exception("Servicio de datos no encontrado")

            # Seleccionar la característica de vibración x, y, z
            for axis in BLEUUIDs.CHARACTERISTIC_AXIS_R.keys():
                if axis not in axis_names:
                    continue

                self.char_axis[axis] = await service.characteristic(
                    BLEUUIDs.CHARACTERISTIC_AXIS_R[axis]
                )
                if not self.char_axis[axis]:
                    raise Exception(f"Característica de vibración {axis} no encontrada")

                # Suscribirse a notificaciones
                await self.char_axis[axis].subscribe(notify=True)
                print(f"📡 Suscrito a notificaciones de vibración {axis.upper()}")

        except Exception as e:
            print(f"❌ Error al suscribirse a notificaciones: {e}")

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

    async def read_axis_notified(self, axis_name):
        """Lee datos de vibración del eje especificado"""
        while True:
            try:
                data = await self.char_axis[axis_name].notified(timeout_ms=500)

                page = struct.unpack("<H", data[0:2])[0]

                if page == 0:
                    # Inicializar la lista de muestras
                    self.samples[axis_name] = []
                    # samples = [
                    #     # Convertir Qm.n a float y multiplicar por 9806.65
                    #     # para convertir a mm/s²
                    #     print(" ".join("0x{:02X}".format(b) for b in data[i : i + 2]))
                    #     for i in range(2, len(data), 2)
                    # ]
                    # guardar_csv(
                    #     f"data_{axis_name}.csv",
                    #     samples,
                    # )

                samples = [
                    # Convertir Qm.n a float y multiplicar por 9806.65
                    # para convertir a mm/s²
                    self.q_to_float(struct.unpack("<h", data[i : i + 2])[0]) * 9806.65
                    for i in range(2, len(data), 2)
                ]

                # if page == 0:
                #     print("Data mm/s² :", samples)

                self.samples[axis_name] = self.samples[axis_name] + samples

                if self.device_info["samples_by_page"] == (page + 1):
                    self.samples[axis_name] = self.samples[axis_name][
                        : self.device_info["num_samples"]
                    ]

                    rms = rms_global(
                        self.samples[axis_name],
                        self.device_info.get("calibrated_fs"),
                    )

                    print(f"🔢 RMS Global: {rms:.2f} mm/s")

                    # === Calcular FFT con ventana Hanning
                    freq_bins, magnitude = compute_fft(
                        self.samples[axis_name],
                        fs=self.device_info.get("calibrated_fs"),
                        window_type="hanning",
                    )

                    # === Graficar espectro
                    plot_spectrum_ascii(
                        freq_bins, magnitude, max_freq=3000, num_lines=15, width=60
                    )

                    # # === Mostrar los 10 picos más altos (sin incluir DC)
                    print("\n10 picos más altos")
                    print("-----------------")
                    print("Frecuencia (Hz) | Magnitud")
                    print("-" * 30)

                    # # Ignorar la componente DC (frecuencia cero)
                    magnitude[0] = 0

                    # # Copiar magnitudes para poder modificarlas durante la búsqueda de picos
                    mag_for_peaks = magnitude.copy()

                    for i in range(10):
                        idx = np.argmax(mag_for_peaks)
                        freq = freq_bins[idx]
                        mag = mag_for_peaks[idx]
                        print(f"{freq:.2f} Hz | {mag:.3f}")

                        # Eliminar no solo el pico exacto sino también sus alrededores
                        window_size = 3  # Ajustar según sea necesario
                        start_idx = max(0, idx - window_size)
                        end_idx = min(len(mag_for_peaks), idx + window_size + 1)
                        mag_for_peaks[start_idx:end_idx] = 0

            except Exception:
                pass
            await asyncio.sleep(0.001)

    async def read_ondemand_axis(self, axis_name):
        """Lee datos de vibración del eje especificado bajo demanda"""
        try:
            while True:
                for page in range(0, self.device_info["samples_by_page"]):
                    await self.start_transmission(axis_name, page)
                await asyncio.sleep(3600)
        except Exception as e:
            print(f"❌ Error al leer datos bajo demanda: {e}")


async def scan_for_device(scan_time_ms=60000, device_name="WS300"):
    """Busca dispositivos BLE con el nombre especificado"""
    print(f"🔍 Escaneando dispositivos BLE ({scan_time_ms / 1000}s)...")
    try:
        async with aioble.scan(
            scan_time_ms, interval_us=30000, window_us=30000, active=True
        ) as scanner:
            async for result in scanner:
                name = result.name()
                if name and device_name in name:
                    print(
                        f"✨ Dispositivo encontrado: {name} ({result.device.addr_hex})"
                    )
                    return result.device

        print(f"⚠️ No se encontró ningún dispositivo con nombre '{device_name}'")
        return None
    except Exception as e:
        print(f"❌ Error durante el escaneo: {e}")
        return None


async def main():
    """Función principal"""
    try:
        # Buscar y conectar al dispositivo
        device = await scan_for_device()
        if not device:
            return

        ws300 = WS300Device(device)
        if not await ws300.connect():
            return

        await ws300.read_config()
        await ws300.queue_reading()
        await asyncio.sleep(2)
        await ws300.subscribe_notifications(["z"])

        # Leer los tres ejes simultáneamente
        await asyncio.gather(
            ws300.read_axis_notified("z"),
            ws300.read_ondemand_axis("z"),
        )

    except Exception as e:
        print(f"❌ Error general: {e}")
    finally:
        # Asegurar la desconexión
        if "ws300" in locals() and ws300.connection:
            await ws300.disconnect()


# Ejecutar el loop de eventos
if __name__ == "__main__":
    asyncio.run(main())
