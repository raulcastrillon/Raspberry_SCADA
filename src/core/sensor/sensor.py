from core.board.measurement import Measurement


class Sensor:
    def __init__(self):
        self.measurements = []

    async def read_async(self) -> None:
        raise NotImplementedError

    async def config_async(self, settings=None):
        raise NotImplementedError

    def _build_measurement(self, value: float, unit: str) -> dict:
        return {"value": value, "unit": unit}

    def _add_measurement(self, measurement: Measurement) -> None:
        self.measurements.append(measurement)

    def get_measurements(self) -> list:
        return self.measurements
