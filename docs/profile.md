# Game profiles

A game profile holds everything specific to one game: its name, title ID,
the update it is made for, and its patches and settings rows. Each is a
folder in `games/`:

```
games/<folder>/
├─ README.md          the game's page: its update and settings (optional)
├─ profile.ini        name, title ID, version, memory, settings defaults
├─ patches/*.ini      patches and option sets, read in name order
├─ asm/*.s            cave code, turned into patches/*.ini (optional)
├─ custom_shaders/    replacement shaders (optional)
├─ local.ini          your paths (git-ignored)
└─ copied.json        what the desktop app copied (git-ignored)
```

The files read as one: `profile.ini`, then `patches/*.ini` in name order,
then `local.ini`. A key in the wrong file stops the tools with the file and
line.

## A new profile

The desktop app makes no profiles: a game needs patches made for it. By
hand:

```bash
python3 -I scripts/pack-game.py new <dump>/updates/<version>/exefs "<Name>" <folder>
```

This writes `profile.ini` with a new title ID and `local.ini` with the dump
path. A new profile has no patches: whether the game runs is up to the
runtime.

## local.ini

Your own paths, never committed. Copy `games/local.ini.template` to
`games/<folder>/local.ini` and fill in what you need:

| Key | Meaning |
|---|---|
| `exefs` | the dump's `exefs` folder; the `romfs` folder beside it is used too |
| `icon` | the home-screen icon: a 256x256 baseline JPEG, at most 128 KiB |
| `shader_pack` | the game's shader pack |
| `movie_pack` | the game's movie pack |
| `dlc` | a folder with the game's DLC, when they are not in `dlc/` of the dump folder |
| `dlc_off` | the IDs of the DLC not to copy, separated by spaces |
| `handheld_clocks`, `movie_size`, `movie_fps` | from older desktop apps, no longer read |

The dump must be the update the profile is made for. Its modules are
compared with the profile's `module_id` lines, and another update is
refused.

## Title keys

These go into the title (NSP). After a change, build and install it again.

| Key | Meaning |
|---|---|
| `name` | the home-screen name |
| `folder` | the game's folder on the SD card (letters, digits, `._-`) |
| `title_id` | the title's ID, `0100xxxxxxxxx000`. Keep it: save data follows it |
| `version` | the update the patches are made for (`0` for the base game) |
| `module_id` | `<module> <build ID>`: the code the patches are made for |
| `author`, `display_version` | shown in the title's details |
| `game_version` | the game's own name of that update (`1.1.1`), shown in the desktop app |
| `experimental = 1` | a profile still being made: the desktop app lists it only when asked |
| `overclocking = required` | the game needs the console overclocked to play well; the desktop app lists it apart (default `not_required`) |
| `save_size`, `save_journal_size` | save data sizes in bytes |
| `temporary_storage_size` | nn::fs temporary storage size in bytes, for a game that mounts it (see below) |

## Game keys

Everything else goes to the console in `game.ini` (`sdftp.py push-ini`, no
new title needed). A key `sdftp.py` does not know stops the write, so none
is left out:

- memory: `memory = lazy | real`, `lazy_heap_mib`, `lazy_chunk_kib`;
- settings defaults: `render`, `dynamic_floor`, `texture_size`,
  `performance_profile` and the like, as in `config/settings.ini.example`;
- patches, options, scene sizes and shader swaps;
- GPU and memory switches: [engine-switches.md](engine-switches.md).

The profiles in `games/` show them in use, each with a comment. Some of
the GPU and timing keys:

| Key | What it does |
|---|---|
| `gpu_render_condition = on \| off \| draws` | the game's occlusion tests reach the GPU, so hidden objects are not drawn (default `on`; `draws`: see [Conditional rendering](#conditional-rendering)) |
| `gpu_gs_fold = on \| off` | geometry shaders that only copy a triangle into several layers, such as a shadow map's, run as plain draws, which is much faster (default `on`). It uses the list `shaders.gsfold` the shader build writes next to the pack |
| `present_pacing = on \| off` | the game starts its next frame later when it would only wait for the screen, so input shows up sooner (default `off`) |
| `gpu_swapchain_images = game \| 2 \| 3 \| 4` | how many screen images the game gets (default `game`, its own count). Fewer means less input lag, and a late frame shows the last picture once more |
| `gpu_skip = <key> ...` | the draws and dispatches that use one of the listed shaders (16-digit keys, up to 64, over as many lines as needed) are left out; so are the mesh draws whose mesh or task shader is listed. Made for finding which shader draws what, it also takes out a costly effect a game can do without |
| `gpu_skip_shadow = off \| on \| <size> ...` | the draws into shadow maps are left out, so objects cast no shadows (default `off`). A shadow map here is a square depth-only render target, 512 pixels or more a side with `on`, or of one of up to 4 sizes given (64 to 8192). The game's clears of it still run, so what samples it sees no shadow. A game may have other square depth-only targets (depth for water or reflections): give the shadow map's size to keep those |
| `nvn_command_min = 512 \| 1024 \| 2048 \| 4096 \| 8192` | the smallest piece of command memory the game asks for at a time (default `512`) |
| `frame_steps = <module>+0x<offset> 0x<word> x<n> [max<k>]` | at a frame limit below the game's own rate, the game runs several steps of play in each frame instead of drawing frames nobody sees. It needs a hook in the game's code and changes the order of the game's logic, so it can stop a game mode; no profile uses it now (Mario Tennis Fever's frames not shown run the game's logic only instead) |

## Patches

A patch replaces one 32-bit word in the game's code or read-only data. The
old word is checked first; a mismatch stops the boot with the reason.

```
patch = <module>+0x<offset> 0x<old word> 0x<new word> [note]
```

`<module>` is `main`, `rtld`, `sdk`, `subsdk0` to `subsdk9`, or `nro<n>` for
a module the game loads later. Code that does not fit in place goes into the
code cave, module `cave`:

```
patch = main+0x<offset> 0x<old word> b:cave+0x<offset> [note]
patch = cave+0x<offset> 0x0 0x<new word> [note]
```

