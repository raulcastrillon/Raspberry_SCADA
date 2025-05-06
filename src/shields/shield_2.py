############## Shield One ##########################################
# Shied 2: Hardware de sensores 1-wire y I2C                       #
#                                                                  #
# Detalle:                                                         #
#                                                                  #
#   * 3 entradas de sensors 1-wire (Conectados a pines del ESP32)  #
#   * 1 I2C - SHT30 default (Humedad y temperatura u otro)         #
#   * 1 entrada digital (Conectados a pines del ESP32)             #
#                                                                  #
# Configuracion:                                                   #
#     * jumper 1 superior 1-2 pin 34 y 2-3 pin 4.                  #
#     * jumper 2 inferior 1-2 deshabilita io: 4 1wire 2-3 habilita #
#                                                                  #
# Header main:                                                     #
#  1A: pin_data_1wire                                              #
####################################################################


import functools
from .shield_base import ShieldBase
from core.board.config import load_config, update_config
from core.drivers import ADS1015, SHT30, DS18X20, DigitalInput
from core.board.measurement import IoType


class Shield2(ShieldBase):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"{self.__class__.__name__} setup sensors")
        index = 0

        io = load_config("shields.ini").get("shield_2", {})

        ads_i2c = ADS1015(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 22)),
            int(io.get("sda_pin", 21)),
            int(io.get("i2c_address_2", 72)),
        )
        if ads_i2c.devices:
            print(f"ADS1015 found on I2C at address {ads_i2c.addr}")
            for channel in range(0, 2):
                config = self.get_config(index, "ma")
                print("config: ", config)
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
                index = index + 1
        else:
            print(f"ADS1015 !!not found!! on I2C at address {ads_i2c.addr}")

        temp_config = {
            "unit": "°C",
            "max_value": 125,
            "min_value": -55,
            "max_samples": 100,
            "io_samples": 5,
            "type": IoType.AI_PHYSICAL,
        }
        for io_pin in range(1, 4):
            pin = int(io.get(f"dat_pin_{io_pin}"))
            ds18x20 = DS18X20(pin)
            if ds18x20.roms:
                print(f"DS18X20 found on pin {pin}")
                config = self.get_config(index, "°C")
                print("config: ", config)
                self.add_measurement(get_value=ds18x20.read_async, channel=io_pin, **temp_config)
                index = index + 1
            else:
                print(f"DS18X20 !!not found!! on pin {pin}")

        sht30 = SHT30(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 22)),
            int(io.get("sda_pin", 21)),
            int(io.get("i2c_address", 68)),
        )

        if sht30.devices:
            print(f"SHT30 found on I2C at address: {sht30.addr}")
            config = self.get_config(index, "°C")
            print("config: ", config)
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=0),
                channel=4,
                **temp_config,
            )
            index = index + 1
            print(f"SHT30 found on I2C at address: {sht30.addr}")
            config = self.get_config(index, "%")
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=1),
                channel=5,
                unit="%",
                max_value=100,
                min_value=0,
                max_samples=100,
                io_samples=5,
                type=IoType.AI_PHYSICAL,
            )
            index = index + 1
        else:
            print(f"SHT30 !!not found!! on I2C at address: {sht30.addr}")

        input = DigitalInput(int(io.get("digital_input_pin", 34)))
        config = self.get_config(index, "I/O")
        self.add_measurement(
            get_value=input.read_async,
            channel=6,
            type=IoType.DI_LOGIC_STATUS,
        )


shield_2 = Shield2()
