import re


def validate_dict(data, schema):
    for key, rule in schema.items():
        if key not in data and rule.get("required", False):
            return False, f"Missing key '{key}'"
        if key not in data:
            continue
        value = data[key]
        expected_type = rule.get("type")
        if expected_type and not isinstance(value, expected_type):
            return False, f"'{key}' is not of the expected type"
        if isinstance(value, str):
            length = len(value)
        elif isinstance(value, list):
            length = len(value)
        else:
            length = value
        if "min" in rule:
            if rule["min"] == 0 and length == 0:
                return True, "Valid data"
            if length < rule["min"]:
                return False, f"'{key}' is less than the allowed minimum"
        if "max" in rule and length > rule["max"]:
            return False, f"'{key}' exceeds the allowed maximum"
        if "regex" in rule:
            pattern = rule["regex"]
            if not re.match(pattern, value):
                return False, f"'{key}' does not match the required pattern"
    return True, "Valid data"


def to_bool(value, default=None):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        value = value.lower()
        if value in ("true", "1", "yes"):
            return True
        elif value in ("false", "0", "no"):
            return False
    return default


def to_int(value, default=None):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def to_float(value, default=None):
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def raw_to_value_scale(value, min_input, max_input, min_scale, max_scale):
    try:
        if value is None:
            return None
        if min_input is None or max_input is None:
            print("Invalid min_input or max_input")
            return value
        if min_scale is None or max_scale is None:
            print("Invalid min_scale or max_scale")
            return value
        return ((value - min_input) / (max_input - min_input)) * (max_scale - min_scale) + min_scale
    except (ValueError, TypeError):
        print("Error converting raw value to scaled value")
        return None


def params_to_array(raw_params, defaults):
    # Obtener parámetros y limpiar vacíos
    parameters = [p for p in raw_params.split(",") if p.strip() != ""]

    # Rellenar con valores por defecto si faltan parámetros
    return parameters + defaults[len(parameters) :]
