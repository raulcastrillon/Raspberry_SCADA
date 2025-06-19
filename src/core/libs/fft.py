import math
from ulab import numpy as np


# Simulación de fallos en motores eléctricos
def simulate_all_motor_faults(samples=8192, fs=10000):
    t = np.linspace(0, samples / fs, num=samples)

    signal = np.zeros(len(t))

    # 1. Desequilibrio (50 Hz)
    signal += 1.0 * np.sin(2 * math.pi * 50 * t)

    # 2. Desalineación (100 Hz, 150 Hz)
    signal += 0.5 * np.sin(2 * math.pi * 100 * t)
    signal += 0.3 * np.sin(2 * math.pi * 150 * t)

    # 3. Holguras mecánicas (componentes múltiples e irregulares)
    signal += 0.2 * np.sin(2 * math.pi * 70 * t)
    signal += 0.2 * np.sin(2 * math.pi * 210 * t)
    signal += 0.1 * np.sin(2 * math.pi * 90 * t)

    # 4. Falla de rodamientos (alta frecuencia)
    signal += 0.1 * np.sin(2 * math.pi * 3000 * t)
    signal += 0.1 * np.sin(2 * math.pi * 3200 * t)
    signal += 0.1 * np.sin(2 * math.pi * 3500 * t)

    # 5. Fallas eléctricas (armónicos tipo 250 Hz, 500 Hz)
    signal += 0.15 * np.sin(2 * math.pi * 250 * t)
    signal += 0.1 * np.sin(2 * math.pi * 500 * t)

    return signal


def guardar_csv(nombre_archivo, datos_g):
    try:
        with open(nombre_archivo, "w") as f:
            f.write("Muestra,Aceleracion_G\n")  # Encabezado
            for i, g in enumerate(datos_g):
                f.write(f"{i},{g:.5f}\n")
        print("✅ Archivo guardado:", nombre_archivo)
    except Exception as e:
        print("❌ Error al guardar archivo:", e)


def pad_to_next_pow2(signal):
    try:
        length = len(signal)
        if (length & (length - 1)) == 0:
            return signal  # ya es potencia de 2
        next_pow2 = 1 << (int(math.log2(length)) + 1)
        padding = np.zeros(next_pow2 - length)
        return np.concatenate((np.array(signal), padding))
    except Exception as e:
        print(f"Error en pad_to_next_pow2: {e}")
        raise e


def rms_global(signal, fs=1000):
    # 1. Parámetros
    dt = 1 / fs

    # 2. Asegurarse de que la señal es un array de numpy
    aceleracion = np.array(signal)

    # 4. Integrar para obtener velocidad en m/s
    velocidad = np.zeros(len(aceleracion))
    for i in range(1, len(aceleracion)):
        velocidad[i] = velocidad[i - 1] + aceleracion[i] * dt

    # 5. Calcular RMS de la velocidad
    return np.sqrt(np.mean(velocidad**2))


# Función para aplicar ventana y calcular FFT
def compute_fft(origin_signal, fs=1000, window_type="hanning"):
    signal = pad_to_next_pow2(origin_signal)
    n = len(signal)

    # Aplicar ventana
    if window_type.lower() == "hanning":
        window = 0.5 * (1 - np.cos(2 * np.pi * np.arange(n) / n))
        window_correction = 2.0  # Factor de corrección para ventana Hanning
    elif window_type.lower() == "hamming":
        window = 0.54 - 0.46 * np.cos(2 * np.pi * np.arange(n) / n)
        window_correction = 1.85  # Factor de corrección aproximado para ventana Hamming
    elif window_type.lower() == "blackman":
        window = (
            0.42
            - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)
            + 0.08 * np.cos(4 * np.pi * np.arange(n) / n)
        )
        window_correction = 2.8  # Factor de corrección aproximado para ventana Blackman
    else:  # rectangular (sin ventana)
        window = np.ones(n)
        window_correction = 1.0

    # Aplicar ventana a la señal
    windowed_signal = signal * window

    # Calcular FFT
    fft_result = np.fft.fft(windowed_signal)

    # Solo usar la mitad del espectro (hasta la frecuencia de Nyquist)
    n_bins = n // 2
    magnitude = abs(fft_result[:n_bins])
    print(f"n_bins: {n_bins}")

    # Normalizar la magnitud y aplicar factor de corrección
    magnitude = window_correction * magnitude / (n / 2)

    # Calcular frecuencias
    freq_bins = np.linspace(0, fs / 2, n_bins)

    return freq_bins, magnitude


