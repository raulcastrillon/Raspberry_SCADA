       ┌───────────────┐
       │    Sensor     │
       │ (GPIO/I2C/SPI)│
       └───────┬───────┘
               │ Lectura periódica
               ▼
        ┌──────────────┐
        │  sensors.py  │
        │ (Hilo Sensor)│
        └───────┬──────┘
                │ Guarda último valor
                ▼
        ┌──────────────┐
        │  last_value  │
        │ (archivo txt)│
        └───────┬──────┘
        ┌───────┴─────────────┐
        │                      │
        ▼                      ▼
 ┌──────────────┐        ┌──────────────┐
 │communications│        │   display.py │
 │ (Hilo Comm)  │        │ (Hilo Display)│
 └───────┬──────┘        └───────┬───────┘
         │ HTTPS POST             │ Serial UART
         ▼                        ▼
 ┌──────────────────┐     ┌──────────────────┐
 │   Fracttal One   │     │   Nextion LCD    │
 │ (Plataforma IoT) │     │ (Pantalla local) │
 └──────────────────┘     └──────────────────┘
