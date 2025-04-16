#!/bin/bash
# Script para compilar MicroPython personalizado con soporte para BLE, SpiRAM y OTA

# Colores para mensajes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${YELLOW}============================================${NC}"
echo -e "${YELLOW}COMPILACIÓN DE MICROPYTHON PARA ESP32${NC}"
echo -e "${YELLOW}BLE + SpiRAM + OTA${NC}"
echo -e "${YELLOW}============================================${NC}"

# Directorio de trabajo
WORK_DIR=$(pwd)
BUILD_DIR="${WORK_DIR}/../build"
FIRMWARE_DIR="${BUILD_DIR}/firmware"
FREEZE_DIR="ports/esp32/modules"

# Verificar si ya existe el directorio de compilación
if [ -d "$BUILD_DIR" ]; then
    echo -e "${YELLOW}El directorio de compilación ya existe.${NC}"
    read -p "¿Desea eliminar y reclonar MicroPython? (s/n): " REBUILD
    if [ "$REBUILD" = "s" ]; then
        echo "Eliminando directorio de compilación anterior..."
        rm -rf "$BUILD_DIR"
    fi
fi

# Crear directorios necesarios
mkdir -p "$BUILD_DIR"
mkdir -p "$FIRMWARE_DIR"

# Comprobar prerequisitos
echo -e "\n${YELLOW}Comprobando prerequisitos...${NC}"

# Verificar si git está instalado
if ! command -v git &> /dev/null; then
    echo -e "${RED}Git no está instalado. Por favor, instale git e intente de nuevo.${NC}"
    exit 1
fi

# Verificar si python está instalado
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python 3 no está instalado. Por favor, instale Python 3 e intente de nuevo.${NC}"
    exit 1
fi

# Verificar si make está instalado
if ! command -v make &> /dev/null; then
    echo -e "${RED}make no está instalado. Por favor, instale make e intente de nuevo.${NC}"
    exit 1
fi

# Comprobar entorno virtual para evitar conflictos
python3 -m venv "$BUILD_DIR/venv" || { echo -e "${RED}No se pudo crear el entorno virtual.${NC}"; exit 1; }
source "$BUILD_DIR/venv/bin/activate" || { echo -e "${RED}No se pudo activar el entorno virtual.${NC}"; exit 1; }
pip install --upgrade pip
pip install esptool pyparsing mpremote

cd "$BUILD_DIR" || { echo -e "${RED}No se pudo acceder al directorio de construcción.${NC}"; exit 1; }

# Configuración para el edificado
echo -e "\n${YELLOW}Configurando para ESP32 con SpiRAM...${NC}"

# Intentar encontrar ESP-IDF automáticamente en ubicaciones comunes
if [ -d "$HOME/esp/v5.4.1/esp-idf" ]; then
    export ESPIDF="$HOME/esp/v5.4.1/esp-idf"
elif [ -d "$HOME/esp/esp-idf" ]; then
    export ESPIDF="/esp/esp-idf"
elif [ -d "/opt/esp/idf" ]; then
    export ESPIDF="/opt/esp/idf"
elif [ -d "$IDF_PATH" ]; then
    export ESPIDF="$IDF_PATH"
else
    echo -e "${YELLOW}No se encontró ESP-IDF automáticamente.${NC}"
    
    # Pedir al usuario que introduzca la ruta
    read -p "${YELLOW}Por favor, introduce la ruta completa a ESP-IDF: " USER_IDF_PATH
    
    if [ -d "$USER_IDF_PATH" ]; then
        export ESPIDF="$USER_IDF_PATH"
    else
        echo -e "${RED}La ruta proporcionada no existe. No se utilizará ESP-IDF.${NC}"
        echo -e "${YELLOW}Intentando compilar sin ESP-IDF específico...${NC}"
    fi
fi

