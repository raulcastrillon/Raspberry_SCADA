records = {
    "record_0_3.txt": {"record": {"default_position": 3}},
    "record_0_0.txt": {"record": {"position": 1}},
    "record_0_1.txt": {"record": {"position": 0}},
    "record_0_2.txt": {"record": {"perro": 2}},
}

new_records = []
for index, key in enumerate(records):
    record = records[key]["record"]
    position = record.get("position", record.get("default_position", index))
    new_records.append({"position": int(position)})

new_records = sorted(
    new_records,
    key=lambda x: x["position"],
)

print(new_records)
