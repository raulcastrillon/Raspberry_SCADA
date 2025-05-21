#!/bin/bash

# Configuración
FOLDER="../src/www"       # Carpeta de origen
IMAGE="web.vfat"          # Nombre del archivo de imagen
SIZE_MB=128              # Tamaño de la imagen en MB
PARTITION_ADDR="0xa10000" # Dirección en flash (debe coincidir con partitions.csv)

# Verifica dependencias
command -v mkfs.vfat >/dev/null || { echo "Falta mkfs.vfat"; exit 1; }
command -v mcopy >/dev/null || { echo "Falta mtools (mcopy)"; exit 1; }

# 1. Crear imagen vacía
echo "Creando imagen VFAT vacía..."
dd if=/dev/zero of="$IMAGE" bs=1k count=$SIZE_MB

# 2. Formatear como VFAT
echo "Formateando como VFAT..."
mkfs.vfat "$IMAGE"

# 3. Copiar archivos a la imagen
echo "Copiando archivos desde '$FOLDER' a la imagen..."
mmd -i "$IMAGE" ::/www
mcopy -i "$IMAGE" -s "$FOLDER"/* ::/www

# 4. Mostrar contenido (opcional)
echo "Contenido de la imagen:"
mdir -i "$IMAGE" ::/www

# 5. Flashear usando esptool.py
echo "Flasheando imagen VFAT al ESP32 en $PARTITION_ADDR..."
esptool.py --chip esp32 write_flash "$PARTITION_ADDR" "$IMAGE"

echo "¡Listo! Imagen flasheada."