Longer cave code is written as `asm/<name>.s` and turned into
`patches/<name>.ini` with `scripts/o2n_cave.py`. `make check-cave` checks
that the two match.

```bash
python3 -I scripts/o2n_cave.py games/<folder>/asm/<name>.s
```

## The environment map's faces

A game that draws the scene around the camera into a small cube map, one face
a frame (for reflections and ambient light), pays a whole scene pass for each
face. `cube_faces` names an instruction that runs once a frame for each map
being made, after the game read how many more faces to draw now (`w<a>`) and
how many are drawn (`w<b>`); `w<c>` is the map's place in the list and
`x<d>` the list's address (a game can have a list for each of its scenes).
The four registers must differ.

```
cube_faces = <module>+0x<offset> 0x<word there> w<a> w<b> w<c> x<d> [note]
```

The frame pacing summaries then say how many faces the game draws a frame
and what a face costs in GPU time, measured against the frame next to it.
Without the line nothing is hooked.

With `gpu_probe_every = <n>` (1 to 60; 1, the default, leaves the game's
answer as it is) the runtime sets `w<a>` to 0 in all but every n-th frame.
The game then makes no camera and no draws for the map that frame and goes
on with the same face later, so reflections and ambient light follow the
camera later: a map of six faces takes about n times as long. A whole map at
once (a scene change, a warp) and the first two maps of a new place stay as
the game does them. The place must be one where 0 means "nothing this time"
to the game's code. On battery, where the GPU is the bottleneck, this trades
a slower environment map for shorter frames.

```
gpu_probe_every = 4
gpu_probe_every = 4 alternate
```

`alternate` turns it off and on with the frame pacing summaries, so one run
compares both. The summaries say what a face costs and what was saved.

## Options

An option is a row in the settings app that turns patches on or off:

```
option = <name> <on|off> <Label>
patch = @<name> main+0x<offset> 0x<old word> 0x<new word> [note]
```

A name `<group>:<value>` makes the option one choice of a row, and a label
`<Row>: <Choice>` names both. At most one choice of a group is on:

```
option = shadow:full off Shadow map: 2048 (the game's)
option = shadow:half off Shadow map: 1024
option = shadow:off on Shadow map: Off
```

A choice can also turn on the runtime's FXAA. A game that anti-aliases
with DLSS gets none on the Switch 1, because the runtime's DLSS stand-in
reads no motion vectors. With this line the stand-in runs FXAA on the scene
before it upscales it, while that choice is on:

```
option = aa:fxaa on Anti-aliasing: Forced FXAA
option = aa:off off Anti-aliasing: Off
scene_fxaa = @aa:fxaa on
```

If the game also has an anti-aliasing pass of its own, patch it off in the
same choice, so the two don't both run.

## Large pools the game uses only a part of

With lazy memory, a memory pool gets its memory only where the game
touches it. But when the game asks for a pool's GPU address, the pool gets
one GPU block over all of it, and the kernel then keeps every page of the
pool mapped, used or not. A game that asks for the address of a large pool
it fills only partly (a terrain pool of 202 MiB with 59 MiB used, say) pays
for the whole pool. This line gives pools over lazy memory of at least that
many MiB GPU blocks only where the game uses them, as shader code pools
get:

```
gpu_pool_parts = 64
```

The address the game gets is made up, and the runtime moves it to the
partial blocks wherever the game passes it to a command. The value is 16
to 4096 (MiB). Without the line, such pools get the whole-pool block, as
before. Use it when the memory status lines show a large pool mapped in
lazy memory that the game uses only a part of, and the game runs short of
memory.

## Buffers whose window finds no room

The runtime gives a pool's buffers GPU memory in 2 MiB windows of lazy
memory, and keeps `gpu_map_headroom_mib` (128 MiB by default) free for the
game's own heap. When a window would cut into that, it is refused, and
every buffer in it reads a stand-in block for its life: a few small
buffers can then draw large black or wrong areas. This line gives such a
buffer a GPU block of its own, over only the 256 KiB pieces it lies in,
while that many MiB stay free:

```
gpu_map_buffer_headroom_mib = 64
```

The block is tried after the window's own reclaim pass, at most 256 are
made, and a status line counts the blocks made and refused. The value is 0
to 1024 (MiB); 0, or no line, keeps the stand-in, as before. Use it when the
log shows a pool's window refused with some memory still free, and the
game draws black or garbage areas from then on.

## Shader cache invalidations

When the runtime writes a compute shader's constants again (a slot of its
constant ring the GPU may have read before), it invalidates the GPU's shader
caches. deko3d's invalidation drops the instruction cache with the data
caches, so the shaders after it are fetched from memory again. A game with
many compute dispatches whose constants change may run its compute work a
little faster with this line, which keeps the instruction cache unless
shader code was uploaded since the queue's last full invalidation:

```
gpu_data_invalidate = on
```

`alternate` switches it with every frame pacing summary in the log, which
also counts the invalidations, so one run can compare both. The game's own
barriers are not changed. Without the line, or with `off`, every
invalidation drops the instruction cache, as before.

## Pictures the game reads back

The game's CPU-cached memory pools are uncached for the CPU where the GPU
uses them (`gpu_cached_pools`), so a game that copies a picture into a pool
and then reads it on the CPU, to pack a save's screenshot for example, reads
each byte from memory. That can take a worker thread a second or more, and
frames that wait for it stall. With this line, a CPU-cached pool that one
texture copy of 1 MiB or more fills is made cached for the CPU once the
thread that recorded the copy has waited for the queue (`nvnQueueFinish`):

```
gpu_readback_cached = on
```

It stays cached until the game ends the pool or copies into it again. GPU
writes into the pool other than such a copy are not followed, so a game that
uses one pool for both must leave this off. When the game ends such a pool,
the log says how long it stood and how much CPU time its thread spent (up
to 24 lines).
Without the line, or with `off`, the pool stays uncached and nothing is
followed or logged, as before.

