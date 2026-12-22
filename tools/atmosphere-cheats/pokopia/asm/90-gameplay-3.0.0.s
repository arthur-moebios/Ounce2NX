// Pokopia 3.0.0 (main 24b7f279...): gameplay options, all off by default. Offline play only.
// Source of patches/90-gameplay-3.0.0.ini: run scripts/o2n_cave.py after a change.
//
// The sites and what each register holds come from two MIT-licensed mods for
// game version 2.0.1 (76a489f3...); for 3.0.0 each site was found again by its
// instructions and the code around it (the 2.0.1 source is asm/90-gameplay.s):
//   Modtopia's run_speed, gathering_boost and instant_text
//     (github.com/Dittobyte/modtopia, (c) 2026 The Modtopia contributors)
//   PokoCraft (github.com/MelianLuthien/pokocraft, (c) 2026 MelianLuthien)
// There they are hooks in C; here the same change is made by game code.
// Only caller-saved registers that the game writes again before reading.

//! base = 0xc00
//! option = run:game on Running speed: Game's
//! option = run:x125 off Running speed: 1.25x
//! option = run:x150 off Running speed: 1.5x
//! option = run:x200 off Running speed: 2x
//! patch = @run:x125 main+0x75b3c0 0x1e20400a b:{run_x125} running speed, in s0
//! patch = @run:x150 main+0x75b3c0 0x1e20400a b:{run_x150} running speed, in s0
//! patch = @run:x200 main+0x75b3c0 0x1e20400a b:{run_x200} running speed, in s0
//! option = drops:game on Gathered materials: Game's
//! option = drops:x2 off Gathered materials: 2x
//! option = drops:x3 off Gathered materials: 3x
//! patch = @drops:x2 main+0x823fa4 0xb9400268 b:{drops_x2} rolled drops, at the exit
//! patch = @drops:x3 main+0x823fa4 0xb9400268 b:{drops_x3} rolled drops, at the exit
//! option = text:game on Dialogue text: Game's speed
//! option = text:instant off Dialogue text: At once
//! patch = @text:instant main+0xf8b254 0xbd020260 b:{text_instant} characters a frame, in s0
//! option = craft:game on Crafting: Game's rules
//! option = craft:keep off Crafting: Keeps your materials
//! option = craft:free off Crafting: Needs no materials
//! note = craft:keep You need the materials, but they are not used up
//! patch = @craft:keep main+0x7d7020 0xd503237f 0x52800002 no ingredients to take: mov w2,#0 (was pacibsp)
//! patch = @craft:keep main+0x7d5e3c 0x360024c0 0xd503201f cost always paid: nop
//! patch = @craft:keep main+0x7d5b98 0xaa0003e8 b:{craft_avail} a valid recipe has its materials
//! patch = @craft:free main+0x7d7020 0xd503237f 0x52800002 no ingredients to take: mov w2,#0 (was pacibsp)
//! patch = @craft:free main+0x7d5e3c 0x360024c0 0xd503201f cost always paid: nop
//! patch = @craft:free main+0x7d5b98 0xaa0003e8 b:{craft_avail} a valid recipe has its materials
//! patch = @craft:free main+0xfe9fd4 0x340001a0 0x1400000d fill the recipe without materials: b
//! patch = @craft:free main+0xfea020 0x13003c16 b:{craft_qty} up to 99 when the bag allows 0

    .text
    .global run_x125, run_x150, run_x200, drops_x2, drops_x3
    .global text_instant, craft_avail, craft_qty

// Player::MoveSpeed+0xa78: s0 the speed just asked for, w26 2 when it is the
// running one (1: walking). The game compares s0 next, so flags are free.
.macro RUN name, factor
    .p2align 4
\name:
    cmp     w26, #2
    b.ne    1f
    fmov    s10, #\factor
    fmul    s0, s0, s10
1:  fmov    s10, s0                 // as the game
    b       main_75b3c4
.endm
    RUN run_x125, 1.25
    RUN run_x150, 1.5
    RUN run_x200, 2.0

// Drops::Roll+0x46c, its exit: x20 up to four stacks of 16 bytes with the
// count a byte at +0xc, [x19] how many are filled. Counts stop at 255.
.macro DROPS name, factor
    .p2align 4
\name:
    ldr     w8, [x19]
    cbz     x20, 3f
    cmp     w8, #4
    b.hi    3f
    cbz     w8, 3f
    mov     w9, #\factor
    mov     w10, #255
    add     x11, x20, #0xc
1:  ldrb    w12, [x11]
    mul     w12, w12, w9
    cmp     w12, w10
    csel    w12, w12, w10, lo
    strb    w12, [x11], #16
    subs    w8, w8, #1
    b.ne    1b
    ldr     w8, [x19]               // as the game
3:  b       main_823fa8
.endm
    DROPS drops_x2, 2
    DROPS drops_x3, 3

// Message::UpdateSpeed+0x150: s0 the characters to show this frame; 0 is a
// paused text and stays 0.
    .p2align 4
text_instant:
    fcmp    s0, #0.0
    b.le    1f
    movz    w8, #0x447a, lsl #16    // 1000.0
    fmov    s0, w8
1:  str     s0, [x19, #0x200]       // as the game
    b       main_f8b258

// main+0x7d5b98: w0 the recipe's item, x0's high half 1 when its materials
// are there. The game goes on with w8 = item, w2 = that flag.
    .p2align 4
craft_avail:
    mov     x8, x0                  // as the game
    lsr     x2, x0, #32             // as the game
    cbnz    w2, 1f
    sub     w9, w8, #1
    and     w9, w9, #0xffff
    cmp     w9, #0x5db
    cset    w2, lo
1:  b       main_7d5ba0

// main+0xfea020: w0 how many the bag allows.
    .p2align 4
craft_qty:
    cbnz    w0, 1f
    mov     w0, #99
1:  sxth    w22, w0                 // as the game
    b       main_fea024
