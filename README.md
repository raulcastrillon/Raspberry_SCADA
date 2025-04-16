# Proyecto ESP32 con MicroPython (BLE, SpiRAM, OTA)

Este proyecto implementa una aplicación MicroPython para ESP32 con las siguientes características:
- Soporte BLE (Bluetooth Low Energy)
- Utilización de SpiRAM
- Actualizaciones OTA (Over-the-Air)
- Capacidad para congelar módulos directamente desde GitHub

## Requisitos

- ESP32 con suficiente memoria (recomendado ESP32-WROVER con SpiRAM)
- Python 3.7+
- esptool.py
- rshell o ampy para transferir archivos
- [Firmware personalizado de MicroPython](#compilación-del-firmware)

## Estructura del proyecto

```
.
├── lib/             # Bibliotecas y módulos personalizados
├── src/             # Código fuente principal
└── tools/           # Scripts y herramientas de compilación
```

## ¿Qué es "congelar" (freeze) módulos?

Congelar módulos es una técnica que permite incluir bibliotecas Python directamente en el firmware de MicroPython. Esto proporciona varios beneficios:

1. **Mayor rendimiento**: Los módulos congelados se ejecutan más rápido que los módulos importados desde el sistema de archivos.
2. **Menor consumo de RAM**: Los módulos congelados ocupan espacio en la memoria flash, no en la RAM.
3. **Disponibilidad inmediata**: Los módulos están siempre disponibles sin necesidad de descargarlos al dispositivo.

## Cómo congelar módulos desde GitHub

El script `build_micropython.sh` ahora permite congelar módulos directamente desde repositorios de GitHub. Para utilizar esta función:

1. Edita el archivo `requirements.txt` y añade los módulos que quieres congelar usando el siguiente formato:

```
# Módulos estándar de micropython-lib
nombre_del_modulo

# Módulos desde GitHub
github:usuario/repositorio[@rama][:ruta/al/archivo_o_carpeta]
```

### Ejemplos de formatos para GitHub

- **Repositorio completo**: 
  ```
  github:micropython/micropython-lib
  ```
  El script buscará archivos Python en la raíz o en carpetas comunes como `src`, `lib`, etc.

- **Módulo específico**:
  ```
  github:pfalcon/pycopy-lib@master:umqtt.simple/umqtt/simple.py
  ```
  Esto clonará el repositorio, rama `master`, y congelará el archivo específico.

- **Directorio específico**:
  ```
  github:micropython/micropython-lib@master:python-stdlib/io
  ```
  Esto congelará todos los archivos Python en el directorio especificado.

- **Rama específica**:
  ```
  github:usuario/repo@dev:path/to/module
  ```
  Si no se especifica una rama, se usa `master` por defecto.

## Compilación del firmware

Para compilar un firmware personalizado de MicroPython con soporte para BLE, SpiRAM, OTA y módulos congelados:

1. Clonar el repositorio de MicroPython:
```bash
git clone https://github.com/micropython/micropython.git
cd micropython
```

2. Instalar dependencias:
```bash
make -C mpy-cross
cd ports/esp32
make submodules
```

3. Configurar el firmware personalizado con BLE, SpiRAM y OTA:
```bash
make BOARD=ESP32_GENERIC BOARD_VARIANT=SPIRAM_JTAG BOARD_JSON=boards/ESP32_GENERIC_SPIRAM.json
```

4. Compilar con las opciones deseadas:
```bash
make USER_C_MODULES=../../micropython-esp32-ble/micropython.cmake CFLAGS_EXTRA="-DCONFIG_SPIRAM_CACHE_WORKAROUND -DMICROPY_PY_USE_BLUETOOTH=1 -DCONFIG_BT_ENABLED=1 -DMICROPY_PY_BLUETOOTH_ENABLE_CENTRAL_MODE=1" FROZEN_MANIFEST="boards/manifest_ota.py" all
```

5. Compilar el firmware con los módulos congelados:
```bash
cd tools
./build_micropython.sh
```

El firmware compilado se guardará en la carpeta `firmware` con un nombre que incluye la fecha actual.

6. Flashear el firmware al ESP32:
```bash
esptool.py --chip esp32 --port /dev/ttyUSB0 --baud 460800 write_flash -z 0x1000 build-ESP32_GENERIC/firmware.bin
```

Después de compilar, también puedes flashear el firmware usando:
```bash
esptool.py --chip esp32 --baud 460800 --port /dev/cu.usbserial-XXX write_flash -z 0x1000 firmware/firmware_ble_spiram_ota_YYYYMMDD.bin
```

Reemplaza `/dev/cu.usbserial-XXX` con el puerto correcto de tu dispositivo y `YYYYMMDD` con la fecha del firmware generado.

## Instalación y Uso

1. Flashear el firmware al ESP32
2. Transferir los archivos de la carpeta `src` y `lib` al ESP32
3. Reiniciar el dispositivo

## Licencia

MIT