if [ -n "$ESPIDF" ] && [ -d "$ESPIDF" ]; then
    echo -e "${GREEN}Usando ESP-IDF en: ${ESPIDF}${NC}"
    
    # Configurar el entorno ESP-IDF si existe el script export.sh
    if [ -f "$ESPIDF/export.sh" ]; then
        echo -e "${YELLOW}Configurando entorno ESP-IDF...${NC}"
        # Guardar el entorno actual
        OLD_PATH=$PATH
        # Configurar el entorno IDF de forma completa (no silenciada para poder ver errores)
        source "$ESPIDF/export.sh"
        
        # Verificar que idf.py está disponible
        if ! command -v idf.py &> /dev/null; then
            echo -e "${RED}Error: idf.py no está disponible después de cargar el entorno ESP-IDF.${NC}"
            echo -e "${YELLOW}Comprobando la estructura del ESP-IDF...${NC}"
            # Comprobar si existe directamente en la carpeta ESP-IDF
            if [ -f "$ESPIDF/tools/idf.py" ]; then
                echo -e "${YELLOW}Encontrado idf.py en $ESPIDF/tools/, añadiendo al PATH...${NC}"
                export PATH="$ESPIDF/tools:$PATH"
            else
                echo -e "${RED}No se pudo encontrar idf.py. Esto puede afectar la compilación.${NC}"
            fi
        else
            echo -e "${GREEN}idf.py encontrado en: $(which idf.py)${NC}"
        fi
        
        # Verificar la versión de ESP-IDF
        echo -e "${YELLOW}ESP-IDF versión:${NC}"
        python -c "import os; exec(open(os.path.join('$ESPIDF','tools/idf_py_actions/tools.py')).read()); print(IDF_VERSION)" 2>/dev/null || echo -e "${YELLOW}No se pudo determinar la versión de ESP-IDF${NC}"
    fi
else
    echo -e "${YELLOW}Compilando sin especificar ESP-IDF. Esto podría funcionar si ESP-IDF está en el PATH.${NC}"
fi

# Clonar MicroPython si no existe
if [ ! -d "$BUILD_DIR/micropython" ]; then
    echo -e "\n${YELLOW}Clonando repositorio de MicroPython...${NC}"
    git clone https://github.com/micropython/micropython.git || { echo -e "${RED}Error al clonar MicroPython.${NC}"; exit 1; }
    cd micropython || { echo -e "${RED}No se pudo acceder al directorio micropython.${NC}"; exit 1; }
    git checkout v1.25.0 || { echo -e "${RED}Error al cambiar a la versión 1.25.0.${NC}"; exit 1; }
    git submodule update --init || { echo -e "${RED}Error al inicializar submódulos.${NC}"; exit 1; }
    
    # Clonar el repositorio de ulab si no existe
    echo -e "\n${YELLOW}Clonando repositorio de ulab...${NC}"
    if [ ! -d "lib/ulab" ]; then
        git clone https://github.com/v923z/micropython-ulab.git lib/ulab || { echo -e "${RED}Error al clonar ulab.${NC}"; exit 1; }
    fi
else
    echo -e "\n${YELLOW}Usando repositorio MicroPython existente...${NC}"
    cd micropython || { echo -e "${RED}No se pudo acceder al directorio micropython.${NC}"; exit 1; }
    git pull || { echo -e "${YELLOW}Advertencia: No se pudo actualizar desde el repositorio remoto.${NC}"; }
    git submodule update --init || { echo -e "${RED}Error al inicializar submódulos.${NC}"; exit 1; }
    
    # Actualizar o clonar ulab si es necesario
    if [ ! -d "lib/ulab" ]; then
        echo -e "\n${YELLOW}Clonando repositorio de ulab...${NC}"
        git clone https://github.com/v923z/micropython-ulab.git lib/ulab || { echo -e "${RED}Error al clonar ulab.${NC}"; exit 1; }
    else
        echo -e "\n${YELLOW}Actualizando repositorio de ulab...${NC}"
        (cd lib/ulab && git pull) || { echo -e "${YELLOW}Advertencia: No se pudo actualizar ulab.${NC}"; }
    fi
