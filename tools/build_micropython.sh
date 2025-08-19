#!/bin/bash
# Script para compilar MicroPython personalizado con soporte para BLE, SpiRAM y OTA

# Colores para mensajes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Parámetros de línea de comandos
MOBILE_BUILD=false

# Procesar argumentos de línea de comandos
while [[ $# -gt 0 ]]; do
    case $1 in
        --mobile)
            MOBILE_BUILD=true
            shift
            ;;
        -h|--help)
            echo "Uso: $0 [opciones]"
            echo "Opciones:"
            echo "  --mobile    Compilar firmware para versión móvil (FRACTTAL_MOBILE)"
            echo "  -h, --help  Mostrar esta ayuda"
            exit 0
            ;;
        *)
            echo "Opción desconocida: $1"
            echo "Use -h o --help para ver las opciones disponibles"
            exit 1
            ;;
    esac
done

# Establecer el prefijo del nombre de la placa
if [ "$MOBILE_BUILD" = true ]; then
    BOARD_PREFIX="FRACTTAL_MOBILE"
    echo -e "${YELLOW}Modo de compilación: MÓVIL${NC}"
else
    BOARD_PREFIX="FRACTTAL"
    echo -e "${YELLOW}Modo de compilación: ESTÁNDAR${NC}"
fi

echo -e "${YELLOW}============================================${NC}"
echo -e "${YELLOW}COMPILACIÓN DE MICROPYTHON PARA ESP32${NC}"
echo -e "${YELLOW}BLE + SpiRAM + OTA${NC}"
echo -e "${YELLOW}============================================${NC}"

# Directorio de trabajo
WORK_DIR=$(pwd)
BUILD_DIR="${WORK_DIR}/../build"
FIRMWARE_DIR="${BUILD_DIR}/firmware"
C_MODULES_DIR="${WORK_DIR}/../modules" # Carpeta para módulos de usuario
CUSTOM_FREEZE_DIR="${BUILD_DIR}/modules" # Nueva carpeta para módulos congelados
V_MPY="v1.25.0"

# Intenta obtener el tag más cercano, si falla usa el hash del commit
GIT_TAG=$(git describe --tags --exact-match 2>/dev/null || echo "")
if [ -z "$GIT_TAG" ]; then
    GIT_HASH=$(git rev-parse --short HEAD) || { echo -e "${RED}Error al obtener el hash del commit.${NC}"; exit 1; }
    VERSION_ID="${GIT_HASH}"
    echo -e "${GREEN}Hash del commit: ${GIT_HASH}${NC}"
else
    VERSION_ID="${GIT_TAG}"
    echo -e "${GREEN}Tag del commit: ${GIT_TAG}${NC}"
fi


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
pip install --upgrade certifi
pip install esptool pyparsing mpremote click

cd "$BUILD_DIR" || { echo -e "${RED}No se pudo acceder al directorio de construcción.${NC}"; exit 1; }

# Configuración para el edificado
echo -e "\n${YELLOW}Configurando para ESP32 con SpiRAM...${NC}"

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
    
    # Preguntar al usuario si desea instalar ESP-IDF
    read -p "¿Desea instalar ESP-IDF automáticamente? (s/n): " INSTALL_IDF
    if [ "$INSTALL_IDF" = "s" ]; then
        echo -e "${YELLOW}Instalando ESP-IDF...${NC}"
        mkdir -p "$HOME/esp"
        cd "$HOME/esp" || { echo -e "${RED}No se pudo crear el directorio $HOME/esp.${NC}"; exit 1; }
        
        # Descargar ESP-IDF
        git clone --recursive https://github.com/espressif/esp-idf.git || { echo -e "${RED}Error al clonar ESP-IDF.${NC}"; exit 1; }
        cd esp-idf || { echo -e "${RED}No se pudo acceder al directorio esp-idf.${NC}"; exit 1; }
        
        # Configurar la versión recomendada
        git checkout v5.4.1 || { echo -e "${RED}Error al cambiar a la versión v5.4.1.${NC}"; exit 1; }
        git submodule update --init --recursive || { echo -e "${RED}Error al inicializar submódulos de ESP-IDF.${NC}"; exit 1; }
        
        # Ejecutar el script de instalación
        ./install.sh || { echo -e "${RED}Error al ejecutar el script de instalación de ESP-IDF.${NC}"; exit 1; }
        
        export ESPIDF="$HOME/esp/esp-idf"
        echo -e "${GREEN}ESP-IDF instalado correctamente en: $ESPIDF${NC}"
    else
        echo -e "${RED}ESP-IDF no está instalado. No se puede continuar.${NC}"
        exit 1
    fi
