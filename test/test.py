import struct

registers= (20447,16867)

fmt = ">" + "H" * len(registers)
raw_bytes = struct.pack(fmt, *registers)


# Print each byte in hexadecimal format
for i in raw_bytes:
    print(f"{i:02x}")


print("-----------------")
# Intercambia los pares de 2 bytes (word swap)
swapped = bytearray()
for i in range(0, len(raw_bytes), 2):
    swapped.extend(raw_bytes[i + 1: i + 2])
    swapped.extend(raw_bytes[i : i + 1])

        
raw_bytes = bytes(swapped)

# Print each byte in hexadecimal format
for i in raw_bytes:
    print(f"{i:02x}")

print(struct.unpack("<f", raw_bytes)[0])
