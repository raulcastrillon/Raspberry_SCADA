#include <stdlib.h>
#include "py/runtime.h"
#include "py/obj.h"
#include "py/objmodule.h"
#include "py/mphal.h"
#include "./fft.h"

//=========================================================
// Start of esp32_fft data type definition
//=========================================================

typedef struct _esp32_fft_obj_t
{
    mp_obj_base_t base;
    size_t len; // number of complex numbers (length of FFT)
    // The data is stored as a flat array of floats, where each complex number
    // is represented by two consecutive floats: [real, imaginary].
    // For example, if the FFT length is 4, the data array will have
    // 8 floats: [r0, i0, r1, i1, r2, i2, r3, i3].
    float *data;
} esp32_fft_obj_t;

static mp_obj_t esp32_fft_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw, const mp_obj_t *args);
static mp_obj_t esp32_fft_clean_up(mp_obj_t self_in);
static mp_obj_t esp32_fft_process_data(mp_obj_t self_in, mp_obj_t iterable);

static mp_obj_t esp32_fft_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw, const mp_obj_t *args)
{
    // the constructor for esp32_fft should not take any arguments
    mp_arg_check_num(n_args, n_kw, 0, 0, false);

    esp32_fft_obj_t *self = m_new_obj(esp32_fft_obj_t);
    self->base.type = type;
    self->len = 0;
    self->data = NULL;

    return MP_OBJ_FROM_PTR(self);
}

static mp_obj_t esp32_fft_process_data(mp_obj_t self_in, mp_obj_t iterable)
{
    esp32_fft_obj_t *self = (esp32_fft_obj_t *)MP_OBJ_TO_PTR(self_in);
    mp_int_t len = mp_obj_get_int(mp_obj_len(iterable));

    // Calculate closest power of two
    size_t power_of_two = 1;
    while (power_of_two < len)
        power_of_two <<= 1;

    float *c_data = fft_allocate(power_of_two * 2);
    if (c_data == NULL)
        mp_raise_OSError(MP_QSTR_ENOMEM);

    float *wind = fft_allocate(len);
    if (wind == NULL)
    {
        fft_free(c_data);
        mp_raise_OSError(MP_QSTR_ENOMEM);
    }

    // Generate Hann window
    fft_fill_window_hann(wind, len);

    // Convert iterable data to complex format
    size_t i = 0;
    for (i = 0; i < len; i++)
    {
        mp_obj_t item = mp_obj_subscr(iterable, MP_OBJ_NEW_SMALL_INT(i), MP_OBJ_SENTINEL);
        c_data[i * 2] = mp_obj_get_float(item) * wind[i]; // Real part
        c_data[i * 2 + 1] = 0.0f;                         // Imaginary part
    }
    for (; i < power_of_two; i++)
    {
        c_data[i * 2] = 0.0f; // Zero padding for unused elements
        c_data[i * 2 + 1] = 0.0f;
    }

    fft_free(wind);

    if (!fft_from_complex_data(c_data, power_of_two))
    {
        fft_free(c_data);
        mp_raise_OSError(MP_QSTR_ENOBUFS);
    }

    if (self->data != NULL)
        esp32_fft_clean_up(MP_OBJ_FROM_PTR(self));
    self->data = c_data;
    self->len = power_of_two;

    mp_obj_t barray = mp_obj_new_bytearray(self->len * 2 * sizeof(float), (uint8_t *)self->data);

    // TODO: Eval if is not possible to free the buffer inside this function
    esp32_fft_clean_up(MP_OBJ_FROM_PTR(self));
    return barray;
}
static MP_DEFINE_CONST_FUN_OBJ_2(esp32_fft_process_data_obj, esp32_fft_process_data);

