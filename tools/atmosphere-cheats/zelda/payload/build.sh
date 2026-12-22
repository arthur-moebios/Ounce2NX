#!/bin/sh
# Builds payload.bin (the cave's bytes from main+0x3c461e0) and payload.map
set -e
cd "$(dirname "$0")"
CC=aarch64-linux-gnu-gcc
FL="${EXTRA} -Os -march=armv8-a -mno-outline-atomics -ffreestanding -fno-builtin -fno-pic -fno-pie -mcmodel=small -ffixed-x18 -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -fomit-frame-pointer -fno-tree-loop-distribute-patterns -fno-math-errno -fno-jump-tables -Wall -Wextra -Wno-unused-parameter"
for f in core mod_time mod_items mod_life mod_rupee mod_fly allequip; do $CC $FL -c $f.c -o $f.o; done
$CC $FL -c entry.S -o entry.o
$CC -nostdlib -static -no-pie -Wl,-T,link.ld -Wl,--build-id=none -Wl,-Map,payload.map entry.o core.o mod_time.o mod_items.o mod_life.o mod_rupee.o mod_fly.o allequip.o -o payload.elf
aarch64-linux-gnu-objcopy -O binary payload.elf payload.bin
aarch64-linux-gnu-objdump -d payload.elf > payload.dis
# no data or bss, nothing outside .text, no v8-v15 above 64 bits, no call outside the game's functions
aarch64-linux-gnu-readelf -SW payload.elf | grep -E ' \.(data|bss|text|rodata)' && { echo "data/bss present"; exit 1; } || true
grep -E '\b(q|v)(8|9|1[0-5])\b' payload.dis | grep -v 'zc_hook' && { echo "v8-v15 used as vectors"; exit 1; } || true
aarch64-linux-gnu-nm -n payload.elf | grep -E ' [Tt] ' > payload.syms
aarch64-linux-gnu-readelf -SW payload.elf | grep -E ' \.(core|mod_|allequip)'
ls -l payload.bin
python3 -I mkjson.py
