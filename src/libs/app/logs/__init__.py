import os
import time

LOG_FILES = ["log1.txt", "log2.txt", "log3.txt"]
MAX_LOG_SIZE = 1024  # Tamaño máximo del archivo en bytes
LOG_BUFFER = []
BUFFER_SIZE = 5  # Escribir después de 5 mensajes


def get_current_log_index():
    """
    Determina el índice del archivo de log actual basado en su tamaño.
    Devuelve el índice del primer archivo con espacio disponible o el último
    archivo lleno.
    """
    for index, log_file in enumerate(LOG_FILES):
        try:
            # Verificar el tamaño del archivo
            file_size = os.stat(log_file)[6]
            if file_size < MAX_LOG_SIZE:
                return index  # Archivo con espacio disponible
        except OSError:
            # Si el archivo no existe, considerarlo como vacío
            return index
    # Si todos los archivos están llenos, devuelve el índice del último
    return len(LOG_FILES) - 1


# Obtener el índice actual
current_log_index = get_current_log_index()


def file_exists(filename):
    try:
        os.stat(filename)
        return True
    except OSError:
        return False


def get_current_log_file():
    return LOG_FILES[current_log_index]


def get_timestamp():
    """
    Obtiene la fecha y hora actual formateada como string.
    """
    # Obtiene el tiempo local (tu dispositivo debe estar configurado)
    t = time.gmtime()
    # Formato YYYY-MM-DD HH:MM:SS UTC
    return f"{t[0]:04d}-{t[1]:02d}-{t[2]:02d} {t[3]:02d}:{t[4]:02d}:{t[5]:02d} UTC"


def rotate_logs():
    global current_log_index
    current_log_index = (current_log_index + 1) % len(LOG_FILES)
    open(get_current_log_file(), "w").close()  # Limpiar el próximo archivo


def flush_logs():
    global LOG_BUFFER
    log_file = f"logs/{get_current_log_file()}"
    if not file_exists(log_file):
        open(log_file, "w").close()
    try:
        if os.stat(log_file)[6] >= MAX_LOG_SIZE:
            rotate_logs()
        with open(log_file, "a") as f:
            for msg in LOG_BUFFER:
                f.write(msg + "\n")
        LOG_BUFFER = []  # Limpiar buffer
    except OSError as e:
        print("Error al escribir logs:", e)


def write_log_buffered(type, message):
    timestamped_message = f"[{get_timestamp()}][{type}] - {message}"
    LOG_BUFFER.append(timestamped_message)
    if len(LOG_BUFFER) >= BUFFER_SIZE:
        flush_logs()
