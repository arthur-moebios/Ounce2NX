/* The cave's entry points. Each replaces one game instruction with a branch here and ends by doing what that
   instruction did. */
#include "mb.h"
    .section .entry, "ax"
    .global zc_hook

/* main+0x2c2172c (f_82c415e0, Link's update; was: tbnz w8, #1, main+0x2c21748). x19 the actor. Every register the
   payload may change is kept: x0-x17 and x30 (C keeps x19-x29 and d8-d15, and is built with x18 fixed). The flags and
   the other SIMD registers are not live here: every path to this point either sets none of them or passes a call
   (0x2c216dc, 0x2c21874), the function takes no SIMD arguments, and both ways on set or call before reading them. */
zc_hook:
    sub     sp, sp, #0xa0
    stp     x0, x1, [sp, #0x00]
    stp     x2, x3, [sp, #0x10]
    stp     x4, x5, [sp, #0x20]
    stp     x6, x7, [sp, #0x30]
    stp     x8, x9, [sp, #0x40]
    stp     x10, x11, [sp, #0x50]
    stp     x12, x13, [sp, #0x60]
    stp     x14, x15, [sp, #0x70]
    stp     x16, x17, [sp, #0x80]
    str     x30, [sp, #0x90]
    mov     x0, x19
    bl      zc_main
    ldr     x30, [sp, #0x90]
    ldp     x16, x17, [sp, #0x80]
    ldp     x14, x15, [sp, #0x70]
    ldp     x12, x13, [sp, #0x60]
    ldp     x10, x11, [sp, #0x50]
    ldp     x8, x9, [sp, #0x40]
    ldp     x6, x7, [sp, #0x30]
    ldp     x4, x5, [sp, #0x20]
    ldp     x2, x3, [sp, #0x10]
    ldp     x0, x1, [sp, #0x00]
    add     sp, sp, #0xa0
    tbnz    w8, #1, 1f
    b       g_move_go          /* main+0x2c21730 */
1:  b       g_move_skip        /* main+0x2c21748 */

/* main+0x935428 and main+0x9354e0 (f_809552f0, the move Link's walk, run and swim go through; was: mov w9, #60.0f,
   which the next instruction moves to s1). x0 the controller, s0 its forward speed in metres a frame. Link's is scaled
   by the mailbox's factor while the payload names his controller there, and only up to 0.25 a frame (15 m/s, as
   Hookshot: a ledge climb's speed is left alone). x9, s1 and the flags are free here (set again before any read). */
.macro SPEED back
    ldr     x9, MBPTR
    cbz     x9, 1f
    ldr     x9, [x9, #MB_CTRL]
    cmp     x9, x0
    b.ne    1f
    fmov    w9, s0
    ubfx    w9, w9, #20, #11
    cmp     w9, #0x3e8
    b.hi    1f
    ldr     x9, MBPTR
    ldr     s1, [x9, #MB_SPEED]
    fmul    s0, s0, s1
1:  mov     w9, #0x42700000
    b       \back
.endm
    .section .mod_speed, "ax"
    .global zc_speed1, zc_speed2
zc_speed1:
    SPEED   g_speed1_back
zc_speed2:
    SPEED   g_speed2_back

/* main+0x2c21724 (f_82c415e0, Link's update, two instructions before zc_hook's site, on every path to it; was:
   mov w28, #0xc4), for the all-equipment block (allequip.c), which needs no core. Only x8 and x10 are kept: this is
   the straight run from the join at main+0x2c2171c, whose only ways in (the whole text checked: main+0x2c216e8,
   main+0x2c21880 and the fall-through from main+0x2c21714/0x2c21710) are two right after a call (bl main+0xcff340 at
   main+0x2c216dc and main+0x2c21874) and one without; so after the join the game can count only on what it sets after
   those calls (x10, and w8 at main+0x2c2171c) and on what a call keeps (x19-x29, d8-d15, sp): x0-x7, x9, x11-x17,
   x30, the flags and the other SIMD registers hold nothing it reads. (teste/teste-estatico.py checks these words.) */
    .section .ae_entry, "ax"
    .global ae_hook
ae_hook:
    stp     x8, x10, [sp, #-16]!
    mov     x0, x19
    bl      ae_main
    ldp     x8, x10, [sp], #16
    mov     w28, #0xc4
    b       g_ae_back          /* main+0x2c21728 */

    .section .ae_mbptr, "aw"
    .global AE_MBPTR
    .balign 8
AE_MBPTR:
    .quad   0

    .section .mbptr, "aw"
    .global MBPTR
    .balign 8
MBPTR:
    .quad   0
