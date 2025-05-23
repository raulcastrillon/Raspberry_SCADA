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
from core.board import Main, Measurement, IoType, Slot
from core.drivers import ADS1015, SHT30, DS18X20, DigitalInput, MAX31865
from core.board.pin_out import (
    i2c_1,
    spi_2,
    scl_2_io_pin_4,
    sda_2_io_pin_25,
    io_pin_26,
    io_pin_34,
)


class Shield2(Main):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"!! {self.__class__.__name__} !! setup sensors")

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=i2c_1)
        if ads_i2c.detect():
            for channel in [0, 1, 2, 3]:
                self.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(ads_i2c.read_async, channel=channel),
                        label="ma",
                        max_value=20,
                        min_value=4,
                        slot=Slot.IO_ANALOG,
                        channel=channel,
                        type=IoType.AI_PHYSICAL,
                    ),
                )

        temp_config = {
            "label": "°C",
            "max_value": 125,
            "min_value": -55,
            "type": IoType.AI_PHYSICAL,
        }

        # SHT30
        sht30 = SHT30(i2c=i2c_1)
        if sht30.detect():
            self.add_measurement(
                Measurement(
                    get_read_value=functools.partial(sht30.read_async, channel=0),
                    **temp_config,
                    slot=Slot.RH_TEMP,
                    channel=0,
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
                )
            )

        temps = {}
        for channel, pin in enumerate(
            [
                scl_2_io_pin_4,
                sda_2_io_pin_25,
                io_pin_26,
            ]
        ):
            temps[channel] = MAX31865(
                spi=spi_2,
                cs=Pin(pin, Pin.OUT),
            )
            # If MAX31865 not detected, try DS18X20
            if temps[channel].detect():
                self.add_measurement(
                    Measurement(
                        get_read_value=temps[channel].read_async,
                        **temp_config,
                        max_value=400,
                        min_value=-225,
                        slot=Slot.PT_100,
                        channel=channel,
                    )
                )
            else:
                temps[channel] = DS18X20(pin)
                if temps[channel].detect():
                    self.add_measurement(
                        Measurement(
                            get_read_value=temps[channel].read_async,
                            **temp_config,
                            slot=Slot.TEMP,
                            channel=channel,
                        )
                    )

        # Digital Input
        input = DigitalInput(0, io_pin_34)
        self.add_measurement(
            Measurement(
                get_read_value=input.read_async,
                label="DI",
                slot=Slot.IO_DIGITAL,
                channel=0,
                max_samples=1,
                type=IoType.DI_LOGIC_STATUS,
            )
        )


shield_2 = Shield2()
