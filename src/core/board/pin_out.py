###########################################################################################
#      	                                                                                  #
#                        ┌──────────────────────────────────────┐                         #
#                    3V3 │ 1         ESP32 WROVER IE         38 │ GND                     #
#                  EN/CH │ 2          16MB Flash             37 │ IO23                    #
#                  IO36* │ 3          8MB RAM                36 │ IO22                    #
#                  IO39* │ 4                                 35 │ -TXD0                   #
#                  IO34* │ 5                                 34 │ -RXD0                   #
#                  IO35* │ 6                                 33 │ IO21                    #
#                  IO32  │ 7                                 32 │ IO19                    #
#                  IO33  │ 8                                 31 │ IO18                    #
#                  IO25  │ 9                                 30 │ IO5                     #
#                  IO26  │10                                 29 │ IO17                    #
#                  IO27  │11                                 28 │ IO16                    #
#                  IO14  │12                                 27 │ IO4                     #
#                  IO12  │13                                 26 │ IO0 (Boot)              #
#                  GND   │14                                 25 │ IO2                     #
#                  IO13  │15                                 24 │ IO15                    #
#                  IO9†  │16                                 23 │ IO8†                    #
#                  IO10† │17                                 22 │ IO7†                    #
#                  IO11† │18                                 21 │ IO6†                    #
#                   5V   │19                                 20 │ GND                     #
#                        └──────────────────────────────────────┘                         #
#      	                                                                                  #
#      	                                                                                  #
#      	† Pines conectados al flash SPI interno – ⚠️ no usar sin cuidado.                 #
#      	* Pines de entrada analógica (ADC) – ⚠️ no usar sin cuidado.                      #
#      	- Pines como TXD0/RXD0 se usan por defecto para el UART por consola.              #
#      	                                                                                  #
###########################################################################################
import network
from machine import WDT, UART, SPI, Pin, I2C, Timer
from .config import load_config, update_config
from core.drivers.tca9539 import TCA9539


def is_build_as_mobile() -> bool:
    """Check if the current build is for mobile."""
    from os import uname

    if uname().machine.startswith("FRACTTAL_MOBILE"):
        return True
    return False


# Crear una interfaz de red Wi-Fi en modo STA (cliente)
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

# Obtener la dirección MAC
_raw_mac = wlan.config("mac")
mac = ":".join(["{:02x}".format(b) for b in _raw_mac])

config_txt = load_config()

# Load configuration from config file
ports_config = config_txt.get("ports", {})


##################    PIN (4)  ###########################
# pin (4) Input on Shield #(1, 3).                       #
# DS18X20 - cs on Shield  #(2).                          #
# scl_2 on Shield  #(3).                                 #
##########################################################

##################    PIN (25)  ##########################
# pin (25) Input on Shield #(1, 3).                      #
# DS18X20 - cs on Shield #(2, 3).                        #
# sda_2 on Shield  #(3).                                 #
##########################################################

##################    PIN (26)  ##########################
# pin (26) Input on  Shield #(1).                        #
# DS18X20 - cs on Shield #(2, 3).                        #
##########################################################

##################    PIN (34)  ##########################
# pin (34) Input on Shield (2).                          #
##########################################################

##################    UART (1)  ##########################
# Display nextion Shield #(1,2,3)                        #
##########################################################

##################    UART (2)  ##########################
# Modem Ec25 Shield #(1,2,3)                             #
# Modbus Shield #(3)                                     #
##########################################################

##################    SPI (2)  ###########################
# W550 Shield #(1,2,3)                                   #
# MAX31865 Shield #(2)                                   #
##########################################################

##################    I2C (1)  ###########################
# ADS1015 address 0x48 on  Shield #(1,2)                 #
# SHT30  address 0x44 on Shield #(1,2,3)                 #
# SC16IS752 address 0x48 on Shield #(3)                  #
##########################################################
i2c_1 = I2C(
    int(ports_config.get("i2c_number_1", 0)),
    scl=Pin(int(ports_config.get("scl_pin_1", 22))),
    sda=Pin(int(ports_config.get("sda_pin_1", 21))),
    freq=100000,
)

##################    I2C (2)  ###########################
# ADS1015 address 0x48 on Shield #(3)                    #
##########################################################

wdt = WDT(timeout=1800 * 1000)  # 30 minutos
wdt.feed()


