/* Module: rupees (PlayerStatus.CurrentRupee, as Hookshot's Rupees row writes it) kept at the cheat's amount */
#include "zc.h"
__attribute__((section(".mod_rupee"))) void mod_rupee(u64 mb) {
    u64 at = gd_int_at(0xa77921d7u);
    u32 want = LD32(mb + MB_RUPEES);
    if (at && LD32(at + 28) < want) ST32(at + 28, want);
}
