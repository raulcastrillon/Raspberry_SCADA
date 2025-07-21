import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

def plot_vibration_data():
    """
    Lee y grafica los datos de vibración desde el archivo vib.csv
    """
    # Obtener la ruta del archivo CSV
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(script_dir, 'vib.csv')
    
    try:
        # Leer los datos del CSV
        df = pd.read_csv(csv_file)
        
        # Verificar que las columnas existan
        if 'Muestra' not in df.columns or 'Aceleracion_G' not in df.columns:
            raise ValueError("El archivo CSV debe contener las columnas 'Muestra' y 'Aceleracion_G'")
        
        # Crear la figura y el subplot
        plt.figure(figsize=(15, 8))
        
        # Graficar los datos
        plt.plot(df['Muestra'], df['Aceleracion_G'], 'b-', linewidth=0.8, alpha=0.7)
        
        # Configurar el gráfico
        plt.title('Datos de Vibración - Aceleración vs Tiempo', fontsize=16, fontweight='bold')
        plt.xlabel('Muestra', fontsize=12)
        plt.ylabel('Aceleración (G)', fontsize=12)
        plt.grid(True, alpha=0.3)
        
        # Agregar estadísticas básicas
        mean_acc = df['Aceleracion_G'].mean()
        max_acc = df['Aceleracion_G'].max()
        min_acc = df['Aceleracion_G'].min()
        std_acc = df['Aceleracion_G'].std()
        
        # Agregar líneas de referencia
        plt.axhline(y=mean_acc, color='r', linestyle='--', alpha=0.7, label=f'Media: {mean_acc:.3f}G')
        plt.axhline(y=mean_acc + std_acc, color='orange', linestyle=':', alpha=0.7, label=f'+1σ: {mean_acc + std_acc:.3f}G')
        plt.axhline(y=mean_acc - std_acc, color='orange', linestyle=':', alpha=0.7, label=f'-1σ: {mean_acc - std_acc:.3f}G')
        
        # Agregar leyenda
        plt.legend()
        
        # Ajustar el layout
        plt.tight_layout()
        
        # Mostrar estadísticas en la consola
        print("=" * 50)
        print("ESTADÍSTICAS DE LOS DATOS DE VIBRACIÓN")
        print("=" * 50)
        print(f"Número total de muestras: {len(df)}")
        print(f"Aceleración promedio: {mean_acc:.4f} G")
        print(f"Aceleración máxima: {max_acc:.4f} G")
        print(f"Aceleración mínima: {min_acc:.4f} G")
        print(f"Desviación estándar: {std_acc:.4f} G")
        print(f"Rango: {max_acc - min_acc:.4f} G")
        print("=" * 50)
        
        # Mostrar el gráfico
        plt.show()
        
        # Opcionalmente, guardar el gráfico
        save_plot = input("\n¿Desea guardar el gráfico como imagen? (s/n): ").lower().strip()
        if save_plot in ['s', 'si', 'sí', 'y', 'yes']:
            output_file = os.path.join(script_dir, 'vibration_plot.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"Gráfico guardado como: {output_file}")
        
    except FileNotFoundError:
        print(f"Error: No se pudo encontrar el archivo {csv_file}")
        print("Asegúrese de que el archivo vib.csv existe en la carpeta doc/")
    except pd.errors.EmptyDataError:
        print("Error: El archivo CSV está vacío")
    except pd.errors.ParserError:
        print("Error: No se pudo parsear el archivo CSV")
    except Exception as e:
        print(f"Error inesperado: {str(e)}")

def create_advanced_analysis():
    """
    Crea un análisis más avanzado de los datos de vibración
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(script_dir, 'vib.csv')
    
    try:
        df = pd.read_csv(csv_file)
        
        # Crear subplots múltiples
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('Análisis Avanzado de Datos de Vibración', fontsize=16, fontweight='bold')
        
        # 1. Gráfico de serie temporal
        axes[0, 0].plot(df['Muestra'], df['Aceleracion_G'], 'b-', linewidth=0.8)
        axes[0, 0].set_title('Serie Temporal')
        axes[0, 0].set_xlabel('Muestra')
        axes[0, 0].set_ylabel('Aceleración (G)')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Histograma
        axes[0, 1].hist(df['Aceleracion_G'], bins=50, alpha=0.7, color='green', edgecolor='black')
        axes[0, 1].set_title('Distribución de Aceleración')
        axes[0, 1].set_xlabel('Aceleración (G)')
        axes[0, 1].set_ylabel('Frecuencia')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Espectro de frecuencias (FFT)
        fft_data = np.fft.fft(df['Aceleracion_G'])
        freqs = np.fft.fftfreq(len(df), d=1/10000)  # Frecuencia de muestreo = 10 kHz
        magnitude = np.abs(fft_data)
        
        # Solo mostrar la mitad positiva del espectro
        positive_freqs = freqs[:len(freqs)//2]
        positive_magnitude = magnitude[:len(magnitude)//2]
        
        axes[1, 0].plot(positive_freqs, positive_magnitude)
        axes[1, 0].set_title('Espectro de Frecuencias (FFT)')
        axes[1, 0].set_xlabel('Frecuencia (Hz)')
        axes[1, 0].set_ylabel('Magnitud')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Análisis de ventana móvil (RMS)
        window_size = 100
        rms_values = []
        samples = []
        
        for i in range(window_size, len(df)):
            window_data = df['Aceleracion_G'].iloc[i-window_size:i]
            rms = np.sqrt(np.mean(window_data**2))
            rms_values.append(rms)
            samples.append(i)
        
        axes[1, 1].plot(samples, rms_values, 'r-', linewidth=1.5)
        axes[1, 1].set_title(f'RMS en Ventana Móvil (ventana={window_size})')
        axes[1, 1].set_xlabel('Muestra')
        axes[1, 1].set_ylabel('RMS (G)')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()
        
    except Exception as e:
        print(f"Error en el análisis avanzado: {str(e)}")

if __name__ == "__main__":
    print("Graficador de Datos de Vibración")
    print("================================")
    print("1. Gráfico básico")
    print("2. Análisis avanzado")
    
    choice = input("\nSeleccione una opción (1 o 2): ").strip()
    
    if choice == "1":
        plot_vibration_data()
    elif choice == "2":
        create_advanced_analysis()
    else:
        print("Opción no válida. Ejecutando gráfico básico...")
        plot_vibration_data()
