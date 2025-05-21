def on_message( message):
    if message.get("PE") == 129:
        config_txt = {"alejo": {"general": {}}, "iot": {}}
        if "general" in message:
            new_general = message["general"]
            config_txt["general"].update(new_general)
            reporting_period_ms = int(config_txt["general"].get("reporting_period") or 3600) * 1000
            print("Configuration updated", config_txt)
        else:
            print("No general configuration found in message")
    else:
        print("Message does not contain PE 129")


on_message(
    {
        "PE": "129",
        "id_hub": 3222,
        "general": {
            "time_zone": "utc",
            "mask": "676767898",
            "dhcp": "true",
            "bluetooth": "true",
            "done": False,
            "local_ip": "192.168.1.0",
            "device_name": "Checho test 3",
        },
        "id_company": 110,
        "id_job_queue": "66789764-2984-4229-b4c6-bf9336d8b70f",
        "type": "eventIot",
    }
)
