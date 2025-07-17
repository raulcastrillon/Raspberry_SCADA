#include "esp_heap_caps.h"
#include "stdbool.h"

float *fft_from_real_data(const float *real_data, int length);
bool fft_from_complex_data(float *complex_data, int length);
void fft_fill_window_hann(float *wind, int length);
float *fft_allocate(int length);
void fft_free(float *data);