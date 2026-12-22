"""testvm.py <o2n-game.nso> <main.bin>: os cheats gerados rodam na VM de cheats do Atmosphère (vm/zrun) contra um
processo de mentira: runtime + main do jogo. Deixa em $ZTMP/t (padrão /tmp/zelda-cheats-teste) a memória depois de
ligar tudo, para o testemu.py."""
import importlib.util, json, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(HERE)
MAINBIN = sys.argv[2]
Z = os.environ.get('ZTMP', '/tmp/zelda-cheats-teste')
GEN = TOP + '/gerar-cheat.py'
sp = importlib.util.spec_from_file_location('gc', GEN); gc = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; sp.loader.exec_module(gc)
g = gc.Gen(sys.argv[1]); cheats = g.cheats()
os.makedirs(Z + '/t', exist_ok=True)
out = Z + '/t/out-' + g.bid
path = gc.write(out, g, cheats)
bid, img, segs, bss = gc.nso(sys.argv[1])
end = (segs[2][0] + segs[2][1] + bss + 0xfff) & ~0xfff
rtimg = Z + '/t/rt-%s.img' % g.bid
open(rtimg, 'wb').write(img + bytes(end - len(img)))
names = [n for n, _ in cheats]
RT, G = 0x5500000000, 0x7123400000
pay = open(TOP + '/payload/payload.bin', 'rb').read(); js = json.load(open(TOP + '/payload/payload.json'))
base = js['base']; mbo = js['mailbox']
def drop(tag):   # (each dump is the whole main: removed once checked)
    for f in os.listdir(Z + '/t'):
        if f.startswith(tag + '-') and f.endswith(('.main', '.rt')): os.remove(Z + '/t/' + f)
def run(steps, tag):
    sf = Z + '/t/steps-' + tag
    head = ['mb %x' % (g.mb & ~0xfff), 'rel %x %x' % (g.rel_at, g.rel_val)]
    open(sf, 'w').write('\n'.join(head + steps) + '\n')
    r = subprocess.run([HERE + '/vm/zrun', rtimg, MAINBIN, path, sf, Z + '/t/' + tag], capture_output=True, text=True)
    print(r.stdout + r.stderr); assert r.returncode == 0, tag
    return lambda k: (open(Z + '/t/%s-%s.main' % (tag, k), 'rb').read(), open(Z + '/t/%s-%s.rt' % (tag, k), 'rb').read())
I = [n for n in names if n.startswith('Instalar')]
inst = '|'.join(I)
AE = [n for n in names if n.startswith('Todo o equipamento')]
ae = '|'.join(AE)
assert AE and names[-len(AE):] == AE, 'all equipment: the last entries'
main0 = open(MAINBIN, 'rb').read()
def cave(m): return m[base:0x3c47000]
# 1: game not loaded (g_b.dst 0): nothing written; then loaded but another game version (guard word changed): nothing
d = run(['var %x 0' % g.var, 'on ' + inst, 'exec 3', 'dump a', 'var %x %x' % (g.var, G), 'poke %x 0' % 0x2c21730, 'exec 3', 'dump b'], 'notloaded')
m, r = d('a'); assert m == main0
pk = bytearray(main0); pk[0x2c21730:0x2c21734] = bytes(4)
m, r = d('b'); assert m == bytes(pk)
print('not loaded / other version: nothing written')
# 2: install in two goes (1/3 then 2/3 and 3/3), then again: nothing more written
d = run(['var %x %x' % (g.var, G), 'on ' + I[0], 'exec 2', 'dump a', 'on ' + inst, 'exec 1', 'dump b', 'exec 3', 'dump c', 'on ' + I[2], 'exec 1'], 'install')
m, r = d('a'); assert m[0x2c2172c:0x2c21730] == main0[0x2c2172c:0x2c21730]
m, r = d('b')
lo, size = js['sections']['core']; mbptr = js['symbols']['MBPTR']
exp = bytearray(main0[lo:lo + size]); exp[:] = pay[lo - base:lo - base + size]
struct.pack_into('<Q', exp, mbptr - lo, RT + g.mb)
assert m[lo:lo + size] == bytes(exp), 'core bytes'
assert m[lo + size:0x3c47000] == bytes(0x3c47000 - lo - size), 'beyond the core'
b = 0x14000000 | ((js['symbols']['zc_hook'] - 0x2c2172c) >> 2)
assert struct.unpack_from('<I', m, 0x2c2172c)[0] == b
diff = [i for i in range(len(m)) if False]
print('core installed: %d bytes as payload.bin, MBPTR = runtime+0x%x, hook b 0x%08x' % (size, g.mb, b))
open(Z + '/t/installed-%s.main' % g.bid, 'wb').write(m); open(Z + '/t/installed-%s.rt' % g.bid, 'wb').write(r)
# 3: modules and combos
def mods(m, name):
    lo, size = js['sections'][name]
    return m[lo:lo + size] == pay[lo - base:lo - base + size]
