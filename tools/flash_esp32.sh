#!/bin/bash
# Script para flashear un ESP32 con un archivo .bin

# Colores para mensajes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${YELLOW}============================================${NC}"
echo -e "${YELLOW}FLASH MICROPYTHON PARA ESP32${NC}"
echo -e "${YELLOW}BLE + SpiRAM + OTA${NC}"
echo -e "${YELLOW}============================================${NC}"

# Directorio de trabajo
WORK_DIR=$(pwd)
BUILD_DIR="${WORK_DIR}/../build"
FIRMWARE_DIR="${BUILD_DIR}/firmware"

# Comprobar entorno virtual para evitar conflictos
python3 -m venv "$BUILD_DIR/venv" || { echo -e "${RED}No se pudo crear el entorno virtual.${NC}"; exit 1; }
source "$BUILD_DIR/venv/bin/activate" || { echo -e "${RED}No se pudo activar el entorno virtual.${NC}"; exit 1; }
pip install --upgrade pip
pip install --upgrade certifi
pip install esptool pyparsing mpremote click

# Configuración para el edificado
echo -e "\n${YELLOW}Cargando ESP-IDF${NC}"

# Intentar encontrar ESP-IDF automáticamente en ubicaciones comunes
if [ -d "$HOME/esp/v5.4.1/esp-idf" ]; then
    export ESPIDF="$HOME/esp/v5.4.1/esp-idf"
elif [ -d "$HOME/esp/esp-idf" ]; then
    export ESPIDF="$HOME/esp/esp-idf"
elif [ -d "/opt/esp/idf" ]; then
    export ESPIDF="/opt/esp/idf"
elif [ -d "$IDF_PATH" ]; then
    export ESPIDF="$IDF_PATH"
else
    echo -e "${RED}No se encontró ESP-IDF automáticamente.${NC}"
    exit 1
fi 

available_ports=($(ls /dev/tty.* /dev/cu.usbserial-* /dev/tty.usbserial-* /dev/ttyUSB* /dev/cu.SLAB_USBtoUART 2>/dev/null))

if [ ${#available_ports[@]} -eq 0 ]; then
    echo -e "${RED}No se encontraron puertos seriales disponibles.${NC}"
    exit 1
fi

if [ ${#available_ports[@]} -eq 1 ]; then
    echo -e "${GREEN}Puerto serial detectado: ${available_ports[0]}${NC}"
    echo "${available_ports[0]}"
    return
fi

echo -e "${YELLOW}Múltiples puertos seriales disponibles:${NC}"
for i in "${!available_ports[@]}"; do
    echo -e "  ${GREEN}$((i+1)).${NC} ${available_ports[$i]}"
done

echo -e "${YELLOW}Seleccione el puerto serial (1-${#available_ports[@]}):${NC}"
read -r selection

if ! [[ "$selection" =~ ^[0-9]+$ ]] || [ "$selection" -lt 1 ] || [ "$selection" -gt ${#available_ports[@]} ]; then
    echo -e "${RED}Selección inválida.${NC}"
    exit 1
fi

selected_port="${available_ports[$((selection-1))]}"
echo -e "${GREEN}Puerto seleccionado: $selected_port${NC}"

if [ -z "$selected_port" ]; then
    echo -e "${RED}No se pudo obtener un puerto serial válido.${NC}"
    exit 1
fi

# Extraer el nombre del firmware del archivo ota.json
FIRMWARE=$(jq -r '.firmware' $FIRMWARE_DIR/ota.json)

# Parametro de entrada puerto serial
esptool.py --chip esp32 --baud 460800 --port $selected_port write_flash -z 0x1000 "${FIRMWARE_DIR}/$FIRMWARE" || { echo -e "${RED} Error Flasheado el ESP32 .${NC}"; exit 1; }

# mpremote upload folder al vfat
mpremote --port $selected_port fs rm -r :data || { echo -e "${RED} Error eliminando carpeta /data .${NC}"; exit 1; }
mpremote --port $selected_port fs mkdir :data || { echo -e "${RED} Error creando carpeta /data .${NC}"; exit 1; }
mpremote --port $selected_port fs cp -r "$WORK_DIR../src/data" :data || { echo -e "${RED} Error copiando carpeta /data .${NC}"; exit 1; }

echo -e "\n${YELLOW}Para conectarse:${NC}"
echo -e "idf.py --port $selected_port monitor\n\n"

echo -e "\n${GREEN}============================================${NC}"
echo -e "${GREEN}Flasheado correctamente el ESP32${NC}"
echo -e "${GREEN}============================================${NC}"
