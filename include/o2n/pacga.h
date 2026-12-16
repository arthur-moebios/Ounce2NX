#pragma once

/*
 * PACGA for the Switch 1's CPU (o2n/rewrite.h, site kind pacga).
 *
 * The Switch 2's SDK signs a saved context (setjmp's, for one) with
 * PACGA and compares the code when it goes back to it; a code that does not
 * match stops the game. The Switch 1's ARMv8.0 CPU has no PACGA, so the
 * rewrite sends each one to o2n_pacga. Its codes are not the Switch 2's
 * (that key is the hardware's), but they only need to agree with each other
 * within one run: the same data and modifier give the same code, and a
 * change to either gives another one.
 */

#include <stdint.h>

/* The key, set once before the game's threads start. All threads and
 * modules share it; changing it while contexts signed with it are alive
 * would make them fail their check. */
void o2n_pacga_set_key(uint64_t low, uint64_t high);

/* PACGA's result for data and modifier with that key. Called from the
 * rewrite's stubs on game threads: general registers only, no libc. */
uint64_t o2n_pacga(uint64_t data, uint64_t modifier);

/* SipHash-2-4 of the two words (16 bytes, little endian) with the key,
 * its upper 32 bits in the upper 32 bits of the result, the lower ones
 * zero, as PACGA puts them. For the host tests. */
uint64_t o2n_pacga_with_key(uint64_t data, uint64_t modifier, uint64_t low, uint64_t high);
