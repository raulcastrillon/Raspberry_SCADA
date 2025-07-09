# Directorio de trabajo
WORK_DIR=$(pwd)
BUILD_DIR="${WORK_DIR}/../build"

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
    echo -e "${YELLOW}No se encontró ESP-IDF automáticamente.${NC}"
    exit 1
fi

source "$ESPIDF/export.sh"

# Define build path prefix for cleaner code
BUILD_PREFIX="$BUILD_DIR/micropython/ports/esp32/build-ESP32_GENERIC-16MB"
# Erase the entire flash memory of ESP32
esptool.py --chip esp32 -b 460800 \
    --before default_reset \
    --after hard_reset \
    erase_flash
