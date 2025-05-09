from .ads1015 import ADS1015


class MB7072(ADS1015):
    def __init__(self, i2c_number, scl_pin, sda_pin, addr):
        super().__init__(i2c_number, scl_pin, sda_pin, addr)

    def calculate_percentage(self, level):
        if self.config["altura"] == 0:
            return 0  # Avoid division by zero if the tank height is not configured
        percentage = (level / self.config["altura"]) * 100
        return min(max(percentage, 0), 100)  # Ensure the percentage is between 0 and 100

    def calculate_level(self, distance):
        if self.config["altura"] == 0 and self.config["area"] == 0:
            return distance  # If altura and area are 0, level equals distance
        return max(0, min(self.config["altura"], self.config["altura"] - distance))

    async def read_async(self, channel=0, variable_index=0, config=None):
        try:
            distance = super().read_async(channel=channel)
            level = self.calculate_level(distance)
            volume = level * self.config["area"] if self.config["area"] > 0 else 0
            percentage = self.calculate_percentage(level)
            variables = (volume, level, percentage)
            return variables[variable_index]
        except Exception as e:
            print(f"Error reading channels {self.__class__.__name__}: {e} ")
            return None
