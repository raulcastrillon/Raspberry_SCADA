import time
import machine
from libs.app.config import update_config
from libs.app.display import (
    display,
    PAGE_EVENT_CONFIG,
    PAGE_MAIN,
    BTN_FACTORY_HARD,
    BTN_OTA,
    BTN_RESET,
    PAGE_CONFIG,
)
import ota.rollback

buzzer = machine.Pin(13, machine.Pin.OUT)  # GPIO4 configurado como entrada con pull-up

# Variables globales
start_time = None  # Para registrar el tiempo inicial
pressed = False  # Estado del botón
_on_start_update_process_ = None  # Callback para actualizar el firmware


# Función para reiniciar la máquina
def reset_machine():
    global buzzer
    print("Reiniciando...")
    buzzer.on()
    time.sleep(1)
    buzzer.off()
    display.reset()
    update_config("general", "mode", PAGE_MAIN)
    machine.reset()


# Función para actualizar el firmware
def event_ota_update(_=None):
    print("OTA Update started")
    if _on_start_update_process_:
        _on_start_update_process_()
    else:
        print("OTA Process can't be started")


# Función para restaurar parámetros de fábrica
def reset_to_factory(hard=False):
    global buzzer
    print("Restaurando parámetros de fábrica...")
    buzzer.on()
    # Aquí puedes agregar la lógica para reiniciar los parámetros
    time.sleep(1)
    buzzer.off()
    print("Parámetros restaurados.")
    update_config(
        "general", "mode", PAGE_EVENT_CONFIG
    )  # Actualiza el archivo de configuración
    if hard:
        update_config("wifi", "ssid", "")
        update_config("wifi", "password", "")
        display.reset()
    machine.reset()


# Callback para manejar la interrupción
def button_hardware(pin):
    global start_time, pressed
    if pin.value():  # Botón presionado
        if not pressed:  # Solo registra el inicio una vez
            start_time = time.ticks_ms()
            pressed = True
    else:  # Botón soltado (nivel alto)
        if pressed:  # Si estaba presionado, calcula el tiempo
            elapsed_time = time.ticks_diff(time.ticks_ms(), start_time)
            pressed = False
            if elapsed_time >= 10000:  # 10 segundos en milisegundos
                reset_to_factory(True)


# Función para configurar los eventos Core
def machine_events(mode, on_start_update=None):
    # Configuración del botón
    ota.rollback.cancel()  # Cancela rollback

    if on_start_update is None:
        print("No se ha definido una función de actualización")
        _on_start_update_process_ = lambda: None
    else:
        print("Se ha definido una función de actualización")
        _on_start_update_process_ = on_start_update

    if mode == PAGE_EVENT_CONFIG:
        display.on_load(lambda: display.goto_page(PAGE_CONFIG))
    else:
        display.on_page(PAGE_EVENT_CONFIG, reset_to_factory)  # Botón de fábrica "soft"

    display.on_button(
        BTN_FACTORY_HARD,
        lambda: reset_to_factory(True),
    )  # Botón de fábrica "hard"
    # display.on_button(BTN_OTA, event_ota_update)  # Botón de actualización de firmware
    if _on_start_update_process_:
        display.on_button(
            BTN_OTA, _on_start_update_process_
        )  # Botón de actualización de firmware
    display.on_button(BTN_RESET, reset_machine)  # Botón de reinicio

    # Crear un temporizador OTA
    temporizador = machine.Timer(0)
    temporizador.init(
        period=86400 * 1000,
        mode=machine.Timer.PERIODIC,
        callback=event_ota_update,
    )

    # Crear un temporizador Display
    temporizador = machine.Timer(1)
    temporizador.init(
        period=500,
        mode=machine.Timer.PERIODIC,
        callback=lambda _: display.read_event(),
    )

    # # Configurar interrupción Reset
    # button = machine.Pin(15, machine.Pin.IN)
    # if button.value():
    #     button.irq(
    #         trigger=machine.Pin.IRQ_FALLING | machine.Pin.IRQ_RISING,
    #         handler=button_hardware,
    #     )