## Compute passes in fewer frames

Some games make a map every frame in two parts: a few compute passes that
make something never seen itself and that changes slowly, then the passes
that make what the picture reads from it. Zelda: Ocarina of Time moves its
low mist that way: five passes make the mist's velocity, two more move the
mist along it. When the frame pacing summaries show such passes costly,
these lines run the first part in one frame of two (`on`) or of four
(`quarter`), and the rest still in every frame:

```
gpu_flow_half = quarter
gpu_flow_half_shaders = <key> <key> <key> <key> <key>
```

List the compute shaders' keys (at most 8) in the order the game dispatches
them; the lines add up. A round is left out only if its first shader comes
first and the others follow in order on the same queue; anything else runs
as the game recorded it. The effect follows what moves more slowly, so
check it in play. Without the lines, or with `gpu_flow_half = off`, every
pass runs in every frame, as before.

## Fewer lights a pixel

Some games light the picture with clustered lights: the screen is cut into
clusters, each with a list of the lights that reach it, and a pixel shader
loops over its cluster's list up to a limit in a uniform buffer. Zelda:
Ocarina of Time does, and those pixel shaders are the dearest of its colour
pass. These lines cap the loop at a few lights:

```
gpu_light_cap = 4
gpu_light_cap_offset = 0x710
```

`gpu_light_cap_offset` is where the limit is in the shaders' uniform buffer,
in bytes; the runtime finds the shaders whose code takes the minimum of the
light count and the constant there. The limit is lowered for the pass that
reads it and put back after it, so the game's own value is never lost.
Where more lights than the cap reach a spot, the rest go dark there.
`gpu_light_cap = count` changes nothing and logs, in each frame pacing
summary, how many draws have such a loop and the limits the game wrote, to
check the offset and choose a cap; `4 alternate` compares a cap of 4 with
none, a summary each. Without the lines, or with `gpu_light_cap = off`,
nothing changes.

## A smaller fog grid

Some games keep their fog in 3D textures and fill them on the compute queue
every frame, over the part of the textures a scale in their constants asks
for. Zelda: Ocarina of Time does, and those passes are among the dearest
of its frame. The runtime can write a smaller scale where the game keeps
it, so the game's own shaders fill, and read, fewer cells:

```
gpu_fog_grid = 50
gpu_fog_grid_cells = 128 72 96
gpu_fog_grid_fog = 2 24.xyw 32
gpu_fog_grid_env = 1 95.xyz 96
gpu_fog_grid_shaders = start <key> <key> <key> <key>
gpu_fog_grid_shaders = fill <key> <key> ...
gpu_fog_grid_shaders = after 0 <key> <key> <key>
```

`gpu_fog_grid` is the percentage of the game's grid kept each way, 50 to
90 (50 is a quarter of the cells in all, and the fog's edges look
coarser), or `alternate`: 70 and the game's own in turns, a frame pacing
summary each, to compare them. The other lines say where the grid is:

- `gpu_fog_grid_cells`: the textures' size in cells, each way.
- `gpu_fog_grid_fog` and `gpu_fog_grid_env`: the two uniform buffers that
  hold the scale, the one the filling shaders read and the one the shaders
  that sample the fog read, as the filling shaders have them: their compute
  slot, the 16-byte vector with the depth slices' near and far ends and
  power (and which components hold them, in that order), and the vector
  whose x, y and z are the scale. The two must name the same range, or the
  game's grid stays.
- `gpu_fog_grid_shaders`: the compute shaders that begin a frame's fill
  (`start`) and that fill after them (`fill`), and, with the slot they read
  the fog buffer from, shaders later in the frame that read it (`after`):
  if one reads another buffer than the volumes were filled from, the
  game's grid stays from then on. The lines add up, 16 keys each kind.

Environment buffers bound elsewhere in the frame get the same scale. The
runtime gives up, with a line in the log, if the game writes a scale with
GPU commands. Without the lines, or with `gpu_fog_grid = off`, nothing
changes.

## Mesh shaders

```
shader_mesh = on
```