static mp_obj_t esp32_fft_clean_up(mp_obj_t self_in)
{
    esp32_fft_obj_t *self = (esp32_fft_obj_t *)MP_OBJ_TO_PTR(self_in);
    if (self->data != NULL)
    {
        fft_free(self->data);
        self->data = NULL;
        self->len = 0;
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(esp32_fft_clean_up_obj, esp32_fft_clean_up);

static const mp_rom_map_elem_t esp32_fft_locals_dict_table[] = {
    {MP_ROM_QSTR(MP_QSTR_process_data), MP_ROM_PTR(&esp32_fft_process_data_obj)},
    {MP_ROM_QSTR(MP_QSTR_clean_up), MP_ROM_PTR(&esp32_fft_clean_up_obj)},
};
static MP_DEFINE_CONST_DICT(esp32_fft_locals_dict, esp32_fft_locals_dict_table);

MP_DEFINE_CONST_OBJ_TYPE(
    esp32_fft_type,
    MP_QSTR_Esp32Fft,
    MP_TYPE_FLAG_NONE,
    make_new, esp32_fft_make_new,
    locals_dict, &esp32_fft_locals_dict);

//=========================================================
// End of esp32_fft data type definition
//=========================================================

static mp_obj_t esp32_integrate_euler(mp_obj_t iterable, mp_obj_t dt)
{
    // This function integrates the data from the iterable using Euler's method.
    // It assumes that the iterable contains float values representing the data to be integrated.

    mp_float_t delta_t = mp_obj_get_float(dt);
    if (delta_t <= 0)
        mp_raise_OSError(MP_QSTR_EINVAL);

    // Get the length of the iterable
    mp_int_t len = mp_obj_get_int(mp_obj_len(iterable));
    float *integrated_data = malloc(len * sizeof(float));
    if (integrated_data == NULL)
        mp_raise_OSError(MP_QSTR_ENOMEM);

    // Initialize first value to 0
    integrated_data[0] = 0.0f;

    // Perform Euler integration: y[n+1] = y[n] + dt * f(x[n])
    for (mp_int_t i = 1; i < len; i++)
    {
        mp_obj_t prev_item = mp_obj_subscr(iterable, MP_OBJ_NEW_SMALL_INT(i - 1), MP_OBJ_SENTINEL);
        float prev_value = mp_obj_get_float(prev_item);
        integrated_data[i] = integrated_data[i - 1] + delta_t * prev_value;
    }

    // Create a new list to return the integrated data
    mp_obj_t result_list = mp_obj_new_list(len, NULL);
    for (mp_int_t i = 0; i < len; i++)
        mp_obj_list_store(result_list, MP_OBJ_NEW_SMALL_INT(i), mp_obj_new_float(integrated_data[i]));

    // b_arr = mp_obj_new_bytearray(len * sizeof(float), (uint8_t *)integrated_data);
    // Clean up allocated memory
    free(integrated_data);

    return result_list;
    // return b_arr;
}
static MP_DEFINE_CONST_FUN_OBJ_2(esp32_integrate_euler_obj, esp32_integrate_euler);

static mp_obj_t esp32_integrate_trapz(mp_obj_t iterable, mp_obj_t dt)
{
    // This function integrates the data from the iterable using the trapezoidal rule.
    // It assumes that the iterable contains float values representing the data to be integrated.

    mp_float_t delta_t = mp_obj_get_float(dt);
    if (delta_t <= 0)
        mp_raise_OSError(MP_QSTR_EINVAL);

    // Get the length of the iterable
    mp_int_t len = mp_obj_get_int(mp_obj_len(iterable));
    float *integrated_data = malloc(len * sizeof(float));
    if (integrated_data == NULL)
        mp_raise_OSError(MP_QSTR_ENOMEM);

    // Initialize first value to 0
    integrated_data[0] = 0.0f;

    // Perform trapezoidal integration: y[n+1] = y[n] + 0.5 * dt * (f(x[n]) + f(x[n+1]))
    for (mp_int_t i = 1; i < len; i++)
    {
        mp_obj_t prev_item = mp_obj_subscr(iterable, MP_OBJ_NEW_SMALL_INT(i - 1), MP_OBJ_SENTINEL);
        mp_obj_t curr_item = mp_obj_subscr(iterable, MP_OBJ_NEW_SMALL_INT(i), MP_OBJ_SENTINEL);
        float prev_value = mp_obj_get_float(prev_item);
        float curr_value = mp_obj_get_float(curr_item);
        integrated_data[i] = integrated_data[i - 1] + 0.5f * delta_t * (prev_value + curr_value);
    }

    // Create a new list to return the integrated data
    mp_obj_t result_list = mp_obj_new_list(len, NULL);
    for (mp_int_t i = 0; i < len; i++)
        mp_obj_list_store(result_list, MP_OBJ_NEW_SMALL_INT(i), mp_obj_new_float(integrated_data[i]));

    // Clean up allocated memory
    free(integrated_data);

    return result_list;
}
static MP_DEFINE_CONST_FUN_OBJ_2(esp32_integrate_trapz_obj, esp32_integrate_trapz);

static const mp_rom_map_elem_t esp32_fft_module_globals_table[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_esp32_fft)},
    {MP_ROM_QSTR(MP_QSTR_Esp32Fft), MP_ROM_PTR(&esp32_fft_type)},
    {MP_ROM_QSTR(MP_QSTR_integrate_euler), MP_ROM_PTR(&esp32_integrate_euler_obj)},
    {MP_ROM_QSTR(MP_QSTR_integrate_trapz), MP_ROM_PTR(&esp32_integrate_trapz_obj)},
};
static MP_DEFINE_CONST_DICT(esp32_fft_module_globals, esp32_fft_module_globals_table);

const mp_obj_module_t esp32_fft_module = {
    .base = {&mp_type_module},
    .globals = (mp_obj_dict_t *)&esp32_fft_module_globals,
};

MP_REGISTER_MODULE(MP_QSTR_esp32_fft, esp32_fft_module);