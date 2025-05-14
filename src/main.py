import asyncio
import _thread
from core.tasks import IoTask, TaskMqtt, OtaTask, TaskWatchDog
from core.tasks.task_watchdog import PAGE_EVENT_CONFIG
from core.board.config import load_config
from core.board.display import display, PAGE_MAIN


mqtt_worker: TaskMqtt | None = None
ota_worker: OtaTask | None = None
io_worker: IoTask | None = None


def on_update_event():
    global ota_worker
    print("Update event")
    if ota_worker:
        ota_worker.start_update_process()


async def on_start_update_process():
    global mqtt_worker
    global io_worker
    print("OTA Update started")
    if mqtt_worker:
        await mqtt_worker.suspend()
    if io_worker:
        await io_worker.suspend()
    else:
        print("Io worker not found")


async def on_finish_update_process():
    global mqtt_worker
    global io_worker
    print("OTA Update finished")
    if mqtt_worker:
        await mqtt_worker.resume()
    if io_worker:
        await io_worker.resume()

    display.goto_page(PAGE_MAIN)


async def main():
    general = load_config().get("general", {})
    mode = general.get("mode")
    config_model = general.get("model")
    display_num_vars = general.get("display_num_vars")

    if config_model == "4_20ma":
        from shields import shield_1 as model
    elif config_model == "rh_temp":
        from shields import shield_2 as model
    elif config_model == "level":
        from shields import shield_2 as model
    elif config_model == "pulse_pro":
        from shields import shield_3 as model
    elif config_model in {"modbus_master", "modbus_slave"}:
        from shields import shield_3 as model
    else:
        from shields import shield_dummy as model

    task_list = []
    model.set_model(config_model)
    io_worker = IoTask(model)
    task_list.append(io_worker.run())

    watch_dog = TaskWatchDog(model)
    task_list.append(watch_dog.run(mode=mode, on_start_update=on_update_event))  # Configura el evento de actualización

    # Crea tareas asíncronas
    if mode == PAGE_EVENT_CONFIG:
        print("Starting in configuration mode")
        from core.tasks.task_config import start_access_point

        task_list.append(start_access_point())

    else:
        print("Starting in normal mode")
        from core.tasks.task_network import internet_connection

        global mqtt_worker, ota_worker

        mqtt_worker = TaskMqtt(model)
        ota_worker = OtaTask(
            on_start_update_process=on_start_update_process,
            on_finish_update_process=on_finish_update_process,
            display_num_vars=display_num_vars,
        )

        task_list.append(internet_connection())
        task_list.append(mqtt_worker.run())
        task_list.append(ota_worker.run())

    await asyncio.gather(*task_list)
