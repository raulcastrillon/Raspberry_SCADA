from abc import ABC, abstractmethod

class HardwarePinsInterface(ABC):
    """Interfaz base para abstraer pines de hardware en distintas plataformas."""

    @staticmethod
    @abstractmethod
    def setup():
        """Inicializa los pines del sistema (I2C, SPI, UART, GPIO, etc)."""
        pass

    # ----- Periféricos básicos -----
    buzzer = None
    spi_2 = None
    i2c_1 = None
    i2c_2 = None
    modbus_uart = None
    modem_uart = None
    display_uart = None

    # ----- Pines comunes -----
    MODEM_RESET_PIN = None
    FACTORY_RESET_PIN = None
    W550_RESET_PIN = None
    W550_CS_PIN = None
    W550_INT_PIN = None