M = lambda r, f, n=4: int.from_bytes(r[g.mb + mbo[f]:g.mb + mbo[f] + n], 'little')
dest = [n for n in names if n.startswith('Viajar: Lago')][0]
fly = [n for n in names if n.startswith('Voo')][0]; spd = [n for n in names if n.startswith('Velocidade 2x')][0]
tim = [n for n in names if n.startswith('Hora')][0]; age = [n for n in names if n.startswith('Trocar')][0]
itm = [n for n in names if n.startswith('Itens')][0]; life = 'Vida infinita'; rup = [n for n in names if n.startswith('Rupias 500')][0]
ZL, ZR = 0x100, 0x200
steps = ['var %x %x' % (g.var, G), 'on ' + inst, 'exec 1',
         'on ' + '|'.join([dest, age, tim, life, rup]), 'keys 0', 'exec 2', 'dump idle',
         'keys %x' % (ZL | ZR | 0x8000), 'exec 1', 'keys %x' % (ZL | ZR | 0x2000), 'exec 1', 'dump nokeys',
         'keys %x' % (ZL | ZR), 'exec 1', 'keys %x' % (ZL | ZR | 0x4000), 'exec 1', 'dump time',
         'on ' + '|'.join([fly, spd]), 'keys %x' % (0x20000 | 0x80), 'exec 1', 'dump fly0',
         'keys %x' % (ZL | ZR | 0x1000), 'exec 1', 'dump flykeys',
         'on ' + ae, 'keys 0', 'exec 1',
         'on ' + itm, 'keys 0', 'exec 1', 'keys %x' % (ZL | ZR | 0x20), 'exec 1', 'dump items']
d = run(steps, 'combos')
DI = [n for n in names if n.startswith('Viajar')]
assert len(DI) == len(gc.DEST) and DI.index(dest) == 8 and not any('ZL' in n for n in DI + [age, fly]), 'names'
m, r = d('idle'); assert M(r, 'MB_CMD') == 0 and mods(m, 'mod_time') and mods(m, 'mod_life') and mods(m, 'mod_rupee')
assert M(r, 'MB_TTL_LIFE', 1) == gc.TTL and M(r, 'MB_TTL_RUPEE', 1) == gc.TTL and M(r, 'MB_RUPEES') == 500
s = lambda r, f: r[g.mb + mbo[f]:].split(b'\0')[0].decode()
assert (s(r, 'MB_BANC_C'), s(r, 'MB_BANC_A'), s(r, 'MB_START'), s(r, 'MB_BOOT'), s(r, 'MB_EVNAME')) == ('HyruleField_Child', 'HyruleField_Adult', 'LakeHylia_FromGerudoValley', 'Dm_SY_BancChangeArrive_LakeHylia_02', 'Dm_SY_BancChangeGo')
# travel and the age switch: no key, just on: the destination's number and the TTLs, refreshed at every tick
assert M(r, 'MB_TV_KEY', 1) == 9 and M(r, 'MB_TV_TTL', 1) == gc.TTL_ONE and M(r, 'MB_AGE_TTL', 1) == gc.TTL_ONE
assert M(r, 'MB_TV_DONE', 1) == 0 and M(r, 'MB_AGE_DONE', 1) == 0 and r[g.mb + mbo['MB_SENT']:g.mb + mbo['MB_SENT'] + 0xa0] == bytes(0xa0)
m, r = d('nokeys'); assert M(r, 'MB_CMD') == 0, 'ZL+ZR+Down/Up do nothing now'
m, r = d('time'); assert M(r, 'MB_CMD') == mbo['CMD_TIME']
m, r = d('fly0'); assert mods(m, 'mod_fly') and mods(m, 'mod_speed') and M(r, 'MB_KEYS') == 0b100010 and M(r, 'MB_TTL_FLY', 1) == gc.TTL
assert struct.unpack('<f', r[g.mb + mbo['MB_SPEED']:][:4])[0] == 2.0 and M(r, 'MB_TTL_SPEED', 1) == gc.TTL
assert struct.unpack('<f', r[g.mb + mbo['MB_FLYSPEED']:][:4])[0] == struct.unpack('<f', struct.pack('<f', gc.FLY_STEP))[0]
for site, orig, tgt, gw, w in gc.HOOK_SPEED:
    assert struct.unpack_from('<I', m, site)[0] == 0x14000000 | ((js['symbols'][tgt] - site) >> 2 & 0x3ffffff)
