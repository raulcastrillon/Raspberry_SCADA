############## Shield One ###########################################
# Shield 3: Hardware MODBUS y sensors                               #
#                                                                   #
# Detalle:                                                          #
#   * Comunicación MODBUS (UART/I2C compartido con modulo celular)  #
#   * Contine un ADC externo de 2 canales (comunicación I2C)        #
#   * 3 entradas de sensores 1-wire (Conectados a pines del ESP32)  #
#   * Sensor conectado por I2C (Humedad y temperatura u otro)       #
#####################################################################


import functools
from core.board.measurement import IoType
from core.drivers import ADS1015, DS18X20, SHT30, MODBUS
from shields.shield_base import ShieldBase
from core.board.config import load_config


class Shield3(ShieldBase):
    channels = []

    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"{self.__class__.__name__} setup sensors, model: {self.model}")
        io = load_config("shields.ini").get("shield_3", {})
        channel = 0

        if self.model == "modbus_master":
            # Load the configuration MODBUS
            modbus = MODBUS(
                int(io.get("i2c_number", 0)),  # I2C bus number
                int(io.get("scl_pin", 22)),  # I2C SCL pin
                int(io.get("sda_pin", 21)),  # I2C SDA pin
                int(io.get("i2c_address_2", 72)),  # I2C address
            )
            for reg in range(0, 2):
                config = self.get_config(channel, f"reg_{reg}")
                print("config: ", config)
                parameters = config.get("params", "1").split(",")  # slave_addr, starting_addr, register_qty, funcion

                slave_addr = 1
                starting_addr = 0
                register_qty = 1
                function = 4
                type_data = "int"

                # Check if the parameters are valid
                if 0 < len(parameters):
                    slave_addr = parameters[0]

                if 1 < len(parameters):
                    starting_addr = parameters[1]

                if 2 < len(parameters):
                    register_qty = parameters[2]

                if 3 < len(parameters):
                    function = parameters[3]

                if 4 < len(parameters):
                    type_data = parameters[4]

                self.add_measurement(
                    get_value=functools.partial(
                        modbus.read_async,
                        slave_addr=slave_addr,
                        starting_addr=starting_addr,
                        register_qty=register_qty,
                        function=function,
                        type_data=type_data,
                    ),
                    channel=channel,
                    unit=f"reg_{channel}",
                    type=IoType.AI_PHYSICAL,
                )
                channel += 1

        onewire_scan = 3
        # Load the configuration Analog
        ads_i2c = ADS1015(
            int(io.get("i2c_number_2", 1)),  # I2C bus number
            int(io.get("scl_pin_2", 4)),  # I2C SCL pin
            int(io.get("sda_pin_2", 25)),  # I2C SDA pin
            int(io.get("i2c_address_2", 72)),  # I2C address
        )
        if ads_i2c.detect():
            onewire_scan = 1
            print(f"ADS1015 found on I2C at address {ads_i2c.addr}")
            for adc_number in range(0, 2):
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

        temp_config = {
            "unit": "°C",
            "max_value": 125,
            "min_value": -55,
            "max_samples": 100,
            "io_samples": 5,
            "type": IoType.AI_PHYSICAL,
        }

        for io_pin in range(0, onewire_scan):
            pin = int(io.get(f"dat_pin_{io_pin + 1}"))
            ds18x20 = DS18X20(pin)
            if ds18x20.detect():
                config = self.get_config(channel, "°C")
                print("config: ", config)
                self.add_measurement(
                    get_value=ds18x20.read_async,
                    channel=channel,
                    **temp_config,
                )
                channel += 1

        sht30 = SHT30(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 22)),
            int(io.get("sda_pin", 21)),
            int(io.get("i2c_address", 68)),
        )

        if sht30.detect():
            print(f"SHT30 found on I2C at address: {sht30.addr}")
            config = self.get_config(channel, "°C")
            print("config: ", config)
            self.add_measurement(
                get_value=functools.partial(sht30.read_async, channel=0),
                channel=channel,
                **temp_config,
            )
            channel += 1
            config = self.get_config(channel, "%")
            print("config: ", config)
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

        return True


shield_3 = Shield3()
