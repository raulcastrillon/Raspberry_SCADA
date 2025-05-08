############## Shield One #####################################
# Shield 1: Hardware de entradas análogas y digitales         #
#                                                             #
# Detalle:                                                    #
#   * 1 comunicación I2C ADC externo de 4 canales.            #
#   * 4 entradas digitales (Pines directos del ESP32).        #
#                                                             #
###############################################################


import functools
from .shield_base import ShieldBase
from core.board.measurement import IoType
from core.board.config import load_config
from core.drivers import ADS1015, DigitalInput


class Shield1(ShieldBase):
    channels = []

    def __init__(self):
        super().__init__()

    async def config_async(self):
        """
        Configure the shield.
        """
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")
        io = load_config("shields.ini").get("shield_1", {})
        channel = 0
        # Load the configuration Analog
        ads_i2c = ADS1015(
            int(io.get("i2c_number_2", 1)),  # I2C bus number
            int(io.get("scl_pin_2", 4)),  # I2C SCL pin
            int(io.get("sda_pin_2", 25)),  # I2C SDA pin
            int(io.get("i2c_address_2", 72)),  # I2C address
        )
        if ads_i2c.detect():
            print(f"ADS1015 found on I2C at address {ads_i2c.addr}")
            for adc_number in range(0, 4):
                config = self.get_config(channel, "ma")
                print("config: ", config)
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

        for pin_number in range(1, 5):
            input_pin = DigitalInput(
                pin=int(io.get(f"input_pin_{pin_number}")),
            )
            config = self.get_config(channel, "I/O")
            print("config: ", config)
            self.add_measurement(
                get_value=input_pin.read_async,
                channel=channel,
                unit="DI",
                type=IoType.DI_LOGIC_STATUS,
            )
            channel += 1


shield_1 = Shield1()