m, r = d('flykeys'); assert M(r, 'MB_CMD') == mbo['CMD_TIME'], 'ZL+ZR+Left does nothing now (flight: on while on)'
m, r = d('items'); assert M(r, 'MB_CMD') == mbo['CMD_ITEMS'] and mods(m, 'mod_items')
lst = r[g.mb + mbo['MB_ITEMS']:g.mb + mbo['MB_ITEMS'] + 0x200]
print('items list in the mailbox:', lst[:lst.find(b'\0\0')+2])
open(Z + '/t/all-%s.main' % g.bid, 'wb').write(m); open(Z + '/t/all-%s.rt' % g.bid, 'wb').write(r)
print('travel (key 9, TTL %d), age switch (TTL %d) and flight (TTL %d) just on, no keys; time and items on their keys' % (
    gc.TTL_ONE, gc.TTL_ONE, gc.TTL))
# every destination: its own number, the strings, nothing else in the mailbox
for k, n in enumerate(DI):
    d = run(['var %x %x' % (g.var, G), 'on ' + n, 'exec 1', 'dump a'], 'dest%d' % k)
    m, r = d('a')
    nm, ch, ad, st, bo = gc.DEST[k]
    assert m == main0 and M(r, 'MB_TV_KEY', 1) == k + 1 and M(r, 'MB_TV_TTL', 1) == gc.TTL_ONE, n
    assert (s(r, 'MB_BANC_C'), s(r, 'MB_BANC_A'), s(r, 'MB_START'), s(r, 'MB_BOOT')) == (ch or '', ad or '', st, bo), n
    drop('dest%d' % k)
print('%d destinations: numbers 1..%d, their strings, nothing written in the game' % (len(DI), len(DI)))
# a module's TTL or command only with the module in place: not without the game, not on another version
for tag, pre in (('nogame', ['var %x 0' % g.var]), ('otherver', ['var %x %x' % (g.var, G), 'poke %x 0' % 0x2c21730])):
    d = run(pre + ['on ' + '|'.join([tim, life, rup, fly, itm]), 'keys %x' % (ZL | ZR), 'exec 1', 'keys %x' % (ZL | ZR | 0x4000), 'exec 1',
                   'keys %x' % (ZL | ZR), 'exec 1', 'keys %x' % (ZL | ZR | 0x20), 'exec 1', 'dump a'], 'gate-' + tag)
    m, r = d('a')
    assert M(r, 'MB_CMD') == 0 and all(M(r, f, 1) == 0 for f in ('MB_TTL_LIFE', 'MB_TTL_RUPEE', 'MB_TTL_FLY')), tag
    drop('gate-' + tag)
print('time, items, life, rupees, flight: no command and no TTL without their module (no game, other version)')
# 4: everything at once is over the VM's 1024 opcodes (the Atmosphere refuses: documented); install + a usual set fits
# (the console's set of 2026-12-20: base + a destination + life + rupees + items + all equipment = over 1024: the
# Atmosphere loads nothing at all, so no cheat ran)
mer = [n for n in names if n.startswith('Viajar: Mercado')][0]; r1k = [n for n in names if n.startswith('Rupias 1000')][0]
d = run(['on ' + '|'.join(I + [mer, life, r1k, itm] + AE), 'expect_load 0', 'on ' + '|'.join([mer, life, r1k, itm] + AE), 'expect_load 1'], 'console')
print('the console set of 2026-12-20 is over 1024 opcodes (nothing loads); without the base it loads')
d = run(['on *', 'expect_load 0', 'on ' + '|'.join(I + [dest, age, tim, life]), 'expect_load 1',
         'on ' + '|'.join([n for n in names if not n.startswith('Instalar') and not n.startswith('Todo') and not n.startswith('Viajar') and not n.startswith('Velocidade 1') and not n.startswith('Velocidade 3') and not n.startswith('Rupias 2') and not n.startswith('Rupias 1')] + [dest]), 'expect_load 1'], 'budget')

# 5: all equipment (just turned on: no base, no key)
AES = js['symbols']; alo, asize = js['sections']['allequip']; AL = AES['AE_LIST']; lst_ae = g.ae_list()
HA = gc.HOOK_AE
bae = 0x14000000 | ((AES['ae_hook'] - HA[0]) >> 2 & 0x3ffffff)
def ae_ok(m):
    exp = bytearray(pay[alo - base:alo - base + asize]); struct.pack_into('<Q', exp, AES['AE_MBPTR'] - alo, RT + g.mb)
    return m[alo:alo + asize] == bytes(exp) and m[AL:AL + len(lst_ae)] == lst_ae and \
        struct.unpack_from('<I', m, HA[0])[0] == bae