fi

# Configurar el entorno ESP-IDF si existe el script export.sh
if [ -n "$ESPIDF" ] && [ -d "$ESPIDF" ]; then
    echo -e "${GREEN}Usando ESP-IDF en: ${ESPIDF}${NC}"
    if [ -f "$ESPIDF/export.sh" ]; then
        echo -e "${YELLOW}Configurando entorno ESP-IDF...${NC}"
        source "$ESPIDF/export.sh"
    fi
else
    echo -e "${RED}No se pudo configurar ESP-IDF. Verifique la instalación.${NC}"
    exit 1
fi

# Clonar MicroPython si no existe
if [ ! -d "$BUILD_DIR/micropython" ]; then
    echo -e "\n${YELLOW}Clonando repositorio de MicroPython...${NC}"
    git clone https://github.com/micropython/micropython.git || { echo -e "${RED}Error al clonar MicroPython.${NC}"; exit 1; }
    cd micropython || { echo -e "${RED}No se pudo acceder al directorio micropython.${NC}"; exit 1; }
    git checkout $V_MPY || { echo -e "${RED}Error al cambiar a la versión 1.25.0.${NC}"; exit 1; }
    git submodule update --init || { echo -e "${RED}Error al inicializar submódulos.${NC}"; exit 1; }
    
    # Aplicar parches para W5500 network_lan
    patch ports/esp32/network_lan.c < ../../modules/patches/network_lan.patch || { echo -e "${RED}Error al aplicar el parche para W5500.${NC}"; exit 1; }

    # Clonar el repositorio de ulab si no existe
    echo -e "\n${YELLOW}Clonando repositorio de ulab...${NC}"
    if [ ! -d "$C_MODULES_DIR/ulab" ]; then
        git clone https://github.com/v923z/micropython-ulab.git $C_MODULES_DIR/ulab || { echo -e "${RED}Error al clonar ulab.${NC}"; exit 1; }
    fi
else
    echo -e "\n${YELLOW}Usando repositorio MicroPython existente...${NC}"
    cd micropython || { echo -e "${RED}No se pudo acceder al directorio micropython.${NC}"; exit 1; }
    git pull || { echo -e "${YELLOW}Advertencia: No se pudo actualizar desde el repositorio remoto.${NC}"; }
    git submodule update --init || { echo -e "${RED}Error al inicializar submódulos.${NC}"; exit 1; }
    
    # Actualizar o clonar ulab si es necesario
    if [ ! -d "$C_MODULES_DIR/ulab" ]; then
        echo -e "\n${YELLOW}Clonando repositorio de ulab...${NC}"
        git clone https://github.com/v923z/micropython-ulab.git $C_MODULES_DIR/ulab || { echo -e "${RED}Error al clonar ulab.${NC}"; exit 1; }
    else
        echo -e "\n${YELLOW}Actualizando repositorio de ulab...${NC}"
        (cd $C_MODULES_DIR/ulab && git pull) || { echo -e "${YELLOW}Advertencia: No se pudo actualizar ulab.${NC}"; }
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

# # crear archivo de dependencias para ESP32_GENERIC
# cat > $ESP32_DIR/../../idf_component.yml<< 'EOL'
# dependencies:
#   idf:
#     version: '>=4.1.0'
#   espressif/esp-dsp:
#     version: '*'
#     rules:
#       - if: "idf_version >=4.1"
# EOL

