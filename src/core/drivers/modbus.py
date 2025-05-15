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
        uart,
        i2c,
        i2c_detect_pin,
        slave_addr=None,
    ):
        is_i2c = Pin(i2c_detect_pin, Pin.IN)
        if is_i2c.value():
            uart = I2CUart(
                i2c=i2c,
                addr=72,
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
        defaults = [1, 4, 0, 1, "int", ">", 0]

        # Obtener parámetros y limpiar vacíos
        raw_params = config.get("params", "")
        parameters = [p for p in raw_params.split(",") if p.strip() != ""]

        # Rellenar con valores por defecto si faltan parámetros
        parameters = parameters + defaults[len(parameters) :]

        # Asignar parámetros con conversión si es necesario
        slave_addr = int(parameters[0])  # Entero Direccion de esclavo
        function = int(parameters[1])  # Entero Funcion 0x01, 0x02, 0x03, 0x04
        starting_addr = int(parameters[2])  # Entero Direccion de inicio
        register_qty = int(parameters[3])  # Entero Cantidad de registros
        type_data = str(parameters[4])  # String Tipo de dato "int" o "float"
        # byte order '>' big-endian, '<' little-endian, '>SWAP' big-endian swap, '<SWAP' little-endian swap
        byte_order = parameters[5]
        signed = bool(parameters[6] == "1" or parameters[5] == 1)  # Booleano Si es signed o no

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

            # Convertir los registros modbus (16 bits) a enteros
            fmt = "<" if "SWAP" in byte_order else ">"
            fmt += "H" * len(registers)
            raw_bytes = struct.pack(fmt, *registers)

            fmt = byte_order.replace("SWAP", "")

            # Convertir el buffer de bytes a un valor numérico
            if "short" in type_data:
                fmt += "h" if signed else "H"
            elif "int" in type_data:
                fmt += "i" if signed else "I"
            elif "long" in type_data:
                fmt += "l" if signed else "L"
            elif "longlong" in type_data:
                fmt += "q" if signed else "Q"
            elif "float" in type_data:
                fmt += "f"
            elif "double" in type_data:
                fmt += "d"
            elif "datetime" in type_data:
                fmt += "H"
            else:
                return raw_bytes

            return struct.unpack(fmt, raw_bytes)[0]
        except Exception:
            return None