fi

# Compilar mpy-cross
echo -e "\n${YELLOW}Compilando mpy-cross...${NC}"
make -C mpy-cross || { echo -e "${RED}Error al compilar mpy-cross.${NC}"; exit 1; }

# Ir al directorio esp32
cd ports/esp32 || { echo -e "${RED}No se pudo acceder al directorio ports/esp32.${NC}"; exit 1; }

# Obtener submódulos específicos de ESP32
echo -e "\n${YELLOW}Inicializando submódulos de ESP32...${NC}"
make submodules || { echo -e "${RED}Error al inicializar submódulos de ESP32.${NC}"; exit 1; }

ESP32_DIR="${BUILD_DIR}/micropython/ports/esp32/boards/ESP32_GENERIC"

# Archivo de configuración personalizado para sdkconfig
cat > $ESP32_DIR/sdkconfig.16mb << 'EOL'
CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y
CONFIG_PARTITION_TABLE_CUSTOM=y
CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_16mb.csv"
EOL

# Archivo de configuración personalizado para sdkconfig
cat > $ESP32_DIR/mpconfigvariant_16MB.cmake << 'EOL'
set(SDKCONFIG_DEFAULTS
    ${SDKCONFIG_DEFAULTS}
    boards/ESP32_GENERIC/sdkconfig.ota
    boards/ESP32_GENERIC/sdkconfig.16mb
    boards/sdkconfig.spiram
)

# Habilitar ulab como módulo nativo
set(MICROPY_PY_ULAB (1))
set(MICROPY_PY_ULAB_APPROX (1))
set(MICROPY_PY_ULAB_COMPARE (1))
set(MICROPY_PY_ULAB_FFT (1))
set(MICROPY_PY_ULAB_FILTER (1))
set(MICROPY_PY_ULAB_LINALG (1))
set(MICROPY_PY_ULAB_NUMERICAL (1))
set(MICROPY_PY_ULAB_POLY (1))

# Incluir ulab en el build (agregar directorios a incluir)
list(APPEND MICROPY_USER_C_MODULES ${CMAKE_CURRENT_LIST_DIR}/../../../lib/ulab/code)

list(APPEND MICROPY_DEF_BOARD
    MICROPY_HW_BOARD_NAME="FRACTTAL SENSE"
)
EOL

# Crear archivo de particiones para OTA
cat > partitions_16mb.csv << 'EOL'
# Nombre,   Tipo, SubTipo, Offset,   Tamaño, Flags
nvs,      data, nvs,     0x9000,   0x4000,
otadata,  data, ota,     0xd000,   0x2000,
phy_init, data, phy,     0xf000,   0x1000,
ota_0,    app,  ota_0,   0x10000,  0x270000,
ota_1,    app,  ota_1,   0x280000, 0x270000,
vfs,      data, fat,     0x4f0000, 0xb10000,
EOL

# Compilar el firmware
echo -e "\n${YELLOW}Compilando firmware MicroPython para ESP32...${NC}"

# Crear archivo manifest para funcionalidades adicionales y asegurarnos de que se guarde en la ubicación correcta
MANIFEST_FILE="$(pwd)/manifest_16mb.py"
cat > "$MANIFEST_FILE" << 'EOL'
# Include the default board manifest
include("$(MPY_DIR)/ports/esp32/boards/manifest.py")

# Add required packages from micropython-lib
EOL

# Limpiar compilaciones anteriores
make clean

# Leer línea por línea el archivo de requerimientos y manejar posibles errores
echo -e "\n${YELLOW}Instalando módulos requeridos...${NC}"
# Crear directorio de módulos si no existe
mkdir -p "$BUILD_DIR/micropython/$FREEZE_DIR"

# Verificar que el archivo requirements.txt existe
if [ ! -f "${WORK_DIR}/../requirements.txt" ]; then
    echo -e "${YELLOW}Advertencia: No se encontró el archivo requirements.txt${NC}"
