
value = -160

min_input = 0
max_input = 1
min_scale = 0
max_scale = 1

print(f"raw_to_value: {value} -> {min_input}, {max_input}, {min_scale}, {max_scale}")

new_value = value * (max_scale - min_scale) / (max_input - min_input) + min_scale
print(f"new_value: {new_value}")