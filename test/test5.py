
def calculate_percentage(level, height=0):
    if height == 0:
        return 0  # Avoid division by zero if the tank height is not configured
    percentage = (level / height) * 100
    return min(max(percentage, 0), 100)  # Ensure the percentage is between 0 and 100

def calculate_level( distance, height=0):
    if height == 0:
        return distance  # If altura and area are 0, level equals distance
    return max(0, min(height, height - distance))

distance = 0 # Example distance from the sensor to the water surface
area_tank = 10 # Example area of the tank base
height_empty_tank= 3 # Example height of the empty tank

level = calculate_level(distance, height=height_empty_tank)
volume = level * area_tank if area_tank > 0 else 0
percentage = calculate_percentage(level, height=height_empty_tank)
variables = (level, volume, percentage)
print(f"distance:{distance} Level: {level} m, Volume: {volume} m³, Percentage: {percentage}%")
