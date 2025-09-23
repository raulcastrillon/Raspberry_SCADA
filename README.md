# Proyecto IoT con Raspberry Pi + Fracttal One + Nextion

Este proyecto implementa un sistema IoT basado en **Raspberry Pi** que:

1. Lee valores desde un sensor físico (ejemplo: temperatura, humedad, vibraciones, etc.).  
2. Envía los datos en tiempo real a **Fracttal One** mediante comunicación **HTTPS segura**.  
3. Muestra los valores en una **pantalla Nextion**, actualizada constantemente.  
4. Ejecuta las funcionalidades en **hilos separados**, asegurando paralelismo y robustez.  

---

## 📂 Estructura del Proyecto

```bash
.
├── main.py                 # Punto de entrada, inicia y gestiona los hilos
├── threads/
│   ├── sensor_thread.py    # Hilo para lectura del sensor
│   ├── fracttal_thread.py  # Hilo para envío HTTPS a Fracttal One
│   ├── nextion_thread.py   # Hilo para comunicación con pantalla Nextion
│   ├── monitor_thread.py   # Hilo opcional para supervisión del sistema
│
├── utils/
│   ├── config.py           # Configuración general (API keys, puertos, URLs, etc.)
│   ├── logger.py           # Sistema de logs unificado
│
├── requirements.txt        # Dependencias necesarias para el proyecto
├── README.md               # Documentación principal
└── docs/
    └── flow_diagram.png    # Diagrama de flujo del sistema