# Archivo de configuración personalizado para sdkconfig
cat > $ESP32_DIR/sdkconfig.16mb << 'EOL'
CONFIG_ESPTOOLPY_FLASHSIZE_16MB=y
CONFIG_PARTITION_TABLE_CUSTOM=y
CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions_16mb.csv"
CONFIG_MBEDTLS_SSL_MAX_CONTENT_LEN=16384
CONFIG_MBEDTLS_TLS_ENABLED=y
CONFIG_MBEDTLS_TLS_CLIENT=y
CONFIG_MBEDTLS_TLS_SERVER=y
CONFIG_SPIRAM_SPEED=80
CONFIG_ESPTOOLPY_FLASHFREQ_80M=y

#
# DSP Library
#
CONFIG_DSP_OPTIMIZATIONS_SUPPORTED=y
# CONFIG_DSP_ANSI is not set
CONFIG_DSP_OPTIMIZED=y
CONFIG_DSP_OPTIMIZATION=1
# CONFIG_DSP_MAX_FFT_SIZE_512 is not set
# CONFIG_DSP_MAX_FFT_SIZE_1024 is not set
# CONFIG_DSP_MAX_FFT_SIZE_2048 is not set
# CONFIG_DSP_MAX_FFT_SIZE_4096 is not set
# CONFIG_DSP_MAX_FFT_SIZE_8192 is not set
CONFIG_DSP_MAX_FFT_SIZE_16384=y
# CONFIG_DSP_MAX_FFT_SIZE_32768 is not set
CONFIG_DSP_MAX_FFT_SIZE=16384
# end of DSP Library
EOL

# Archivo de configuración personalizado para sdkconfig
cat > $ESP32_DIR/mpconfigvariant_16MB.cmake << EOL
set(SDKCONFIG_DEFAULTS
    \${SDKCONFIG_DEFAULTS}
    boards/sdkconfig.spiram
    boards/sdkconfig.240mhz
    boards/ESP32_GENERIC/sdkconfig.ota
    boards/ESP32_GENERIC/sdkconfig.16mb
)

# Habilitar ulab como módulo nativo
set(MICROPY_PY_ENC28J60 (1))
set(MICROPY_PY_PCNT (1))
set(MICROPY_PY_ULAB (1))
set(MICROPY_PY_ULAB_APPROX (1))
set(MICROPY_PY_ULAB_COMPARE (1))
set(MICROPY_PY_ULAB_FFT (1))
set(MICROPY_PY_ULAB_FILTER (1))
set(MICROPY_PY_ULAB_LINALG (1))
set(MICROPY_PY_ULAB_NUMERICAL (1))
set(MICROPY_PY_ULAB_POLY (1))

# Habilitar ESP-DSP
set(MICROPY_PY_ESP_DSP (1))

# Incluir ulab en el build (agregar directorios a incluir)
list(APPEND MICROPY_USER_C_MODULES \${CMAKE_CURRENT_LIST_DIR}/../../../../../../modules/ulab)

list(APPEND MICROPY_USER_C_MODULES \${CMAKE_CURRENT_LIST_DIR}/../../../../../../modules/pcnt)

list(APPEND MICROPY_USER_C_MODULES \${CMAKE_CURRENT_LIST_DIR}/../../../../../../modules/enc28j60)

list(APPEND MICROPY_USER_C_MODULES \${CMAKE_CURRENT_LIST_DIR}/../../../../../../modules/fft)

list(APPEND MICROPY_DEF_BOARD
    MICROPY_HW_BOARD_NAME="${BOARD_PREFIX} ${VERSION_ID}"
)
EOL

