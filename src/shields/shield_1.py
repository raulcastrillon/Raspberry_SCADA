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
from core.board.config import to_bool
from core.drivers import ADS1015, SHT30, DigitalInput, MB7072
from core.board import Main, Measurement, Slot, load_config
from core.board.pin_out import i2c_1, FracttalSensePins
from core.libs.utils import to_float


class Shield1(Main):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        """
        Configure the shield.
        """
        print(f"!! {self.__class__.__name__} !! setup sensors")

        config_txt = load_config()
        is_level = to_bool(config_txt["general"].get("is_level"), False)

        # Load the configuration Analog
        if is_level:
            mb7072 = MB7072(i2c=i2c_1)
            height_empty_tank = to_float(config_txt["general"].get("level_height"), 0)
            area_tank = to_float(config_txt["general"].get("level_area"), 0)

            for channel, label in enumerate(["m", "m³", "%"]):
                self.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(
                            mb7072.read_async,
                            channel=channel,
                            height_empty_tank=height_empty_tank,
                            area_tank=area_tank,
                        ),
                        label=label,
                        slot=Slot.IO_ANALOG,
                        channel=channel,
                    ),
                )
        else:
            ads_i2c = ADS1015(i2c=i2c_1)
            if ads_i2c.detect():
                for channel in [0, 1, 2, 3]:
                    self.add_measurement(
                        Measurement(
                            get_read_value=functools.partial(
                                ads_i2c.read_async, channel=channel
                            ),
                            label="ma",
                            slot=Slot.IO_ANALOG,
                            channel=channel,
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
                ),
            )

        # Load the configuration Digital Input
        io = {}
        for channel, num_pin in enumerate(
            [
                FracttalSensePins.IO_PIN_26,
                FracttalSensePins.SDA_2_IO_PIN_25,
                FracttalSensePins.IO_PIN_34,
                FracttalSensePins.SCL_2_IO_PIN_4,
            ]
        ):
            io[channel] = DigitalInput(channel, num_pin)
            self.add_measurement(
                Measurement(
                    get_read_value=io[channel].read_async,
                    label="DI",
                    slot=Slot.IO_DIGITAL,
                    channel=channel,
                    max_samples=1,
                ),
            )


shield_1 = Shield1()
