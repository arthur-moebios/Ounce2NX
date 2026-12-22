/* The mailbox: a few hundred bytes in the runtime's own memory (the tail of its last page, after .bss), written by the
   Atmosphere cheats and read by the payload in the game's code cave. Offsets are fixed: gerar-cheat.py uses them. */
#ifndef ZC_MB_H
#define ZC_MB_H
#define MB_LOCK      0x00  /* u32: payload's try-lock (Link can be updated by different workers) */
#define MB_CMD       0x04  /* u32: one-shot command from a key cheat, cleared by the payload when taken */
#define MB_KEYS      0x08  /* u32: cheat: bit 0 L-stick left, 1 up, 2 right, 3 down, 4 L, 5 R */
/* (0x0c..0x0f: the TTLs before they moved to MB_TTL, unused) */
#define MB_SPEED     0x10  /* float: movement speed factor (cheat) */
#define MB_FLYSPEED  0x14  /* float: flight step in game units per Link update (cheat) */
#define MB_CTRL      0x18  /* u64: Link's controller while the speed factor applies, else 0 (payload -> trampolines) */
#define MB_FLY_ON    0x20  /* u32: (no longer used: the flight is on while its TTL is) */
#define MB_HOUR      0x24  /* u32: time-of-day step (payload) */
#define MB_TP_TICK   0x28  /* u64: system tick (cntpct) of the last map change sent (payload) */
#define MB_FLY_ACTOR 0x30  /* u64 (payload) */
#define MB_FLY_TICK  0x38  /* u32: MB_ALIVE at the flight's last step (payload) */
#define MB_TARGET    0x40  /* float[3] (payload) */
#define MB_STATUS    0x4c  /* u32: last command's outcome (payload), for checking with a memory viewer */
#define MB_ALIVE     0x50  /* u32: Link updates seen (payload) */
#define MB_RUPEES    0x54  /* u32: rupees to keep (cheat: what the wallet holds) */
#define MB_TTL       0x58  /* u8 x8: cheats set them each tick; the payload counts them all down per Link update: the */
#define MB_TTL_SPEED 0x58  /*   feature is on while its counter is above zero (off ~1 s after the cheat) */
#define MB_TTL_FLY   0x59
#define MB_TTL_LIFE  0x5a
#define MB_TTL_RUPEE 0x5b
#define MB_TV_TTL    0x5c  /*   a destination cheat (with MB_TV_KEY) */
#define MB_AGE_TTL   0x5d  /*   the age switch cheat */
#define MB_TV_KEY    0x60  /* u8: the destination cheat's number, 1.. (cheat) */
#define MB_TV_DONE   0x61  /* u8: the destination last taken (payload; 0 again once MB_TV_TTL is out) */
#define MB_AGE_DONE  0x62  /* u8: the age switch taken in this activation (payload; 0 again once MB_AGE_TTL is out) */
#define MB_DEST      0x80  /* the destination cheat's strings: */
#define MB_BANC_C    0x80  /*   char[32] child map ("" none) */
#define MB_BANC_A    0xa0  /*   char[32] adult map ("" none) */
#define MB_START     0xc0  /*   char[48] start point */
#define MB_BOOT      0xf0  /*   char[48] arrival event */

#define MB_ITEMS     0x120 /* items cheat: [u8 count][name\0]... ended by a 0 count; up to 0x200 bytes */
#define MB_AE_TTL    0x320 /* u8: the all-equipment cheats set it each tick; allequip.c counts it down per Link update */
#define MB_AE_STATE  0x324 /* u32: all equipment given in this activation (allequip.c; 0 again once the TTL is out) */
#define MB_SENT      0x330 /* a copy of MB_DEST..MB_ITEMS as sent (payload: the event reads the names after the request, */
                           /*   and the cheat may change MB_DEST meanwhile) */
#define MB_EVNAME    0x3d0 /* char[24]: "Dm_SY_BancChangeGo", the travel event (written by the destination cheats) */
#define MB_SIZE      0x3e8 /* (the mailbox takes (MB_SIZE rounded up to 0x100) at the end of the page: still 0x400) */
#define CMD_TRAVEL 1   /* (MB_STATUS only: travel and the age switch go by MB_TV_TTL and MB_AGE_TTL, no command) */
#define CMD_AGE    2
#define CMD_TIME   3
#define CMD_FLY    4   /* (no longer used) */
#define CMD_ITEMS  5
#endif
