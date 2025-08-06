############## Shield Three #################################################################
# Shield 3: Hardware MODBUS y sensors                                                       #
#                                                                                           #
# Detalle:                                                                                  #
#   * 1 MODBUS (UART/I2C compartido con modulo celular) (i2c 1) (uart2)                     #
#       ->* Dos jumper 1-2 habilita(modbus->Uart) , 2-3 habilita(modbus->i2c)               #
#       ->* Input [34] a uno para identificar conversor                                     #
#   * 1 ADC externo de 2 canales (comunicación I2C) (i2c 2)                                 #
#   * 3 entradas de sensores 1-wire (Conectados a pines del ESP32)  [26, 25, 4] or Inputs   #
#   * 1 Sensor conectado por I2C (Humedad y temperatura u otro) (i2c 1)                     #
#                                                                                           #
#  Nota: si tiene modulo soldado no puede ir jumper en 1-2                                  #
#############################################################################################

import functools

from core.libs.utils import to_bool, to_int
from .energy_const import MODBUS_REGISTERS
from core.board.config import load_records, save_records
from core.drivers import ADS1015, DS18X20, SHT30, MODBUS, DigitalInput
from core.board import Main, Measurement, Slot, load_config
from core.board.pin_out import (
    i2c_1,
    FracttalSensePins,
)


class Shield3(Main):
    def __init__(self):
        super().__init__()

    async def config_async(self):
        print(f"!! {self.__class__.__name__} !! setup sensors")

        config_txt = load_config()
        modbus_baudrate = to_int(config_txt["general"].get("modbus_baudrate"), 9600)
        modbus_energy = to_bool(config_txt["general"].get("modbus_energy"), False)

        records: dict = load_records()
        regs_count = len([k for k in records if k.startswith(f"record_{Slot.MODBUS}")])

        # Si no hay registros de modbus y se ha configurado modbus_energy, se crean los registros por defecto
        if modbus_energy and regs_count == 0:
            records = {}
            for channel, reg in enumerate(MODBUS_REGISTERS):
                records[f"record_{Slot.MODBUS}_{channel}.txt"] = {
                    "record": {
                        "label": reg["label"],
                        "slot": Slot.MODBUS,
                        "channel": channel,
                        "params": (
                            f"{reg['slave_addr']},4,{reg['starting_addr']},"
                            f"{reg['register_qty']},{reg['type_data']},"
                            f"{reg['byte_order']},{reg['signed']}"
                        ),
                    }
                }
            save_records(records)
            regs_count = len(MODBUS_REGISTERS)

        if regs_count > 0:
            modbus = modbus = MODBUS(
                uart=FracttalSensePins.modem_modbus_uart,
                i2c=i2c_1,
                i2c_detect_pin=FracttalSensePins.MODBUS_DETECT_PIN,
                baudrate=modbus_baudrate,
            )

            for channel in range(0, regs_count):
                self.add_measurement(
                    Measurement(
                        get_read_value=modbus.read_async,
                        label=f"reg_{channel}",
                        slot=Slot.MODBUS,
                        channel=channel,
                    ),
                )

        io_pins = [
            FracttalSensePins.IO_PIN_26,
            FracttalSensePins.SDA_2_IO_PIN_25,
            FracttalSensePins.SCL_2_IO_PIN_4,
        ]

        # Load the configuration Analog
        ads_i2c = ADS1015(i2c=FracttalSensePins.i2c_2)
        if ads_i2c.detect():
            # otros pines usado por (i2c 2)
            io_pins = [FracttalSensePins.IO_PIN_26]
            for channel in range(0, 4):
                self.add_measurement(
                    Measurement(
                        get_read_value=functools.partial(ads_i2c.read_async, channel=channel),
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
                    max_value=150,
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

        temps_io = {}
        for channel, pin in enumerate(io_pins):
            temps_io[channel] = DS18X20(pin)
            if temps_io[channel].detect():
                self.add_measurement(
                    Measurement(
                        get_read_value=temps_io[channel].read_async,
                        label="°C",
                        max_value=150,
                        min_value=-55,
                        slot=Slot.TEMP,
                        channel=channel,
                    ),
                )
            else:
                # Digital Input
                temps_io[channel] = DigitalInput(channel, pin, pull_down=True)
                self.add_measurement(
                    Measurement(
                        get_read_value=temps_io[channel].read_async,
                        label="DI",
                        slot=Slot.IO_DIGITAL,
                        channel=channel,
                        max_samples=1,
                    ),
                )

        return True


shield_3 = Shield3()
