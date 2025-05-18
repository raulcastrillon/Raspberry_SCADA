import time
from typing import Callable

from .config import load_config, update_config
from core.libs import to_float


class IoType:
    INVALID = 0
    DI_LOGIC_STATUS = 1
    AI_PHYSICAL = 2
    BUFFER = 3


class AlarmStatus:
    OUT_OF_RANGE = 0
    IN_RANGE = 1


class Slot:
    IO_ANALOG = 0
    IO_DIGITAL = 1
    TEMP = 2
    RH_TEMP = 3
    MODBUS = 4
    PT_100 = 5
    LEVEL = 6
    BLUETOOTH = 7


class Measurement:
    THRESHOLD_TIMEOUT = 120 * 1000

    def __init__(
        self,
        get_read_value: Callable[[str], None],
        slot: int = 0,
        channel: int = 0,
        label: str = "",
        type: IoType = IoType.AI_PHYSICAL,
        max_samples: int = 100,
        io_samples: int = 5,
        max_value: float | None = None,
        min_value: float | None = None,
        alarmt: float = 0,
        alarmh: float = None,
        alarml: float = None,
        min_input=0,
        max_input=1,
        min_scale=0,
        max_scale=1,
        params="",
        error_timeout_ms=5000,
        index=None,
    ):
        self._index = index
        self._get_read_value = get_read_value
        self._error_timeout_ms = error_timeout_ms
        self._last_error_time_ms = time.ticks_ms()
        self._last_alarmh_time_ms = None
        self._last_alarml_time_ms = None
        self._on_alarm = AlarmStatus.IN_RANGE
        self._last_callback_time_ms = None
        self._on_alarm_callback = None
        self._value_samples = []
        self._io_samples = io_samples
        self._max_samples = max_samples
        self._last_value = None
        self.type = IoType.INVALID
        self._config = {
            "slot": slot,
            "channel": channel,
            "label": label,
            "default_type": type,
            "max_value": max_value,
            "min_value": min_value,
            "alarmt": alarmt,
            "alarmh": alarmh,
            "alarml": alarml,
            "min_input": min_input,
            "max_input": max_input,
            "min_scale": min_scale,
            "max_scale": max_scale,
            "params": params,
        }
        self._config = self._get_config(slot, channel, default_config=self._config)
        if self._config.get("default_type") is None:
            self._config["default_type"] = type
            self.save_config(slot, channel, self._config)
        if self._config.get("position") is None:
            self._config["position"] = self._config.get("default_position")
            self.save_config(slot, channel, self._config)

    def _get_config(self, slot, channel, default_config={}):
        config_txt = load_config()
        record = config_txt.get(f"record_{slot}_{channel}")
        if record is None:
            self.save_config(slot, channel, default_config)
            record = default_config
        return record

    def save_config(self, slot, channel, config):
        update_config(f"record_{slot}_{channel}", config)

    def set_config(self, key, value):
        self._config[key] = value
        self.save_config(
            self._config.get("slot"),
            self._config.get("channel"),
            self._config,
        )

    def _is_on_range(self, value):
        if self.type != IoType.AI_PHYSICAL:
            return True

        max_value = to_float(self._config.get("max_value"))
        min_value = to_float(self._config.get("min_value"))

        return (
            value is not None
            and (max_value is None or value <= max_value)
            and (min_value is None or value >= min_value)
        )

    def _handle_value_range(self, value):
        if self._is_on_range(value):
            self.type = int(self._config.get("default_type"))
            self._last_error_time_ms = time.ticks_ms()
            return value

        if time.ticks_diff(time.ticks_ms(), self._last_error_time_ms) > self._error_timeout_ms:
            self.type = IoType.INVALID

        return None

    def is_on_alarm(self):
        if self._on_alarm == AlarmStatus.OUT_OF_RANGE:
            return True
        return False

    def _handle_alarm_callback(self):
        if self._on_alarm_callback is None:
            return

        if (
            self._last_callback_time_ms is None
            or time.ticks_diff(time.ticks_ms(), self._last_callback_time_ms) > Measurement.THRESHOLD_TIMEOUT
        ):
            self._last_callback_time_ms = time.ticks_ms()
            self._on_alarm_callback(event=self._on_alarm)

    def _handle_alarm(self, value):
        alarmh = to_float(self._config.get("alarmh"))
        alarml = to_float(self._config.get("alarml"))
        alarmt_sec = to_float(self._config.get("alarmt"))

        alarmt_sec_ms = alarmt_sec * 1000

        # Check if the value is within the alarm range
        if alarmh is not None and value > alarmh:
            if self._last_alarmh_time_ms is None:
                self._last_alarmh_time_ms = time.ticks_ms()
                self._last_alarml_time_ms = None

            if time.ticks_diff(time.ticks_ms(), self._last_alarmh_time_ms) > alarmt_sec_ms:
                self._last_alarmh_time_ms = time.ticks_ms()
                self._on_alarm = AlarmStatus.OUT_OF_RANGE
                self._handle_alarm_callback()
            return

        elif alarml is not None and value < alarml:
            if self._last_alarml_time_ms is None:
                self._last_alarmh_time_ms = None
                self._last_alarml_time_ms = time.ticks_ms()

            if time.ticks_diff(time.ticks_ms(), self._last_alarml_time_ms) > alarmt_sec_ms:
                self._last_alarml_time_ms = time.ticks_ms()
                self._on_alarm = AlarmStatus.OUT_OF_RANGE
                self._handle_alarm_callback()
            return

        # If the value is within the alarm range, reset the alarm
        self._last_alarmh_time_ms = None
        self._last_alarml_time_ms = None
        self._last_callback_time_ms = None
        self._on_alarm = AlarmStatus.IN_RANGE

    # Se promediaron las lecturas del sensor para obtener el valor medio
    def arithmetic_mean(self):
        if len(self._value_samples) == 0:
            return 0
        return sum(self._value_samples) / len(self._value_samples)

    #  La mediana es el valor medio de la lista de muestras
    def median(self):
        if len(self._value_samples) == 0:
            return 0
        sorted_samples = sorted(self._value_samples)
        mid = len(sorted_samples) // 2
        if len(sorted_samples) % 2 == 0:
            return (sorted_samples[mid - 1] + sorted_samples[mid]) / 2
        else:
            return sorted_samples[mid]

    # El modo devuelve el valor más frecuente en la lista de muestras
    def mode(self):
        if len(self._value_samples) == 0:
            return 0
        frequency = {}
        for sample in self._value_samples:
            frequency[sample] = frequency.get(sample, 0) + 1
        mode_value = max(frequency, key=frequency.get)
        return mode_value

    async def update(self):
        value = await self._get_read_value(config=self._config)

        if self.type != IoType.BUFFER:
            if self._handle_value_range(value) is None:
                return

            self._handle_alarm(value)

            if self.type != IoType.DI_LOGIC_STATUS:
                if len(self._value_samples) >= self._io_samples:
                    self._value_samples.pop(0)
                self._value_samples.append(value)
                self._last_value = self.arithmetic_mean()
            else:
                self._last_value = value
        else:
            self._last_value = value

    def on_alarm(self, callback):
        self._on_alarm_callback = callback

    def get_record(self, average=False):
        return [
            int(self._config.get("slot")),
            int(self._config.get("channel")),
            int(self.type),
            self.median() if average else self._last_value,
        ]

    def get_config(self, key):
        return self._config.get(key)

    def get_value(self):
        return self._last_value
