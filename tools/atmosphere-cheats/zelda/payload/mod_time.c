/* Module: the time of day (Hookshot's oot_set_time: ExecuteWmSetTime's call, seconds since midnight), each press the
   next of 06, 09, 12, ... 03 h */
#include "zc.h"
__attribute__((section(".mod_time"))) void mod_time(u64 mb) {
    u64 world = singleton(&SLOT_WORLD);
    if (!world || !LD64(world + 0x510)) return;
    u32 step = LD32(mb + MB_HOUR) + 1;
    ST32(mb + MB_HOUR, step);
    wm_set_time(world, ((step * 3 + 6) % 24) * 3600);
}
