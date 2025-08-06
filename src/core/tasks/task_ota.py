import asyncio
import ota.update
import ota.status

from .task_base import TaskBase
from core.board import load_config, update_config, ui
from core.board.gui import GUI


class OtaTask(TaskBase):
    def __init__(
        self,
        on_start_update_process=None,
        on_finish_update_process=None,
    ):
        super().__init__("OtaTask", "OTA Update Task")
        self.on_start_update_process = on_start_update_process
        self.on_finish_update_process = on_finish_update_process
        self.startEvent = asyncio.Event()
        config_txt = load_config()
        self.ota_config = config_txt.get("ota", {})
        self.display_num_vars = config_txt.get("general").get("display_num_vars", "6")

    def start_update_process(self):
        self.startEvent.set()

    async def __await_to_start(self):
        await self.startEvent.wait()
        self.startEvent.clear()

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

    def _ota_display(self):
        try:
            url = self.ota_config.get("url")
            sha_display = self.ota_config.get("sha_display")

            url_display = None
            length = None

            print("Checking for display firmware update...")
            with ota.update.open_url(f"{url}/ota.json") as file:
                from json import load

                data: dict = load(file)
                for tft in data["tft_files"]:
                    if (
                        self.display_num_vars in tft["name"]
                        and tft["sha"] != sha_display
                    ):
                        url_display = f"{url}/{self.display_num_vars}_variables.tft"
                        length = tft["length"]
                        sha_display = tft["sha"]
                        break

            if url_display is None:
                print("No hay actualizaciones para el display")
                return

            print("Updating display firmware...")
            with ota.update.open_url(url_display) as file:
                success = ui.send_firmware(file, length)

            if not success:
                print("Error sending display firmware")
                return

            update_config("ota", "sha_display", sha_display)
            print("Display firmware updated")
            ota.status.ota_reboot()
        except Exception as e:
            ui.hw_reset()
            print("Error updating display firmware:", e)

    async def run(self):
        while True:
            await self.__await_to_start()

            if self.on_start_update_process:
                await self.on_start_update_process()

            self.ota_update()
            if isinstance(ui, GUI):
                await asyncio.sleep(2)
                self._ota_display()

            if self.on_finish_update_process:
                await self.on_finish_update_process()

            print("OTA process finished")
