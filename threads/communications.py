import logging
import time
import requests

logger = logging.getLogger("Comm")

def run(config):
    logger.info("Hilo de comunicaciones iniciado")
    url = config["api_url"]
    headers = {"Authorization": f"Bearer {config['api_key']}"}
    
    while True:
        try:
            with open("logs/last_value.txt") as f:
                value = f.read().strip()
            
            payload = {"sensor": "temp", "value": value}
            r = requests.post(url, headers=headers, json=payload)
            
            if r.status_code == 200:
                logger.info(f"Dato enviado a Fracttal One: {value}")
            else:
                logger.error(f"Error {r.status_code}: {r.text}")
        except Exception as e:
            logger.error(f"Fallo comunicación: {e}")
        
        time.sleep(10)
