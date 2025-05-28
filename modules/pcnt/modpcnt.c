#include "py/obj.h"
#include "py/runtime.h"
#include "driver/pulse_cnt.h"

// Definición del objeto pcnt_unit_obj_t
typedef struct _pcnt_unit_obj_t
{
    mp_obj_base_t base;
    pcnt_unit_handle_t pcnt_unit;
    pcnt_channel_handle_t pcnt_chan_pin;
} pcnt_unit_obj_t;

// pcnt_init(pin)
static mp_obj_t pcnt_make_new(const mp_obj_type_t *type, size_t n_args, size_t n_kw, const mp_obj_t *args)
{
    mp_arg_check_num(n_args, n_kw, 1, MP_OBJ_FUN_ARGS_MAX, true);

    enum
    {
        ARG_edge,
        ARG_level,
        ARG_high,
        ARG_low,
        ARG_filter_ns,
        ARG_edge_pos_act,
        ARG_edge_neg_act,
        ARG_level_high_act,
        ARG_level_low_act,
        ARG_invert_edge_input,
        ARG_invert_level_input
    };

    int edge_gpio_num = (n_args > 0) ? mp_obj_get_int(args[ARG_edge]) : -1;
    int level_gpio_num = (n_args > 1) ? mp_obj_get_int(args[ARG_level]) : -1;
    int high = (n_args > 2) ? mp_obj_get_int(args[ARG_high]) : 32767;
    int low = (n_args > 3) ? mp_obj_get_int(args[ARG_low]) : -32768;
    uint16_t filter_ns = (n_args > 4) ? mp_obj_get_int(args[ARG_filter_ns]) : 1000;
    uint16_t edge_pos_act = (n_args > 5) ? mp_obj_get_int(args[ARG_edge_pos_act]) : PCNT_CHANNEL_EDGE_ACTION_INCREASE;
    uint16_t edge_neg_act = (n_args > 6) ? mp_obj_get_int(args[ARG_edge_neg_act]) : PCNT_CHANNEL_EDGE_ACTION_HOLD;
    uint16_t level_high_act = (n_args > 7) ? mp_obj_get_int(args[ARG_level_high_act]) : PCNT_CHANNEL_LEVEL_ACTION_KEEP;
    uint16_t level_low_act = (n_args > 8) ? mp_obj_get_int(args[ARG_level_low_act]) : PCNT_CHANNEL_LEVEL_ACTION_KEEP;
    uint32_t invert_edge_input = (n_args > 9) ? mp_obj_get_int(args[ARG_invert_edge_input]) : 0;
    uint32_t invert_level_input = (n_args > 10) ? mp_obj_get_int(args[ARG_invert_level_input]) : 0;

    pcnt_unit_config_t unit_config = {
        .high_limit = high,
        .low_limit = low,
    };

    pcnt_unit_obj_t *self = m_new_obj(pcnt_unit_obj_t);
    self->base.type = type;
    self->pcnt_unit = NULL;
    self->pcnt_chan_pin = NULL;

    pcnt_new_unit(&unit_config, &self->pcnt_unit);

    pcnt_glitch_filter_config_t filter_config = {
        .max_glitch_ns = filter_ns,
    };
    pcnt_unit_set_glitch_filter(self->pcnt_unit, &filter_config);

    pcnt_chan_config_t chan_pin_config = {
        .edge_gpio_num = edge_gpio_num,
        .level_gpio_num = level_gpio_num,
        .flags = {
            .invert_edge_input = invert_edge_input,
            .invert_level_input = invert_level_input,
        }};

    pcnt_new_channel(self->pcnt_unit, &chan_pin_config, &self->pcnt_chan_pin);
    pcnt_channel_set_edge_action(self->pcnt_chan_pin, edge_pos_act, edge_neg_act);
    pcnt_channel_set_level_action(self->pcnt_chan_pin, level_high_act, level_low_act);

    pcnt_unit_enable(self->pcnt_unit);
    pcnt_unit_clear_count(self->pcnt_unit);
    pcnt_unit_start(self->pcnt_unit);

    return MP_OBJ_FROM_PTR(self);
}

