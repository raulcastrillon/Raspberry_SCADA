#include "./fft.h"
#include <math.h>
#include "esp_dsp.h"
#include "fft.h"

float *fft_from_real_data(const float *real_data, int length)
{
    float *complex_data = fft_allocate(length * 2);
    if (complex_data == NULL)
        return NULL;

    float *wind = fft_allocate(length);
    if (wind == NULL)
    {
        fft_free(complex_data);
        return NULL;
    }

    fft_fill_window_hann(wind, length);

    // Convert real data to complex format
    for (int i = 0; i < length; i++)
    {
        complex_data[i * 2 + 0] = real_data[i] * wind[i]; // Real part
        complex_data[i * 2 + 1] = 0.0f;                   // Imaginary part
    }
    fft_free(wind);

    if (!fft_from_complex_data(complex_data, length))
    {
        fft_free(complex_data);
        return NULL;
    }

    return complex_data;
}

bool fft_from_complex_data(float *complex_data, int length)
{
    esp_err_t ret = dsps_fft2r_init_fc32(NULL, length);
    if (ret != ESP_OK)
        return false;
    dsps_fft2r_fc32(complex_data, length);
    dsps_bit_rev_fc32(complex_data, length);
    // Convert two complex vectors to one complex vector
    dsps_cplx2reC_fc32(complex_data, length);
    dsps_fft2r_deinit_fc32();
    return true;
}

void fft_fill_window_hann(float *wind, int length)
{
    // Generate Hann window
    dsps_wind_hann_f32(wind, length);
}

float *fft_allocate(int length)
{
    float *data = (float *)heap_caps_aligned_alloc(16, length * sizeof(float), MALLOC_CAP_DEFAULT);
    if (data == NULL)
        return NULL;
    return data;
}

void fft_free(float *data)
{
    if (data != NULL)
    {
        heap_caps_free(data);
        data = NULL;
    }
}
