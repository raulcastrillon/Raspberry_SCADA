import csv
import os

def generate_c_header():
    # Read the CSV file
    csv_file_path = 'vib.csv'
    header_file_path = 'vib_data.h'
    
    acceleration_data = []
    
    # Read CSV file and extract acceleration data
    with open(csv_file_path, 'r') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            acceleration_data.append(float(row['Aceleracion_G']))
    
    # Generate C header file
    with open(header_file_path, 'w') as headerfile:
        headerfile.write('#ifndef VIB_DATA_H\n')
        headerfile.write('#define VIB_DATA_H\n\n')
        headerfile.write('#include <stddef.h>\n\n')
        headerfile.write(f'// Vibration acceleration data ({len(acceleration_data)} samples)\n')
        headerfile.write(f'#define VIB_DATA_SIZE {len(acceleration_data)}\n\n')
        headerfile.write('const float vib_acceleration_data[VIB_DATA_SIZE] = {\n')
        
        # Write data in rows of 8 values for better readability
        for i, value in enumerate(acceleration_data):
            if i % 8 == 0:
                headerfile.write('    ')
            
            headerfile.write(f'{value:8.5f}f')
            
            if i < len(acceleration_data) - 1:
                headerfile.write(',')
                if (i + 1) % 8 == 0:
                    headerfile.write('\n')
                else:
                    headerfile.write(' ')
            else:
                headerfile.write('\n')
        
        headerfile.write('};\n\n')
        headerfile.write('#endif // VIB_DATA_H\n')
    
    print(f"Header file '{header_file_path}' generated successfully!")
    print(f"Contains {len(acceleration_data)} acceleration data points")

if __name__ == "__main__":
    generate_c_header()
