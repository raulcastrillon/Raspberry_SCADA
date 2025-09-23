import logging
import time
import random

logger = logging.getLogger("Sensors")

# Simula lectura de sensor (ej. temperatura en °C)
def read_sensor():
    return round(20 + random.uniform(-2, 2), 2)

def run(config):
    logger.info("Hilo de sensores iniciado")
    while True:
        value = read_sensor()
        logger.debug(f"Valor leído del sensor: {value}")
        # Guardar valor en un archivo compartido
        with open("logs/last_value.txt", "w") as f:
            f.write(str(value))
        time.sleep(5)
