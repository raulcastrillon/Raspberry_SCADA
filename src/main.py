import asyncio

from core.board.config import to_bool
from core.tasks import IoTask, TaskReporting, OtaTask, TaskWatchDog
from core.board import ui, UIState, ShieldType, PAGE_EVENT_CONFIG, load_config
from core.board.pin_out import supports_low_power_mode


reporting_worker: TaskReporting | None = None
ota_worker: OtaTask | None = None
io_worker: IoTask | None = None
monitor_power_mode_worker = None


def on_update_event():
    global ota_worker
    print("Update event")
    if ota_worker:
        ota_worker.start_update_process()


async def on_start_update_process():
    global reporting_worker
    global io_worker
    global monitor_power_mode_worker
    print("OTA Update started")
    if reporting_worker:
        await reporting_worker.suspend()
    if io_worker:
        await io_worker.suspend()
    if monitor_power_mode_worker:
        await monitor_power_mode_worker.suspend()


async def on_finish_update_process():
    global reporting_worker
    global io_worker
    global monitor_power_mode_worker
    print("OTA Update finished")
    if reporting_worker:
        await reporting_worker.resume()
    if io_worker:
        await io_worker.resume()
    if monitor_power_mode_worker:
        await monitor_power_mode_worker.resume()

    ui.set_state(UIState.MAIN)


async def main():
    global io_worker
    config_txt = load_config()
    general = config_txt.get("general", {})

    mode = general.get("mode")
    config_model = general.get("model")
    is_modbus_slave = bool(general.get("modbus_slave", False))

    if ShieldType.Shield1 in config_model:
        from shields import shield_1 as shield
    elif ShieldType.Shield2 in config_model:
        from shields import shield_2 as shield
    elif ShieldType.Shield3 in config_model:
        from shields import shield_3 as shield
    elif ShieldType.ShieldMobile in config_model:
        from shields import shield_mobile as shield
    else:
        config_model = ShieldType.ShieldDummy
        from shields import shield_dummy as shield

    is_bluetooth = to_bool(general["bluetooth"], False)
    bluetooth_serials = []
    if is_bluetooth:
        bluetooth_serials = [
            int(serial.strip()) for serial in general["bluetooth_serials"].split(",")
        ]

    task_list = []
    io_worker = IoTask(shield, bluetooth_serials=bluetooth_serials)
    task_list.append(io_worker.run(is_modbus_slave))

    watch_dog = TaskWatchDog()
    task_list.append(
        watch_dog.run(mode=mode, on_start_update=on_update_event)
    )  # Configura el evento de actualización

    # Crea tareas asíncronas
    if mode == PAGE_EVENT_CONFIG:
        print("Starting in configuration mode")
        from core.tasks.task_config import start_access_point

        task_list.append(start_access_point())

    else:
        print("Starting in normal mode")
        from core.tasks.task_network import internet_connection

        global reporting_worker, ota_worker

        reporting_worker = TaskReporting(shield)
        ota_worker = OtaTask(
            on_start_update_process=on_start_update_process,
            on_finish_update_process=on_finish_update_process,
        )

        task_list.append(internet_connection())
        task_list.append(reporting_worker.run(on_start_update=on_update_event))
        task_list.append(ota_worker.run())
        if supports_low_power_mode():
            from core.tasks import TaskPowerStateMonitor

            global monitor_power_mode_worker
            monitor_power_mode_worker = TaskPowerStateMonitor()
            task_list.append(monitor_power_mode_worker.run())

    await asyncio.gather(*task_list)
