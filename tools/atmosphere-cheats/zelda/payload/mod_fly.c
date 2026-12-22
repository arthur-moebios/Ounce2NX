/* Module: Hookshot's no-clip flight (oot_update_player_cheats), on the digital sticks the cheat passes: the left stick
   moves Link along the camera, R up, L down, by the cheat's step at each of his updates. He is held where the flight
   puts him by OneShotPhysicsCctChangePosition, which goes through walls; when the game moves him away (a respawn), or
   after a gap in his updates, the flight starts again from where he is. */
#include "zc.h"
__attribute__((section(".mod_fly"))) void mod_fly(u64 mb, u64 actor, u64 comp) {
    u64 ctrl = player_controller(comp);
    if (!ctrl) return;
    u32 now = LD32(mb + MB_ALIVE), last = LD32(mb + MB_FLY_TICK);
    ST32(mb + MB_FLY_TICK, now);
    float *tg = (float *)(mb + MB_TARGET), pos[4], far = 0;
    for (int i = 0; i < 3; i++) {
        pos[i] = LDF(actor + 796 + 4 * i);
        float d = pos[i] - tg[i];
        far += d * d;
    }
    if (LD64(mb + MB_FLY_ACTOR) != actor || now - last != 1 || far > 4.0f) {
        for (int i = 0; i < 3; i++) tg[i] = pos[i];
        ST64(mb + MB_FLY_ACTOR, actor);
        return;
    }
    u32 k = LD32(mb + MB_KEYS);
    float right = (int)(k >> 2 & 1) - (int)(k & 1), fwd = (int)(k >> 1 & 1) - (int)(k >> 3 & 1);
    float v[3] = {right, (int)(k >> 5 & 1) - (int)(k >> 4 & 1), -fwd};
    {   /* along the gameplay camera: its view's right vector in x, z (Hookshot's oot_gameplay_view) */
        u64 m = singleton(&SLOT_CAMERA);
        u64 cams = m && LD32(m + 32) ? LD64(m + 40) : 0;
        u64 cam = cams ? LD64(cams) : 0;
        u64 view = cam ? LD64(cam + 120) : 0;
        if (view && LD64(view) == (u64)VT_VIEW) {
            float x = LDF(view + 8), z = LDF(view + 16), l = __builtin_sqrtf(x * x + z * z);
            if (l > 0.01f) {
                x /= l, z /= l;
                v[0] = x * right + z * fwd, v[2] = z * right - x * fwd;
            }
        }
    }
    float l = __builtin_sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    float s = LDF(mb + MB_FLYSPEED) / (l > 1.0f ? l : 1.0f);
    for (int i = 0; i < 3; i++) pos[i] = tg[i] += v[i] * s;
    pos[3] = 0;
    cct_change_position(ctrl, pos);
}
