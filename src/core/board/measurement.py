import time
from typing import Callable

from core.libs.utils import to_int

from .config import load_config, write_config
from core.libs import to_float
from core.libs.rtc import is_timed_out
from core.drivers import DiType


# I/O-type-index
class IoType:
    INVALID = 0
    DI_LOGIC_STATUS = 1
    DI_COUNTER_VALUE = 2
    DI_TIMER_VALUE = 3
    AI_PHYSICAL_VALUE = 19
    AI_PHYSICAL_VALUE_F = 23
    EXPANSION_BIT_DATA = 30
    EXPANSION_WORD_DATA = 32
    RFID_TAG_READ = 100
    FFT_DATA = 120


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
    BLUETOOTH = 6
    RFID = 7


class Measurement:
    THRESHOLD_TIMEOUT_SEC = 360  # 6 minutos

    def __init__(
        self,
        get_read_value: Callable[[str], None],
        slot: int = 0,
        channel: int = 0,
        label: str = "",
        max_samples: int = 100,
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
        error_timeout_ms=4000,
        index=None,
        save_config=True,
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
        self._max_samples = max_samples
        self._last_value = None
        self.type = IoType.INVALID
        self._config = {
            "slot": slot,
            "channel": channel,
            "label": label,
            "max_value": max_value,
            "min_value": min_value,
            "alarmt": alarmt,
            "alarmh": alarmh,
            "alarml": alarml,
            "min_input": min_input,
            "max_input": max_input,
            "min_scale": min_scale,
            "max_scale": max_scale,
            "show": True,
            "params": params,
        }
        if save_config:
            record_txt = load_config(f"record_{slot}_{channel}.txt")
            record = record_txt.get("record")
            if record is None:
                self.save_config(slot, channel, self._config)
            else:
                self._config.update(record)

    def save_config(self, slot, channel, config):
        write_config({"record": config}, f"record_{slot}_{channel}.txt")

    def set_config(self, key, value):
        self._config[key] = value
        self.save_config(
            self._config.get("slot"),
            self._config.get("channel"),
            self._config,
        )

    def get_valid_type(self):
        slot = to_int(self._config.get("slot"), 0)
        params = self._config.get("params", "").split(",")
        valid_type = IoType.AI_PHYSICAL_VALUE_F

        if slot in {Slot.IO_DIGITAL}:
            valid_type = IoType.DI_LOGIC_STATUS
            di_type = to_int(params[0], 0)
            if di_type == DiType.COUNTER or di_type == DiType.RPM:
                valid_type = IoType.DI_COUNTER_VALUE
            elif to_int(params[0], 0) == DiType.TIMER:
                valid_type = IoType.DI_TIMER_VALUE
        elif slot == Slot.MODBUS:
            valid_type = IoType.EXPANSION_WORD_DATA
        elif slot == Slot.BLUETOOTH:
            valid_type = self._index
        elif slot == Slot.RFID:
            valid_type = IoType.RFID_TAG_READ

        return valid_type

    def _is_valid_value(self, value):
        max_value = to_float(self._config.get("max_value"))
        min_value = to_float(self._config.get("min_value"))

        # Check if the value is within the range
        if (
            value is not None
            and (max_value is None or value <= max_value)
            and (min_value is None or value >= min_value)
        ):
            self.type = self.get_valid_type()
            self._last_error_time_ms = time.ticks_ms()
            return value

        if is_timed_out(self._last_error_time_ms, self._error_timeout_ms):
            self.type = IoType.INVALID

        return None

    def is_on_alarm(self):
        if self._on_alarm == AlarmStatus.OUT_OF_RANGE:
            return True
        return False

    async def _handle_alarm_callback(self):
        if self._on_alarm_callback is None:
            return

        if self._last_callback_time_ms is None or is_timed_out(
            self._last_callback_time_ms, Measurement.THRESHOLD_TIMEOUT_SEC * 1000
        ):
            self._last_callback_time_ms = time.ticks_ms()
            await self._on_alarm_callback(event=self._on_alarm)

    async def _handle_alarm(self, value):
        try:
            alarmh = to_float(self._config.get("alarmh"))
            alarml = to_float(self._config.get("alarml"))
            alarmt_sec = to_float(self._config.get("alarmt"), 0)

            alarmt_ms = alarmt_sec * 1000

            # Check if the value is within the alarm range
            if alarmh is not None and value > alarmh:
                if self._last_alarmh_time_ms is None:
                    self._last_alarmh_time_ms = time.ticks_ms()
                    self._last_alarml_time_ms = None

                if is_timed_out(self._last_alarmh_time_ms, alarmt_ms):
                    self._last_alarmh_time_ms = time.ticks_ms()
                    self._on_alarm = AlarmStatus.OUT_OF_RANGE
                    await self._handle_alarm_callback()
                return

            elif alarml is not None and value < alarml:
                if self._last_alarml_time_ms is None:
                    self._last_alarmh_time_ms = None
                    self._last_alarml_time_ms = time.ticks_ms()

                if is_timed_out(self._last_alarml_time_ms, alarmt_ms):
                    self._last_alarml_time_ms = time.ticks_ms()
                    self._on_alarm = AlarmStatus.OUT_OF_RANGE
                    await self._handle_alarm_callback()
                return
        except Exception as e:
            print("Error handling alarm:", e)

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

        if self.type not in {IoType.RFID_TAG_READ, IoType.FFT_DATA}:
            if self._is_valid_value(value) is None:
                return

            await self._handle_alarm(value)

            if self.type not in {
                IoType.DI_LOGIC_STATUS,
                IoType.DI_COUNTER_VALUE,
                IoType.DI_TIMER_VALUE,
            }:
                if len(self._value_samples) >= self._max_samples:
                    self._value_samples.pop(0)
                self._value_samples.append(value)
        self._last_value = value

    def on_alarm(self, callback):
        self._on_alarm_callback = callback

    def get_record(self, average=False):
        data_type = self.type
        value = self._last_value

        if average and self.type in {
            IoType.AI_PHYSICAL_VALUE,
            IoType.AI_PHYSICAL_VALUE_F,
            IoType.EXPANSION_WORD_DATA,
        }:
            data_type = self.get_valid_type()
            value = self.median()

        # TODO: temporal fix to work around a fracttal one issue
        if data_type == IoType.DI_TIMER_VALUE:
            data_type = IoType.AI_PHYSICAL_VALUE_F

        return [
            int(self._config.get("slot")),
            int(self._config.get("channel")),
            data_type,
            value,
        ]

    def get_config(self, key, default=None):
        return self._config.get(key, default)

    def get_value(self):
        return self._last_value
