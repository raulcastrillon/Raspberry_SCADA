#include "py/obj.h"
#include "py/runtime.h"
#include "py/mperrno.h"
#include "py/mphal.h"

// QSTR declarations for method names and type/module names
// If not using qstrdefs, define them here for build/test
#ifndef MP_QSTR_ENC28J60
#define MP_QSTR_ENC28J60 (MP_QSTR_0 + 1)
#endif
#ifndef MP_QSTR_enc28j60
#define MP_QSTR_enc28j60 (MP_QSTR_0 + 2)
#endif
#ifndef MP_QSTR_active
#define MP_QSTR_active (MP_QSTR_0 + 3)
#endif
#ifndef MP_QSTR_isconnected
#define MP_QSTR_isconnected (MP_QSTR_0 + 4)
#endif

// Placeholder for ENC28J60 driver state
typedef struct _mp_obj_enc28j60_t
{
    mp_obj_base_t base;
    // Add hardware-specific fields here (SPI, CS, etc)
} mp_obj_enc28j60_t;

static mp_obj_t enc28j60_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw, const mp_obj_t *args)
{
    mp_obj_enc28j60_t *self = m_new_obj(mp_obj_enc28j60_t);
    self->base.type = type;
    // TODO: Parse args for SPI, CS, etc
    return MP_OBJ_FROM_PTR(self);
}

static mp_obj_t enc28j60_active(mp_obj_t self_in, mp_obj_t active_in)
{
    // TODO: Implement enabling/disabling the interface
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(enc28j60_active_obj, enc28j60_active);

static mp_obj_t enc28j60_isconnected(mp_obj_t self_in)
{
    // TODO: Return connection status
    return mp_const_true;
}
static MP_DEFINE_CONST_FUN_OBJ_1(enc28j60_isconnected_obj, enc28j60_isconnected);

// Diccionario de métodos del objeto ENC28J60
static const mp_rom_map_elem_t enc28j60_locals_dict_table[] = {
    {MP_ROM_QSTR(MP_QSTR_active), MP_ROM_PTR(&enc28j60_active_obj)},
    {MP_ROM_QSTR(MP_QSTR_isconnected), MP_ROM_PTR(&enc28j60_isconnected_obj)},
    // TODO: Add more methods as needed
};
static MP_DEFINE_CONST_DICT(enc28j60_locals_dict, enc28j60_locals_dict_table);

// Definición del tipo de objeto
static MP_DEFINE_CONST_OBJ_TYPE(
    enc28j60_type,
    MP_QSTR_ENC28J60,
    MP_TYPE_FLAG_NONE,
    make_new, enc28j60_make_new,
    locals_dict, &enc28j60_locals_dict);

static const mp_rom_map_elem_t mp_module_enc28j60_globals_table[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_enc28j60)},
    {MP_ROM_QSTR(MP_QSTR_ENC28J60), MP_ROM_PTR(&enc28j60_type)},
};
static MP_DEFINE_CONST_DICT(mp_module_enc28j60_globals, mp_module_enc28j60_globals_table);

const mp_obj_module_t mp_module_enc28j60 = {
    .base = {&mp_type_module},
    .globals = (mp_obj_dict_t *)&mp_module_enc28j60_globals,
};

MP_REGISTER_MODULE(MP_QSTR_enc28j60, mp_module_enc28j60);