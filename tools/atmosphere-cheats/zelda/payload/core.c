/* Zelda: Ocarina of Time (Switch 2, update 131072, main e0f3ccfa) under Ounce2NX: the debug tools of the Hookshot PC
   port (v3.0.2: host/hos_main.c, nx2/oot_patches.py) redone as game code that Atmosphere cheats drive.

   The core runs from Link's update: main+0x2c2172c in f_82c415e0 (Hookshot's hos_oot_lift_player site, x19 the actor)
   branches to zc_hook (entry.S), which calls zc_main(actor). The cheats talk to it through the mailbox (mb.h). The
   map change (travel, age switch), Link's life and rupees and the movement speed's controller are here; the flight,
   the time of day and the items are modules their own cheats install. */
#include "zc.h"

#define H_CHILD 0xcea220d3u    /* Sequence_IsChildhood */
#define H_LOADING 0xef2b60c2u  /* Sequence_IsLoadingBanc */
#define H_MAPHIDE 0x9a4dd779u  /* MapIconDeactivateByAreaActor */

u64 singleton(u64 *slot) {
    u64 h = LD64(slot);
    return h ? LD64(h) : 0;
}

/* copies s and its end into d if they fit in cap bytes: 1 done, 0 not */
static int scopy(char *d, const char *s, u32 cap) {
    for (u32 i = 0;; i++) {
        if (i >= cap) return 0;
        if (!(d[i] = s[i])) return 1;
    }
}

/* An entry of one of GameDataMgr's containers (Hookshot's oot_gamedata_set_bool / oot_gamedata_int_at): the (hash,
   index) table at mgr+tab (its size at +tab+12), the entries at mgr+tab-8 (their count at mgr+tab-16), size bytes
   each. 0 when the save has none */
u64 gd_entry(u32 tab, u32 size, u32 hash) {
    u64 mgr = singleton(&SLOT_GAMEDATA);
    if (!mgr) return 0;
    u64 table = LD64(mgr + tab), e = LD64(mgr + tab - 8);
    u32 n = LD32(mgr + tab + 12), count = LD32(mgr + tab - 16);
    if (!table || !e || !n || n > (1u << 22)) return 0;
    for (u32 probe = 0, slot = hash % n; probe < n; probe++, slot = (slot + 1) % n) {
        u32 key = LD32(table + slot * 8ul);
        if (!key) return 0;
        if (key == hash) {
            u32 i = LD32(table + slot * 8ul + 4);
            return i < count ? e + (u64)i * size : 0;
        }
    }
    return 0;
}
/* a bool's value (as the getter f_8022d9c0 reads it), 0 when there is none */
static int gd_bool(u32 hash) {
    u64 e = gd_bool_at(hash);
    return e && (LD8(e + 22) & 1);
}

/* One argument of an EventRequestArg (Hookshot's oot_event_arg): its entries at arg+8 (capacity arg+0, count arg+16),
   200 bytes each: +0 type (1 a string pointer, 4 a bool), +8 the name's buffer, +16 its capacity, +152 the value */
static int event_arg(u8 *arg, const char *name, u32 type, u64 value) {
    u32 count = *(u32 *)(arg + 16);
    if (count >= *(u32 *)arg) return 0;
    u64 entry = *(u64 *)(arg + 8) + (u64)count * 200;
    u64 buf = LD64(entry + 8);
    if (!buf || !scopy((char *)buf, name, LD32(entry + 16))) return 0;
    ST64(entry + 152, value);
    ST32(entry, type);
    *(u32 *)(arg + 16) = count + 1;
    return 1;
}

/* Hookshot's oot_teleport (and with flip its oot_toggle_age): the Dm_SY_BancChangeGo event with the destination
   cheat's map, start point and arrival event, for Link's age (flip: the other age, Sequence_IsChildhood written first
   and put back if the map change was not taken). Status: 1 sent, 2 no event manager or an event playing, 3 a map
   loading, 4 no map for that age, 5 the request could not be built, 6 too soon (8 s), 7 the event manager refused,
   8 Link's age not in the game data (one_shot adds 10: no destination cheat on) */
static u32 travel(u64 mb, u64 actor, int flip) {
    u64 now = ticks(), last = LD64(mb + MB_TP_TICK);
    if (last && now - last < 8ul * TICKS) return 6;
    u64 events = singleton(&SLOT_EVENTMGR);
    if (!events || LD64(events + 104)) return 2;
    int child = 1;
    if (gd_bool(H_LOADING)) return 3;
    u64 age = gd_bool_at(H_CHILD);
    if (age) child = LD8(age + 22) & 1;
    else if (flip) return 8;
    child ^= flip;
    u32 banc = child ? MB_BANC_C : MB_BANC_A;
    if (!LD8(mb + banc)) return 4;
    /* (the event reads them after the request returns: a copy the cheat does not write, kept for 8 s at least) */
    u64 sent = mb + MB_SENT - MB_DEST;
    for (u32 i = MB_DEST; i < MB_ITEMS; i += 8) ST64(sent + i, LD64(mb + i));
    if (flip) ST8(age + 22, child);

    u8 arg[0x1b20 + 0x100] __attribute__((aligned(16)));
    ev_make_arg(arg);
    u64 buf = *(u64 *)(arg + 6800);
    int ok = buf && scopy((char *)buf, (const char *)(mb + MB_EVNAME), *(u32 *)(arg + 6808));
    ok = ok && event_arg(arg, S_NEXTBANC, 1, sent + banc);
    ok = ok && event_arg(arg, S_NEXTSTART, 1, sent + MB_START);
    ok = ok && event_arg(arg, S_BOOTEVENT, 1, sent + MB_BOOT);
    ok = ok && event_arg(arg, S_CHECKAIR, 4, 0);
    u64 result = 0;
    if (ok) {
        ev_set_link(arg + 0x1950, actor, 0);
        result = ev_request(events, arg);
    }
    for (u8 *link = arg + 0x1950; link <= arg + 0x1968; link += 0x18) {   /* the request's cleanup of its two links */
        *(u64 *)link = (u64)VT_LINK;
        ev_release_link(link);
    }
    if (!result) {
        if (flip) ST8(age + 22, !child);
        return ok ? 7 : 5;
    }
    ST64(mb + MB_TP_TICK, now);
    /* (Hookshot issues 2217, 2588: an area left by a teleport can leave the minimap hidden; the setter queues the
       change for the save too) */
    if (gd_bool(H_MAPHIDE)) gd_set_bool(singleton(&SLOT_GAMEDATA), 0, H_MAPHIDE);
    return 1;
}

