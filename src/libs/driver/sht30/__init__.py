from machine import I2C, Pin
import time


class SHT30:
    def __init__(
        self,
        i2c_number=0,
        scl_pin=22,
        sda_pin=21,
        addr=0x44,
    ):
        self.i2c = I2C(
            i2c_number,
            scl=Pin(scl_pin),
            sda=Pin(sda_pin),
            freq=100000,
        )
        self.addr = addr

    def read_data(self):
        # Enviar comando de medición
        self.i2c.writeto(self.addr, b"\x2c\x06")
        time.sleep(0.5)

        # Leer 6 bytes de datos
        data = self.i2c.readfrom(self.addr, 6)

        # Procesar temperatura
        temp_raw = data[0] << 8 | data[1]
        temperature = -45 + (175 * (temp_raw / 65535.0))

        # Procesar humedad
        hum_raw = data[3] << 8 | data[4]
        humidity = 100 * (hum_raw / 65535.0)

        return temperature, humidity
