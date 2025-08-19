from core.board.pin_out import HardwarePins, MobilePins

default_config: dict | None = None

if HardwarePins is MobilePins:
    from .defaul_config_mobile import default_config_mobile
    default_config = default_config_mobile
else:
    from .default_config_sense import default_config_sense
    default_config = default_config_sense
