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
from .config import load_config
from core.drivers.tca9539 import TCA9539


# Crear una interfaz de red Wi-Fi en modo STA (cliente)
wlan = network.WLAN(network.STA_IF)
wlan.active(True)

# Obtener la dirección MAC
_raw_mac = wlan.config("mac")
mac = ":".join(["{:02x}".format(b) for b in _raw_mac])

config_txt = load_config()

# Load configuration from config file
ports_config = config_txt.get("ports", {})

# factory_modem_reset_pin = int(ports_config.get("factory_modem_reset_pin", 15))

##################    PIN (4)  ###########################
# pin (4) Input on Shield #(1, 3).                       #
# DS18X20 - cs on Shield  #(2).                          #
# scl_2 on Shield  #(3).                                 #
##########################################################
# scl_2_io_pin_4 = int(ports_config.get("io_pin_4", 4))

##################    PIN (25)  ##########################
# pin (25) Input on Shield #(1, 3).                      #
# DS18X20 - cs on Shield #(2, 3).                        #
# sda_2 on Shield  #(3).                                 #
##########################################################
# sda_2_io_pin_25 = int(ports_config.get("sda_2_io_pin_25", 25))

##################    PIN (26)  ##########################
# pin (26) Input on  Shield #(1).                        #
# DS18X20 - cs on Shield #(2, 3).                        #
##########################################################
# io_pin_26 = int(ports_config.get("io_pin_26", 26))  # Now accessed via FracttalSensePins.IO_PIN_26

##################    PIN (34)  ##########################
# pin (34) Input on Shield (2).                          #
##########################################################
# io_pin_34 = int(ports_config.get("io_pin_34", 34))

##################    UART (1)  ##########################
# Display nextion Shield #(1,2,3)                        #
##########################################################
# display_uart = UART(
#     int(ports_config.get("uart_num_1", 1)),
#     baudrate=9600,
#     tx=int(ports_config.get("tx_pin_1", 14)),
#     rx=int(ports_config.get("rx_pin_1", 27)),
# )
# display_reset_pin = int(ports_config.get("display_reset_pin", 2))

##################    UART (2)  ##########################
# Modem Ec25 Shield #(1,2,3)                             #
# Modbus Shield #(3)                                     #
##########################################################
# modem_modbus_uart = UART(
#     int(ports_config.get("uart_num_2", 2)),
#     baudrate=9600,
#     tx=int(ports_config.get("tx_pin_2", 33)),
#     rx=int(ports_config.get("rx_pin_2", 32)),
# )
# modbus_detect_pin = int(ports_config.get("modbus_detect_pin", 34))

##################    SPI (2)  ###########################
# W550 Shield #(1,2,3)                                   #
# MAX31865 Shield #(2)                                   #
##########################################################
# spi_2 = SPI(
#     int(ports_config.get("spi_num_2", 2)),
#     baudrate=5000000,
#     phase=1,
#     sck=Pin(int(ports_config.get("sck_pin_2", 18))),
#     mosi=Pin(int(ports_config.get("mosi_pin_2", 23))),
#     miso=Pin(int(ports_config.get("miso_pin_2", 19))),
# )

# w550_reset_pin = int(ports_config.get("reset_pin_0", 0))
# w550_cs_pin = int(ports_config.get("cs_pin_5", 5))

# descomentar para usar el pin de interrupcion
# w550_int_pin = int(ports_config.get("int_pin_35", 35))
# w550_int_pin = None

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
# i2c_2 = I2C(
#     int(ports_config.get("i2c_number_2", 1)),
#     scl=Pin(scl_2_io_pin_4),
#     sda=Pin(sda_2_io_pin_25),
#     freq=100000,
# )

wdt = WDT(timeout=1800 * 1000)  # 30 minutos
wdt.feed()
# display_timer = Timer(1)

# detectar el TCA9539
expander = TCA9539(i2c_1)

if expander.detect():
    print("TCA9539 conectado")


############### Fracttal Sense Pins #################
#     Pin setup for Fracttal Sense board.           #
######################################################
class FracttalSensePins:
    FACTORY_MODEM_RESET_PIN = int(ports_config.get("factory_modem_reset_pin", 15))
    SCL_2_IO_PIN_4 = int(ports_config.get("io_pin_4", 4))
    SDA_2_IO_PIN_25 = int(ports_config.get("sda_2_io_pin_25", 25))
    IO_PIN_26 = int(ports_config.get("io_pin_26", 26))
    IO_PIN_34 = int(ports_config.get("io_pin_34", 34))
    DISPLAY_RESET_PIN = int(ports_config.get("display_reset_pin", 2))
    MODBUS_DETECT_PIN = int(ports_config.get("modbus_detect_pin", 34))
    W550_RESET_PIN = int(ports_config.get("reset_pin_0", 0))
    W550_CS_PIN = int(ports_config.get("cs_pin_5", 5))

    buzzer = Pin(int(ports_config.get("buzzer_pin", 13)), Pin.OUT)

    # descomentar para usar el pin de interrupcion
    # w550_int_pin = int(ports_config.get("int_pin_35", 35))
    W550_INT_PIN = None
    DISPLAY_TIMER = Timer(1)

    # Communication ports
    display_uart = UART(
        int(ports_config.get("uart_num_1", 1)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_1", 14)),
        rx=int(ports_config.get("rx_pin_1", 27)),
    )

    modem_modbus_uart = UART(
        int(ports_config.get("uart_num_2", 2)),
        baudrate=9600,
        tx=int(ports_config.get("tx_pin_2", 33)),
        rx=int(ports_config.get("rx_pin_2", 32)),
    )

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


############### Mobile UI #################
#        Pin setup for mobile UI.         #
###########################################
class MobileUIPins:
    # this pin is not used in the hardware
    # LED_B_PIN = int(ports_config.get("mobile_led_b_pin", 23))
    LED_G_PIN = int(ports_config.get("mobile_led_g_pin", 12))
    LED_R_PIN = int(ports_config.get("mobile_led_r_pin", 4))
    BUTTON_PIN = int(ports_config.get("mobile_button_pin", 35))
    BUZZER_PIN = int(ports_config.get("mobile_buzzer_pin", 0))
    RX_CELL_PIN = int(ports_config.get("mobile_rx_cell_pin", 27))
    TX_CELL_PIN = int(ports_config.get("mobile_rx_cell_pin", 14))
    ENABLE_CELL_PIN = int(ports_config.get("mobile_enable_cell_pin", 13))
    RST_CELL_PIN = int(ports_config.get("mobile_enable_cell_pin", 26))
    TX_MDB_PIN = int(ports_config.get("mobile_tx_mdb_pin", 33))
    RX_MDB_PIN = int(ports_config.get("mobile_tx_mdb_pin", 32))
    # SDA_PIN = int(ports_config.get("mobile_sda_pin", 21))
    # SCL_PIN = int(ports_config.get("mobile_scl_pin", 22))
    # SCLK_PIN = int(ports_config.get("mobile_sclk_pin", 18))
    # MOSI_PIN = int(ports_config.get("mobile_mosi_pin", 23))
    # MISO_PIN = int(ports_config.get("mobile_miso_pin", 19))
    # CS_PIN = int(ports_config.get("mobile_cs_pin", 5))
    # EN_PWR_PIN = int(ports_config.get("mobile_en_voltage_pin", 15))

    # # se debe activar la fuente auxiliar para mantener la alimentación
    # # del mcu cuando entra en modo de bajo consumo
    # EN_3V3_PIN = int(ports_config.get("mobile_en_3v3_pin", 25))
