from .ads1015 import ADS1015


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
            defaults = [0, 10]
            raw_params = config.get("params", "")
            parameters = [p for p in raw_params.split(",") if p.strip() != ""]

            # Rellenar con valores por defecto si faltan parámetros
            parameters = parameters + defaults[len(parameters) :]

            # Asignar parámetros con conversión si es necesario
            height = int(parameters[0])  # altura
            area = int(parameters[1])  # area

            distance = await super().read_async(channel=0, config=config)

            level = self.calculate_level(distance, area=area, height=height)
            volume = level * area if area > 0 else 0
            percentage = self.calculate_percentage(level, height=height)
            variables = (volume, level, percentage)
            print("MB7072 read_async variables: ", variables)
            return variables[channel]
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
