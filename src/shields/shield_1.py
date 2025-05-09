############## Shield One ###################################################
# Shield 1: Hardware de entradas análogas y digitales                       #
#                                                                           #
# Detalle:                                                                  #
#   * 1 Comunicación I2C ADC externo de 4 canales. (i2c 1)                  #
#   * 1 I2C - SHT30 default (Humedad y temperatura u otro) (i2c 1)          #
#   * 4 Entradas digitales (Pines directos del ESP32). [26, 25, 34, 4]      #
#                                                                           #
#############################################################################


import functools
from core.board import ShieldBase
from core.board.measurement import IoType
from core.drivers import ADS1015, SHT30, DigitalInput


class Shield1(ShieldBase):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        """
        Configure the shield.
        """
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")
        channel = 0

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=self.get_i2c_1_config())
        if ads_i2c.detect():
            for adc_number in [0, 1, 2, 3]:
                self.add_measurement(
                    get_value=functools.partial(ads_i2c.read_async, channel=adc_number),
                    channel=channel,
                    unit="ma",
                    max_value=20,
                    min_value=4,
                    max_samples=100,
                    io_samples=5,
                    type=IoType.AI_PHYSICAL,
                )
                channel += 1

        # SHT30
        sht30 = SHT30(i2c=self.get_i2c_1_config())

        if sht30.detect():
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=0),
                channel=channel,
                unit="°C",
                max_value=125,
                min_value=-55,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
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

        # Load the configuration Digital
        input_pins = [26, 25, 34, 4]

        for input_pin in input_pins:
            input_io = DigitalInput(pin=input_pin)
            self.add_measurement(
                get_value=input_io.read_async,
                channel=channel,
                unit="DI",
                type=IoType.DI_LOGIC_STATUS,
            )
            channel += 1


shield_1 = Shield1()
