import threading
import logging
import time

from config.config_loader import load_config, setup_logging
from threads import sensors, communications, display

def main():
    # Configuración inicial
    config = load_config()
    setup_logging(config.get("log_level", "INFO"))
    logger = logging.getLogger("Main")

    logger.info("Iniciando proyecto IoT en Raspberry...")

    # Arrancar hilos
    sensor_thread = threading.Thread(target=sensors.run, args=(config,), daemon=True)
    comm_thread = threading.Thread(target=communications.run, args=(config,), daemon=True)
    disp_thread = threading.Thread(target=display.run, args=(config,), daemon=True)

    sensor_thread.start()
    comm_thread.start()
    disp_thread.start()

    # Mantener vivo el programa
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Apagando sistema...")

if __name__ == "__main__":
    main()
