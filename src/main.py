import asyncio
from core.tasks import IoTask, TaskMqtt, OtaTask
from core.tasks.task_factory import PAGE_EVENT_CONFIG, machine_events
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


async def create_tasks(mode, config_model, display_num_vars=4):
    global io_worker

    if config_model == "4_20ma":
        from shields import shield_1 as model
    elif config_model == "rh_temp":
        from shields import shield_2 as model
    elif config_model == "level":
        from shields import shield_2 as model
    elif config_model == "pulse_pro":
        from shields import shield_3 as model
    elif config_model == "modbus":
        from shields import shield_3 as model
    else:
        from shields import shield_dummy as model

    io_worker = IoTask(model)
    task_list = []
    task_list.append(asyncio.create_task(io_worker.execute()))
    # Crea tareas asíncronas
    if mode == PAGE_EVENT_CONFIG:
        from core.tasks.task_server import (
            start_web_server,
            start_dns_server,
            setup_access_point,
        )
        from core.board.network import IP

        setup_access_point()

        task_list.append(asyncio.create_task(start_dns_server()))
        task_list.append(asyncio.create_task(start_web_server(host=IP)))

    else:
        from core.tasks.task_network import internet_connection

        global mqtt_worker, ota_worker

        mqtt_worker = TaskMqtt(model)
        ota_worker = OtaTask(
            on_start_update_process=on_start_update_process,
            on_finish_update_process=on_finish_update_process,
            display_num_vars=display_num_vars,
        )

        task_list.append(asyncio.create_task(internet_connection()))
        task_list.append(asyncio.create_task(mqtt_worker.execute()))
        task_list.append(asyncio.create_task(ota_worker.execute()))

    try:
        await asyncio.gather(*task_list)
    except asyncio.CancelledError:
        pass


async def main():
    general = load_config().get("general", {})
    mode = general.get("mode")
    config_model = general.get("model")
    display_num_vars = general.get("display_num_vars")

    machine_events(mode, on_update_event)

    while True:
        await create_tasks(mode, config_model=config_model, display_num_vars=display_num_vars)
        print("Reiniciando tareas...")
        await asyncio.sleep(2)
