import os

from core.libs import validate_dict
from core.libs.utils import to_bool, to_int

__cache__ = {}

CONFIG = "config.txt"


# Obtener la ruta raíz de los archivos estáticos
def get_root_path():
    return "/"


# Función para cargar los registros de configuración sensores
def load_records():
    record_x = "record_"
    paths = [f for f in os.listdir() if f.startswith(record_x)]

    records = {}
    for path in paths:
        records[path] = load_config(path)

    return records


def save_records(records: dict):
    for path, record in records.items():
        write_config(record, path=path)


def delete_all_records():
    record_x = "record_"
    paths = [f for f in os.listdir() if f.startswith(record_x)]

    for path in paths:
        try:
            os.remove(path)
            if path in __cache__:
                __cache__.pop(path, None)
        except Exception as e:
            print(f"Error deleting {path}: {e}")


def delete_record(path: str):
    try:
        os.remove(path)
        if path in __cache__:
            __cache__.pop(path, None)
    except Exception as e:
        print(f"Error deleting {path}: {e}")


# Función para guardar o actualizar una configuración en un archivo .txt
def write_config(config: dict, path="config.txt", cache=True):
    global __cache__
    try:
        with open(f"{get_root_path()}{path}", "w") as f:
            for f_section, values in config.items():
                # Escribir el nombre de la sección
                f.write(f"[{f_section}]\n")
                for f_key, f_value in values.items():
                    # Escribir cada clave=valor
                    f.write(f"{f_key} = {f_value}\n")
                f.write("\n")  # Línea en blanco entre secciones
        if cache:
            __cache__[path] = config
    except Exception as e:
        print("Error guardando la configuración:", e)


# Leer archivo de configuración con secciones
def load_config(path="config.txt", from_cache=True):
    global __cache__
    config = {}
    current_section = None

    if from_cache and __cache__.get(path):
        return __cache__[path]

    try:
        with open(f"{get_root_path()}{path}", "r") as f:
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
                        config[current_section][key] = [
                            v.strip("'\"\t ") for v in value.split(",")
                        ]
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

        __cache__[path] = config
        return config
    except Exception as e:
        print("Error leyendo el archivo de configuración:", e)
        if path == "config.txt":
            from .default_config import default_config

            print("Defaults values")
            write_config(default_config)
            __cache__ = default_config
            return default_config
        return {}


# Función para guardar o actualizar una configuración en un archivo .txt
def update_config(section, key=None, value=None, path="config.txt", cache=True):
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

    write_config(config, path, cache)


def get_flat_config():
    config_txt = load_config()
    records_txt = load_records()

    records = []
    for name in records_txt:
        record = records_txt[name]["record"]
        record["position"] = record.get(
            "position", record.get("default_position", len(records))
        )
        records.append(record)

    records = sorted(
        records,
        key=lambda x: int(x["position"]),
    )

    data = {
        "ssid": config_txt["wifi"].get("ssid", ""),
        "password": config_txt["wifi"].get("password", ""),
        "apn": config_txt["lte_ppp"].get("apn", ""),
        "apn_user": config_txt["lte_ppp"].get("user", ""),
        "apn_password": config_txt["lte_ppp"].get("password", ""),
        "model": config_txt["general"].get("model", "rh_temp"),
        "modbus_slave": to_bool(config_txt["general"].get("modbus_slave"), False),
        "modbus_baudrate": to_int(config_txt["general"].get("modbus_baudrate"), 9600),
        "modbus_id": to_int(config_txt["general"].get("modbus_id"), 1),
        "modbus_energy": to_bool(config_txt["general"].get("modbus_energy"), False),
        "is_level": to_bool(config_txt["general"].get("is_level"), False),
        "level_height": to_int(config_txt["general"].get("level_height"), 0),
        "level_area": to_int(config_txt["general"].get("level_area"), 0),
        "bluetooth": to_bool(config_txt["general"].get("bluetooth"), False),
        "bluetooth_serials": config_txt["general"].get("bluetooth_serials", ""),
        "time_zone": config_txt["general"].get("time_zone", "Europe/London"),
        "reporting_period": to_int(config_txt["general"].get("reporting_period"), 3600),
        "device_name": config_txt["general"].get("device_name", ""),
        "api_key": config_txt["general"].get("api_key", ""),
        "dhcp": to_bool(config_txt["general"].get("dhcp"), True),
        "local_ip": config_txt["general"].get("local_ip", ""),
        "mask": config_txt["general"].get("mask", ""),
        "dns": config_txt["general"].get("dns", ""),
        "gateway": config_txt["general"].get("gateway", ""),
        "display_num_vars": to_int(config_txt["general"].get("display_num_vars"), 6),
        "records": records,
    }

    if config_txt["general"].get("is_mobile", False):
        data["is_mobile"] = True

    return data