# Crear archivo de particiones para OTA
cat > partitions_16mb.csv << 'EOL'
# Nombre,   Tipo, SubTipo, Offset,   Tamaño, Flags
nvs,      data, nvs,     0x9000,   16K,
otadata,  data, ota,     0xd000,   8K,
phy_init, data, phy,     0xf000,   4K,
ota_0,    app,  ota_0,   0x10000,  5M,
ota_1,    app,  ota_1,   0x510000, 5M,
vfs,      data, fat,     0xa10000, 6080K,
EOL

# Compilar el firmware
echo -e "\n${YELLOW}Compilando firmware MicroPython para ESP32...${NC}"

# Crear archivo manifest para funcionalidades adicionales y asegurarnos de que se guarde en la ubicación correcta
MANIFEST_FILE="$(pwd)/manifest_16mb.py"
cat > "$MANIFEST_FILE" << EOL
# Include the default board manifest
include("\$(MPY_DIR)/ports/esp32/boards/manifest.py")

# Add required packages from micropython-lib

freeze("${CUSTOM_FREEZE_DIR}")

EOL

# Limpiar compilaciones anteriores
make clean

# Agregar el componente ESP-DSP para optimizar el rendimiento en el calculo de FFT
source "$ESPIDF/export.sh" || { echo -e "${RED}No se pudo configurar el entorno ESP-IDF.${NC}"; exit 1; }
idf.py add-dependency "espressif/esp-dsp"

# Crear y limpiar directorio custom-freezer
echo -e "\n${YELLOW}Preparando directorio custom-freezer...${NC}"
if [ -d "$CUSTOM_FREEZE_DIR" ]; then
    echo -e "${YELLOW}Limpiando directorio custom-freezer existente...${NC}"
    rm -rf "$CUSTOM_FREEZE_DIR"
fi
mkdir -p "$CUSTOM_FREEZE_DIR"

