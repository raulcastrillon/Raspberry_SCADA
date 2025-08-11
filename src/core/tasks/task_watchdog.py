import asyncio
import time
import ota.rollback
from machine import Pin, Timer, reset as main_reset

from .task_base import TaskBase
from core.board.config import delete_all_records
from core.libs.rtc import is_timed_out
from core.board import update_config, write_config
from core.board import (
    ui,
    PAGE_EVENT_CONFIG,
    PAGE_MAIN,
)
from core.board.ui import UIEvent, UIState

from core.board.pin_out import wdt, FracttalSensePins as HardwarePins
# from core.board.pin_out import wdt, MobilePins as HardwarePins


class TaskWatchDog(TaskBase):
    def __init__(self):
        super().__init__("TaskWatchDog", "Task WatchDog connection")
        self.start_time = time.ticks_ms()
        self._on_start_update_process = None  # Callback para actualizar el firmware
        self.pressed = (
            False
            if HardwarePins.FACTORY_RESET_PIN is None
            else Pin(HardwarePins.FACTORY_RESET_PIN, Pin.IN).value()
        )

    # Función para actualizar el firmware
    def event_ota_update(self, _=None):
        print("OTA Update started")
        if self._on_start_update_process:
            self._on_start_update_process()
        else:
            print("OTA Process can't be started")

    # Función para restaurar parámetros de fábrica
    def reset_to_factory(self, hard=False):
        HardwarePins.buzzer.on()

        if hard:
            from core.board.default_config import default_config

            print("Restaurando parámetros de fábrica...")
            write_config(default_config)
            delete_all_records()
            time.sleep(4)
            ui.hw_reset()
        else:
            update_config(
                "general", "mode", PAGE_EVENT_CONFIG
            )  # Actualiza el archivo de configuración

        time.sleep(1)
        HardwarePins.buzzer.off()
        main_reset()

    # Función para reiniciar la máquina
    def reset_machine(self):
        print("Reiniciando...")
        HardwarePins.buzzer.on()
        time.sleep(1)
        HardwarePins.buzzer.off()
        ui.hw_reset()
        update_config("general", "mode", PAGE_MAIN)
        main_reset()

    async def run(self, mode, on_start_update=None):
        # Configuración del botón
        ota.rollback.cancel()  # Cancela rollback

        HardwarePins.buzzer.on()
        time.sleep(0.2)
        HardwarePins.buzzer.off()

        if on_start_update is None:
            print("No se ha definido una función de actualización")
            self._on_start_update_process = lambda: None
        else:
            print("Se ha definido una función de actualización")
            self._on_start_update_process = on_start_update

        if mode == PAGE_EVENT_CONFIG:
            ui.on_load(lambda: ui.set_state(UIState.CONFIG))
        else:
            ui.on_event(UIEvent.START_CONFIG, self.reset_to_factory)

        ui.on_event(UIEvent.FACTORY_RESET, lambda: self.reset_to_factory(True))

        if self._on_start_update_process:
            ui.on_event(UIEvent.START_OTA, self._on_start_update_process)
        ui.on_event(UIEvent.REBOOT, self.reset_machine)

        # Crear un temporizador OTA
        self.timer_ota = Timer(0)
        self.timer_ota.init(
            period=86400 * 1000,  # 24 horas
            mode=Timer.PERIODIC,
            callback=self.event_ota_update,
        )

        # Esperar indefinidamente
        while True:
            if self.pressed and not is_timed_out(self.start_time, 10000):
                self.pressed = self.start_time
            elif self.pressed:
                self.reset_to_factory(True)

            wdt.feed()
            await asyncio.sleep(60)
