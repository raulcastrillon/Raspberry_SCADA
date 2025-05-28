from .ads1015 import ADS1015
from core.libs import params_to_array, raw_to_value_scale, to_float


class MB7072(ADS1015):
    def __init__(self, i2c, addr=72):
        super().__init__(i2c, addr)

    def calculate_percentage(self, level, height=0):
        if height == 0:
            return 0  # Avoid division by zero if the tank height is not configured
        percentage = (level / height) * 100
        return min(max(percentage, 0), 100)  # Ensure the percentage is between 0 and 100

    def calculate_level(self, distance, area=0, height=0):
        if height == 0 and area == 0:
            return distance  # If altura and area are 0, level equals distance
        return max(0, min(height, height - distance))

    async def read_async(self, channel=0, config={}):
        try:
            min_input = to_float(config.get("min_input"), 0)
            max_input = to_float(config.get("max_input"), 1)
            min_scale = to_float(config.get("min_scale"), 0)
            max_scale = to_float(config.get("max_scale"), 1)

            parameters = params_to_array(
                config.get("params", ""),
                [0, 0],
            )

            # Asignar parámetros con conversión si es necesario
            height_empty_tank = int(parameters[0])  # altura
            area_tank = int(parameters[1])  # area

            distance = await super().read_async(channel=0, config=config)
            distance = raw_to_value_scale(
                distance,
                min_input,
                max_input,
                min_scale,
                max_scale,
            )
            level = self.calculate_level(distance, area=area_tank, height=height_empty_tank)
            volume = level * area_tank if area_tank > 0 else 0
            percentage = self.calculate_percentage(level, height=height_empty_tank)
            variables = (level, volume, percentage)

            return variables[channel]
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