// Método start para el objeto PCNT
static mp_obj_t pcnt_unit_resume(mp_obj_t self_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    pcnt_unit_start(self->pcnt_unit);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(pcnt_unit_resume_obj, pcnt_unit_resume);

// Método stop para el objeto PCNT
static mp_obj_t pcnt_unit_pause(mp_obj_t self_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    pcnt_unit_stop(self->pcnt_unit);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(pcnt_unit_pause_obj, pcnt_unit_pause);

// Método clear para el objeto PCNT
static mp_obj_t pcnt_unit_clear(mp_obj_t self_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    pcnt_unit_clear_count(self->pcnt_unit);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(pcnt_unit_clear_obj, pcnt_unit_clear);

// Método value para el objeto PCNT
static mp_obj_t pcnt_unit_value(mp_obj_t self_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    int count = 0;
    pcnt_unit_get_count(self->pcnt_unit, &count);
    return mp_obj_new_int(count);
}
static MP_DEFINE_CONST_FUN_OBJ_1(pcnt_unit_value_obj, pcnt_unit_value);

// Método config para el objeto PCNT
static mp_obj_t pcnt_unit_edge_action(mp_obj_t self_in, mp_obj_t pos_act_in, mp_obj_t neg_act_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    mp_int_t pos_act = mp_obj_get_int(pos_act_in);
    mp_int_t neg_act = mp_obj_get_int(neg_act_in);
    pcnt_channel_set_edge_action(self->pcnt_chan_pin, pos_act, neg_act);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(pcnt_unit_edge_action_obj, pcnt_unit_edge_action);

// Método config para el objeto PCNT
static mp_obj_t pcnt_unit_level_action(mp_obj_t self_in, mp_obj_t high_act_in, mp_obj_t low_act_in)
{
    pcnt_unit_obj_t *self = MP_OBJ_TO_PTR(self_in);
    mp_int_t high_act = mp_obj_get_int(high_act_in);
    mp_int_t low_act = mp_obj_get_int(low_act_in);
    pcnt_channel_set_level_action(self->pcnt_chan_pin, high_act, low_act);
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(pcnt_unit_level_action_obj, pcnt_unit_level_action);

// Diccionario de métodos del objeto PCNT
static const mp_rom_map_elem_t pcnt_unit_locals_dict_table[] = {
    {MP_ROM_QSTR(MP_QSTR_value), MP_ROM_PTR(&pcnt_unit_value_obj)},
    {MP_ROM_QSTR(MP_QSTR_resume), MP_ROM_PTR(&pcnt_unit_resume_obj)},
    {MP_ROM_QSTR(MP_QSTR_pause), MP_ROM_PTR(&pcnt_unit_pause_obj)},
    {MP_ROM_QSTR(MP_QSTR_clear), MP_ROM_PTR(&pcnt_unit_clear_obj)},
    {MP_ROM_QSTR(MP_QSTR_edge_action), MP_ROM_PTR(&pcnt_unit_edge_action_obj)},
    {MP_ROM_QSTR(MP_QSTR_level_action), MP_ROM_PTR(&pcnt_unit_level_action_obj)},
};
static MP_DEFINE_CONST_DICT(pcnt_unit_locals_dict, pcnt_unit_locals_dict_table);

// Definición del tipo de objeto
static MP_DEFINE_CONST_OBJ_TYPE(
    pcnt_unit_type,
    MP_QSTR_PCNT,
    MP_TYPE_FLAG_NONE,
    make_new, pcnt_make_new,
    locals_dict, &pcnt_unit_locals_dict);

// Tabla de funciones del módulo
static const mp_rom_map_elem_t pcnt_module_globals_table[] = {
    {MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_pcnt)},
    {MP_ROM_QSTR(MP_QSTR_PCNT), MP_ROM_PTR(&pcnt_unit_type)},
    {MP_ROM_QSTR(MP_QSTR_EDGE_ACTION_HOLD), MP_ROM_INT(PCNT_CHANNEL_EDGE_ACTION_HOLD)},
    {MP_ROM_QSTR(MP_QSTR_EDGE_ACTION_INCREASE), MP_ROM_INT(PCNT_CHANNEL_EDGE_ACTION_INCREASE)},
    {MP_ROM_QSTR(MP_QSTR_EDGE_ACTION_DECREASE), MP_ROM_INT(PCNT_CHANNEL_EDGE_ACTION_DECREASE)},
    {MP_ROM_QSTR(MP_QSTR_LEVEL_ACTION_KEEP), MP_ROM_INT(PCNT_CHANNEL_LEVEL_ACTION_KEEP)},
    {MP_ROM_QSTR(MP_QSTR_LEVEL_ACTION_INVERSE), MP_ROM_INT(PCNT_CHANNEL_LEVEL_ACTION_INVERSE)},
    {MP_ROM_QSTR(MP_QSTR_LEVEL_ACTION_HOLD), MP_ROM_INT(PCNT_CHANNEL_LEVEL_ACTION_HOLD)},
};
static MP_DEFINE_CONST_DICT(pcnt_module_globals, pcnt_module_globals_table);

// Registro del módulo
const mp_obj_module_t mp_module_pcnt = {
    .base = {&mp_type_module},
    .globals = (mp_obj_dict_t *)&pcnt_module_globals,
};

MP_REGISTER_MODULE(MP_QSTR_pcnt, mp_module_pcnt);
