import ntptime
import re
import requests
from machine import RTC

utc_offset = 0


def update_ntp_time():
    global utc_offset

    try:
        # Mapeo básico de zonas horarias a UTC offsets
        timezone_offsets = {
            "Africa/Abidjan": 0,
            "Africa/Accra": 0,
            "Africa/Addis_Ababa": 3,
            "Africa/Algiers": 1,
            "Africa/Asmara": 3,
            "Africa/Bamako": 0,
            "Africa/Bangui": 1,
            "Africa/Banjul": 0,
            "Africa/Bissau": 0,
            "Africa/Blantyre": 2,
            "Africa/Brazzaville": 1,
            "Africa/Bujumbura": 2,
            "Africa/Cairo": 2,
            "Africa/Casablanca": 0,
            "Africa/Ceuta": 1,
            "Africa/Conakry": 0,
            "Africa/Dakar": 0,
            "Africa/Dar_es_Salaam": 3,
            "Africa/Djibouti": 3,
            "Africa/Douala": 1,
            "Africa/El_Aaiun": 0,
            "Africa/Freetown": 0,
            "Africa/Gaborone": 2,
            "Africa/Harare": 2,
            "Africa/Johannesburg": 2,
            "Africa/Juba": 3,
            "Africa/Kampala": 3,
            "Africa/Khartoum": 2,
            "Africa/Kigali": 2,
            "Africa/Kinshasa": 1,
            "Africa/Lagos": 1,
            "Africa/Libreville": 1,
            "Africa/Lome": 0,
            "Africa/Luanda": 1,
            "Africa/Lubumbashi": 2,
            "Africa/Lusaka": 2,
            "Africa/Malabo": 1,
            "Africa/Maputo": 2,
            "Africa/Maseru": 2,
            "Africa/Mbabane": 2,
            "Africa/Mogadishu": 3,
            "Africa/Monrovia": 0,
            "Africa/Nairobi": 3,
            "Africa/Ndjamena": 1,
            "Africa/Niamey": 1,
            "Africa/Nouakchott": 0,
            "Africa/Ouagadougou": 0,
            "Africa/Porto-Novo": 1,
            "Africa/Sao_Tome": 0,
            "Africa/Tripoli": 2,
            "Africa/Tunis": 1,
            "Africa/Windhoek": 2,
            "America/Adak": -10,
            "America/Anchorage": -9,
            "America/Anguilla": -4,
            "America/Antigua": -4,
            "America/Araguaina": -3,
            "America/Argentina/Buenos_Aires": -3,
            "America/Argentina/Catamarca": -3,
            "America/Argentina/Cordoba": -3,
            "America/Argentina/Jujuy": -3,
            "America/Argentina/La_Rioja": -3,
            "America/Argentina/Mendoza": -3,
            "America/Argentina/Rio_Gallegos": -3,
            "America/Argentina/Salta": -3,
            "America/Argentina/San_Juan": -3,
            "America/Argentina/San_Luis": -3,
            "America/Argentina/Tucuman": -3,
            "America/Argentina/Ushuaia": -3,
            "America/Aruba": -4,
            "America/Asuncion": -4,
            "America/Atikokan": -5,
            "America/Bahia": -3,
            "America/Bahia_Banderas": -6,
            "America/Barbados": -4,
            "America/Belem": -3,
            "America/Belize": -6,
            "America/Blanc-Sablon": -4,
            "America/Boa_Vista": -4,
            "America/Bogota": -5,
            "America/Boise": -7,
            "America/Cambridge_Bay": -7,
            "America/Campo_Grande": -4,
            "America/Cancun": -5,
            "America/Caracas": -4,
            "America/Cayenne": -3,
            "America/Cayman": -5,
            "America/Chicago": -6,
            "America/Chihuahua": -7,
            "America/Costa_Rica": -6,
            "America/Creston": -7,
            "America/Cuiaba": -4,
            "America/Curacao": -4,
            "America/Danmarkshavn": 0,
            "America/Dawson": -8,
            "America/Dawson_Creek": -7,
            "America/Denver": -7,
            "America/Detroit": -5,
            "America/Dominica": -4,
            "America/Edmonton": -7,
            "America/Eirunepe": -5,
            "America/El_Salvador": -6,
            "America/Fort_Nelson": -7,
            "America/Fortaleza": -3,
            "America/Glace_Bay": -4,
            "America/Goose_Bay": -4,
            "America/Grand_Turk": -5,
            "America/Grenada": -4,
            "America/Guadeloupe": -4,
            "America/Guatemala": -6,
            "America/Guayaquil": -5,
            "America/Guyana": -4,
            "America/Halifax": -4,
            "America/Havana": -5,
            "America/Hermosillo": -7,
            "America/Indiana/Indianapolis": -5,
            "America/Indiana/Knox": -6,
            "America/Indiana/Marengo": -5,
            "America/Indiana/Petersburg": -5,
            "America/Indiana/Tell_City": -6,
            "America/Indiana/Vevay": -5,
            "America/Indiana/Vincennes": -5,
            "America/Indiana/Winamac": -5,
            "America/Inuvik": -7,
            "America/Iqaluit": -5,
            "America/Jamaica": -5,
            "America/Juneau": -9,
            "America/Kentucky/Louisville": -5,
            "America/Kentucky/Monticello": -5,
            "America/La_Paz": -4,
            "America/Lima": -5,
            "America/Los_Angeles": -8,
            "America/Manaus": -4,
            "America/Monterrey": -6,
            "America/New_York": -5,
            "America/Panama": -5,
            "America/Phoenix": -7,
            "America/Santiago": -4,
            "America/Sao_Paulo": -3,
            "America/Tijuana": -8,
            "America/Toronto": -5,
            "America/Vancouver": -8,
            "Europe/Amsterdam": 1,
            "Europe/Andorra": 1,
            "Europe/Astrakhan": 4,
            "Europe/Athens": 2,
            "Europe/Belgrade": 1,
            "Europe/Berlin": 1,
            "Europe/Bratislava": 1,
            "Europe/Brussels": 1,
            "Europe/Bucharest": 2,
            "Europe/Budapest": 1,
            "Europe/Busingen": 1,
            "Europe/Chisinau": 2,
            "Europe/Copenhagen": 1,
            "Europe/Dublin": 0,
            "Europe/Gibraltar": 1,
            "Europe/Guernsey": 0,
            "Europe/Helsinki": 2,
            "Europe/Isle_of_Man": 0,
            "Europe/Istanbul": 3,
            "Europe/Jersey": 0,
            "Europe/Kaliningrad": 2,
            "Europe/Kiev": 2,
            "Europe/Kirov": 3,
            "Europe/Lisbon": 0,
            "Europe/Ljubljana": 1,
            "Europe/London": 0,
            "Europe/Luxembourg": 1,
            "Europe/Madrid": 1,
            "Europe/Malta": 1,
            "Europe/Mariehamn": 2,
            "Europe/Minsk": 3,
            "Europe/Monaco": 1,
            "Europe/Moscow": 3,
            "Europe/Oslo": 1,
            "Europe/Paris": 1,
            "Europe/Podgorica": 1,
            "Europe/Prague": 1,
            "Europe/Riga": 2,
            "Europe/Rome": 1,
            "Europe/Samara": 4,
            "Europe/San_Marino": 1,
            "Europe/Sarajevo": 1,
            "Europe/Saratov": 4,
            "Europe/Simferopol": 3,
            "Europe/Skopje": 1,
            "Europe/Sofia": 2,
            "Europe/Stockholm": 1,
            "Europe/Tallinn": 2,
            "Europe/Tirane": 1,
            "Europe/Ulyanovsk": 4,
            "Europe/Uzhgorod": 2,
            "Europe/Vaduz": 1,
            "Europe/Vatican": 1,
            "Europe/Vienna": 1,
            "Europe/Vilnius": 2,
            "Europe/Volgograd": 4,
            "Europe/Warsaw": 1,
            "Europe/Zagreb": 1,
            "Europe/Zaporozhye": 2,
            "Europe/Zurich": 1,
        }
        # Obtener ubicación mediante una API (como IP-API o Google Geolocation)
        response = requests.get("http://ip-api.com/json")
        data = response.json()
        response.close()
        # Obtener zona horaria
        timezone = data.get("timezone", None)
        utc_offset = timezone_offsets.get(timezone, 0)
        print(f"Zona horaria: {timezone}, Desplazamiento UTC: {utc_offset} horas")
        ntptime.settime()
    except Exception as e:
        print("Error actualizando hora NTP:", e)


def get_local_time():
    global utc_offset
    # Obtener hora UTC
    rtc = RTC()
    utc_time = rtc.datetime()
    # Calcular hora local
    local_time = list(utc_time)
    local_time[4] = (local_time[4] + utc_offset) % 24  # Ajustar horas
    return local_time


def get_utc_time():
    rtc = RTC()
    return rtc.datetime()


def validate_dict(data, schema):
    for key, rule in schema.items():
        if key not in data:
            return False, f"Missing key '{key}'"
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


def to_float(value, default=None):
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def raw_to_value_scale(value, min_input, max_input, min_scale, max_scale):
    if value is None:
        return None

    return value * (max_scale - min_scale) / (max_input - min_input) + min_scale


def params_to_array(raw_params, defaults):
    # Obtener parámetros y limpiar vacíos
    parameters = [p for p in raw_params.split(",") if p.strip() != ""]

    # Rellenar con valores por defecto si faltan parámetros
    return parameters + defaults[len(parameters) :]
