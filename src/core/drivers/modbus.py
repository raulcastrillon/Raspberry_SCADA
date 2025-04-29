from umodbus.serial import Serial as ModbusRTUMaster
from core.drivers.i2c_uart import I2CUart


class MODBUS:
    def __init__(
        self,
        baudrate=9600,
        data_bits=8,
        stop_bits=1,
        parity=None,
    ):
        super().__init__()

        # Load the configuration MODBUS Uart default!!
        self.modbus = ModbusRTUMaster(
            uart_id=2,
            baudrate=baudrate,
            data_bits=data_bits,
            stop_bits=stop_bits,
            parity=parity,
            pins=[33, 32],
        )
        # try Load the configuration MODBUS I2C
        i2c_uart = I2CUart(
            baudrate=baudrate,
            bits=data_bits,
            parity=parity,
            stop=stop_bits,
            timeout=0,
        )
        # Check if the I2C UART device is available
        if i2c_uart.devices:
            self.modbus._uart = i2c_uart

    async def read_async(self, slave_addr, starting_addr=1, register_qty=1, signed=False):
        try:

            registers = self.modbus.read_holding_registers(slave_addr, starting_addr, register_qty, signed)
            return registers[0]
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