############### Fracttal Sense Pins #################
#     Pin setup for Fracttal Sense board.           #
######################################################
class FracttalSensePins:
    # usados en el TaskWatchDog y en network.py
    MODEM_RESET_PIN = int(ports_config.get("factory_modem_reset_pin", 15))
    FACTORY_RESET_PIN = MODEM_RESET_PIN

    # usados solo en los shields
    SCL_2_IO_PIN_4 = int(ports_config.get("io_pin_4", 4))
    SDA_2_IO_PIN_25 = int(ports_config.get("sda_2_io_pin_25", 25))
    IO_PIN_26 = int(ports_config.get("io_pin_26", 26))
    IO_PIN_34 = int(ports_config.get("io_pin_34", 34))

    # usado en task_io.py y en shield_3
    MODBUS_DETECT_PIN = int(ports_config.get("modbus_detect_pin", 34))

    # usados en network.py
    W550_RESET_PIN = int(ports_config.get("reset_pin_0", 0))
    W550_CS_PIN = int(ports_config.get("cs_pin_5", 5))
    # descomentar para usar el pin de interrupcion
    # w550_int_pin = int(ports_config.get("int_pin_35", 35))
    W550_INT_PIN = None

    expander = None

    buzzer = Pin(int(ports_config.get("buzzer_pin", 13)), Pin.OUT)

    #########################
    #  Communication ports  #
    #########################

    UI_TIMER = Timer(1)

    DISPLAY_RESET_PIN = int(ports_config.get("display_reset_pin", 2))
    display_uart = UART(
        int(ports_config.get("uart_num_1", 1)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_1", 14)),
        rx=int(ports_config.get("rx_pin_1", 27)),
    )

    modbus_uart = UART(
        int(ports_config.get("uart_num_2", 2)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_2", 33)),
        rx=int(ports_config.get("rx_pin_2", 32)),
    )

    modem_uart = modbus_uart

    spi_2 = SPI(
        int(ports_config.get("spi_num_2", 2)),
        baudrate=5000000,
        phase=1,
        sck=Pin(int(ports_config.get("sck_pin_2", 18))),
        mosi=Pin(int(ports_config.get("mosi_pin_2", 23))),
        miso=Pin(int(ports_config.get("miso_pin_2", 19))),
    )

    i2c_2 = I2C(
        int(ports_config.get("i2c_number_2", 1)),
        scl=Pin(SCL_2_IO_PIN_4),
        sda=Pin(SDA_2_IO_PIN_25),
        freq=100000,
    )

    @staticmethod
    def setup():
        # detectar el TCA9539
        FracttalSensePins.expander = TCA9539(i2c_1)

        if FracttalSensePins.expander.detect():
            print("TCA9539 conectado")

        general = load_config().get("general", {})
        if "is_mobile" in general and general["is_mobile"]:
            update_config("general", "is_mobile", False)


############### Mobile #################
#        Pin setup for mobile.         #
########################################
class MobilePins:
    FACTORY_RESET_PIN = None
    MODBUS_DETECT_PIN = None

    # LED_B_PIN = int(ports_config.get("mobile_led_b_pin", 23))
    LED_G_PIN = int(ports_config.get("mobile_led_g_pin", 12))
    LED_R_PIN = int(ports_config.get("mobile_led_r_pin", 4))
    button_pin = Pin(int(ports_config.get("mobile_button_pin", 35)), Pin.IN)
    status_pin = Pin(
        int(ports_config.get("mobile_status_pin", 36)), Pin.IN, Pin.PULL_DOWN
    )

    # se debe activar la fuente auxiliar para mantener la alimentación
    # del mcu cuando entra en modo de bajo consumo
    EN_3V3_PIN = Pin(
        int(ports_config.get("mobile_en_3v3_pin", 25)), Pin.OUT, hold=False
    )
    EN_PWR_PIN = Pin(
        int(ports_config.get("mobile_en_voltage_pin", 15)), Pin.OUT, hold=False
    )

    MODEM_ENABLE_PIN = int(ports_config.get("mobile_modem_enable_pin", 13))
    MODEM_RESET_PIN = int(ports_config.get("mobile_modem_reset_pin", 26))
    CS_AUX_FLASH_PIN = int(ports_config.get("mobile_cs_pin", 5))

    buzzer = Pin(int(ports_config.get("buzzer_pin", 2)), Pin.OUT)

    UI_TIMER = Timer(1)

    modbus_uart = UART(
        int(ports_config.get("uart_num_2", 2)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_2", 33)),
        rx=int(ports_config.get("rx_pin_2", 32)),
    )

    modem_uart = UART(
        int(ports_config.get("uart_num_1", 1)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_1", 14)),
        rx=int(ports_config.get("rx_pin_1", 27)),
    )

    spi_2 = SPI(
        int(ports_config.get("spi_num_2", 2)),
        baudrate=5000000,
        phase=1,
        sck=Pin(int(ports_config.get("sck_pin_2", 18))),
        mosi=Pin(int(ports_config.get("mosi_pin_2", 23))),
        miso=Pin(int(ports_config.get("miso_pin_2", 19))),
    )

    @staticmethod
    def setup():
        general = load_config().get("general", {})
        if "is_mobile" not in general or not general["is_mobile"]:
            update_config("general", "is_mobile", True)

        MobilePins.enable_normal_mode()

    @staticmethod
    def enable_normal_mode():
        MobilePins.EN_PWR_PIN.on()
        MobilePins.EN_3V3_PIN.off()

    @staticmethod
    def enable_low_power_mode():
        from machine import deepsleep
        from esp32 import wake_on_ext1, WAKEUP_ANY_HIGH

        MobilePins.EN_3V3_PIN.on()
        MobilePins.EN_PWR_PIN.off()
        MobilePins.EN_3V3_PIN.init(hold=True)
        MobilePins.EN_PWR_PIN.init(hold=True)
        wake_on_ext1((MobilePins.button_pin, MobilePins.status_pin), WAKEUP_ANY_HIGH)
        deepsleep(60000)  # Sleep for 60 seconds


def _set_hardware_pins():
    if is_build_as_mobile():
        print("Using MobilePins for hardware pins")
        return MobilePins
    else:
        print("Using FracttalSensePins for hardware pins")
        return FracttalSensePins


####################################
#           HardwarePins           #
####################################
HardwarePins = _set_hardware_pins()


def supports_low_power_mode():
    """Check if the current hardware supports low power mode."""
    return HardwarePins is MobilePins
