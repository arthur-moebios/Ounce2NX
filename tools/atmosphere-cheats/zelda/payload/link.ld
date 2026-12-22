/* Main offsets (Hookshot's guest address - 0x80020000), checked against the flat main image by test-payload.py. */
ENTRY(zc_hook)
CAVE = 0x3c461e0;
ev_make_arg = 0xd79f10; ev_request = 0xd7a820; ev_set_link = 0x2bc440; ev_release_link = 0x20b6f0;
gd_get_bool = 0x20d9c0; gd_set_bool = 0x682b20; wm_set_time = 0x34522d0; cct_change_position = 0x6b2530;
pouch_edit = 0x28b4a70; pouch_count = 0x5963e0;
SLOT_GAMEDATA = 0x4c7e180; SLOT_EVENTMGR = 0x4c7e090; SLOT_WORLD = 0x4c7e898; SLOT_CAMERA = 0x4c86bc0;
SLOT_POUCH = 0x4c7e0d0; SLOT_STATE = 0x4c7e2a8; SLOT_ACTORDB = 0x4e96888; SLOT_ACTORINFO = 0x4e6c060;
SLOT_POUCHMGR = 0x4e78e28;
VT_ACTOR = 0x4b25e18; VT_PLAYER = 0x4b4c460; VT_CTRL = 0x4c34f10; VT_VIEW = 0x4bf8a88; VT_LINK = 0x4974b20;
S_SCRIPT = 0x3eea6d8; S_NEXTBANC = 0x3da3ccd; S_NEXTSTART = 0x3ce488e; S_BOOTEVENT = 0x3cf0912;
S_CHECKAIR = 0x3d3d6e5;
g_ae_back = 0x2c21728; AE_STRBASE = 0x3c40000; AE_PREFIX = 0x3dffedd; AE_LIST = 0x484c100;
g_move_go = 0x2c21730; g_move_skip = 0x2c21748; g_speed1_back = 0x93542c; g_speed2_back = 0x9354e4;
/* The core first (three install cheats), then each module where its own cheat writes it. All of it must end before
   the main's read-only data at 0x3c47000 (the text's padding, zeros in the file). */
SECTIONS {
    . = CAVE;
    .core : { entry.o(.entry) core.o(.text*) core.o(.rodata*) . = ALIGN(8); entry.o(.mbptr) . = ALIGN(8); }
    .mod_speed : { entry.o(.mod_speed) . = ALIGN(8); }
    .mod_time : { mod_time.o(.mod_time) mod_time.o(.rodata*) . = ALIGN(8); }
    .mod_items : { mod_items.o(.mod_items) mod_items.o(.rodata*) . = ALIGN(8); }
    .mod_life : { mod_life.o(.mod_life) mod_life.o(.rodata*) . = ALIGN(8); }
    .mod_rupee : { mod_rupee.o(.mod_rupee) mod_rupee.o(.rodata*) . = ALIGN(8); }
    .mod_fly : { mod_fly.o(.mod_fly) mod_fly.o(.rodata*) . = ALIGN(8); }
    /* the all-equipment block and its mailbox pointer (its list, AE_LIST, is gerar-cheat.py's, after the rodata) */
    .allequip : { entry.o(.ae_entry) allequip.o(.text*) allequip.o(.rodata*) . = ALIGN(8); entry.o(.ae_mbptr) . = ALIGN(8); }
    ASSERT(. <= 0x3c47000, "the payload does not fit in the cave")
    /DISCARD/ : { *(.text*) *(.data*) *(.bss*) *(.comment) *(.note*) *(.eh_frame*) }
}
