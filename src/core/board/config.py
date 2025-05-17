__cache__ = None

CONFIG = "config.txt"


# Obtener la ruta raíz de los archivos estáticos
def get_root_path():
    return "/"


def write_config(config):
    global __cache__
    try:
        with open(f"{get_root_path()}{CONFIG}", "w") as f:
            for f_section, values in config.items():
                # Escribir el nombre de la sección
                f.write(f"[{f_section}]\n")
                for f_key, f_value in values.items():
                    # Escribir cada clave=valor
                    f.write(f"{f_key} = {f_value}\n")
                f.write("\n")  # Línea en blanco entre secciones

        __cache__ = config
    except Exception as e:
        print("Error guardando la configuración:", e)


# Leer archivo de configuración con secciones
def load_config(from_cache=True):
    global __cache__
    config = {}
    current_section = None

    if from_cache and __cache__:
        return __cache__

    try:
        with open(f"{get_root_path()}{CONFIG}", "r") as f:
            for line in f:
                line = line.strip()
                # Ignorar líneas vacías o comentarios
                if not line or line.startswith("#"):
                    continue

                # Detectar secciones
                if line.startswith("[") and line.endswith("]"):
                    current_section = line[1:-1].strip("'\"\t ")
                    config[current_section] = {}
                # Parsear clave=valor dentro de una sección
                elif "=" in line and current_section:
                    key, value = line.split("=", 1)
                    key = key.strip("'\"\t ")
                    value = value.strip("'\"\t ")

                    # Detectar si es un array (contiene comas)
                    if value.startswith("[") and value.endswith("]"):
                        # Remover brackets y dividir por comas
                        value = value[1:-1]  # quita los []
                        config[current_section][key] = [v.strip("'\"\t ") for v in value.split(",")]
                    elif value.lower() == "none":
                        config[current_section][key] = None
                    elif value.lower() == "true":
                        config[current_section][key] = True
                    elif value.lower() == "false":
                        config[current_section][key] = False
                    else:
                        config[current_section][key] = value
                else:
                    raise ValueError(f"Formato inválido en línea: {line}")
        __cache__ = config
        return config
    except Exception as e:
        print("Error leyendo el archivo de configuración:", e)
        from .default_config import default_config

        print("Defaults values")
        write_config(default_config)
        __cache__ = default_config
        return default_config


# Función para guardar o actualizar una configuración en un archivo .txt
def update_config(section, key=None, value=None):
    config = load_config()

    # Actualizar o añadir la clave-valor
    if isinstance(key, str) and section not in config:
        config[section] = {}

    if isinstance(section, dict):
        for f_section, values in section.items():
            config[f_section] = values
    elif isinstance(key, dict):
        config[section] = key
    elif isinstance(value, list):
        # Convertir la lista a una cadena con comas
        config[section][key] = "[" + ",".join([str(v) for v in value]) + "]"
    elif isinstance(value, bool):
        config[section][key] = str(value).lower()
    elif value is None:
        config[section][key] = "None"
    else:
        config[section][key] = str(value)

    write_config(config)


def print_config():
    try:
        with open(f"{get_root_path()}{CONFIG}", "r") as f:
            print(f.read())
    except Exception as e:
        print("Error reading config file:", e)
