/* All equipment (the "Todo o equipamento" cheats): a block of its own, with no base, no module and no key. Its own
   hook, main+0x2c21724 in Link's update (two instructions before the base's, both run), calls ae_main(actor); the
   cheats write the block, the list after it (AE_LIST, made by gerar-cheat.py from its ALL_EQUIP and SONGS) and the
   mailbox's address (AE_MBPTR), and keep MB_AE_TTL up while they are on.

   Once per activation: when the cheats are on (TTL above zero), on Link's update, with the pouch ready and
   MB_AE_STATE still 0, it takes the state (1) and gives each pouch content of the list Link has none of, as Hookshot's
   Inventory editor does it (oot_pouch_count, oot_pouch_change, as mod_items), and sets each song's IsGet flag with the
   game's setter. Then it stays idle: consumed items are not given again while the cheats stay on. With the cheats off
   the TTL runs out (counted on Link's updates only) and the state goes back to 0, so turning them on again gives what
   is missing then. */
#include "zc.h"

/* AE_LIST (in the page's tail after the main's rodata: zeros in the file, mapped read-only, used by nothing): u32
   items, each (prefix << 31 | count << 24 | name - AE_STRBASE), prefix 1 for a name that starts with "Item_" (AE_PREFIX)
   kept without it, ended by 0; then u32 song flag hashes, ended by 0; then the names the game's rodata does not have */
extern const u32 AE_LIST[];
extern const char AE_STRBASE[], AE_PREFIX[];
extern volatile u64 AE_MBPTR;   /* entry.S */

void ae_main(u64 actor) {
    u64 mb = AE_MBPTR;
    if (!mb) return;
    if (!LD8(mb + MB_AE_TTL)) {   /* the cheats are off: armed for the next time */
        ST32(mb + MB_AE_STATE, 0);
        return;
    }
    /* Link only (as zc_main): other actors share this update */
    if (LD64(actor) != (u64)VT_ACTOR) return;
    u64 comp = LD64(actor + 624);
    u64 mv = comp ? LD64(comp + 800) : 0;
    if (!mv || LD64(mv + 24) != actor) return;
    u64 player = mv - 0x1d50;
    if (LD64(player) != (u64)VT_PLAYER) return;
    u64 res = LD64(player + 16);
    if (!res || LD32(res + 88) != 0x79616c50u || (LD32(res + 92) & 0xffffff) != 0x7265) return;   /* "Player" */
    ST8(mb + MB_AE_TTL, LD8(mb + MB_AE_TTL) - 1);
    if (LD32(mb + MB_AE_STATE)) return;   /* given already */
    u64 ps = LD64(&SLOT_POUCH), ss = LD64(&SLOT_STATE), mgr = LD64(&SLOT_POUCHMGR);
    u64 gd = LD64(&SLOT_GAMEDATA);   /* (the core's singleton() is not here: no base needed) */
    gd = gd ? LD64(gd) : 0;
    if (!mgr || !ps || !LD64(ps) || !ss || !LD64(ss) || !LD64(&SLOT_ACTORDB) || !LD64(&SLOT_ACTORINFO) || !gd) return;
    if (__atomic_exchange_n((u32 *)(mb + MB_AE_STATE), 1, __ATOMIC_ACQUIRE)) return;
    const u32 *p = AE_LIST;
    for (; *p; p++) {
        u8 ev[0xe0] __attribute__((aligned(16)));
        for (int i = 0; i < 0xe0; i += 8) *(volatile u64 *)(ev + i) = 0;
        u64 e = (u64)ev, name = e + 0x80;
        u8 *d = ev + 0x80;   /* (the generator keeps the names under 0x5f bytes) */
        if (*p >> 31) for (const char *s = AE_PREFIX; *s;) *d++ = *s++;
        for (const char *s = AE_STRBASE + (*p & 0xffffff); *s;) *d++ = *s++;
        s32 n = pouch_count(mgr, &name, 0, 0);
        if (n < 0 && p == AE_LIST) {   /* the first (the Kokiri Sword, as Hookshot's "loaded" test): no save yet */
            ST32(mb + MB_AE_STATE, 0);
            return;
        }
        if (n) continue;   /* (has some, or -1: not known) */
        *(u64 *)(ev + 0x20) = e + 0x60;
        *(u64 *)(ev + 0x30) = e + 0x70;
        *(u64 *)(ev + 0x38) = e + 0x68;
        *(u64 *)(ev + 0x48) = e + 0x74;
        *(u64 *)(ev + 0x50) = e + 0x74;
        *(u64 *)(ev + 0x60) = name;
        *(u64 *)(ev + 0x68) = (u64)S_SCRIPT;
        *(u32 *)(ev + 0x70) = *p >> 24 & 0x7f;
        pouch_edit(ev);
    }
    for (p++; *p; p++) gd_set_bool(gd, 1, *p);
}
