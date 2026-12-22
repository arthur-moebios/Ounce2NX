/* Module: the items cheat's list (mailbox MB_ITEMS: [u8 count][name\0]... ended by a 0 count): each pouch content Link
   has none of is given, count of it, as Hookshot's Inventory editor does it (oot_pouch_count, oot_pouch_change) */
#include "zc.h"
__attribute__((section(".mod_items"))) void mod_items(u64 mb) {
    u64 ps = LD64(&SLOT_POUCH), ss = LD64(&SLOT_STATE), mgr = LD64(&SLOT_POUCHMGR);
    if (!mgr || !ps || !LD64(ps) || !ss || !LD64(ss) || !LD64(&SLOT_ACTORDB) || !LD64(&SLOT_ACTORINFO)) return;
    const u8 *p = (const u8 *)(mb + MB_ITEMS), *end = p + 0x1f0;
    while (p < end && *p) {
        u32 count = *p++;
        u64 name = (u64)p;
        while (*p) p++;
        p++;
        if (pouch_count(mgr, &name, 0, 0)) continue;   /* (has some, or -1: not known) */
        u8 ev[0xe0] __attribute__((aligned(16)));
        for (int i = 0; i < 0xe0; i += 8) *(volatile u64 *)(ev + i) = 0;
        u64 e = (u64)ev;
        for (int i = 0; i < 0x5f && ((const u8 *)name)[i]; i++) ev[0x80 + i] = ((const u8 *)name)[i];
        *(u64 *)(ev + 0x20) = e + 0x60;
        *(u64 *)(ev + 0x30) = e + 0x70;
        *(u64 *)(ev + 0x38) = e + 0x68;
        *(u64 *)(ev + 0x48) = e + 0x74;
        *(u64 *)(ev + 0x50) = e + 0x74;
        *(u64 *)(ev + 0x60) = e + 0x80;
        *(u64 *)(ev + 0x68) = (u64)S_SCRIPT;
        *(u32 *)(ev + 0x70) = count;
        pouch_edit(ev);
    }
}