def changed(m):   # the main's 4-byte words that differ from main.bin
    import array
    a, b = array.array('I', m), array.array('I', main0)
    return [i * 4 for i in range(len(a)) if a[i] != b[i]]
for n_, c_ in cheats[-len(AE):]: assert gc.count(c_) <= gc.OPS_MAX, n_
# 5a: game not loaded, then another version (base guard word), then the hook site or its guard changed: no hook
d = run(['var %x 0' % g.var, 'on ' + ae, 'exec 3', 'dump a', 'var %x %x' % (g.var, G), 'poke %x 0' % 0x2c21730, 'exec 3', 'dump b'], 'ae-notloaded')
m, r = d('a'); assert m == main0 and M(r, 'MB_AE_TTL', 1) == gc.AE_TTL   # (the mailbox is the runtime's: written)
m, r = d('b'); assert m == bytes(pk)
for tag, poke in (('site', HA[0]), ('guard', HA[3])):
    d = run(['var %x %x' % (g.var, G), 'poke %x 12345678' % poke, 'on ' + ae, 'exec 3', 'dump a'], 'ae-' + tag)
    m, r = d('a')
    assert struct.unpack_from('<I', m, HA[0])[0] != bae and all(alo <= x < 0x3c47000 or AL <= x < gc.AE_LIST_END or x == poke for x in changed(m)), tag
print('all equipment: nothing without the game or on another version; no hook when its word or its guard differ')
# 5b: each part alone: no hook; both: the block as payload.bin, the list, AE_MBPTR, the hook; nothing else
for k, nm in enumerate(AE):
    d = run(['var %x %x' % (g.var, G), 'on ' + nm, 'exec 3', 'dump a'], 'ae-part%d' % k)
    m, r = d('a'); assert struct.unpack_from('<I', m, HA[0])[0] == HA[1] and m[0x2c2172c:0x2c21730] == main0[0x2c2172c:0x2c21730]
d = run(['var %x %x' % (g.var, G), 'on ' + ae, 'exec 1', 'dump a', 'exec 5', 'dump b'], 'ae-install')
m, r = d('a'); assert ae_ok(m)
ch = changed(m); assert all(alo <= x < alo + asize or AL <= x < AL + len(lst_ae) or x == HA[0] for x in ch), [hex(x) for x in ch if not (alo <= x < 0x3c47000 or AL <= x < gc.AE_LIST_END)]
assert m[js['sections']['core'][0]:alo] == main0[js['sections']['core'][0]:alo], 'the base area untouched'
assert M(r, 'MB_AE_TTL', 1) == gc.AE_TTL and r[g.mb:g.mb + 0x320] == bytes(0x320), 'the base mailbox fields untouched'
m2, r2 = d('b'); assert m2 == m
print('all equipment: %d part(s) (%s opcodes), installed in one go: block %d bytes, list %d bytes at main+0x%x, hook b 0x%08x at main+0x%x' % (
    len(AE), '+'.join(str(gc.count(c)) for _, c in cheats[-len(AE):]), asize, len(lst_ae), AL, bae, HA[0]))
# 5c: with the base: base first, then all equipment; and all equipment first, then the base: both hooks and blocks
for order, steps in (('base-first', ['on ' + inst, 'exec 1', 'on ' + ae, 'exec 1']), ('ae-first', ['on ' + ae, 'exec 1', 'on ' + inst, 'exec 1'])):
    d = run(['var %x %x' % (g.var, G)] + steps + ['on ' + '|'.join([age, life]), 'exec 1', 'dump a'], 'ae-' + order)
    m, r = d('a')
    lo_, size_ = js['sections']['core']
    exp = bytearray(pay[lo_ - base:lo_ - base + size_]); struct.pack_into('<Q', exp, mbptr - lo_, RT + g.mb)
    assert m[lo_:lo_ + size_] == bytes(exp) and struct.unpack_from('<I', m, 0x2c2172c)[0] == b and ae_ok(m), order
    assert mods(m, 'mod_life') and M(r, 'MB_TTL_LIFE', 1) == gc.TTL and M(r, 'MB_AE_TTL', 1) == gc.AE_TTL
print('all equipment with the base, in either order: both blocks and both hooks in place')
# 5d: the budget: all equipment + a destination + age + time + life loads; with the base's three parts it does not
d = run(['on ' + '|'.join(AE + [dest, age, tim, life]), 'expect_load 1', 'on ' + '|'.join(AE + I), 'expect_load 0'], 'ae-budget')
print('VM checks passed for', g.bid)
