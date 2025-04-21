from libs.app.config import load_config
from libs.models.base_model import BaseModel
from libs.app.sensor.ultrasound import Ultrasound

class Level(BaseModel):
    def __init__(self):
        super().__init__()
        self.ultrasound = None

    async def _setup_sensors_async(self, settings=None):
        io = load_config().get("io", {})
     
        self.ultrasound = Ultrasound(
            int(io.get("i2c_number", 0)),
            int(io.get("scl_pin", 22)),
            int(io.get("sda_pin", 21)),
            int(io.get("i2c_address", "0x48"), 16),
        )
        try:
            # Configurar el sensor
            if not await self.ultrasound.config_async(settings=settings):
                print("Error configurando Ultrasound")
                return False
        except OSError as e:
            print(f"Error inicializando Ultrasound: {e}")
            return False

        # Asignar canales a las mediciones del sensor ultrasound
        for i, m in enumerate(self.ultrasound.get_measurements()):
            m.channel = i + 1

        # Agregar el sensor Analog a la lista de sensores
        self._add_sensor([self.ultrasound])
        return True