/* Link's controller (vtable VT_CTRL, the one OneShotPhysicsCctChangePosition moves) from his components */
u64 player_controller(u64 comp) {
    u64 c = LD64(LD64(LD64(comp + 80) + 32) + 16);
    c = c ? LD64(c + 8) : 0;
    return c && LD64(c) == (u64)VT_CTRL ? c : 0;
}

/* MB_TTL's eight counters down by one each (those above zero), at once; their values before */
static u64 count_down(u64 mb) {
    u64 t = LD64(mb + MB_TTL), lo = 0x7f7f7f7f7f7f7f7ful;
    ST64(mb + MB_TTL, t - ((((t & lo) + lo) | t) & ~lo) / 0x80);
    return t;
}
#define ON(t, f) ((t) >> ((f) - MB_TTL) * 8 & 0xff)

/* Travel and the age switch, on turning their cheats on: each cheat keeps its TTL up while on (counted down here with
   the others); a request is new when the TTL comes back after running out (the cheat turned off for ~1.5 s and on
   again), or, for travel, when the destination's number changes. The age switch goes to the destination cheat that is
   on (and counts as its travel too). Taken once; while it is refused for now (an event, a map loading, the 8 s, no
   destination on for the age switch) it stays pending as long as its cheat stays on (as all equipment waits for a
   save: turning the cheat off drops it); refused otherwise (no map for that age, the event manager said no, ...) it
   is dropped, not tried again at each update. MB_STATUS: CMD_TRAVEL or CMD_AGE << 8 | travel()'s, at each try */
#define TV_LATER ((1u << 2) | (1u << 3) | (1u << 6) | (1u << 10))
static void one_shot(u64 mb, u64 actor, u64 ttl) {
    u8 *m = (u8 *)mb;
    u32 tv = ON(ttl, MB_TV_TTL), ag = ON(ttl, MB_AGE_TTL), key = m[MB_TV_KEY];
    if (!tv) m[MB_TV_DONE] = 0;
    if (!ag) m[MB_AGE_DONE] = 0;
    u32 flip = ag && !m[MB_AGE_DONE];
    if (flip || (tv && key != m[MB_TV_DONE])) {
        u32 st = tv ? travel(mb, actor, flip) : 10;
        *(u32 *)(m + MB_STATUS) = (flip + CMD_TRAVEL) << 8 | st;
        if (TV_LATER >> st & 1) return;
        m[MB_AGE_DONE] = ag != 0;
        if (tv) m[MB_TV_DONE] = key;
    }
}

void zc_main(u64 actor) {
    u64 mb = MBPTR;
    if (!mb) return;
    /* Link only (Hookshot's hos_oot_lift_player and hos_oot_is_player): other actors share this update */
    if (LD64(actor) != (u64)VT_ACTOR) return;
    u64 comp = LD64(actor + 624);
    u64 mv = comp ? LD64(comp + 800) : 0;
    if (!mv || LD64(mv + 24) != actor) return;
    u64 player = mv - 0x1d50;
    if (LD64(player) != (u64)VT_PLAYER) return;
    u64 res = LD64(player + 16);
    if (!res || LD32(res + 88) != 0x79616c50u || (LD32(res + 92) & 0xffffff) != 0x7265) return;   /* "Player" */
    if (__atomic_exchange_n((u32 *)(mb + MB_LOCK), 1, __ATOMIC_ACQUIRE)) return;
    ST32(mb + MB_ALIVE, LD32(mb + MB_ALIVE) + 1);

    u32 cmd = LD32(mb + MB_CMD);
    if (cmd) {
        /* (a module's cheat writes its command or its TTL only with the module in place: no check here) */
        ST32(mb + MB_CMD, 0);
        if (cmd == CMD_TIME) mod_time(mb);
        else if (cmd == CMD_ITEMS) mod_items(mb);
        ST32(mb + MB_STATUS, cmd << 8 | 1);
    }
    u64 ttl = count_down(mb);
    one_shot(mb, actor, ttl);
    u64 ev = singleton(&SLOT_EVENTMGR);
    ev = !ev || LD64(ev + 104);   /* an event playing (a cutscene, a talk, a map change's) */
    u64 ctrl = 0;
    if (ON(ttl, MB_TTL_SPEED) && (LD32(mb + MB_KEYS) & 15) && !ev) ctrl = player_controller(comp);
    ST64(mb + MB_CTRL, ctrl);
    if (ON(ttl, MB_TTL_LIFE)) mod_life(player);
    if (ON(ttl, MB_TTL_RUPEE)) mod_rupee(mb);
    if (ON(ttl, MB_TTL_FLY) && !ev) mod_fly(mb, actor, comp);   /* (on while its cheat is) */
    else ST64(mb + MB_FLY_ACTOR, 0);
    __atomic_store_n((u32 *)(mb + MB_LOCK), 0, __ATOMIC_RELEASE);
}