# === Función para visualizar el espectro (versión ASCII para terminal)
def plot_spectrum_ascii(freqs, mags, max_freq=500, num_lines=20, width=80):
    # Limitar a la frecuencia máxima de interés
    max_idx = np.argmin(abs(freqs - max_freq))
    plot_freqs = freqs[:max_idx]
    plot_mags = mags[:max_idx]

    # Encontrar el valor máximo para normalizar
    max_mag = np.max(plot_mags)
    normalized_mags = plot_mags / max_mag * num_lines

    # Crear una matriz para el gráfico
    graph = [[" " for _ in range(width)] for _ in range(num_lines)]

    # Escala de frecuencia (convertir índice a posición en el gráfico)
    freq_to_col = lambda f: int((f / max_freq) * (width - 1))

    # Dibujar los valores
    for i, (freq, mag) in enumerate(zip(plot_freqs, normalized_mags)):
        col = freq_to_col(freq)
        # Evitar índices fuera de rango
        if 0 <= col < width:
            # Dibujar una barra vertical
            height = int(mag)
            for j in range(height):
                row = num_lines - 1 - j
                if 0 <= row < num_lines:
                    graph[row][col] = "|"

    # Imprimir el gráfico
    print(f"FFT Spectrum (0-{max_freq} Hz)")
    print("-" * width)
    for line in graph:
        print("".join(line))
    print("-" * width)

    # Imprimir la escala de frecuencia - versión compatible con MicroPython
    scale_points = [0, max_freq // 4, max_freq // 2, 3 * max_freq // 4, max_freq]
    scale_line = [" "] * width

    for point in scale_points:
        pos = freq_to_col(point)
        # Asegurarse de que hay suficiente espacio
        if pos < width:
            # Convertir el número a string
            num_str = str(point)
            # Colocar cada dígito en la posición correcta
            for i, digit in enumerate(num_str):
                if pos + i < width:
                    scale_line[pos + i] = digit

    print("".join(scale_line))


# === Función para encontrar el pico más cercano a una frecuencia objetivo
def find_closest_peak(target_freq, freqs, mags, threshold=0.05):
    # Encontrar bins cercanos a la frecuencia objetivo
    freq_range = 5  # Buscar en ±5 Hz
    min_idx = np.argmin(abs(freqs - max(0, target_freq - freq_range)))
    max_idx = np.argmin(abs(freqs - min(freqs[-1], target_freq + freq_range)))

    # Buscar el pico más alto en ese rango
    peak_idx = min_idx + np.argmax(mags[min_idx : max_idx + 1])
    peak_mag = mags[peak_idx]
    peak_freq = freqs[peak_idx]

    return peak_freq, peak_mag


def find_top_peaks(freq_bins, magnitude, num_peaks=20, exclude_dc=True, window_size=3):
    """
    Encuentra los N picos más altos en el espectro FFT

    Args:
        freq_bins: Array de frecuencias
        magnitude: Array de magnitudes correspondientes
        num_peaks: Número de picos a encontrar (default 20)
        exclude_dc: Si excluir la componente DC (frecuencia 0) (default True)
        window_size: Tamaño de ventana para eliminar alrededores del pico encontrado

    Returns:
        Lista de tuplas (frecuencia, magnitud) ordenadas por magnitud descendente
    """
    # Copiar magnitudes para poder modificarlas durante la búsqueda
    mag_for_peaks = magnitude.copy()

    # Ignorar la componente DC si se solicita
    if exclude_dc:
        mag_for_peaks[0] = 0

    peaks = []

    for i in range(num_peaks):
        # Encontrar el índice del pico más alto restante
        idx = np.argmax(mag_for_peaks)
        freq = freq_bins[idx]
        mag = mag_for_peaks[idx]

        # Si la magnitud es cero, no hay más picos significativos
        if mag == 0:
            break

        peaks.append((freq, mag))

        # Eliminar el pico y sus alrededores para evitar seleccionar el mismo pico múltiples veces
        start_idx = max(0, idx - window_size)
        end_idx = min(len(mag_for_peaks), idx + window_size + 1)
        mag_for_peaks[start_idx:end_idx] = 0

    return peaks


def print_top_peaks(freq_bins, magnitude, num_peaks=20, title=None):
    """
    Imprime los N picos más altos de forma formateada

    Args:
        freq_bins: Array de frecuencias
        magnitude: Array de magnitudes correspondientes
        num_peaks: Número de picos a mostrar (default 20)
        title: Título personalizado para la tabla
    """
    peaks = find_top_peaks(freq_bins, magnitude, num_peaks)

    if title is None:
        title = f"{len(peaks)} picos más altos"

    print(f"\n{title}")
    print("-" * (len(title) + 4))
    print("Rank | Frecuencia (Hz) | Magnitud")
    print("-" * 35)

    for i, (freq, mag) in enumerate(peaks, 1):
        print(f"{i:4d} | {freq:11.2f} | {mag:8.3f}")


def simulate_and_plot():
    # FFT
    samples = 6400
    fs = 13232

    signal = simulate_all_motor_faults(samples, fs)

    # === Calcular FFT con ventana Hanning
    freq_bins, magnitude = compute_fft(signal, fs=fs, window_type="hanning")

    # === Mostrar visualización ASCII del espectro
    plot_spectrum_ascii(freq_bins, magnitude, max_freq=400, num_lines=15, width=60)

    # === Mostrar los 20 picos más altos (sin incluir DC)
    print_top_peaks(freq_bins, magnitude, num_peaks=20, title="20 picos más altos del espectro")
