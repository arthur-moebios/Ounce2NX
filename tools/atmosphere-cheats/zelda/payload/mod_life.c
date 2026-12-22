/* Module: Link's life (quarter hearts, at *(player+7184)+8 where the game's damage writes it: Hookshot's patch_life)
   kept at his most (PlayerStatus.MaxLife) */
#include "zc.h"
__attribute__((section(".mod_life"))) void mod_life(u64 player) {
    u64 at = gd_int_at(0xfbe01da1u), lp = LD64(player + 7184);
    u32 most = at ? LD32(at + 28) : 0;
    if (lp && most && most < 400 && LD32(lp + 8) < most) ST32(lp + 8, most);
}
