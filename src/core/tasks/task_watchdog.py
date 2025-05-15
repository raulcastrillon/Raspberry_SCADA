import asyncio
import time
from machine import Pin, Timer, reset as main_reset
import ota.rollback

from core.board import Board
from core.board.config import update_config
from core.tasks import TaskBase
from core.board.display import (
    display,
    PAGE_EVENT_CONFIG,
    PAGE_MAIN,
    BTN_FACTORY_HARD,
    BTN_OTA,
    BTN_RESET,
    PAGE_CONFIG,
)
from core.board.pin_out import factory_modem_reset_pin, buzzer_pin


class TaskWatchDog(TaskBase):
    def __init__(self, model):
        super().__init__("TaskWatchDog", "Task WatchDog connection")
        self.model = model
        self.start_time = time.ticks_ms()
        self.reset_factory = Pin(factory_modem_reset_pin, Pin.IN)
        self.pressed = self.reset_factory.value()
        self.buzzer = Pin(buzzer_pin, Pin.OUT)  # GPIO4 configurado como entrada con pull-up
        self._on_start_update_process = None  # Callback para actualizar el firmware

    # Función para actualizar el firmware
    def event_ota_update(self, _=None):
        print("OTA Update started")
        if self._on_start_update_process:
            self._on_start_update_process()
        else:
            print("OTA Process can't be started")

    # Función para restaurar parámetros de fábrica
    def reset_to_factory(self, hard=False):
        global buzzer
        print("Restaurando parámetros de fábrica...")
        self.buzzer.on()

        if hard:
            from core.board.config.default_config import default_config

            update_config(default_config)
            display.reset()
        else:
            update_config("general", "mode", PAGE_EVENT_CONFIG)  # Actualiza el archivo de configuración

        time.sleep(1)
        self.buzzer.off()
        main_reset()

    # Función para reiniciar la máquina
    def reset_machine(self):
        global buzzer
        print("Reiniciando...")
        self.buzzer.on()
        time.sleep(1)
        self.buzzer.off()
        display.reset()
        update_config("general", "mode", PAGE_MAIN)
        main_reset()

    async def run(self, mode, on_start_update=None):
        # Configuración del botón
        ota.rollback.cancel()  # Cancela rollback

        if on_start_update is None:
            print("No se ha definido una función de actualización")
            self._on_start_update_process = lambda: None
        else:
            print("Se ha definido una función de actualización")
            self._on_start_update_process = on_start_update

        if mode == PAGE_EVENT_CONFIG:
            display.on_load(lambda: display.goto_page(PAGE_CONFIG))
        else:
            display.on_page(PAGE_EVENT_CONFIG, self.reset_to_factory)  # Botón de fábrica "soft"

        display.on_button(
            BTN_FACTORY_HARD,
            lambda: self.reset_to_factory(True),
        )  # Botón de fábrica "hard"

        # display.on_button(BTN_OTA, event_ota_update)  # Botón de actualización de firmware
        if self._on_start_update_process:
            display.on_button(BTN_OTA, self._on_start_update_process)  # Botón de actualización de firmware
        display.on_button(BTN_RESET, self.reset_machine)  # Botón de reinicio

        # Crear un temporizador OTA
        temporizador = Timer(0)
        temporizador.init(
            period=86400 * 1000,
            mode=Timer.PERIODIC,
            callback=self.event_ota_update,
        )

        # Crear un temporizador Display
        temporizador = Timer(1)
        temporizador.init(
            period=500,
            mode=Timer.PERIODIC,
            callback=lambda _: display.read_event(),
        )

        # Esperar indefinidamente
        while True:
            if self.pressed and time.ticks_diff(time.ticks_ms(), self.start_time) < 10000:
                self.pressed = self.start_time.value()
            elif self.pressed:
                self.reset_to_factory(True)

            await asyncio.sleep(10000)
