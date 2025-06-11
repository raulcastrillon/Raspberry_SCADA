import asyncio

from core.board.config import to_bool
from core.tasks import IoTask, TaskBle, TaskReporting, OtaTask, TaskWatchDog
from core.tasks.task_watchdog import PAGE_EVENT_CONFIG
from core.board import display, ShieldType, PAGE_MAIN, load_config


reporting_worker: TaskReporting | None = None
ota_worker: OtaTask | None = None
io_worker: IoTask | None = None
ble_worker: TaskBle | None = None


def on_update_event():
    global ota_worker
    print("Update event")
    if ota_worker:
        ota_worker.start_update_process()


async def on_start_update_process():
    global reporting_worker
    global io_worker
    print("OTA Update started")
    if reporting_worker:
        await reporting_worker.suspend()
    if io_worker:
        await io_worker.suspend()
    else:
        print("Io worker not found")


async def on_finish_update_process():
    global reporting_worker
    global io_worker
    print("OTA Update finished")
    if reporting_worker:
        await reporting_worker.resume()
    if io_worker:
        await io_worker.resume()

    display.goto_page(PAGE_MAIN)


async def main():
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
    else:
        config_model = ShieldType.ShieldDummy
        from shields import shield_dummy as shield

    task_list = []
    io_worker = IoTask(shield)
    task_list.append(io_worker.run(is_modbus_slave))

    watch_dog = TaskWatchDog()
    task_list.append(watch_dog.run(mode=mode, on_start_update=on_update_event))  # Configura el evento de actualización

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

        is_bluetooth = to_bool(general["bluetooth"], False)
        if is_bluetooth:
            print("Bluetooth enabled")
            bluetooth_serials = general["bluetooth_serials"].split(",")
            ble_worker = TaskBle(shield, bluetooth_serials)
            task_list.append(ble_worker.run())

    await asyncio.gather(*task_list)
