import struct
from core.drivers.i2c_uart import I2CUart
from core.board.network import Network


class MODBUS:
    def __init__(
        self,
        i2c_number,
        scl_pin,
        sda_pin,
        addr=72,
        uart_id=2,
        baudrate=9600,
        data_bits=8,
        stop_bits=1,
        parity=None,
        slave_addr=None,
    ):
        super().__init__()
        # Load the configuration MODBUS Uart default!!

        if slave_addr:
            from umodbus.serial import ModbusRTU

            self.modbus = ModbusRTU(
                addr=slave_addr,
                uart_id=uart_id,
                baudrate=baudrate,
                data_bits=data_bits,
                stop_bits=stop_bits,
                parity=parity,
                pins=[33, 32],
            )
        else:
            from umodbus.serial import Serial as ModbusRTUMaster

            self.modbus = ModbusRTUMaster(
                uart_id=uart_id,
                baudrate=baudrate,
                data_bits=data_bits,
                stop_bits=stop_bits,
                parity=parity,
                pins=[33, 32],
            )

        # try Load the configuration MODBUS I2C
        uart = I2CUart(
            i2c_number=i2c_number,
            scl_pin=scl_pin,
            sda_pin=sda_pin,
            addr=addr,
            baudrate=baudrate,
            bits=data_bits,
            stop=stop_bits,
            parity=parity,
            timeout=0,
        )

        # Check if the I2C UART device is available
        if uart.devices:
            self.modbus._uart = uart

    def send_data(self, register_definitions):
        try:
            self.modbus.setup_registers(register_definitions)
            print(f"send_data Modbus: {register_definitions}")
            self.modbus.process()
        except Exception as e:
            print(f"Error sending data to MODBUS: {e}")

    async def read_async(self, slave_addr, starting_addr=1, register_qty=1, signed=False, function=4, type_data="int"):
        try:
            registers = [0]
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

            print(
                f"slave_addr={slave_addr}, starting_addr={starting_addr}, "
                f"register_qty={register_qty}, function={function}, "
                f"type_data={type_data}, registers={registers}"
            )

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
                f"Error reading channels {self.__class__.__name__}: {e} "
                f"slave_addr={slave_addr}, starting_addr={starting_addr}"
            )
            return None
