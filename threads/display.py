import logging
import time
import serial

logger = logging.getLogger("Display")

def run(config):
    logger.info("Hilo de display iniciado")
    ser = serial.Serial(config["serial_port"], config["baud_rate"], timeout=1)
    time.sleep(2)

    while True:
        try:
            with open("logs/last_value.txt") as f:
                value = f.read().strip()
            
            cmd = f't0.txt="Temp: {value} C"'
            ser.write(cmd.encode("utf-8") + b'\xFF\xFF\xFF')
            logger.debug(f"Mostrado en Nextion: {value}")
        except Exception as e:
            logger.error(f"Error en display: {e}")
        time.sleep(5)
