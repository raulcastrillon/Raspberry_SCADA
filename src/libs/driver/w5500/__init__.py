try:
    import machine
    import network
    from libs.app.config import load_config
except ImportError:
    import unix.machine as machine
    import unix.network as network


def get_W5500():
    # W5500
    w5500_config = load_config().get("w5500", {})
    spi_num = int(w5500_config.get("spi_num", 2))
    sck_pin = int(w5500_config.get("sck_pin", 18))
    mosi_pin = int(w5500_config.get("mosi_pin", 23))
    miso_pin = int(w5500_config.get("miso_pin", 19))
    rst_pin = int(w5500_config.get("rst_pin", 0))
    cs_pin = int(w5500_config.get("cs_pin", 5))
    int_pin = int(w5500_config.get("int_pin", 35))

    spi = machine.SPI(
        spi_num,
        baudrate=5000000,
        polarity=0,
        phase=0,
        sck=machine.Pin(sck_pin),
        mosi=machine.Pin(mosi_pin),
        miso=machine.Pin(miso_pin),
    )

    return {
        "phy_type": network.PHY_W5500,
        "spi": spi,
        "phy_addr": 1,
        "cs": cs_pin,
        "reset": rst_pin,
        "int": int_pin,
    }
