def calculate_percentage(level, height=0):
    if height == 0:
        return 0  # Avoid division by zero if the tank height is not configured
    percentage = (level / height) * 100
    return min(max(percentage, 0), 100)  # Ensure the percentage is between 0 and 100


def calculate_level(distance, area=0, height=0):
    if height == 0 and area == 0:
        return distance  # If altura and area are 0, level equals distance
    return max(0, min(height, height - distance))


defaults = [0, 10]
raw_params = ""
parameters = [p for p in raw_params.split(",") if p.strip() != ""]

# Rellenar con valores por defecto si faltan parámetros
parameters = parameters + defaults[len(parameters) :]

# Asignar parámetros con conversión si es necesario
height = int(parameters[0])  # altura
area = int(parameters[1])  # area

distance = 0.45

level = calculate_level(distance, area=area, height=height)
volume = level * area if area > 0 else 0
percentage = calculate_percentage(level, height=height)
variables = (volume, level, percentage)
print("MB7072 read_async variables: ", variables)
