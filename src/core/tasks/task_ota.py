import asyncio
import ota.update
import ota.status

from .task_base import TaskBase
from core.board.config import load_config, update_config
from core.board.display import display


class OtaTask(TaskBase):
    def __init__(
        self,
        on_start_update_process=None,
        on_finish_update_process=None,
        display_num_vars=None,
    ):
        super().__init__("OtaTask", "OTA Update Task")
        self.on_start_update_process = on_start_update_process
        self.on_finish_update_process = on_finish_update_process
        self.startEvent = asyncio.Event()
        self.ota_config = load_config().get("ota", {})
        self.display_num_vars = display_num_vars

    def start_update_process(self):
        self.startEvent.set()

    async def __await_to_start(self):
        await self.startEvent.wait()
        self.startEvent.clear()

    async def execute(self):
        while True:
            await self.__await_to_start()

            if self.on_start_update_process:
                await self.on_start_update_process()

            self.ota_update()
            await self.ota_display()

            if self.on_finish_update_process:
                await self.on_finish_update_process()

            print("OTA Update Task finished")

    def ota_update(self):
        """
        Perform OTA (Over-The-Air) firmware update.

        This function retrieves the OTA configuration, checks if the firmware is already
        up to date, and updates the firmware if a new version is available. It also
        updates the OTA configuration with the new firmware's SHA and triggers a reboot.

        Raises:
            Exception: If an error occurs while updating the firmware.
        """
        import gc

        gc.collect()
        print("Free memory for OTA:", gc.mem_free())
        try:
            url = self.ota_config.get("url")
            with ota.update.open_url(f"{url}/ota.json") as file:
                from json import load

                data: dict = load(file)
                if data["sha"] == self.ota_config.get("sha"):
                    print("Firmware is already up to date")
                    return

            print("Updating firmware...")
            # update.from_json(ota_config.get("url"), reboot=False, stream=True)
            ota.update.from_json(f"{url}/ota.json", reboot=False)
            print("Firmware updated")
            update_config("ota", "sha", data["sha"])
            ota.status.ota_reboot()
        except Exception as e:
            print("Error updating firmware:", e)

    async def ota_display(self):
        url = self.ota_config.get("url")
        sha_display = self.ota_config.get("sha_display")

        url_display = None
        length = None

        print("Checking for display firmware update...")
        with ota.update.open_url(f"{url}/ota.json") as file:
            from json import load

            data: dict = load(file)
            for tft in data["tft_files"]:
                if self.display_num_vars in tft["name"] and tft["sha"] != sha_display:
                    url_display = f"{url}/{self.display_num_vars}_variables.tft"
                    length = tft["length"]
                    break

        if url_display is None:
            print("No hay actualizaciones para el display")
            return

        print("Updating display firmware...")
        with ota.update.open_url(url_display) as file:
            await display.send_firmware(file, length)
        print("Display firmware updated")
        ota.status.ota_reboot()