# Leer línea por línea el archivo de requerimientos y manejar posibles errores
echo -e "\n${YELLOW}Instalando módulos requeridos...${NC}"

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
                        cp "$MODULE_SOURCE" "$CUSTOM_FREEZE_DIR/" || {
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
                            TARGET_DIR="$CUSTOM_FREEZE_DIR/$SOURCE_BASENAME"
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
                            cp -r "$MODULE_SOURCE"/*.py "$CUSTOM_FREEZE_DIR/" 2>/dev/null || {
                                echo -e "${RED}No se encontraron archivos .py en $module_path${NC}"
                            }
                        fi
                    else
                        echo -e "${RED}No se encontró $module_path en el repositorio${NC}"
                    fi
                else
                    # No se especificó una ruta, buscar archivos Python en la raíz
                    echo -e "Copiando módulos de la raíz del repositorio ${GREEN}$user_repo${NC} al firmware..."
                    cp "$TEMP_DIR/$user_repo"/*.py "$CUSTOM_FREEZE_DIR/" 2>/dev/null || {
                        echo -e "${YELLOW}No se encontraron archivos .py en la raíz del repositorio.${NC}"
                        
                        # Buscar en carpetas típicas
                        COMMON_DIRS=("src" "lib" "micropython" "upy" "modules")
                        for dir in "${COMMON_DIRS[@]}"; do
                            if [ -d "$TEMP_DIR/$user_repo/$dir" ]; then
                                echo -e "Copiando módulos de ${GREEN}$dir/${NC} al firmware..."
                                cp "$TEMP_DIR/$user_repo/$dir"/*.py "$CUSTOM_FREEZE_DIR/" 2>/dev/null && found=true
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

                    find "$SOURCE_PATH" -name "*.py" -exec cp {} "$CUSTOM_FREEZE_DIR/" \;

                    # Volver al directorio de trabajo
                    cd "$WORK_DIR" || echo -e "${YELLOW}Advertencia: No se pudo volver al directorio de trabajo${NC}"
                    
                    echo -e "Archivos Python de ${GREEN}$freeze_path${NC} copiados al firmware"
                    
                elif [ -d "$SOURCE_PATH" ]; then
                    # Es un directorio, copiar todos los archivos Python manteniendo la estructura
                    echo -e "Copiando recursivamente directorio ${GREEN}$freeze_path${NC} al firmware..."
                    
                    # Crear directorio destino
                    SOURCE_BASENAME=$(basename "$freeze_path")
                    TARGET_DIR="$CUSTOM_FREEZE_DIR/$SOURCE_BASENAME"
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

# Descargar y procesar el bundler SSL
echo -e "\n${YELLOW}Procesando certificados SSL...${NC}"
BUNDLER_URL="https://curl.se/ca/cacert.pem"
BUNDLER_PATH="$BUILD_DIR/cacert.pem"
MINI_BUNDLER_PATH="$BUILD_DIR/mini_cacert.pem"
COMPRESSED_BUNDLER_PY="$CUSTOM_FREEZE_DIR/cacert_compressed.py"

# Descargar el archivo
curl -o "$BUNDLER_PATH" "$BUNDLER_URL" || { echo -e "${RED}Error al descargar el bundler SSL.${NC}"; exit 1; }

# Extraer un subconjunto de certificados importantes
echo -e "${YELLOW}Creando un subconjunto de certificados importantes...${NC}"

# Lista de autoridades de certificación comunes
COMMON_CAS=(
  "DigiCert"
  "Baltimore"
  "Amazon"
  "GlobalSign"
  "GeoTrust"
  "Verisign"
  "Google"
  "Let's Encrypt"
  "Sectigo"
  "Comodo"
  "Starfield"
  "Microsoft"
  "Go Daddy"
)

# Crear un archivo temporal
> "$MINI_BUNDLER_PATH"

# Extraer los certificados que queremos mantener
echo -e "${YELLOW}Extrayendo certificados seleccionados...${NC}"
in_cert=false
save_current=false
cert_buffer=""
cert_name=""
current_header=""

while IFS= read -r line; do
    # Verificar si es un encabezado de certificado (línea antes de =====)
    if [[ "$in_cert" == false && "$save_current" == false  ]]; then
        current_header="$line"
            
        # Comprobar si el encabezado contiene alguna de las CA comunes
        for ca in "${COMMON_CAS[@]}"; do
            if [[ "$current_header" == *"$ca"* ]]; then
                save_current=true
                cert_name="$current_header"
                break
            fi
        done
    fi

    # Inicio de un nuevo certificado
    if [[ "$line" == "-----BEGIN CERTIFICATE-----" ]]; then
        in_cert=true
        cert_buffer="$line"$'\n'
        continue
    fi
    
    # Fin de un certificado
    if [[ "$line" == "-----END CERTIFICATE-----" && "$in_cert" == true ]]; then
        cert_buffer+="$line"$'\n'
        if [[ "$save_current" == true ]]; then
            echo "$cert_buffer" >> "$MINI_BUNDLER_PATH"
            echo -e "Guardando certificado: ${GREEN}$cert_name${NC}"
        fi
        in_cert=false
        save_current=false
        continue
    fi
    
    # Dentro de un certificado
    if [[ "$in_cert" == true ]]; then
        cert_buffer+="$line"$'\n'
    fi
done < "$BUNDLER_PATH"

# Verificar si el archivo resultante contiene certificados
if [ ! -s "$MINI_BUNDLER_PATH" ]; then
    echo -e "${RED}Error: No se encontraron certificados que coincidan con las CAs especificadas${NC}"
    echo -e "${YELLOW}Utilizando los primeros 40 certificados como fallback...${NC}"
    
    # Extraer los primeros 10 certificados como solución de respaldo
    cert_count=0
    in_cert=false
    cert_buffer=""
    
    while IFS= read -r line; do
        if [[ "$line" == "-----BEGIN CERTIFICATE-----" ]]; then
            in_cert=true
            cert_buffer="$line"$'\n'
        elif [[ "$line" == "-----END CERTIFICATE-----" && "$in_cert" == true ]]; then
            cert_buffer+="$line"$'\n'
            echo "$cert_buffer" >> "$MINI_BUNDLER_PATH"
            cert_count=$((cert_count + 1))
            in_cert=false
            
            if [[ $cert_count -ge 40 ]]; then
                break
            fi
        elif [[ "$in_cert" == true ]]; then
            cert_buffer+="$line"$'\n'
        fi
    done < "$BUNDLER_PATH"
    
    echo -e "${GREEN}Se han guardado los primeros $cert_count certificados como fallback${NC}"
fi

# Comprimir el archivo reducido y convertirlo en bytearray
echo -e "${YELLOW}Generando archivo Python con el subconjunto de certificados comprimidos...${NC}"

# Calcular tamaño antes y después
ORIGINAL_SIZE=$(wc -c < "$BUNDLER_PATH")
MINI_SIZE=$(wc -c < "$MINI_BUNDLER_PATH")
REDUCTION=$(( 100 - (MINI_SIZE * 100 / ORIGINAL_SIZE) ))

echo -e "${GREEN}Tamaño original: ${ORIGINAL_SIZE} bytes${NC}"
echo -e "${GREEN}Tamaño reducido: ${MINI_SIZE} bytes${NC}"
echo -e "${GREEN}Reducción: ${REDUCTION}%${NC}"

# Generar Python con el contenido comprimido
echo "# Certificados SSL importantes" > "$COMPRESSED_BUNDLER_PY"
echo "# Reducidos al ${REDUCTION}% del tamaño original" >> "$COMPRESSED_BUNDLER_PY"
echo "bundler_ssl = bytearray(" >> "$COMPRESSED_BUNDLER_PY"

# Comprimir y convertir a hexadecimal con un enfoque más ligero
gzip -c "$MINI_BUNDLER_PATH" | hexdump -v -e '1/1 "0x%02x, "' >> "$COMPRESSED_BUNDLER_PY"

# Cerrar el array
echo ")" >> "$COMPRESSED_BUNDLER_PY"

echo -e "${GREEN}Archivo Python generado: ${COMPRESSED_BUNDLER_PY}${NC}"

# Ir al directorio esp32
cd "$BUILD_DIR/micropython/ports/esp32" || { echo -e "${RED}No se pudo acceder al directorio ports/esp32.${NC}"; exit 1; }

# Compilar con la ruta completa al archivo manifest y añadiendo ulab como módulo de usuario
echo -e "\n${YELLOW}Compilando firmware con BLE, SpiRAM, OTA y ulab...${NC}"
make BOARD=ESP32_GENERIC \
    BOARD_VARIANT=16MB \
    FROZEN_MANIFEST="$MANIFEST_FILE" \
    USER_C_MODULES="../../../../../modules" \
    all || { echo -e "${RED}Error al compilar el firmware.${NC}"; exit 1; }

# Verificar si la compilación fue exitosa
if [ ! -f "build-ESP32_GENERIC-16MB/micropython.bin" ]; then
    echo -e "${RED}Error: No se pudo generar el archivo firmware.bin${NC}"
    exit 1
fi

NAME_BIN_EXT="$(date +"%Y%m%d")_${V_MPY}_${VERSION_ID}.bin"

$WORK_DIR/tool-mkfatfs/mkfatfs -c "$FIRMWARE_DIR/data" -s 6225920 -t fatfs "$FIRMWARE_DIR/www_$NAME_BIN_EXT"

# Copiar firmware al directorio de salida
echo -e "\n${YELLOW}Copiando firmware a la carpeta de salida...${NC}"
cp build-ESP32_GENERIC-16MB/micropython.bin "$FIRMWARE_DIR/ota_$NAME_BIN_EXT"
cp build-ESP32_GENERIC-16MB/firmware.bin "$FIRMWARE_DIR/firmware_$NAME_BIN_EXT"

# Calcular el SHA-256 del archivo
sha=$(sha256sum "$FIRMWARE_DIR/ota_$NAME_BIN_EXT" | awk '{ print $1 }')

# Obtener el tamaño del archivo
length=$(stat -f "%z" "$FIRMWARE_DIR/ota_$NAME_BIN_EXT")

# Formar el JSON
json=$(cat <<EOF
{
  "firmware": "ota_$NAME_BIN_EXT",
  "bootloader": "firmware_$NAME_BIN_EXT",
  "data": "www_$NAME_BIN_EXT",
  "sha": "$sha",
  "length": $length,
  "data_files": ["logo.webp", "favicon.ico", "index.html", "script.js", "style.css", "config.init", "shield.ini"],
  "tft_files": [
EOF
)


# Buscar y procesar archivos .tft en el directorio display
DISPLAY_DIR="${WORK_DIR}/../display"
TFT_FILES_JSON=""
TFT_FILES_COUNT=0

echo -e "\n${YELLOW}Procesando archivos TFT...${NC}"

# Verificar si existe el directorio display
if [ -d "$DISPLAY_DIR" ]; then
    # Encontrar todos los archivos .tft
    TFT_FILES=$(find "$DISPLAY_DIR" -name "*.tft" -type f)
    
    # Inicializar contador
    for tft_file in $TFT_FILES; do
        # Obtener solo el nombre del archivo
        filename=$(basename "$tft_file")
        
        # Calcular SHA-256
        file_sha=$(sha256sum "$tft_file" | awk '{ print $1 }')
        
        # Obtener tamaño del archivo
        file_length=$(stat -f "%z" "$tft_file")
        
        echo -e "Archivo TFT: ${GREEN}$filename${NC} (Tamaño: $file_length bytes)"
        
        # Añadir al JSON
        if [ $TFT_FILES_COUNT -gt 0 ]; then
            TFT_FILES_JSON="${TFT_FILES_JSON},"
        fi
        
        TFT_FILES_JSON="${TFT_FILES_JSON}
    {
      \"name\": \"$filename\",
      \"sha\": \"$file_sha\",
      \"length\": $file_length
    }"
        # Copiar el archivo TFT a la carpeta firmware
        echo -e "Copiando ${GREEN}$filename${NC} a la carpeta firmware..."
        cp "$tft_file" "$FIRMWARE_DIR/"

        TFT_FILES_COUNT=$((TFT_FILES_COUNT + 1))
    done
    
    echo -e "${GREEN}Total de archivos TFT procesados: $TFT_FILES_COUNT${NC}"
else
    echo -e "${YELLOW}Advertencia: No se encontró el directorio 'display'${NC}"
fi

json=$(cat <<EOF
${json}${TFT_FILES_JSON}
  ]
}
EOF
)

# Guardar el JSON en un archivo
echo -e "\n${YELLOW}Guardando información de firmware en ota.json...${NC}"
echo "$json" > "$FIRMWARE_DIR/ota.json"

# Salida
echo -e "\n${GREEN}Compilación completada con éxito!${NC}"
echo -e "${GREEN}El firmware está disponible en:${NC} ${FIRMWARE_DIR}/ota_$NAME_BIN_EXT"
echo -e "\n${YELLOW}Para flashear el firmware:${NC}"
echo -e "${YELLOW}Conectar el ESP32 y ejecutar:${NC}"
echo -e "esptool --chip esp32 -b 460800 --before default_reset --after hard_reset write_flash --flash_mode dio --flash_size 16MB --flash_freq 40m 0x1000 $BUILD_DIR/micropython/ports/esp32/build-ESP32_GENERIC-16MB/bootloader/bootloader.bin 0x8000 $BUILD_DIR/micropython/ports/esp32/build-ESP32_GENERIC-16MB/partition_table/partition-table.bin 0xd000 $BUILD_DIR/micropython/ports/esp32/build-ESP32_GENERIC-16MB/ota_data_initial.bin 0x10000 $BUILD_DIR/micropython/ports/esp32/build-ESP32_GENERIC-16MB/micropython.bin"

# Desactivar el entorno virtual
deactivate

echo -e "\n${YELLOW}============================================${NC}"

