from time import time
from typing import Callable


class IoType:
    INVALID = 0
    DI_LOGIC_STATUS = 1
    AI_PHYSICAL = 2


class ThresholdStatus:
    OUT_OF_RANGE = 0
    IN_RANGE = 1


class Measurement:
    THRESHOLD_TIMEOUT = 2

    def __init__(
        self,
        get_value: Callable[[str], None],
        channel: int = "1",
        unit: str = "",
        type: IoType = IoType.AI_PHYSICAL,
        max_samples: int = 100,
        io_samples: int = 5,
        max_value: float | None = None,
        min_value: float | None = None,
        low_threshold: float | None = None,
        high_threshold: float | None = None,
        error_timeout=5,
    ):
        if max_samples < 1:
            raise ValueError("max_samples must be greater than 0")

        if io_samples < 1:
            raise ValueError("io_samples must be greater than 0")

        self._error_timeout = error_timeout
        self._last_error_time = 0
        self._threshold_callback = None
        self._threshold_error_timeout = time() + Measurement.THRESHOLD_TIMEOUT
        self._threshold_status = ThresholdStatus.IN_RANGE
        self.channel = channel
        self.default_type = type
        self.high_threshold = high_threshold
        self.io_n_samples = io_samples
        self.io_samples = []
        self.low_threshold = low_threshold
        self.max_samples = max_samples
        self.max_value = max_value
        self.min_value = min_value
        self.samples = []
        self.type = IoType.INVALID
        self.unit = unit
        self.value = None
        self.get_value = get_value

    def _is_in_valid_range(self, value):
        return (
            value is not None
            and (self.max_value is None or value <= self.max_value)
            and (self.min_value is None or value >= self.min_value)
        )

    def _handle_value_range(self, value):
        if self._is_in_valid_range(value):
            self.type = self.default_type
            self._last_error_time = time()
            return value
        if self._last_error_time + self._error_timeout < time():
            self.type = IoType.INVALID

        return None

    def _run_callback(self, status: ThresholdStatus):
        if self._threshold_status == status:
            return

        self._threshold_status = status
        if self._threshold_callback:
            self._threshold_callback(status)

    def _handle_threshold(self, value):
        if (self.low_threshold and value > self.low_threshold) or (self.high_threshold and value < self.high_threshold):
            self._threshold_error_timeout = time() + Measurement.THRESHOLD_TIMEOUT
            self._run_callback(ThresholdStatus.IN_RANGE)
            return

        if self._threshold_error_timeout < time():
            self._run_callback(ThresholdStatus.OUT_OF_RANGE)

    async def update(self):
        value = await self.get_value()
        if self._handle_value_range(value) is None:
            return

        self._handle_threshold(value)

        if len(self.io_samples) >= self.io_n_samples:
            self.io_samples.pop(0)
        self.io_samples.append(value)
        self.value = sum(self.io_samples) / len(self.io_samples)

    def update_average(self):
        if len(self.samples) >= self.max_samples:
            self.samples.pop(0)
        self.samples.append(self.value)

    def average(self):
        if len(self.samples) == 0:
            return 0
        return sum(self.samples) / len(self.samples)

    def on_threshold_event(self, callback):
        self._threshold_callback = callback
