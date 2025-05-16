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
from core.board import Board, Measurement
from core.board.measurement import IoType, Slot
from core.drivers import ADS1015, SHT30, DigitalInput, MB7072
from core.board.pin_out import (
    i2c_1,
    scl_2_io_pin_4,
    sda_2_io_pin_25,
    io_pin_26,
    io_pin_34,
)


class Shield1(Board):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        """
        Configure the shield.
        """
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")

        # Load the configuration Analog
        if self.model == "level":
            mb7072 = MB7072(i2c=i2c_1)
            for channel in [0, 1, 2]:
                self.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(mb7072.read_async, channel=channel),
                        label="m",
                        slot=Slot.LEVEL,
                        channel=channel,
                        type=IoType.AI_PHYSICAL,
                    )
                )
        else:
            ads_i2c = ADS1015(i2c=i2c_1)
            if ads_i2c.detect():
                for adc_number in [0, 1, 2, 3]:
                    self.add_measurement(
                        Measurement(
                            get_read_value=functools.partial(ads_i2c.read_async, channel=adc_number),
                            label="ma",
                            max_value=20,
                            min_value=4,
                            slot=Slot.IO_ANALOG,
                            channel=adc_number,
                            type=IoType.AI_PHYSICAL,
                        )
                    )

        # Load the configuration Digital Input
        for index, input_pin in enumerate(
            [
                scl_2_io_pin_4,
                sda_2_io_pin_25,
                io_pin_26,
                io_pin_34,
            ]
        ):
            input_io = DigitalInput(pin=input_pin)
            self.add_measurement(
                Measurement(
                    get_read_value=input_io.read_async,
                    label="DI",
                    type=IoType.DI_LOGIC_STATUS,
                    slot=Slot.IO_DIGITAL,
                    channel=index,
                ),
            )

        # SHT30
        sht30 = SHT30(i2c=i2c_1)
        if sht30.detect():
            self.add_measurement(
                Measurement(
                    get_read_value=functools.partial(sht30.read_async, channel=0),
                    label="°C",
                    max_value=125,
                    min_value=-55,
                    slot=Slot.RH_TEMP,
                    channel=0,
                    type=IoType.AI_PHYSICAL,
                ),
            )
            self.add_measurement(
                Measurement(
                    get_read_value=functools.partial(sht30.read_async, channel=1),
                    label="%",
                    max_value=100,
                    min_value=0,
                    slot=Slot.RH_TEMP,
                    channel=1,
                    type=IoType.AI_PHYSICAL,
                ),
            )


shield_1 = Shield1()
