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
from core.board import ShieldBase
from core.drivers import ADS1015, SHT30, DS18X20, DigitalInput
from core.board.measurement import IoType


class Shield2(ShieldBase):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")
        channel = 0

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=self.get_i2c_1_config())
        if ads_i2c.detect():
            for channel in range(0, 2):
                self.add_measurement(
                    get_value=functools.partial(ads_i2c.read_async, channel=channel),
                    channel=channel,
                    unit="ma",
                    max_value=20,
                    min_value=4,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                )
                channel += 1

        # DS18X20
        temp_config = {
            "unit": "°C",
            "max_value": 125,
            "min_value": -55,
            "max_samples": 100,
            "io_samples": 5,
            "type": IoType.AI_PHYSICAL,
        }

        data_pin = [26, 25, 4]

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
            channel += 1

        # Digital Input
        digital_input = 34
        input = DigitalInput(digital_input)
        self.add_measurement(
            unit="DI",
            get_value=input.read_async,
            channel=channel,
            type=IoType.DI_LOGIC_STATUS,
        )


shield_2 = Shield2()
