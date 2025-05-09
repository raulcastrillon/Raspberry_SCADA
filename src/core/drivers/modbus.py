import struct
from machine import Pin
from umodbus.serial import Serial
from umodbus.modbus import Modbus

from core.drivers.i2c_uart import I2CUart


class ModbusRTUMaster(Serial):
    def __init__(
        self,
        uart,
        data_bits=8,
        stop_bits=1,
        baudrate=9600,
        ctrl_pin=None,
    ):
        # UART flush function is introduced in Micropython v1.20.0
        self._has_uart_flush = callable(getattr(uart, "flush", None))
        self._uart = uart

        if ctrl_pin is not None:
            self._ctrlPin = Pin(ctrl_pin, mode=Pin.OUT)
        else:
            self._ctrlPin = None

        # timing of 1 character in microseconds (us)
        self._t1char = (1000000 * (data_bits + stop_bits + 2)) // baudrate

        # inter-frame delay in microseconds (us)
        # - <= 19200 bps: 3.5x timing of 1 character
        # - > 19200 bps: 1750 us
        if baudrate <= 19200:
            self._inter_frame_delay = (self._t1char * 3500) // 1000
        else:
            self._inter_frame_delay = 1750


class ModbusRTUSlave(Modbus):
    def __init__(self, uart, slave_addr):
        super().__init__(
            # set itf to Serial object, addr_list to [addr]
            ModbusRTUMaster(uart),
            [slave_addr],
        )


class MODBUS:
    def __init__(
        self,
        uart=None,
        i2c=None,
        addr=72,
        slave_addr=None,
    ):
        if i2c:
            uart = I2CUart(
                i2c=i2c,
                addr=addr,
            )

        if slave_addr:
            self.modbus = ModbusRTUSlave(uart=uart, slave_addr=slave_addr)
        else:
            self.modbus = ModbusRTUMaster(uart=uart)

    def send_data(self, register_definitions):
        try:
            self.modbus.setup_registers(register_definitions)
            print(f"send_data Modbus: {register_definitions}")
            self.modbus.process()
        except Exception as e:
            print(f"Error sending data to MODBUS: {e}")

    async def read_async(self, config={}):
        # Valores por defecto
        defaults = [1, 0, 2, 4, "int", 0]

        # Obtener parámetros y limpiar vacíos
        raw_params = config.get("params", "")
        parameters = [p for p in raw_params.split(",") if p.strip() != ""]

        # Rellenar con valores por defecto si faltan parámetros
        parameters = parameters + defaults[len(parameters) :]

        # Asignar parámetros con conversión si es necesario
        slave_addr = int(parameters[0])
        starting_addr = int(parameters[1])
        register_qty = int(parameters[2])
        function = int(parameters[3])
        type_data = str(parameters[4])
        signed = bool(parameters[5])

        print(
            f"slave_addr={slave_addr}, starting_addr={starting_addr}, "
            f"register_qty={register_qty}, function={function}, "
            f"type_data={type_data}, signed={signed}"
        )

        try:
            registers = 0
            if function == 1:
                # Read coils
                registers = self.modbus.read_coils(slave_addr, starting_addr, register_qty)
            elif function == 2:
                # Read discrete inputs
                registers = self.modbus.read_discrete_inputs(slave_addr, starting_addr, register_qty)
            elif function == 3:
                # Read holding registers
                registers = self.modbus.read_holding_registers(slave_addr, starting_addr, register_qty, signed)
            elif function == 4:
                # Read input registers
                registers = self.modbus.read_input_registers(slave_addr, starting_addr, register_qty, signed)

            # Empaquetar los dos registros como 16 bits cada uno, little-endian
            raw_bytes = struct.pack(">" + "H" * len(registers), *registers)

            if type_data == "int":
                # Convert the result to a list of integers
                return struct.unpack(">i", raw_bytes)[0]
            elif type_data == "float":
                # Convert the result to a list of floats
                return struct.unpack(">f", raw_bytes)[0]
            else:
                # If the type is not recognized, return the raw data
                return registers[0]
        except Exception as e:
            print(
                f"slave_addr={slave_addr}, starting_addr={starting_addr}, "
                f"register_qty={register_qty}, function={function}, "
                f"type_data={type_data} error={e}"
            )
            return None
