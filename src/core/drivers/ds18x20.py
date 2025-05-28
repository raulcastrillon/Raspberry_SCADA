import asyncio
from core.libs import raw_to_value_scale, to_float
import onewire
import ds18x20
from machine import Pin


class DS18X20:
    def __init__(self, data_pin, correction_coefficients=None):
        super().__init__()
        self.num_pin = data_pin
        dat = Pin(data_pin)
        self.ds = ds18x20.DS18X20(onewire.OneWire(dat))
        self.roms = self.ds.scan()
        # Coeficientes de corrección de segundo grado (ax² + bx + c)
        # Valores por defecto según datasheet
        self.correction_coefficients = correction_coefficients or {
            "a": 0.0000412,  # coeficiente cuadrático
            "b": 0.9948,  # coeficiente lineal
            "c": 0.1152,  # término constante
        }

    def apply_correction(self, raw_value):
        """
        Aplica el binomio de corrección según la fórmula del datasheet.
        """
        if raw_value is None:
            return None

        a = self.correction_coefficients["a"]
        b = self.correction_coefficients["b"]
        c = self.correction_coefficients["c"]

        # Aplicar el binomio de corrección: ax² + bx + c
        corrected_value = a * raw_value * raw_value + b * raw_value + c

        # Redondear a 2 decimales para evitar falsa precisión
        return round(corrected_value, 2)

    def detect(self):
        if self.roms:
            self.ds.convert_temp()
            temp = self.ds.read_temp(self.roms[0])
            if temp > -55 and temp < 125:
                print(f"DS18X20 detectado, pin: {self.num_pin}")
                return True
        print("No se detectó el DS18X20")
        return False

    async def read_async(self, config=None):
        try:
            self.ds.convert_temp()
            # this delay is necessary for the conversion to take place
            await asyncio.sleep(0.75)

            min_input = to_float(config.get("min_input"), 0)
            max_input = to_float(config.get("max_input"), 1)
            min_scale = to_float(config.get("min_scale"), 0)
            max_scale = to_float(config.get("max_scale"), 1)

            if self.roms:
                raw_temp = self.ds.read_temp(self.roms[0])
                temp = self.apply_correction(raw_temp)
                return raw_to_value_scale(
                    temp,
                    min_input,
                    max_input,
                    min_scale,
                    max_scale,
                )
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
