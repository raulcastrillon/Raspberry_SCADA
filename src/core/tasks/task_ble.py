import functools
from core.board import Main, Slot, load_config
from core.drivers import WS300Reader, find_vibration_sensor
from core.tasks.task_base import TaskBase


class TaskBle(TaskBase):
    def __init__(self, shield: Main, bluetooth_serials: list[str] = None):
        super().__init__("TaskBle", "Bluetooth Task")
        self.ws300 = None
        self.shield = shield
        self.bluetooth_connected = []
        self.bluetooth_serials = bluetooth_serials

    async def bluetooth_connect(self) -> dict:
        try:
            # Buscar y conectar al dispositivo
            device, serial = await find_vibration_sensor(serials=self.bluetooth_serials)
            if not device:
                return

            if serial in self.bluetooth_connected:
                print(f"✅ Dispositivo ya conectado: {serial}")
                return

            self.ws300 = WS300Reader(device)
            if not await self.ws300.connect():
                return

            self.bluetooth_connected.append(serial)

            for channel, label in enumerate(["Bty", "°C", "x", "y", "z"]):
                self.shield.add_measurement(
                    get_value=functools.partial(self.ws300.read_async, channel=channel),
                    label=label,
                    slot=Slot.BLUETOOTH,
                    channel=channel,
                    params=str(serial),
                )

        except Exception as e:
            print(f"❌ Error general: {e}")

    async def run(self):
        print("Starting BLE task")
        await self.bluetooth_connect()

        while True:
            try:
                if self.is_suspend_requested():
                    await self.acknowledge_suspend()
                if self.is_resume_requested():
                    self.acknowledge_resume()

                if not self.ws300 or not self.ws300.is_connected():
                    await self.bluetooth_connect()

                await self.ws300.process_notified()
            except Exception as e:
                print("Error in BLE task:", e)
