from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor import DS18X20, SHT30, DigitalInput


class RHTemp(BaseModel):
    def __init__(self):
        super().__init__()

    async def _setup_sensors_async(self, settings=None):
        print(f"{self.__class__.__name__} setup sensors")
        io = load_config().get("io", {})
        sht30 = SHT30(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 22)),
            int(io.get("sda_pin", 21)),
            int(io.get("i2c_address", "0x44"), 16),
        )
        ds18x20 = DS18X20(int(io.get("dat_pin", 25)))
        digital_input = DigitalInput(int(io.get("digital_input_pin", 4)))
        await sht30.config_async()
        await ds18x20.config_async()
        await digital_input.config_async()

        for i, m in enumerate(
            ds18x20.get_measurements()
            + sht30.get_measurements()
            + digital_input.get_measurements()
        ):
            m.channel = i + 1
        self._add_sensor([ds18x20, sht30, digital_input])
