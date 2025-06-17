# WS300 Vibration Sensor Support

Este directorio contiene el soporte completo para el sensor de vibración WS300 basado en Bluetooth Low Energy (BLE).

## Archivos incluidos

- `ble.py` - Driver principal para el sensor WS300
- `ws300_example.py` - Ejemplos de uso del sensor
- `ws300_config.py` - Configuración y funciones utilitarias

## Características del sensor WS300

El sensor WS300 es un sensor de vibración triaxial que proporciona:

- **Datos de vibración**: Mediciones en ejes X, Y, Z
- **Temperatura**: Temperatura ambiente del sensor
- **Estado de batería**: Nivel de carga de la batería
- **Cola de lectura**: Estado de la cola de lecturas del sensor

## UUIDs del sensor

### Servicios:
- **Parámetros**: `90829500-5B49-42CB-9683-3A68B834786F`
- **Estado**: `90829700-5B49-42CB-9683-3A68B834786F`
- **Datos**: `90829600-5B49-42CB-9683-3A68B834786F`

### Características:
- **Configuración**: `90829501-5B49-42CB-9683-3A68B834786F`
- **Batería**: `90829702-5B49-42CB-9683-3A68B834786F`
- **Cola de lectura**: `90829703-5B49-42CB-9683-3A68B834786F`
- **Datos X**: `90829604-5B49-42CB-9683-3A68B834786F`
- **Datos Y**: `90829606-5B49-42CB-9683-3A68B834786F`
- **Datos Z**: `90829601-5B49-42CB-9683-3A68B834786F`
- **Temperatura**: `90829602-5B49-42CB-9683-3A68B834786F`

## Uso básico

### Ejemplo simple

```python
import asyncio
from ble import WS300

async def main():
    # Crear instancia del sensor
    ws300 = WS300()
    
    # Buscar y conectar al sensor
    addr_type, addr, name = await ws300.scan()
    if addr_type is not None:
        print(f"Sensor encontrado: {name}")
        ws300.connect()
        
        # Esperar conexión
        while not ws300.is_connected():
            await asyncio.sleep(0.1)
        
        print("Conectado al WS300!")
        
        # Leer datos
        def print_data(data):
            x = data.get('x')
            y = data.get('y')
            z = data.get('z')
            temp = data.get('temperature')
            battery = data.get('battery')
            
            print(f"Vibración - X: {x}, Y: {y}, Z: {z}")
            print(f"Temperatura: {temp}°C, Batería: {battery}%")
        
        # Leer todos los datos
        ws300.read(print_data, 'all')
        await asyncio.sleep(2)
        
        # Desconectar
        ws300.disconnect()
    else:
        print("No se encontró el sensor WS300")

# Ejecutar
asyncio.run(main())
```

### Monitoreo continuo

```python
import asyncio
from ble import WS300

async def continuous_monitoring():
    ws300 = WS300()
    
    # Conectar
    addr_type, addr, name = await ws300.scan()
    if addr_type is not None:
        ws300.connect()
        while not ws300.is_connected():
            await asyncio.sleep(0.1)
        
        # Configurar callback para notificaciones
        def on_vibration_data(data):
            x, y, z = data.get('x', 0), data.get('y', 0), data.get('z', 0)
            magnitude = (x**2 + y**2 + z**2)**0.5 if x and y and z else 0
            print(f"Magnitud de vibración: {magnitude:.2f}")
            
            # Alerta si la vibración es alta
            if magnitude > 5.0:
                print("⚠️  ALERTA: Vibración alta detectada!")
        
        ws300.on_notify(on_vibration_data)
        
        # Monitorear por 60 segundos
        for i in range(60):
            ws300.read(on_vibration_data, 'all')
            await asyncio.sleep(1)
        
        ws300.disconnect()

asyncio.run(continuous_monitoring())
```

## API del WS300

### Métodos principales

#### `scan(duration_ms=2000)`
Busca sensores WS300 disponibles.
- **Retorna**: `(addr_type, addr, name)` o `(None, None, None)` si no encuentra nada
- **Parámetros**: 
  - `duration_ms`: Duración del escaneo en milisegundos

#### `connect(addr_type=None, addr=None, callback=None)`
Conecta al sensor.
- **Retorna**: `True` si puede iniciar la conexión, `False` si no
- **Parámetros**:
  - `addr_type`, `addr`: Dirección del sensor (opcional si ya se escaneó)
  - `callback`: Función a llamar cuando se complete la conexión

#### `is_connected()`
Verifica si está conectado al sensor.
- **Retorna**: `True` si está conectado y las características están descubiertas

#### `disconnect()`
Desconecta del sensor.

#### `read(callback, characteristic='all')`
Lee datos del sensor.
- **Parámetros**:
  - `callback`: Función que recibe los datos leídos
  - `characteristic`: Qué leer - `'all'`, `'x'`, `'y'`, `'z'`, `'temperature'`, `'battery'`

#### `on_notify(callback)`
Configura callback para notificaciones automáticas del sensor.

### Métodos de conveniencia

#### `get_vibration_data()`
Retorna todos los datos de vibración cached.

#### `get_x_axis()`, `get_y_axis()`, `get_z_axis()`
Retornan valores individuales de cada eje.

#### `get_temperature()`
Retorna la temperatura.

#### `get_battery_level()`
Retorna el nivel de batería.

## Formato de datos

Los datos del sensor se retornan como un diccionario:

```python
{
    'x': 3.45,          # Vibración eje X
    'y': 2.12,          # Vibración eje Y  
    'z': 4.78,          # Vibración eje Z
    'temperature': 23.5, # Temperatura en °C
    'battery': 85,       # Nivel de batería (%)
    'reading_queue': 0   # Estado de cola de lecturas
}
```

## Configuración avanzada

Usando `ws300_config.py`:

```python
from ws300_config import WS300Config, calculate_vibration_magnitude, classify_vibration_level

# Crear configuración
config = WS300Config()
config.set_vibration_threshold('high')  # o un valor numérico
config.set_battery_warning_level(20)    # 20%

# Calcular magnitud de vibración
magnitude = calculate_vibration_magnitude(x, y, z)

# Clasificar nivel de vibración
level = classify_vibration_level(magnitude)  # 'minimal', 'low', 'medium', 'high', 'critical'
```

## Ejemplos avanzados

Ver `ws300_example.py` para ejemplos completos incluyendo:

- Monitoreo continuo con alertas
- Lectura de datos específicos
- Manejo de eventos y callbacks
- Configuración de umbrales
- Formateo de datos para visualización

## Solución de problemas

### No se encuentra el sensor
- Verificar que el sensor esté encendido
- Asegurar que el Bluetooth esté habilitado
- Aumentar el tiempo de escaneo: `await ws300.scan(10000)`

### Conexión fallida
- Verificar que el sensor no esté conectado a otro dispositivo
- Reiniciar el sensor
- Verificar la proximidad (mantener cerca durante la conexión)

### Datos incompletos
- Verificar que todas las características estén disponibles
- Algunos datos pueden tardar en estar disponibles después de la conexión
- Usar callbacks para recibir datos cuando estén listos

## Compatibilidad

Este código está diseñado para MicroPython con soporte BLE, específicamente:
- ESP32 con MicroPython
- Módulos BLE compatibles con el stack de MicroPython
- Requiere la biblioteca `ble_advertising` para decodificación de datos de advertising