else
    # Leer y procesar cada línea no vacía y que no comience con #
    while read -r line || [ -n "$line" ]; do
        # Ignorar líneas vacías y comentarios
        if [[ ! -z "$line" && ! "$line" =~ ^[[:space:]]*# ]]; then
            # Verificar si es una URL de GitHub o un módulo simple
            if [[ "$line" =~ ^github: ]]; then
                # Formato esperado: github:usuario/repo@rama:carpeta/módulo.py
                repo_info=${line#github:}
                
                # Separar repo y ruta del módulo
                if [[ "$repo_info" =~ @ ]]; then
                    repo_path=${repo_info%%@*}
                    branch_module=${repo_info#*@}
                    
                    # Separar rama y módulo
                    if [[ "$branch_module" =~ : ]]; then
                        branch=${branch_module%%:*}
                        module_path=${branch_module#*:}
                    else
                        branch="master"
                        module_path=$branch_module
                    fi
                else
                    repo_path=$repo_info
                    branch="master"
                    module_path=""
                fi
                
                # Extraer el nombre del usuario y repositorio
                user_repo=$repo_path
                
                # Crear un directorio temporal
                TEMP_DIR="$BUILD_DIR/temp_git_modules"
                mkdir -p "$TEMP_DIR"
                
                echo -e "Clonando ${GREEN}$user_repo${NC} (rama: $branch)..."
                
                # Clonar el repositorio específico con rama específica
                git clone --depth 1 --branch $branch https://github.com/$user_repo.git "$TEMP_DIR/$user_repo" || {
                    echo -e "${RED}Error al clonar $user_repo.${NC}"
                    # Si falla con la rama especificada, intentar con 'main'
                    if [ "$branch" != "main" ]; then
                        echo -e "${YELLOW}Intentando con la rama 'main'...${NC}"
                        git clone --depth 1 --branch main https://github.com/$user_repo.git "$TEMP_DIR/$user_repo" || {
                            echo -e "${RED}Error al clonar $user_repo con rama 'main'.${NC}"
                            continue
                        }
                    else
                        continue
                    fi
                }
                
                # Si se especificó una ruta de módulo, copiarla al directorio de congelación
                if [ ! -z "$module_path" ]; then
                    MODULE_SOURCE="$TEMP_DIR/$user_repo/$module_path"
                    
                    # Verificar si es un archivo específico o un directorio
                    if [ -f "$MODULE_SOURCE" ]; then
                        # Es un archivo, copiar directamente
                        echo -e "Copiando módulo ${GREEN}$module_path${NC} al firmware..."
                        cp "$MODULE_SOURCE" "$BUILD_DIR/micropython/$FREEZE_DIR/" || {
                            echo -e "${RED}Error al copiar $module_path${NC}"
                        }
                    elif [ -d "$MODULE_SOURCE" ]; then
                        # Es un directorio, copiar todos los archivos Python
                        echo -e "Copiando módulos de directorio ${GREEN}$module_path${NC} al firmware..."
                        # Contar los archivos Python en el directorio
                        PY_FILE_COUNT=$(find "$MODULE_SOURCE" -name "*.py" | wc -l)

                        echo -e "Número de archivos Python encontrados: ${GREEN}$PY_FILE_COUNT${NC}"

                        # Si hay muchos archivos Python, crear una carpeta con el nombre del directorio
                        if [ "$PY_FILE_COUNT" -gt 1 ]; then
                            # Crear directorio destino con el nombre de la carpeta
                            SOURCE_BASENAME=$(basename "$module_path")
                            TARGET_DIR="$BUILD_DIR/micropython/$FREEZE_DIR/$SOURCE_BASENAME"
                            mkdir -p "$TARGET_DIR"
                            
                            echo -e "Creando carpeta ${GREEN}$SOURCE_BASENAME${NC} para organizar los múltiples archivos Python..."
                            
                            # Copiar archivos Python manteniendo la estructura de directorios
                            cd "$MODULE_SOURCE" || { 
                                echo -e "${RED}Error: No se pudo acceder a $MODULE_SOURCE${NC}";
                                continue;
                            }
                            
                            # Encontrar todos los archivos .py y copiarlos preservando la estructura
                            find . -name "*.py" | while read -r file; do
                                # Crear el directorio destino si no existe
                                dir_path=$(dirname "$file")
                                if [ "$dir_path" != "." ]; then
                                    mkdir -p "$TARGET_DIR/$dir_path"
                                fi
                                
                                # Copiar el archivo manteniendo la ruta relativa
                                cp "$file" "$TARGET_DIR/$file" || {
                                    echo -e "${RED}Error al copiar $file${NC}"
                                }
                                echo -e "Copiado archivo: ${GREEN}$file${NC}"
                            done
                        else
                            cp -r "$MODULE_SOURCE"/*.py "$BUILD_DIR/micropython/$FREEZE_DIR/" 2>/dev/null || {
                                echo -e "${RED}No se encontraron archivos .py en $module_path${NC}"
                            }
                        fi
                    else
                        echo -e "${RED}No se encontró $module_path en el repositorio${NC}"
                    fi
                else
                    # No se especificó una ruta, buscar archivos Python en la raíz
                    echo -e "Copiando módulos de la raíz del repositorio ${GREEN}$user_repo${NC} al firmware..."
                    cp "$TEMP_DIR/$user_repo"/*.py "$BUILD_DIR/micropython/$FREEZE_DIR/" 2>/dev/null || {
                        echo -e "${YELLOW}No se encontraron archivos .py en la raíz del repositorio.${NC}"
                        
                        # Buscar en carpetas típicas
                        COMMON_DIRS=("src" "lib" "micropython" "upy" "modules")
                        for dir in "${COMMON_DIRS[@]}"; do
                            if [ -d "$TEMP_DIR/$user_repo/$dir" ]; then
                                echo -e "Copiando módulos de ${GREEN}$dir/${NC} al firmware..."
                                cp "$TEMP_DIR/$user_repo/$dir"/*.py "$BUILD_DIR/micropython/$FREEZE_DIR/" 2>/dev/null && found=true
                            fi
                        done
                    }
                fi
                
                echo -e "Módulos de ${GREEN}$user_repo${NC} añadidos al firmware"
                
            elif [[ "$line" =~ ^freeze: ]]; then
                # Formato esperado: freeze:ruta/al/archivo_o_carpeta
                freeze_path=${line#freeze:}
                
                echo -e "Procesando módulo local para congelar: ${GREEN}$freeze_path${NC}..."
                
                # Verificar si es un archivo específico o un directorio
                SOURCE_PATH="${WORK_DIR}/../$freeze_path"
                
                if [ -f "$SOURCE_PATH" ]; then
                    # Es un archivo, copiar directamente
                    echo -e "Copiando ${PY_FILE_COUNT} archivos Python directamente al directorio de congelación..."

                    find "$SOURCE_PATH" -name "*.py" -exec cp {} "$BUILD_DIR/micropython/$FREEZE_DIR/" \;

                    # Volver al directorio de trabajo
                    cd "$WORK_DIR" || echo -e "${YELLOW}Advertencia: No se pudo volver al directorio de trabajo${NC}"
                    
                    echo -e "Archivos Python de ${GREEN}$freeze_path${NC} copiados al firmware"
                    
                elif [ -d "$SOURCE_PATH" ]; then
                    # Es un directorio, copiar todos los archivos Python manteniendo la estructura
                    echo -e "Copiando recursivamente directorio ${GREEN}$freeze_path${NC} al firmware..."
                    
                    # Crear directorio destino
                    SOURCE_BASENAME=$(basename "$freeze_path")
                    TARGET_DIR="$BUILD_DIR/micropython/$FREEZE_DIR/$SOURCE_BASENAME"
                    mkdir -p "$TARGET_DIR"
                    
                    # Copiar archivos Python manteniendo la estructura de directorios
                    cd "$SOURCE_PATH" || { 
                        echo -e "${RED}Error: No se pudo acceder a $SOURCE_PATH${NC}";
                        continue;
                    }
                    
                    # Encontrar todos los archivos .py y copiarlos preservando la estructura
                    find . -name "*.py" | while read -r file; do
                        # Crear el directorio destino si no existe
                        dir_path=$(dirname "$file")
                        if [ "$dir_path" != "." ]; then
                            mkdir -p "$TARGET_DIR/$dir_path"
                        fi
                        
                        # Copiar el archivo manteniendo la ruta relativa
                        cp "$file" "$TARGET_DIR/$file" || {
                            echo -e "${RED}Error al copiar $file${NC}"
                        }
                    done
                    
                    # Volver al directorio de trabajo
                    cd "$WORK_DIR" || echo -e "${YELLOW}Advertencia: No se pudo volver al directorio de trabajo${NC}"
                    
                    echo -e "Estructura de directorios copiada al firmware para ${GREEN}$freeze_path${NC}"
                else
                    echo -e "${RED}Error: La ruta $freeze_path no existe${NC}"
                fi
            else
                # Es un módulo simple, añadirlo al manifest
                module=$line
                echo -e "Instalando ${GREEN}$module${NC}..."
                # add to frozen MANIFEST_FILE
                echo "require(\"$module\")" >> "$MANIFEST_FILE"
            fi
        fi
    done < "${WORK_DIR}/../requirements.txt"
    
    # Limpiar directorio temporal si existe
    if [ -d "$BUILD_DIR/temp_git_modules" ]; then
        echo -e "Limpiando directorios temporales..."
        rm -rf "$BUILD_DIR/temp_git_modules"
    fi
fi

# Listar los módulos instalados
echo -e "\n${YELLOW}Módulos instalados en el directorio de congelación:${NC}"
ls -la "$BUILD_DIR/micropython/$FREEZE_DIR"

# Ir al directorio esp32
cd "$BUILD_DIR/micropython/ports/esp32" || { echo -e "${RED}No se pudo acceder al directorio ports/esp32.${NC}"; exit 1; }

# Compilar con la ruta completa al archivo manifest y añadiendo ulab como módulo de usuario
echo -e "\n${YELLOW}Compilando firmware con BLE, SpiRAM, OTA y ulab...${NC}"
make BOARD=ESP32_GENERIC \
    BOARD_VARIANT=16MB \
    FROZEN_MANIFEST="$MANIFEST_FILE" \
    USER_C_MODULES="${BUILD_DIR}/micropython/lib/ulab/code" \
    all || { echo -e "${RED}Error al compilar el firmware.${NC}"; exit 1; }

# Verificar si la compilación fue exitosa
if [ ! -f "build-ESP32_GENERIC-16MB/firmware.bin" ]; then
    echo -e "${RED}Error: No se pudo generar el archivo firmware.bin${NC}"
    exit 1
fi

# Copiar firmware al directorio de salida
echo -e "\n${YELLOW}Copiando firmware a la carpeta de salida...${NC}"
cp build-ESP32_GENERIC-16MB/firmware.bin "$FIRMWARE_DIR/firmware_$(date +"%Y%m%d").bin"

# Salida
echo -e "\n${GREEN}Compilación completada con éxito!${NC}"
echo -e "${GREEN}El firmware está disponible en:${NC} ${FIRMWARE_DIR}/firmware_$(date +"%Y%m%d").bin"
echo -e "\n${YELLOW}Para flashear el firmware:${NC}"
echo -e "esptool.py --chip esp32 --baud 460800 --port /dev/cu.usbserial-XXX write_flash -z 0x1000 ${FIRMWARE_DIR}/firmware_$(date +"%Y%m%d").bin"

# Desactivar el entorno virtual
deactivate

echo -e "\n${YELLOW}============================================${NC}"