builds the game's NVN2 task and mesh shaders (`tools/shaders/o2n_mesh.py`)
into its shader pack. The Switch 1 GPU has no mesh stage: the runtime runs
them as compute shaders and draws what they write. Without it (`off`, the
default) the pack has none of them, and the game's mesh draws do nothing.
Use it for a game whose extraction's `summary.txt` counts programs with a
mesh shader. Like `shader_host` and `shader_image`, the line is read only
by the shader pack build (`o2n_shbuild.py --profile`, and so the desktop
app's Shader pack step), never written to `game.ini`; another value stops
the build with the file and line.

## Event waits that never end

A game can make one GPU queue wait until an event holds an exact value that
another queue writes, such as a frame number. On a Switch 2 the queues run
side by side. On a Switch 1 they take turns on one GPU, and the writing
queue can already be at the next value before the waiting queue looks: the
wait then never ends and the picture stops for good. If a game stops and
the log's watchdog lines show a queue's last event wait for exactly a value
its event word has already passed, this line lets such a wait also end once
the event has reached or passed its value:

```
gpu_event_equal_wait = at_least
```

Use it only for such a game: a wait for an event to be cleared to 0 passes
at once with it.

`shader_mesh = indexed-vs` builds them too, and also, for each mesh shader
of triangles, an indexed pass-through vertex shader, which the runtime
draws with when `game.ini` has `gpu_mesh_indexed = on` (see below).

```
shader_mesh_direct = on
```

builds the mesh shaders so that they store their vertices and indices
straight into the buffers the runtime draws from, instead of into shared
memory first and copying them out at the end. The buffers hold the same
words, so the runtime and the vertex shaders do not change; a mesh shader
whose stores do not have the usual form keeps the copy. Use it for a game
whose mesh shaders cost much GPU time: in the fork, Ocarina of Time's
heaviest mesh shader went from 8.4 to 2.9 ms in a loading frame. Without
the line (`off`) the pack is as before; it does nothing without
`shader_mesh`.

## Mesh draws

A game whose pack has task and mesh shaders (`shader_mesh`, above) has its
mesh draws run by the runtime as compute work and a draw. These `game.ini`
lines change how; each is off by default, and a game draws right without
them.

```
gpu_mesh_indexed = on
```

Mesh draws of triangles are drawn indexed, through the indexed vertex
shader that `shader_mesh = indexed-vs` adds to the pack. The GPU then runs that
shader about once a vertex, not three times a triangle, which pays off in
a game that draws much of its scenery with mesh shaders. A mesh shader the
pack has no indexed vertex shader for (a pack built without
`indexed-vs`, or a shader with outputs of its own for each primitive) stays
unindexed.

```
gpu_mesh_task_args = on
```

In a mesh draw with a task shader, the task shader writes the mesh step's
dispatch and draw arguments itself, so the runtime's small fix-up shader
and one wait for the GPU between the two steps go away. The gain is small
(a dispatch and a wait a draw). The pack must have been built with tools
that have it (a pack built before draws nothing in those draws with this
on).

```
gpu_mesh_cull = on
```

If thin streaks or triangles fan out from the centre of the screen in a
game that draws with mesh shaders (often bright ones, smeared further by
the game's bloom), some mesh shader leaves vertices unwritten. The Switch 1
puts such a vertex (an all-zero or not finite position) at the screen's
centre. This line drops every primitive with such a vertex before it is
drawn; the frame pacing lines count the drops for each mesh shader. Each
mesh draw it checks costs a small dispatch and a wait, and shaders that
drop nothing for a while are checked less often.

```
gpu_mesh_cond = on
```

A game can draw under a condition (occlusion counters it wrote earlier).
Only the final draw of a mesh draw follows it: its task and mesh shaders
run whatever the condition says. With this line and `gpu_mesh_task_args =
on`, a task-fed mesh draw the condition rejects launches no mesh
workgroups. That pays off in a game whose mesh draws are mostly under
conditions. Without `gpu_mesh_task_args` it does nothing (the boot log
says so).

```
gpu_mesh_batch = on
gpu_mesh_batch_tasks = 0123456789abcdef fedcba9876543210
```

Alone, each mesh draw's compute steps run one after the other, with the
GPU idle between them. With `gpu_mesh_batch = on`, the steps of the mesh
draws of a stretch of a pass run together, ahead of that stretch's draws,
so a pass with many small mesh draws keeps the GPU busy. A batch ends at
anything that may change what its compute work reads (a barrier, a copy, a
dispatch, new render targets, a draw whose shaders write memory). Task-fed
mesh draws go in batches only with `gpu_mesh_task_args = on`; indirect mesh
draws always run alone. The frame pacing lines count the batches and what
ended them.

`gpu_mesh_batch_tasks` lists task shaders (16-digit keys, up to 32, over as
many lines as needed) that launch at most one mesh workgroup for each of
their threads. A batch keeps room for that many mesh workgroups of theirs;
another task shader's draw takes half the mesh output ring, so a batch
holds two at most. List only shaders you know to keep to that: what a
listed one launches past the room is left out. The keys above are
placeholders.

## Thread priorities after a graphics wait

Over a long session, a game's background threads could end up with a higher
priority than the game gave them, as high as the threads that draw each
frame. They then took CPU time from that work, and frames got slower. So
after a thread waits for the runtime's graphics helper, the runtime now
gives it back the priority the game gave it. While a background thread uses
the helper, it runs just above the game's main thread, so the main thread
never waits behind it.

If a game runs worse with this, this line in its profile brings back the
old behaviour:

```
caller_priority = current
```

## Textures the game writes after their init

The Switch 2 and the Switch 1 order the bytes inside each 512-byte block of
a tiled texture differently. The runtime converts a texture's data when the
game makes the texture and when the game flushes what it wrote. Some games
write a texture after making it and never flush it, since the Switch 2's GPU
reads through the CPU's caches; that data then reaches the GPU in the wrong
order. In Zelda: Ocarina of Time this showed as spikes and steps in the
ground and magenta blocks. If a game shows textures like that, this line
makes the runtime also convert a texture when a command binds it, a block
at a time, and only the blocks the game wrote since:

```
tex_bind_convert = on
```

It costs the graphics service thread some CPU time each frame for the
textures it watches, so leave it off where nothing looks wrong.

## Compute work no barrier waited for

NVN asks a game for a barrier between a dispatch and the draw or dispatch
that reads what it wrote. Some Switch 2 games leave it out and still look
right on a Switch 2. deko3d lets that work overlap, so the later draw can
run while the dispatch is still writing, and read what it has not written
yet. Zelda: Ocarina of Time draws its final picture right after the
dispatch that makes it, and without a wait the picture has stale or black
screen blocks with a staircase edge. If a game's picture shows blocks like
that, this line makes draws, event signals and fences wait for the compute
work before them that no barrier of the game's waited for:

```
gpu_compute_wait = draws
```

`on` also makes dispatches wait for the dispatches before them. That can
cost a lot: in Zelda it added about 80 waits a frame, and frames that had
stayed under 100 ms of GPU time took about 110, so try `draws` first.
`alternate` switches between `on` and `off` with every frame pacing summary
in the log, which shows how many waits were added. Without the line, or
with `off`, only the game's own barriers are sent, as before.

## Where a frame's GPU time goes

These diagnostic lines tell which pass a slow frame's GPU time goes to.
They are off by default, cost next to nothing while off, and only write to
the log; leave them out of a profile that is not being studied.

### Draw by draw

```
gpu_draw_timing = on
```

This is the settings app's "Per-draw GPU timing", from the profile; either
one turns it on. One frame in 150 gets a GPU timestamp before every draw on
the queue that presents, so those frames run slower. Each frame pacing
summary (every 600 frames) then lists the shader pairs and the passes that
took the most GPU time in those frames:

```
frame pacing: GPU time by draw (draw_timing): 4 frames timed draw by draw, GPU busy 41.20 ms a frame in them (their 2210 marks a frame slow them); 0 draws not timed, 0 sampled frames dropped so far; most first:
frame pacing:   1920x1080 1 colour (0x25) + depth #1: vs 8c1e0b7a44f2d913 ps 51f0c2d6e8a93b07: 6.10 ms a frame (14%), 212.0 draws (3.0 behind a wait: 0.42 ms), vertex 310k, pixel 1820k invocations a frame
...
frame pacing: GPU time by pass in those frames (each pass's draws, whatever their shaders; a compute shader's dispatches count as draws), most first; work outside them (clears, copies) 2.31 ms a frame:
frame pacing:   1920x1080 1 colour (0x25) + depth #1: 12.04 ms a frame (29%), 640.0 draws with 48 shader pairs, vertex 900k, pixel 4100k invocations a frame
frame pacing:     of them 3.0 draws behind a wait: 0.42 ms
```

(The numbers are made up; the shape of the lines is the runtime's.)

- The times are per frame, averaged over the timed frames, and the
  percentage is of the GPU's busy time in them. The timed frames are slower
  than the others, so compare the lines with each other, not with the
  frame time.
- A pass is named by its targets: size, colour targets and format (or
  `depth only`); `#n` tells apart the sets of the same shape in a frame
  (the first, the second, ...).
  A compute shader's dispatches count as draws of a pass of their own.
- Each draw's time is what it adds after the draws before it, as its
  timestamp is written once the work before it is done.
- `behind a wait`: draws that came right after a barrier that waits for the
  GPU (the game's, or one the runtime adds). Such a draw starts on an empty
  pipe, and its time holds the pipe filling again. Many waits in a pass
  that does little work point at the barriers, not at the shaders.
- `vertex` and `pixel` are the shaders' invocations: a pass with many pixel
  invocations for its size draws over the same pixels many times.

## Where a frame's GPU time goes

These diagnostic lines tell which pass a slow frame's GPU time goes to.
They are off by default, cost next to nothing while off, and only write to
the log; leave them out of a profile that is not being studied.

### Queue by queue

```
gpu_queue_times = on
```

The Switch 1 GPU runs one queue at a time and changes between the queues
with work every few milliseconds, in the middle of whatever they do. So a
pass of the queue that draws (queue 1) can take milliseconds that were
another queue's compute work, and a pass without a single draw can look
slow. With this line the readback frames get a GPU timestamp on every
queue wherever its work changes, and the log says, with the readback, whose
time it was. Readback frames need the `diagnostics` setting and
`gpu_readback = on`; they are the frames 300 and 1200 presents after the
game's first image, then every 600 from 3000 on, ten times.

```
NVN queue times: frame 1520: 1630 marks (0 not reached, 0 did not fit), all in ms of GPU time; queue 1 from its first to its last mark: 37.26. A stretch of queue 1 counts as another queue's turn where that queue made a mark in it, or, as a guess, from 2000 us on while it had work
NVN queue times: queue 1: 26.95 of its own work, 9.10 of other queues' turns in between (2.30 of them guessed): between submits 0.80, held at waits 0.41, finishing at the pass's end 1.20, clears 0.35, draws 22.60, dispatches 1.90, finishing at barriers 0.90
NVN queue times: queue 2: 8.70 of its own work, 0.40 of other queues' turns in between (0.00 of them guessed): held at waits 3.10, dispatches 8.20, finishing before a wait 0.50
NVN queue times:   pass 17 (0 draws, 0 dispatches): 4.20: other queues 3.95; its own: finishing at the pass's end 0.25
NVN queue times: queue 1's 6 passes without draws or dispatches: 7.10, 6.40 of it other queues' turns; 0 of the pass lines not shown
NVN queue times:   +12.40 queue 2 held 3.10 at the event 0x8f2a10040, in pass 15
NVN queue times:   +13.10 queue 2 3b51f0a9c2d48e17 120x68x1: 1.80 (2.05 from mark to mark; 1 dispatch(es))
```

(The numbers are made up; the shape of the lines is the runtime's.)

- A queue's line splits its time into its own work, by kind, and the other
  queues' turns that fell in between. Queue 1 lends its time to the others
  only where they left a mark in it, or, past 2 ms with no mark (a long
  dispatch), as a guess, counted apart.
- A pass line is shown for passes without draws or dispatches that took
  0.15 ms or more, and for any pass that held 0.3 ms or more of other
  queues' turns. Its `pass` number is the one of the readback lines
  (`NVN rb q1 pass <n> ...`) of the same frame.
- `held ... at the event`: a queue waiting for another queue's work (an
  event or sync); `+` times count from the frame's first mark.
- The other queues' dispatches of 0.05 ms or more are listed by compute
  shader and grid, so a heavy one can be found in the shader pack.
- Each mark that closes a group of dispatches, and each pass end, sits
  behind a barrier that waits for the work before it, so the frame runs a
  little slower than the ones around it.

## Copies and the 3D work around them

On the Switch 1 the runtime's graphics library sends a game's buffer and
texture copies to the GPU's copy engine, which runs beside the draws of the
same queue. Nothing orders the two, while a game written for Nintendo's
driver expects each copy to come after the draws recorded before it. If a game copies a target it has just
drawn or cleared (a depth prepass copied into the colour pass's depth
target, say) and the picture then shows missing geometry, flat silhouettes
or blocks that keep an older frame, this line puts a full GPU barrier before
each run of copies and another after it:

```
gpu_copy_barrier = on
```

Each run then costs two waits for the GPU to go idle, so leave it out for a
game that draws right without it. Without the line, or with
`gpu_copy_barrier = off`, copies are sent as before.

Those barriers order the draws and compute work only: the copy engine can
still finish a copy after the draws that read it. If blocks of the picture
still show an older frame (often while the camera moves, and right after a
camera cut), this line also fences each run of copies between the 3D engine
and the copy engine, and turns the barriers on with it:

```
gpu_copy_sync = on
```

It adds a wait for the GPU at both ends of every run, on top of the
barriers. Without the line, or with `gpu_copy_sync = off`, no fence is sent.

## Command memory of the game's queues

Some games submit a whole frame to a queue whose GPU first waits for an
event the game sets from the CPU, and the game sets it only once that
submit has returned. Everything in the frame then has to fit in the queue's
memory before the GPU can start on it. When it does not fit, the runtime's
graphics thread waits for a GPU that waits for the game, and the game hangs
or crashes. Two lines give the game's queues more room:

```
gpu_channel_entries = 32768
gpu_queue_memory = x8
```

`gpu_channel_entries` is the GPU channel's command list ring, in entries of
8 bytes (default `2048`, libnx's). A queue whose submission does not fit
gets it refused by the GPU driver; the log then shows "the GPU driver
refused a command submission". If the driver refuses a larger ring, the
runtime asks for half of it, down to 2048. The memory is the GPU driver's,
not the game's heap.

`gpu_queue_memory` sizes deko3d's own command memory of each queue from what
the game asks for: `x8` is 8 times that, at least the fixed size and at most
8 MiB (default `fixed`: 2 MiB for the first queue, 256 KiB for the others).
deko3d writes about 870 bytes there for each compute dispatch, so a frame
with many mesh draws can fill it, and the graphics service thread then
waits inside deko3d for that queue's GPU, with no game call answered. It
counts only for queues the game makes after it sized its heap
(`memory = lazy`), and comes out of the memory the game has left, so raise
it only as far as needed. The log's queue lines give the sizes.

## A frame larger than the command ring

The runtime replays a game's commands into a ring of 16 MiB for the first
queue (4 MiB for the others). When the ring is full, the graphics service
thread waits for the GPU to finish its oldest part. A game that submits a
frame larger than the ring behind a wait for an event, and then waits for
the service (a sync wait, say) before it sets that event, hangs there: the
service waits for the GPU, the GPU for the game, the game for the service.
This line lets the ring spill:

```
gpu_ring_spill = on
```

When the GPU has not passed the ring's next part in 250 ms, the commands go
on in blocks of 256 KiB made for the purpose, at most 128 a queue (32 MiB),
until it does. Blocks the GPU has passed go back once the ring has room
again. The log tells when a queue starts and stops spilling, and the stall
report counts the blocks. Without the line, or with `off`, the service
waits, as before.

## Conditional rendering

A game can make the GPU skip draws and clears unless two counters in memory
compare as it asks (`nvnCommandBufferSetRenderEnableConditional`), usually
the results of its occlusion tests. By default the runtime puts the
condition on the GPU when the game sets it and leaves it there until the
game ends it. Everything the runtime itself sends through the 3D engine in
between then follows the condition too, although NVN's conditional
rendering never covers it: the clears it makes for a `ClearTexture` of 3D
slices, and memory writes such as a `ClearBuffer`'s first 4 KiB, can be
skipped while the counters say no.

If a game uses conditional rendering and shows stale buffers, missing
clears or GPU faults that go away with `gpu_render_condition = off`, try:

```
gpu_render_condition = draws
```

The condition then goes on the GPU only around each of the game's draws and
clears, and is set back to always right after, so the runtime's own work
always runs. It costs two small commands per draw under a condition. Without
the line, or with `on`, the condition is held as before.

The GPU reads the two counters when the condition reaches it, but the
reports that write them land only when the work before them has finished.
A condition can then read last frame's counters: objects that should be
drawn are skipped, which shows as black or stale blocks that follow the
geometry. This line makes the first of the game's draws or clears under
each condition wait for all the work before it (OpenGL drivers for this GPU
wait the same way):

```
gpu_cond_wait = needed
```

- `on` waits before every condition. It is the safest and the slowest: in
  one game with about 250 conditions a frame it took frames from about 50
  to 71 ms.
- `needed` waits only when the counters may have been written since the
  queue's last wait: a report to one of them, the game's compute work, or a
  wait for a sync or an event (another queue's work).
- `stores` is `needed`, and also waits after a draw whose shaders write to
  memory, for a game whose shaders write the counters themselves.
- `off`, the default, never waits.

Any value but `off` also sets the condition around each draw, as
`gpu_render_condition = draws` does. Start with `needed`; if blocks still
flash, try `stores`, then `on`. The frame pacing summary in the log says
how many conditions waited and why.

## Temporary storage

Some games mount nn::fs temporary storage, a scratch save the console wipes
at each start of the system (Zelda: Ocarina of Time keeps a small file there
from its boot on). The console did not make it for an Ounce2NX title, and
such a game stops when its mount fails (error 2002-1002). The profile gives
its size, in bytes, a multiple of 0x4000:

```
temporary_storage_size = 0x1000000
```

It goes into the title's NACP, and `sdftp.py` writes it to `game.ini` as
`temporary_storage`; the runtime then makes the storage before the game
starts, if it is not there yet (Zelda writes about 144 KiB there, in a
storage of 0x1000000). Without the line nothing is made, as before.

## A memory budget for the game

Some games keep the scenes and resources they no longer use until little
memory is free, and drop them only then. With lazy memory the game is told
a Switch 2's memory totals, and what the runtime compresses or gives back
looks free to it, so such a game can fill the console's memory before it
ever drops anything. This line tells the game that no more is free than the
budget less what it maps itself (with MapPhysicalMemory, for its virtual
address memory), in MiB:

```
memory_game_budget_mib = 1856
```

Nothing is refused: past the budget the game is told none is free, and its
maps go on as before. The budget starts once the game has mapped 256 MiB
itself, after it has sized its heaps. Pick a budget a little above what one
scene needs, with room left for the runtime: Zelda: Ocarina of Time needs
some 1640 MiB for a scene and uses 1856. The log's "game memory" lines count
how often the game was told of less. Without the line, or with `0`, the
game is told all that looks free, as before. It does nothing with
`memory = real`.

## Used memory a game checks at boot

Some games check at boot how much memory they use, and stop when it is over
a limit of their own. With lazy memory the used memory they are told of
also holds the runtime's own (its code, tables and heap), which the game
has no idea of. Zelda: Ocarina of Time stops (svcBreak in its SDK) once the
used memory it is told of passes about 250 MiB, and a runtime that held a
few MiB more than before took it over. This line has the used and the total
memory the game is told of both lowered by that many MiB, 0 to 64, so the
free memory it sees, which games size their heaps from, stays the same:

```
memory_used_trim_mib = 8
```

The log's `game GetInfo 7` and `22` lines show the used memory the game was
first told of. Without the line, or with `0`, nothing changes. It does
nothing with `memory = real`.

## Used memory a game checks at boot

Some games check at boot how much memory they use, and stop when it is over
a limit of their own. With lazy memory the used memory they are told of
also holds the runtime's own (its code, tables and heap), which the game
has no idea of. Zelda: Ocarina of Time stops (svcBreak in its
SDK) once the used memory it is told of passes about 250 MiB. With this line
the runtime measures its own use before the game loads and leaves it out of
both the used and the total memory the game is told of, so the game sees
only its own use, as on a Switch 2, and the free memory it sees, which games
size their heaps from, stays the same:

```
memory_hide_runtime = on
```

The boot log then says how much was left out. Without the line, or with
`off`, the game is told the process's totals, as before. It does nothing
with `memory = real`.

Some games mark a target "already cleared" with a report of 0 and guard
its next clear with a condition on that mark. When the same submit has
already written such a mark, and the value the condition compares it with
is 0 as well, the runtime knows the clear will not run. With this line it
leaves such a clear out, with its condition and the `gpu_cond_wait` wait
before it, which is where it saves GPU time:

```
gpu_clear_known = on
```

Only the reports and writes of the game's own commands on its first queue
are followed. A game whose shaders or other queues write those marks must
leave it off. The frame pacing summary says how many clears a frame were
left out. Without the line, or with `off`, every clear is sent, as before.

## Waking from a sleep when the GPU is done

Some games wait for the GPU after a present by reading an NVN event's value
and sleeping about 1 ms between the reads. The game then learns that the GPU
is done up to a sleep late, and the GPU stands idle until the next frame's
work starts. With this line, a sleep of 0.1 to 2 ms that the presenting
thread makes right after such a read is made in 0.1 ms steps and ends as
soon as the event's value changes:

```
gpu_event_wake = on
```

It only shortens those sleeps; other threads, and longer or unrelated
sleeps, are left as they are. Without the line, or with `off`, every sleep
runs its full time, as before.

## Reclaim pauses and the SDK's sections

With lazy memory, a reclaim pass pauses the game's threads for a few
milliseconds while it gives memory back. The SDK runs short preemption-free
sections (a thread holding one of its spin locks). The kernel pauses a
thread pinned in such a section only once the section ends, and keeps the
pass waiting meanwhile. If the section waits for a thread the pass has
already paused, neither ever goes on: a thread that faults inside a section
waits for the user exception, which only one thread at a time may be in,
and the pass may have paused the thread in it. The game and the runtime's
supervisor then stand still for good. This line makes each pause first wait
up to 0.5 ms for such a section to end, and give up that pass if it does
not (the threads it paused run on, and the next pass tries again):

```
reclaim_section_wait = on
```

The gate then also notes each game thread's TLS address at its SVCs. Passes
given up this way are counted in a reclaim status line, so a game whose
threads are often in a section gets fewer passes. Without the line, or with
`off`, pauses are made as before.

## Physical pools the game only cleared

A game with virtual memory pools (sparse textures) makes a large physical
pool and maps its pages into the virtual pools. With lazy memory, the
runtime maps such pages for the GPU only when a texture or buffer over them
is made, as long as they were never touched. A game that first clears the
whole physical pool with the CPU touches every page, and its memory is then
mapped and held at once, zeros and all (in Zelda: Ocarina of Time, 96% of a
305 MiB CPU-cached physical pool held nothing but zeros). With this line,
the all-zero chunks under a virtual pool's run of a CPU-writable physical
pool are given back before the run is mapped, so they wait for the
textures over them:

```
gpu_vpool_zero_drop = on
```

Each such map reads the pages under it once, on the graphics service
thread. A CPU write the game makes to the same pages at the very moment of
its map could be lost, so leave it off for a game that streams data into a
physical pool while it maps it. Without the line, or with `off`, the pages
are mapped as before.

## Texture blocks of their own

With `texture_size`, the levels of a texture above that size are never
drawn, and the runtime gives their memory back. But the GPU sees a pool of
lazy memory through 2 MiB windows, and the console keeps every page a
window maps, so the left-out levels inside a window stay. This line gives
each texture in such a pool (lazy memory the CPU fills, so the game's own
texture data) a GPU block of its own, over its 64 KiB pages only, so
their memory can go:

```
texture_own_blocks = on
```

It does nothing without `texture_size`. Each block costs some of the GPU
driver's memory and a little time to make, and a game with many textures
gets many of them, so use it only when a game runs short of memory with
`texture_size` set, and watch the log's "texture blocks of their own"
count. Render targets and other pools the CPU cannot touch always keep
their windows: one block per texture there froze the console. Without the
line, or with `off`, textures share the windows, as before.

## Room kept for render targets

When the runtime maps lazy memory for the GPU, it keeps
`gpu_map_headroom_mib` (128 MiB by default) free for the game's own heap.
A map that would cut into it first waits for a reclaim pass, and is
refused if no room comes. The pages of a virtual memory pool are where
games keep their render targets and depth buffers; a refused run of them
leaves a render target on unmapped pages, and the GPU faults the first
time it draws there, which stops the game. This line keeps a smaller
headroom for those runs only:

```
gpu_map_vpool_headroom_mib = 16
```

The value is 0 to 1024 (MiB). Without the line, those runs keep
`gpu_map_headroom_mib`, as before. Use it when the log shows a virtual
pool's run refused, or slow to map, with tens of MiB free; the log counts
the runs that were mapped only thanks to it.

## CPU boost on loads

A game may ask for a CPU boost while it loads (`SetCpuBoostMode`). The
runtime sends it on as the Switch 1's boost mode, which runs the CPU at
1785 MHz but drops the GPU to 76.8 MHz while it lasts. A game that asks at
boot and keeps it then draws with a crawling GPU: the boost mode takes the
place of the clocks the game's Performance profile row picks, and a clock
tool's GPU setting does not help either. This line sends the request as
"Disabled" instead:

```
cpu_boost_mode = off
```

The GPU then keeps its clock; loads lose the CPU boost unless a clock tool
raises the CPU. Use it when the log's frame pacing reports show the GPU at
77 MHz. Without the line, or with `cpu_boost_mode = fastload`, the boost is
sent on, as before.

## Shaders the pack lacks

Some games build shaders while they run, so no file of the game holds
them and the shader pack cannot have them; their draws are skipped. The
log names their keys in `logs/shaders-missing.txt`. With this line the
runtime also keeps the code of each such shader and writes it to
`logs/shader-dumps/<key>.bin`, the first time a program with it is drawn:

```
shader_dumps = on
```

A file holds the shader's control section, then its code (the control
section's length is at its offset 0x30, the code's at 0x44), as the game
gave them: the layout of one entry of `o2n_shextract.py`'s parts. Adding
them to an extraction, so `o2n_shbuild.py --keys` can build a fix pack
(`shaders.fix.pack`) of them, is a manual step for now. At most 1024
shaders are written in a run, and none while `log_level` is off. The files
go to the SD card from the graphics thread while the game plays, and the
code of those shaders stays in memory, so turn it off again once the dumps
are in. Without the line, or with `off`, nothing is written, as before.

## Shader pack keys

Lines that only the shader pack build reads (`o2n_shbuild.py --profile`,
and so the desktop app's Shader pack step), as it reads `shader_host` and
`shader_image`; they are never written to `game.ini`. They hold what the
game's pack needs beyond the defaults, so a plain build makes the pack the
game runs with. A bad value stops the build with the file and line.

| Key | What it does |
|---|---|
| `shader_gfx_scratch_max = 0xe000` | as `--gfx-scratch-max`: the pack asks for at most that much scratch per warp for graphics shaders. Use it when the game stops at boot because the pack holds a few graphics shaders with a large scratch need that the game never draws: the runtime reserves scratch for the largest one before the game sizes its heap |
| `shader_maxregs = <file>` | a file in the profile folder with `<key> <registers>` lines, as `--maxregs`: those shaders get fewer registers, so more of them run at once |

The command line's `--gfx-scratch-max`, and a `--maxregs` cap of the same
shader, win over these lines.

## An upscaler too slow here

Some games make the picture from a smaller scene with an upscaler of their
own that the Switch 1 GPU runs far too slowly. Zelda: Ocarina of Time's is
a small neural network built on matrix instructions the Switch 1 lacks: one
dispatch took a third of a frame. When the frame pacing summaries show such
a compute shader, and it reads one texture and writes one image of the
picture's size, these lines run the runtime's own resize between the two in
place of its dispatches:

```
gpu_upscale_standin = edge
gpu_upscale_standin_shaders = <key> <key> ...
```

`bilinear` is a plain bilinear resize; `edge` follows edges and sharpens
(FSR 1's edge formulas) where the game's sampler filters and clamps, and is
bilinear elsewhere. List every variant of the shader (a game may have one
for each scale and preset, so check docked and handheld); the lines add up,
64 keys at most. The picture loses the detail the upscaler would have
added; a dispatch that does not fit (no image bound, an image not
registered) runs as it is, and the log says why. Without the lines, or with
`gpu_upscale_standin = off`, every dispatch runs as before.

An upscaler may also change how its colours are encoded between what it
reads and what it writes; the resize must then do the same, or the picture
comes out too light or too dark (Zelda's read sqrt(linear) or sRGB: without
the transfer the whole scene got gamma twice). A key can name it after a
colon:

```
gpu_upscale_standin_shaders = <key>:sqrt-linear <key>:srgb-linear <key>:sqrt-srgb <key>
```

`none` (the default, a key without a colon): written as read;
`sqrt-linear`: the texture holds the square root of linear colour, the
image linear (squared); `srgb-linear`: sRGB to linear; `sqrt-srgb`: the
square root of linear to sRGB. The runtime's log names each shader's
transfer the first time it runs; the game's own shader code shows which one
it does before its store.

## The runtime's own threads

A Switch 1 application has 96 threads, and the runtime's helper threads count
among them. A game that makes nearly all 96 itself then fails to make one of
its own (the console stops it with result 0x1a03), often the movie player's.
This line leaves four of the runtime's threads out:

```
runtime_threads = lean
```

What each costs:

- The run watchdog: with `diagnostics = on`, no `heartbeat.txt`, no report
  of a stuck run and no end of the game process after 15 s without GPU
  progress. It also gave the supervisor its priority back when a
  background memory pass left it starved below the game's threads; with
  `lean` those passes keep the supervisor's priority from the start, so
  they take some CPU from the game while they run.
- The stall relief thread: no pauses for game threads that keep their cores
  while no frame comes (a game whose threads spin for locks on a shared
  core may then hold up longer).
- Two of the three helpers for memory faults inside the SDK's critical
  sections (with `memory = lazy`): the one on core 3 serves them alone, a
  little later when Horizon's own services keep that core busy. With
  `fourth_core = on` or `service` all three stay, as game or runtime threads
  then run on core 3.

Without the line (`all`) every thread starts, as before.

## Several updates

A profile can cover more than one update of a game. Each update gets a
folder `versions/<version>/` with its own `version.ini` (its `module_id`
lines) and `patches/`; `profile.ini` then has no `version` and no
`module_id`. The update in use is the one of the chosen dump.

## What a profile may hold

Names, title IDs, offsets, patch words, shader keys, option labels and short
comments. Never the game's code or data, its icon or other art, or logs.
`make check-public` refuses images under `games/`, a committed `local.ini`
and local paths.
