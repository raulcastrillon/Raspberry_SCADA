default_config_mobile = {
    "general": {
        "name": "Fracttal IOT",
        "version": "1.0.0",
        "timeout_scan": 30,
        "network_priority": ["wifi", "ppp"],
        "bluetooth": False,
        "dhcp": True,
        "mode": "main",
        "model": "mobile",
        "is_mobile": True,
        "user": "admin",
        "api_key": "",
        "reporting_period": 3600,
        "display_num_vars": 6,
        "time_zone": "Europe/London",
    },
    "ota": {
        "url": "https://fota.fracttal.io/fota/MPY-MOBILE",
        "sha": "",
        "sha_display": "",
    },
    "rest": {
        "feed_url": "https://box.fracttal.com/iot/sense/io_log",
        "queue_url": "https://box.fracttal.com/iot/sense/queue",
    },
    "wifi": {
        "ssid": "",
        "password": "",
    },
    "lte_ppp": {
        "user": "",
        "apn": "internet.movistar.com.co",
        "password": "",
    },
}
