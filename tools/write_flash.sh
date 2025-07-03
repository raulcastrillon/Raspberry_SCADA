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

# Execute flashing command with better formatting
esptool.py --chip esp32 -b 460800 \
    --before default_reset \
    --after hard_reset \
    write_flash \
    --flash_mode dio \
    --flash_size 16MB \
    --flash_freq 40m \
    0x1000 $BUILD_PREFIX/bootloader/bootloader.bin \
    0x8000 $BUILD_PREFIX/partition_table/partition-table.bin \
    0xd000 $BUILD_PREFIX/ota_data_initial.bin \
    0x10000 $BUILD_PREFIX/micropython.bin