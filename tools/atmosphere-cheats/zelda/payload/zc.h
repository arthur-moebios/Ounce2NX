/* Shared by the payload's parts: the game's symbols (main offsets in link.ld: Hookshot's guest address - 0x80020000)
   and small helpers. */
#ifndef ZC_H
#define ZC_H
#include "mb.h"

typedef unsigned long u64;
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef int s32;

extern void ev_make_arg(u8 *arg);                       /* EventRequestArg's constructor (f_80d99f10) */
extern u64 ev_request(u64 events, u8 *arg);            /* SeqOneShotRequestEvent's request (f_80d9a820) */
extern void ev_set_link(u8 *link, u64 actor, u64 z);   /* the starter actor's link (f_802dc440) */
extern void ev_release_link(u8 *link);                 /* (f_8022b6f0) */
extern u64 gd_get_bool(u64 mgr, u8 *out, u32 hash);    /* GameDataMgr bool getter (f_8022d9c0): bit 0 found */
extern void gd_set_bool(u64 mgr, u32 value, u32 hash); /* GameDataMgr bool setter, queued (f_806a2b20) */
extern void wm_set_time(u64 world, u32 seconds);       /* ExecuteWmSetTime's (f_834722d0) */
extern void cct_change_position(u64 ctrl, float *pos); /* OneShotPhysicsCctChangePosition's (f_806d2530) */
extern void pouch_edit(u8 *event);                     /* OneShotAddOrRemovePouchContent (f_828d4a70) */
extern s32 pouch_count(u64 mgr, u64 *name, u64 a, u64 b); /* (f_805b63e0) */
extern u64 SLOT_GAMEDATA, SLOT_EVENTMGR, SLOT_WORLD, SLOT_CAMERA, SLOT_POUCH, SLOT_STATE, SLOT_ACTORDB,
    SLOT_ACTORINFO, SLOT_POUCHMGR;
extern const char VT_ACTOR[], VT_PLAYER[], VT_CTRL[], VT_VIEW[], VT_LINK[];
extern const char S_SCRIPT[], S_NEXTBANC[], S_NEXTSTART[], S_BOOTEVENT[], S_CHECKAIR[];
extern volatile u64 MBPTR;   /* entry.S: the mailbox's address, written by the install cheat */
void ae_main(u64 actor);     /* allequip.c: the all-equipment block (needs no core) */

/* the modules (each cheat installs its own; their first word stays 0 until then) */
void mod_fly(u64 mb, u64 actor, u64 comp);
void mod_time(u64 mb);
void mod_items(u64 mb);
void mod_life(u64 player);
void mod_rupee(u64 mb);
/* the core's, for the modules */
u64 singleton(u64 *slot);
u64 player_controller(u64 comp);
/* An entry of one of GameDataMgr's containers by name hash, 0 when the save has none */
u64 gd_entry(u32 tab, u32 size, u32 hash);
#define gd_bool_at(h) gd_entry(32, 24, h)   /* + 22: the value (u8) */
#define gd_int_at(h) gd_entry(0xe0, 40, h)  /* + 28: the value (u32) */

#define LD64(a) (*(volatile u64 *)(u64)(a))
#define LD32(a) (*(volatile u32 *)(u64)(a))
#define LD16(a) (*(volatile u16 *)(u64)(a))
#define LD8(a) (*(volatile u8 *)(u64)(a))
#define ST64(a, v) (*(volatile u64 *)(u64)(a) = (v))
#define ST32(a, v) (*(volatile u32 *)(u64)(a) = (v))
#define ST8(a, v) (*(volatile u8 *)(u64)(a) = (v))
#define LDF(a) (*(volatile float *)(u64)(a))

#define TICKS 19200000u   /* the system counter's rate */
static inline u64 ticks(void) {
    u64 t;
    __asm__ volatile("mrs %0, cntpct_el0" : "=r"(t));
    return t;
}
#endif