def flat_config_update(data: dict):
    config_txt = load_config()

    schema = {
        "display_num_vars": {"type": int, "min": 1, "max": 20},
        "ssid": {"type": str, "min": 0, "max": 20},
        "password": {"type": str, "min": 0, "max": 50},
        "dhcp": {"type": bool},
        "apn": {"type": str, "min": 0, "max": 50, "regex": r"^[a-zA-Z0-9._-]+$"},
        "apn_user": {"type": str, "min": 0, "max": 50},
        "apn_password": {"type": str, "min": 0, "max": 50},
        "model": {"type": str, "min": 4, "max": 30},
        "time_zone": {"type": str, "min": 0, "max": 50},
        "reporting_period": {"type": int, "min": 1, "max": 172800},
        "device_name": {"type": str, "min": 0, "max": 50},
        "api_key": {"type": str, "min": 0, "max": 50},
        "bluetooth": {"type": bool},
        "modbus_slave": {"type": bool},
        "modbus_baudrate": {"type": int, "min": 0, "max": 115200},
        "records": {"type": list, "min": 0, "max": 120},
    }

    if data.get("is_level"):
        if data.get("is_level"):
            schema["level_height"] = {"type": int, "min": 0, "max": 115200}
            schema["level_area"] = {"type": int, "min": 0, "max": 115200}
        else:
            data["level_height"] = 0
            data["level_area"] = 0

    if data.get("bluetooth"):
        if data.get("bluetooth"):
            schema["bluetooth_serials"] = {"type": str, "min": 4, "max": 120}
        else:
            data["bluetooth_serials"] = ""

    if data.get("modbus_slave"):
        if data["modbus_slave"]:
            schema["modbus_id"] = {"type": str, "min": 1, "max": 120}
            data["modbus_energy"] = False
        else:
            schema["modbus_energy"] = {"type": bool}
            data["modbus_id"] = ""

    if data.get("dhcp") and not data.get("dhcp"):
        schema["local_ip"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["mask"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["gateway"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["dns"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}

    if data.get("reporting_period"):
        data["reporting_period"] = to_int(data.get("reporting_period"), 3600)

    # Validar datos
    is_valid, info = validate_dict(data, schema)

    if not is_valid:
        return is_valid, info

    # keys y valores seguros
    section_map = {
        "model": ("general", "model"),
        "ssid": ("wifi", "ssid"),
        "password": ("wifi", "password"),
        "apn": ("lte_ppp", "apn"),
        "apn_user": ("lte_ppp", "user"),
        "apn_password": ("lte_ppp", "password"),
        "dhcp": ("general", "dhcp"),
        "local_ip": ("general", "local_ip"),
        "mask": ("general", "mask"),
        "gateway": ("general", "gateway"),
        "dns": ("general", "dns"),
        "display_num_vars": ("general", "display_num_vars"),
        "time_zone": ("general", "time_zone"),
        "device_name": ("general", "device_name"),
        "api_key": ("general", "api_key"),
        "reporting_period": ("general", "reporting_period"),
        "modbus_slave": ("general", "modbus_slave"),
        "modbus_id": ("general", "modbus_id"),
        "modbus_baudrate": ("general", "modbus_baudrate"),
        "modbus_energy": ("general", "modbus_energy"),
        "bluetooth": ("general", "bluetooth"),
        "bluetooth_serials": ("general", "bluetooth_serials"),
        "is_level": ("general", "is_level"),
        "level_height": ("general", "level_height"),
        "level_area": ("general", "level_area"),
    }

    for key, value in data.items():
        if key in section_map:
            section, subkey = section_map[key]
            if section in config_txt:
                config_txt[section][subkey] = value

    if data.get("model") and config_txt["general"]["model"] != data.get("model"):
        config_txt["general"]["model"] = data["model"]
        delete_all_records()
    elif data.get("records"):
        new_records = {}
        for record in data["records"]:
            new_records[f"record_{record['slot']}_{record['channel']}.txt"] = {
                "record": record
            }
        save_records(new_records)

    if data.get("record_delete"):  # Si se solicita eliminar registros
        delete_record(f"record_{data.get('record_delete')}.txt")

    update_config(config_txt)
    return True, "Configuración actualizada correctamente"
