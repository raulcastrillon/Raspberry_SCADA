############## Shield Two #######################################################
# Shied 2: Hardware de sensores 1-wire y I2C                                    #
#                                                                               #
# Detalle:                                                                      #
#                                                                               #
#   * 3 Entradas de sensors 1-wire (Conectados a pines del ESP32) [26, 25, 4]   #
#       ->* jumper inferior 1-2 deshabilita io: 4 1wire 2-3 habilita            #
#   * 1 I2C - SHT30 default (Humedad y temperatura u otro) (i2c 1)              #
#   * 1 ADC externo de 2 canales (comunicación I2C) (i2c 1)                     #
#   * 1 Entrada digital (Conectados a pines del ESP32)   [34]                   #
#       ->* jumper superior 1-2 pin [34] y 2-3 pin [4].                         #
#                                                                               #
# Header main:                                                                  #
#  1A: pin_data_1wire                                                           #
#################################################################################


import functools
from machine import Pin
from core.board import Board
from core.drivers import ADS1015, SHT30, DS18X20, DigitalInput, MAX31865
from core.board.measurement import IoType
from core.board.pin_out import (
    i2c_1,
    i2c_2,
    scl_2_io_pin_4,
    sda_2_io_pin_25,
    io_pin_26,
    io_pin_34,
)


class Shield2(Board):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=i2c_1)
        if ads_i2c.detect():
            for channel in range(0, 2):
                self.add_measurement(
                    get_value=functools.partial(ads_i2c.read_async, channel=channel),
                    unit="ma",
                    max_value=20,
                    min_value=4,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                )

        temp_config = {
            "unit": "°C",
            "max_value": 125,
            "min_value": -55,
            "max_samples": 100,
            "io_samples": 5,
            "type": IoType.AI_PHYSICAL,
        }

        for pin in [
            scl_2_io_pin_4,
            sda_2_io_pin_25,
            io_pin_26,
        ]:
            temp = MAX31865(
                spi=i2c_2,
                cs=Pin(pin, Pin.OUT),
            )
            # If MAX31865 not detected, try DS18X20
            if not temp.detect():
                temp = DS18X20(pin)
                if not temp.detect():
                    continue
            self.add_measurement(
                get_value=temp.read_async,
                **temp_config,
            )

        # SHT30
        sht30 = SHT30(i2c=i2c_1)
        if sht30.detect():
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=0),
                **temp_config,
            )

            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=1),
                unit="%",
                max_value=100,
                min_value=0,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
            )

        # Digital Input
        input = DigitalInput(io_pin_34)
        self.add_measurement(
            unit="DI",
            get_value=input.read_async,
            type=IoType.DI_LOGIC_STATUS,
        )


shield_2 = Shield2()
