############## Shield Three ###########################################################
# Shield 3: Hardware MODBUS y sensors                                                 #
#                                                                                     #
# Detalle:                                                                            #
#   * 1 MODBUS (UART/I2C compartido con modulo celular) (i2c 1) (uart2)               #
#       ->* Dos jumper 1-2 habilita(modbus->Uart) , 2-3 habilita(modbus->i2c)         #
#       ->* Input [34] a uno para identificar conversor                               #
#   * 1 ADC externo de 2 canales (comunicación I2C) (i2c 2)                           #
#   * 3 entradas de sensores 1-wire (Conectados a pines del ESP32)  [26, 25, 4]       #
#   * 1 Sensor conectado por I2C (Humedad y temperatura u otro) (i2c 1)               #
#                                                                                     #
#  Nota: si tiene modulo soldado no puede ir jumper en 1-2                            #
#######################################################################################

import functools
from machine import Pin
from core.board.measurement import IoType
from core.drivers import ADS1015, DS18X20, SHT30, MODBUS
from core.board import ShieldBase, config as config_init


class Shield3(ShieldBase):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")
        channel = 0

        if self.model == "modbus_master":
            is_i2c = Pin(34, Pin.IN)
            # Load the configuration MODBUS
            modbus = MODBUS(
                uart=None if is_i2c else self.get_uart_2_config(),
                i2c=self.get_i2c_1_config() if is_i2c else None,
            )

            records = 0
            for key in sorted(config_init):
                if key.startswith("record_"):
                    records += 1

            for _ in range(0, records):
                self.add_measurement(
                    get_value=modbus.read_async,
                    channel=channel,
                    unit=f"reg_{channel}",
                    type=IoType.AI_PHYSICAL,
                )
                channel += 1

        data_pin = [26, 25, 4]

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=self.get_i2c_2_config())
        if ads_i2c.detect():
            # otros pines usado por (i2c 2)
            data_pin = [26]
            for adc_number in range(0, 2):
                self.add_measurement(
                    get_value=functools.partial(self.modbus_read_async, channel=adc_number),
                    channel=channel,
                    unit="ma",
                    max_value=20,
                    min_value=4,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                )
                channel += 1

        temp_config = {
            "unit": "°C",
            "max_value": 125,
            "min_value": -55,
            "max_samples": 100,
            "io_samples": 5,
            "type": IoType.AI_PHYSICAL,
        }

        for io_pin in data_pin:
            ds18x20 = DS18X20(io_pin)
            if ds18x20.detect():
                self.add_measurement(
                    get_value=ds18x20.read_async,
                    channel=channel,
                    **temp_config,
                )
                channel += 1

        # SHT30
        sht30 = SHT30(i2c=self.get_i2c_1_config())

        if sht30.detect():
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=0),
                channel=channel,
                **temp_config,
            )
            channel += 1
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=1),
                channel=channel,
                unit="%",
                max_value=100,
                min_value=0,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
            )

        return True


shield_3 = Shield3()
