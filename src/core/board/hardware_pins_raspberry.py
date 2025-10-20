import time

from core.board.interfaces.hardware_pins_interface import HardwarePinsInterface

class HardwarePinsRaspberry(HardwarePinsInterface):
    """Implementación simulada para Raspberry Pi (sin hardware físico)."""

    class DummyPin:
        def __init__(self, name):
            self.name = name
            self.state = 0

        def on(self):
            self.state = 1
            print(f"[Raspberry] Pin {self.name} ON")

        def off(self):
            self.state = 0
            print(f"[Raspberry] Pin {self.name} OFF")

    class DummyUART:
        def __init__(self, id, baudrate):
            self.id = id
            self.baudrate = baudrate

        def write(self, data):
            print(f"[Raspberry] UART{self.id} TX → {data}")

    class DummySPI:
        def __init__(self, id):
            self.id = id

        def write(self, data):
            print(f"[Raspberry] SPI{self.id} → {data}")

    class DummyI2C:
        def __init__(self, id):
            self.id = id

        def scan(self):
            print(f"[Raspberry] I2C{self.id} scan (simulado)")
            return [0x48, 0x44]  # Ejemplo de dispositivos simulados

    # ----- Atributos simulados -----
    buzzer = DummyPin("Buzzer")
    spi_2 = DummySPI(2)
    i2c_1 = DummyI2C(1)
    i2c_2 = DummyI2C(2)
    modbus_uart = DummyUART(2, 9600)
    modem_uart = DummyUART(1, 9600)
    display_uart = DummyUART(3, 9600)

    @staticmethod
    def setup():
        print("[Raspberry] Configuración simulada de pines iniciada...")
        time.sleep(1)
        print("[Raspberry] Todos los periféricos simulados inicializados.")
