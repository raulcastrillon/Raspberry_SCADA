import struct

A=0x41
B=0xE3
C=0x4F
D=0xDF

byte_order = ">SWAP"
type_data = "float"
signed = False

buffer = [B, A,  D, C,  ]

registers = []
for i in range(0, len(buffer), 2):
    registers.append(int.from_bytes(buffer[i : i + 2]))

fmt = "<" if "SWAP" in byte_order else ">"
fmt += "H" * len(registers)
print(fmt, registers )
raw_bytes = struct.pack(fmt, *registers)

fmt = byte_order.replace("SWAP", "")

if type_data == "short":
    fmt += "h" if signed else "H"
if type_data == "int":
    fmt += "i" if signed else "I"
elif type_data == "long":
    fmt += "l" if signed else "L"
elif type_data == "longlong":
    fmt += "q" if signed else "Q"
elif type_data == "float":
    fmt += "f"
elif type_data == "double":
    fmt += "d"
elif type_data == "datetime":
    fmt += "H"

print(struct.unpack(fmt, raw_bytes)[0])
