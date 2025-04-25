from pymodbus.client import ModbusSerialClient
import logging

# Opcional: activar logs para depuración
logging.basicConfig()
log = logging.getLogger()
log.setLevel(logging.DEBUG)

# Crear cliente RTU
client = ModbusSerialClient(
    port='/dev/tty.usbmodem556F0182121',  # Cambia según tu puerto serial
    baudrate=9600,
    stopbits=1,
    bytesize=8,
    parity='N',
    timeout=1
)

# Conectar
if client.connect():
    print("Conectado al dispositivo Modbus RTU")

    # Leer 5 registros holding desde dirección 0 del esclavo 1
    result = client.read_holding_registers(address=0, count=5)

    if not result.isError():
        print("Valores leídos:", result.registers)
    else:
        print("Error al leer registros:", result)

    client.close()
else:
    print("No se pudo conectar al dispositivo RTU")