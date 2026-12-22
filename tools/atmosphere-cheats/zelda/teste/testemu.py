"""testemu.py <build ID do runtime>: o payload como a VM o deixou na memória ($ZTMP/t/all-<id>.*, do testvm.py),
rodado no unicorn a partir das instruções do jogo com gancho, contra um estado de jogo de mentira; as funções do jogo
que ele chama são substituídas por funções que anotam os argumentos."""
import json, os, struct, sys, random
from unicorn import *
from unicorn.arm64_const import *

HERE = os.path.dirname(os.path.abspath(__file__)); TOP = os.path.dirname(HERE)
Z = os.environ.get('ZTMP', '/tmp/zelda-cheats-teste')
bid = sys.argv[1]
mainimg = open(Z + '/t/all-%s.main' % bid, 'rb').read()
rtimg = bytearray(open(Z + '/t/all-%s.rt' % bid, 'rb').read())
js = json.load(open(TOP + '/payload/payload.json')); mbo = js['mailbox']; sym = js['symbols']
RT, G = 0x5500000000, 0x7123400000
MAIN = G + 0x20000
HEAP, STACK = 0x2000000000, 0x3000000000
ld = {}
for l in open(TOP + '/payload/link.ld'):
    for part in l.split(';'):
        p = part.split('=')
        if len(p) == 2 and p[1].strip().startswith('0x') and p[0].strip().isidentifier(): ld[p[0].strip()] = int(p[1].strip(), 16)
A = lambda n: MAIN + ld[n]
mbptr = struct.unpack_from('<Q', mainimg, sym['MBPTR'])[0]
MB = mbptr
assert RT <= MB < RT + len(rtimg)

u = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
u.mem_map(MAIN, 0x4f00000); u.mem_write(MAIN, mainimg)
u.mem_map(RT, (len(rtimg) + 0xfff) & ~0xfff); u.mem_write(RT, bytes(rtimg))
u.mem_map(HEAP, 0x100000); u.mem_map(STACK, 0x100000)
u.reg_write(UC_ARM64_REG_CPACR_EL1, u.reg_read(UC_ARM64_REG_CPACR_EL1) | 3 << 20)
q = lambda a, v: u.mem_write(a, struct.pack('<Q', v))
w = lambda a, v: u.mem_write(a, struct.pack('<I', v))
f = lambda a, v: u.mem_write(a, struct.pack('<f', v))
rq = lambda a: struct.unpack('<Q', u.mem_read(a, 8))[0]
rw = lambda a: struct.unpack('<I', u.mem_read(a, 4))[0]
rf = lambda a: struct.unpack('<f', u.mem_read(a, 4))[0]
rs = lambda a: bytes(u.mem_read(a, 64)).split(b'\0')[0].decode()
heap = [HEAP + 0x1000]
def alloc(n):
    a = heap[0]; heap[0] += (n + 15) & ~15; return a

# --- the mock game state ---
def holder_slot(slot, obj):
    h = alloc(16); q(h, obj); q(A(slot), h)
events = alloc(0x200); holder_slot('SLOT_EVENTMGR', events)
mgr = alloc(0x200); holder_slot('SLOT_GAMEDATA', mgr)
H_CHILD, H_LOADING, H_MAPHIDE, H_RUPEE, H_MAXLIFE = 0xcea220d3, 0xef2b60c2, 0x9a4dd779, 0xa77921d7, 0xfbe01da1
def container(tab, esize, items):   # items: [(hash, value)]; open addressing as the game's
    n = 7
    table = alloc(n * 8); ents = alloc(esize * len(items))
    for i, (h, v) in enumerate(items):
        s = h % n
        while rw(table + s * 8): s = (s + 1) % n
        w(table + s * 8, h); w(table + s * 8 + 4, i)
        if esize == 24: u.mem_write(ents + i * 24 + 22, bytes([v]))
        else: w(ents + i * 40 + 28, v)
    q(mgr + tab, table); w(mgr + tab + 12, n); q(mgr + tab - 8, ents); w(mgr + tab - 16, len(items))
    return ents
bools = container(32, 24, [(H_CHILD, 1), (H_LOADING, 0), (H_MAPHIDE, 1), (0x12345678, 1)])
ints = container(0xe0, 40, [(H_MAXLIFE, 48), (H_RUPEE, 10), (0x31ab5580, 20)])
child_at = bools + 0 * 24 + 22; loading_at = bools + 24 + 22
actor = alloc(0x400); comp = alloc(0x400); mv = alloc(0x2000) + 0x1d50; player = mv - 0x1d50
res = alloc(0x80); lifeobj = alloc(0x40)
q(actor, A('VT_ACTOR')); q(actor + 624, comp); q(comp + 800, mv); q(mv + 24, actor)
q(player, A('VT_PLAYER')); q(player + 16, res); u.mem_write(res + 88, b'Player\0'); q(player + 7184, lifeobj); w(lifeobj + 8, 20)
c1, c2, c3, ctrl = alloc(64), alloc(64), alloc(64), alloc(64)
q(comp + 80, c1); q(c1 + 32, c2); q(c2 + 16, c3); q(c3 + 8, ctrl); q(ctrl, A('VT_CTRL'))
q(A('VT_CTRL') + 0xe8, A('cct_change_position'))
for i, v in enumerate((100.0, 5.0, -40.0)): f(actor + 796 + 4 * i, v)
cm = alloc(64); cams = alloc(16); cam = alloc(256); view = alloc(64)
holder_slot('SLOT_CAMERA', cm); w(cm + 32, 1); q(cm + 40, cams); q(cams, cam); q(cam + 120, view); q(view, A('VT_VIEW'))
f(view + 8, 0.0); f(view + 16, 1.0)   # camera right vector = +z
world = alloc(0x600); holder_slot('SLOT_WORLD', world); q(world + 0x510, 1)
for s in ('SLOT_POUCH', 'SLOT_STATE'): holder_slot(s, alloc(16))
q(A('SLOT_ACTORDB'), alloc(16)); q(A('SLOT_ACTORINFO'), alloc(16))
pmgr = alloc(64); q(A('SLOT_POUCHMGR'), pmgr)
pouch = {'Item_Longshot': 0, 'Armor_Adult_HoverBoot': 1, 'Item_Bomb': 0}
unknown = set()   # (names the game does not know: the count is -1)

# --- stubs: record and return ---
calls = []
tick = [10 ** 9]
def ret(uc): uc.reg_write(UC_ARM64_REG_PC, uc.reg_read(UC_ARM64_REG_X30))
X = lambda i: u.reg_read(UC_ARM64_REG_X0 + i) if i < 29 else None
def stub(name):
    def h(uc, addr, size, data):
        x0, x1, x2 = X(0), X(1), X(2)
        if name == 'ev_make_arg':
            ents = alloc(8 * 200)
            w(x0, 8); q(x0 + 8, ents); w(x0 + 16, 0)
            for i in range(8): q(ents + i * 200 + 8, alloc(64)); w(ents + i * 200 + 16, 64)
            q(x0 + 6800, alloc(64)); w(x0 + 6808, 64)
            calls.append((name, x0))
        elif name == 'ev_request':
            n = rw(x1 + 16); ents = rq(x1 + 8); args = {}
            for i in range(n):
                e = ents + i * 200; t = rw(e)
                args[rs(rq(e + 8))] = rs(rq(e + 152)) if t == 1 else (t, u.mem_read(e + 152, 1)[0])
            ptrs = {rs(rq(ents + i * 200 + 8)): rq(ents + i * 200 + 152) for i in range(n) if rw(ents + i * 200) == 1}
            calls.append((name, x0, rs(rq(x1 + 6800)), args, ptrs))
            uc.reg_write(UC_ARM64_REG_X0, result[0])
        elif name == 'ev_set_link': calls.append((name, x0, x1, x2))
        elif name == 'ev_release_link': calls.append((name, x0, rq(x0)))
        elif name == 'gd_set_bool': calls.append((name, x0, x1 & 0xffffffff, x2 & 0xffffffff))
        elif name == 'wm_set_time': calls.append((name, x0, x1 & 0xffffffff))
        elif name == 'cct_change_position': calls.append((name, x0, tuple(rf(x1 + 4 * i) for i in range(4))))
        elif name == 'pouch_count':
            nm = rs(rq(x1)); calls.append((name, x0, nm, x2, X(3)))
            uc.reg_write(UC_ARM64_REG_X0, (-1 if nm in unknown else pouch.get(nm, 0)) & 0xffffffffffffffff)
        elif name == 'pouch_edit':
            e = x0; nm = rs(e + 0x80)
            ok = rq(e + 0x20) == e + 0x60 and rq(e + 0x30) == e + 0x70 and rq(e + 0x38) == e + 0x68 and \
                rq(e + 0x48) == e + 0x74 and rq(e + 0x50) == e + 0x74 and rq(e + 0x60) == e + 0x80 and rs(rq(e + 0x68)) == 'Script'
            calls.append((name, nm, rw(e + 0x70), ok)); pouch[nm] = pouch.get(nm, 0) + rw(e + 0x70)
        ret(uc)
    return h
result = [1]
for n in ('ev_make_arg', 'ev_request', 'ev_set_link', 'ev_release_link', 'gd_set_bool', 'wm_set_time',
          'cct_change_position', 'pouch_count', 'pouch_edit'):
    u.hook_add(UC_HOOK_CODE, stub(n), begin=A(n), end=A(n))
def mrs(uc, addr, size, data):
    if rw(addr) & 0xffffffe0 == 0xd53be020:   # mrs xN, cntpct_el0
        uc.reg_write(UC_ARM64_REG_X0 + (rw(addr) & 31), tick[0]); uc.reg_write(UC_ARM64_REG_PC, addr + 4)
cave_lo = MAIN + js['base']
u.hook_add(UC_HOOK_CODE, mrs, begin=cave_lo, end=MAIN + 0x3c47000)
# the payload never writes the main's text or rodata (mapped read-only in the game): only the stack, the mailbox, the
# game's objects
ro_writes = []
u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, acc, addr, size, v, d: ro_writes.append((hex(uc.reg_read(UC_ARM64_REG_PC)), hex(addr))),
           begin=MAIN, end=MAIN + 0x484d000 - 1)
# the all-equipment block installed too (testvm.py's combos): its hook at main+0x2c21724 runs first, then the base's
AE_SITE = 0x2c21724
ae_on = rw(MAIN + AE_SITE) == 0x14000000 | ((sym['ae_hook'] - AE_SITE) >> 2 & 0x3ffffff)
assert ae_on and struct.unpack_from('<Q', mainimg, sym['AE_MBPTR'])[0] == MB

# --- run from a hooked instruction and check the registers the game may rely on ---
KEEP = ['X%d' % i for i in range(0, 18)] + ['X%d' % i for i in range(19, 31)] + ['D%d' % i for i in range(8, 16)] + ['SP']
R = lambda n: getattr(sys.modules['unicorn.arm64_const'], 'UC_ARM64_REG_' + n)
# from the all-equipment hook (main+0x2c21724): it keeps only what the game reads after it (payload/entry.S)
KEEP_AE = ['X8', 'X10'] + ['X%d' % i for i in range(19, 30)] + ['D%d' % i for i in range(8, 16)] + ['SP']
def link_update(bit1=0, ae=False):
    for i in range(31): u.reg_write(UC_ARM64_REG_X0 + i, random.getrandbits(64))
    for i in range(32): u.reg_write(UC_ARM64_REG_D0 + i, random.getrandbits(64))
    u.reg_write(UC_ARM64_REG_X19, actor); u.reg_write(UC_ARM64_REG_X8, (random.getrandbits(32) & ~2) | bit1 << 1)
    u.reg_write(UC_ARM64_REG_SP, STACK + 0xff000)
    pre = {n: u.reg_read(R(n)) for n in (KEEP_AE if ae else KEEP)}
    if ae: pre['X28'] = 0xc4   # (the instruction the all-equipment hook replaced: mov w28, #0xc4)
    stop = MAIN + (0x2c21748 if bit1 else 0x2c21730)
    u.emu_start(MAIN + (AE_SITE if ae else 0x2c2172c), stop, count=400000)
    assert u.reg_read(UC_ARM64_REG_PC) == stop, hex(u.reg_read(UC_ARM64_REG_PC))
    for n, v in pre.items(): assert u.reg_read(R(n)) == v, n
    if ae: assert rq(STACK + 0xff000 + 16) == pre['X10']   # (and the next one: str x10, [sp, #16])
    assert not ro_writes, ro_writes
mb = lambda off, n=4: int.from_bytes(u.mem_read(MB + off, n), 'little')
def setmb(off, v, n=4): u.mem_write(MB + off, v.to_bytes(n, 'little'))
def take():
    c = list(calls); calls.clear(); return c

random.seed(5)
# mailbox as the VM left it: Lake Hylia strings (destination 9), items list, speed 2.0; all TTLs and commands cleared
# here (each check sets what it needs); all equipment off (its TTL out: idle) until its own checks at the end
TTLS = ('MB_TTL_SPEED', 'MB_TTL_FLY', 'MB_TTL_LIFE', 'MB_TTL_RUPEE', 'MB_TV_TTL', 'MB_AGE_TTL')
setmb(mbo['MB_TTL'], 0, 8); setmb(mbo['MB_CMD'], 0); setmb(mbo['MB_AE_TTL'], 0, 1)
assert mb(mbo['MB_TV_KEY'], 1) == 9 and bytes(u.mem_read(MB + mbo['MB_EVNAME'], 24)).split(b'\0')[0] == b'Dm_SY_BancChangeGo'
link_update(0); link_update(1)
assert take() == []
alive = mb(mbo['MB_ALIVE']); assert alive == 2, alive
print('Link update with nothing on: registers kept, both ways on, alive counter', alive)
# the TTLs: all counted down by one at each Link update, none below zero
for k, fld in enumerate(TTLS[:4]): setmb(mbo[fld], [5, 1, 0, 200][k], 1)
link_update(0); assert [mb(mbo[f], 1) for f in TTLS[:4]] == [4, 0, 0, 199] and take() == []
setmb(mbo['MB_TTL'], 0, 8)
# not Link: nothing (other actors share the update)
u.mem_write(res + 88, b'Enemy\0'); setmb(mbo['MB_TV_TTL'], 45, 1); link_update(0)
assert mb(mbo['MB_ALIVE']) == 3 and mb(mbo['MB_TV_TTL'], 1) == 45 and take() == []
u.mem_write(res + 88, b'Player\0')
# the lock taken by another worker: nothing
setmb(mbo['MB_LOCK'], 1); link_update(0); assert mb(mbo['MB_TV_TTL'], 1) == 45 and take() == []; setmb(mbo['MB_LOCK'], 0)
print('TTLs counted down together; other actors and a held lock: skipped')

SENT = MB + mbo['MB_SENT'] - mbo['MB_DEST']
def on(fld, key=None):   # what a cheat does at each tick while on
    if key is not None: setmb(mbo['MB_TV_KEY'], key, 1)
    setmb(mbo[fld], 45, 1)
def travels(c):
    return [x for x in c if x[0] == 'ev_request']
S8 = 8 * 19200000
# travel on turning the destination on (TTL back with destination 9)
link_update(0); c = take()
names = [x[0] for x in c]
assert names == ['ev_make_arg', 'ev_set_link', 'ev_request', 'ev_release_link', 'ev_release_link', 'gd_set_bool'], names
arg = c[0][1]
assert c[1][1:] == (arg + 0x1950, actor, 0)
assert c[2][1] == events and c[2][2] == 'Dm_SY_BancChangeGo'
assert c[2][3] == {'NextBanc': 'HyruleField_Child', 'NextStartPos': 'LakeHylia_FromGerudoValley',
                   'BootEventName': 'Dm_SY_BancChangeArrive_LakeHylia_02', 'IsCheckAir': (4, 0)}, c[2][3]
assert c[2][4] == {'NextBanc': SENT + mbo['MB_BANC_C'], 'NextStartPos': SENT + mbo['MB_START'],
                   'BootEventName': SENT + mbo['MB_BOOT']}, 'the names from the copy (MB_SENT)'
assert c[3][1:] == (arg + 0x1950, A('VT_LINK')) and c[4][1:] == (arg + 0x1968, A('VT_LINK'))
assert c[5][1:] == (mgr, 0, H_MAPHIDE)
assert mb(mbo['MB_STATUS']) == 0x101 and mb(mbo['MB_TP_TICK'], 8) == tick[0] and mb(mbo['MB_TV_DONE'], 1) == 9
print('travel on turning a destination on: event Dm_SY_BancChangeGo with', c[2][3], '; names from the copy; starter link, cleanup, minimap flag cleared')
# stays on (the cheat keeps the TTL up): never again, not even after the 8 s
for k in range(6):
    tick[0] += S8 + 1; on('MB_TV_TTL'); link_update(k & 1)
assert take() == [] and mb(mbo['MB_TV_DONE'], 1) == 9
print('destination left on: no other travel')
# the cheat changes the destination (another one turned on): the copy the event may still read stays as it was
u.mem_write(MB + mbo['MB_BANC_C'], b'Graveyard_Child\0'); u.mem_write(MB + mbo['MB_BANC_A'], b'Graveyard_Adult\0')
u.mem_write(MB + mbo['MB_START'], b'GraveYard_KakarikoSide\0'); u.mem_write(MB + mbo['MB_BOOT'], b'Dm_SY_BancChangeArrive_Graveyard_01\0')
assert rs(SENT + mbo['MB_BANC_C']) == 'HyruleField_Child' and rs(SENT + mbo['MB_START']) == 'LakeHylia_FromGerudoValley'
# switched to another destination (number 10): travel there
tick[0] += S8 + 1; on('MB_TV_TTL', 10); link_update(0); c = travels(take())
assert len(c) == 1 and c[0][3]['NextBanc'] == 'Graveyard_Child' and c[0][3]['NextStartPos'] == 'GraveYard_KakarikoSide' and mb(mbo['MB_TV_DONE'], 1) == 10
print('switched to another destination: travel there, once')
# off (the TTL runs out) then on again: travel again
setmb(mbo['MB_TV_TTL'], 3, 1)
for k in range(3): link_update(0)
assert take() == [] and mb(mbo['MB_TV_TTL'], 1) == 0 and mb(mbo['MB_TV_DONE'], 1) == 10
link_update(0); assert take() == [] and mb(mbo['MB_TV_DONE'], 1) == 0
tick[0] += S8 + 1; on('MB_TV_TTL'); link_update(0); c = travels(take())
assert len(c) == 1 and c[0][3]['NextBanc'] == 'Graveyard_Child' and mb(mbo['MB_TV_DONE'], 1) == 10
print('destination off until its TTL ran out, then on again: travel again')
# refused for now: pending while on, goes when it can. Too soon (6), then an event playing (2), a map loading (3)
t0 = tick[0]
tick[0] += 5 * 19200000; on('MB_TV_TTL', 9); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x106 and mb(mbo['MB_TV_DONE'], 1) == 10
tick[0] += 2 * 19200000; on('MB_TV_TTL'); link_update(0); assert take() == [] and mb(mbo['MB_STATUS']) == 0x106
tick[0] = t0 + S8 + 1; q(events + 104, 1)
for k in range(3): on('MB_TV_TTL'); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x102
q(events + 104, 0); u.mem_write(loading_at, b'\1'); on('MB_TV_TTL'); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x103 and mb(mbo['MB_TV_DONE'], 1) == 10
u.mem_write(loading_at, b'\0'); on('MB_TV_TTL'); link_update(0); c = travels(take())
assert len(c) == 1 and mb(mbo['MB_STATUS']) == 0x101 and mb(mbo['MB_TV_DONE'], 1) == 9
print('refused for now (too soon 6, an event 2, a map loading 3): kept pending while on, sent once it could')
# refused for good: dropped, not tried at each update. The event manager says no (7); no map for that age (4)
tick[0] += S8 + 1; result[0] = 0; on('MB_TV_TTL', 10); link_update(0); c = take()
assert mb(mbo['MB_STATUS']) == 0x107 and 'gd_set_bool' not in [x[0] for x in c] and mb(mbo['MB_TV_DONE'], 1) == 10
result[0] = 1; on('MB_TV_TTL'); link_update(0); assert take() == []
u.mem_write(MB + mbo['MB_BANC_C'], b'\0'); tick[0] += S8 + 1; on('MB_TV_TTL', 11); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x104 and mb(mbo['MB_TV_DONE'], 1) == 11
on('MB_TV_TTL'); link_update(0); assert take() == []
u.mem_write(MB + mbo['MB_BANC_C'], b'HyruleField_Child\0'); u.mem_write(MB + mbo['MB_BANC_A'], b'HyruleField_Adult\0')
u.mem_write(MB + mbo['MB_START'], b'LakeHylia_FromGerudoValley\0'); u.mem_write(MB + mbo['MB_BOOT'], b'Dm_SY_BancChangeArrive_LakeHylia_02\0')
print('refused for good (the manager says no 7, no map for that age 4): dropped, not retried')

# age switch on turning its cheat on, to the destination that is on: child -> adult map, IsChildhood written 0; counts
# as that destination's travel
tick[0] += S8 + 1; on('MB_TV_TTL', 9); on('MB_AGE_TTL'); link_update(0); c = travels(take())
assert len(c) == 1 and c[0][3]['NextBanc'] == 'HyruleField_Adult' and u.mem_read(child_at, 1)[0] == 0 and mb(mbo['MB_STATUS']) == 0x201
assert mb(mbo['MB_AGE_DONE'], 1) == 1 and mb(mbo['MB_TV_DONE'], 1) == 9
for k in range(4):
    tick[0] += S8 + 1; on('MB_TV_TTL'); on('MB_AGE_TTL'); link_update(0)
assert take() == [] and u.mem_read(child_at, 1)[0] == 0
print('age switch on turning it on: other age map sent, IsChildhood flipped, once (and no travel on top)')
# adult travel uses the adult map (another destination, the age switch still on)
tick[0] += S8 + 1; on('MB_TV_TTL', 10); on('MB_AGE_TTL'); link_update(0); c = travels(take())
assert len(c) == 1 and c[0][3]['NextBanc'] == 'HyruleField_Adult' and mb(mbo['MB_STATUS']) == 0x101
# age off (TTL out) and on again with no destination on: waits (10) until a destination is on
setmb(mbo['MB_AGE_TTL'], 0, 1); setmb(mbo['MB_TV_TTL'], 0, 1); link_update(0); assert mb(mbo['MB_AGE_DONE'], 1) == 0 and mb(mbo['MB_TV_DONE'], 1) == 0
tick[0] += S8 + 1
for k in range(3): on('MB_AGE_TTL'); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x20a and mb(mbo['MB_AGE_DONE'], 1) == 0
on('MB_AGE_TTL'); on('MB_TV_TTL', 9); link_update(0); c = travels(take())
assert len(c) == 1 and c[0][3]['NextBanc'] == 'HyruleField_Child' and u.mem_read(child_at, 1)[0] == 1 and mb(mbo['MB_STATUS']) == 0x201
assert mb(mbo['MB_AGE_DONE'], 1) == 1 and mb(mbo['MB_TV_DONE'], 1) == 9
print('age switch with no destination on: waits for one (10), then switches (adult -> child)')
# refused (the manager says no): the age is put back, dropped
setmb(mbo['MB_AGE_TTL'], 0, 1); on('MB_TV_TTL'); link_update(0)
tick[0] += S8 + 1; result[0] = 0; on('MB_TV_TTL'); on('MB_AGE_TTL'); link_update(0); take()
assert u.mem_read(child_at, 1)[0] == 1 and mb(mbo['MB_STATUS']) == 0x207 and mb(mbo['MB_AGE_DONE'], 1) == 1; result[0] = 1
on('MB_TV_TTL'); on('MB_AGE_TTL'); link_update(0); assert take() == []
# no adult map (a child-only destination): child -> adult refused (4), age unchanged
setmb(mbo['MB_AGE_TTL'], 0, 1); on('MB_TV_TTL'); link_update(0)
u.mem_write(MB + mbo['MB_BANC_A'], b'\0'); tick[0] += S8 + 1; on('MB_TV_TTL'); on('MB_AGE_TTL'); link_update(0)
assert take() == [] and mb(mbo['MB_STATUS']) == 0x204 and u.mem_read(child_at, 1)[0] == 1
u.mem_write(MB + mbo['MB_BANC_A'], b'HyruleField_Adult\0')
setmb(mbo['MB_TTL'], 0, 8); link_update(0); take()
print('age switch refused: put back (7); no map for that age: 4; neither retried')
# time: +3 h each press from 06
for k in range(3):
    setmb(mbo['MB_CMD'], 3); link_update(0)
hours = [x[2] // 3600 for x in take()]; assert hours == [9, 12, 15], hours
q(world + 0x510, 0); setmb(mbo['MB_CMD'], 3); link_update(0); assert take() == []; q(world + 0x510, 1)
print('time of day: set to', hours, 'h; nothing when the world clock is not there')
# items: given only where Link has none
setmb(mbo['MB_CMD'], 5); link_update(0); c = take()
given = [(x[1], x[2]) for x in c if x[0] == 'pouch_edit']; assert all(x[3] for x in c if x[0] == 'pouch_edit')
assert ('Armor_Adult_HoverBoot', 1) not in given and ('Item_Longshot', 1) in given and ('Item_Bomb', 20) in given and len(given) == 11, given
assert all(x[1] == pmgr for x in c if x[0] == 'pouch_count')
print('items: %d given (one already held skipped), event layout as Hookshot builds it' % len(given))
# life and rupees
setmb(mbo['MB_TTL_LIFE'], 3, 1); setmb(mbo['MB_TTL_RUPEE'], 3, 1); link_update(0)
assert rw(lifeobj + 8) == 48 and rw(ints + 40 + 28) == 500 and mb(mbo['MB_TTL_LIFE'], 1) == 2
w(lifeobj + 8, 50); link_update(0); assert rw(lifeobj + 8) == 50   # (above the most: left alone)
w(lifeobj + 8, 4); link_update(0); link_update(0); assert mb(mbo['MB_TTL_LIFE'], 1) == 0
w(lifeobj + 8, 4); link_update(0); assert rw(lifeobj + 8) == 4    # TTL out: off
print('life kept at its most (48), rupees at 500; off when the cheat stops')
# speed: controller named while the stick is held, and the trampolines
setmb(mbo['MB_TTL_SPEED'], 5, 1); setmb(mbo['MB_KEYS'], 0b10); link_update(0); assert mb(mbo['MB_CTRL'], 8) == ctrl
def speed(site, back, x0, s0):
    u.reg_write(UC_ARM64_REG_X0, x0); u.reg_write(UC_ARM64_REG_S0, struct.unpack('<I', struct.pack('<f', s0))[0])
    u.reg_write(UC_ARM64_REG_X8, 0x1234)
    u.emu_start(MAIN + site, MAIN + back, count=100); assert u.reg_read(UC_ARM64_REG_PC) == MAIN + back
    assert u.reg_read(UC_ARM64_REG_X9) & 0xffffffff == 0x42700000 and u.reg_read(UC_ARM64_REG_X8) == 0x1234
    return struct.unpack('<f', struct.pack('<I', u.reg_read(UC_ARM64_REG_S0) & 0xffffffff))[0]
for site, back in ((0x935428, 0x93542c), (0x9354e0, 0x9354e4)):
    F = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
    assert speed(site, back, ctrl, 0.075) == F(F(0.075) * 2) and speed(site, back, ctrl, -0.1) == F(F(-0.1) * 2)
    assert speed(site, back, ctrl, 0.9) == F(0.9) and speed(site, back, ctrl + 8, 0.075) == F(0.075)
setmb(mbo['MB_KEYS'], 0); link_update(0); assert mb(mbo['MB_CTRL'], 8) == 0
assert speed(0x935428, 0x93542c, ctrl, 0.075) == struct.unpack('<f', struct.pack('<f', 0.075))[0]
q(events + 104, 1); setmb(mbo['MB_KEYS'], 1); link_update(0); assert mb(mbo['MB_CTRL'], 8) == 0; q(events + 104, 0)
print('speed: 2x for Link\'s controller while the stick is held (both sites), not above 0.25/frame, not for others, not in events')
# flight: on while its cheat keeps the TTL up
setmb(mbo['MB_TTL_FLY'], 30, 1); setmb(mbo['MB_KEYS'], 0); link_update(0)
assert take() == []          # first step: target = where he is
setmb(mbo['MB_KEYS'], 0b100010)  # stick up + R
link_update(0); c = take(); assert c[0][0] == 'cct_change_position' and c[0][1] == ctrl
p = c[0][2]; step = 0.35 / 2 ** 0.5
assert abs(p[0] - (100.0 + step)) < 1e-4 and abs(p[1] - (5.0 + step)) < 1e-4 and abs(p[2] + 40.0) < 1e-4 and p[3] == 0, p
for i, v in enumerate(p[:3]): f(actor + 796 + 4 * i, v)   # (the game put him there)
setmb(mbo['MB_KEYS'], 0b0100)   # stick right: along the camera's right vector (+z here)
link_update(0); p2 = take()[0][2]; assert abs(p2[2] - (p[2] + 0.35)) < 1e-4 and abs(p2[0] - p[0]) < 1e-4, p2
f(actor + 796, 500.0); link_update(0); assert take() == []   # moved away by the game (a respawn): start from there
q(events + 104, 1); link_update(0); assert take() == [] and mb(mbo['MB_FLY_ACTOR'], 8) == 0; q(events + 104, 0)
setmb(mbo['MB_TTL_FLY'], 0, 1); link_update(0); link_update(0); assert take() == [] and mb(mbo['MB_FLY_ACTOR'], 8) == 0
print('flight: on while on, camera-relative steps of 0.35 (diagonal normalised), up with R, restarts after a respawn, lets go in events, off with the cheat')

# --- all equipment (payload/allequip.c), its hook first and the base's after it in every update above ---
import importlib.util
sys.dont_write_bytecode = True
sp = importlib.util.spec_from_file_location('gc', TOP + '/gerar-cheat.py'); gc = importlib.util.module_from_spec(sp); sp.loader.exec_module(gc)
TT, ST = mbo['MB_AE_TTL'], mbo['MB_AE_STATE']
take(); pouch.clear(); pouch.update({'Weapon_Sword_Kokiri': 1, 'Item_Bomb': 3, 'Item_Hookshot': 1})
unknown.add('Item_FairyBless_DefenseDouble')
setmb(ST, 1); setmb(TT, 0, 1); link_update(0, True); assert take() == [] and mb(ST) == 0 and mb(TT, 1) == 0
print('all equipment off (TTL out): nothing, armed (state 0)')
setmb(TT, gc.AE_TTL, 1)
u.mem_write(res + 88, b'Enemy\0'); link_update(0, True); assert take() == [] and mb(TT, 1) == gc.AE_TTL and mb(ST) == 0
u.mem_write(res + 88, b'Player\0')
q(A('SLOT_POUCHMGR'), 0); link_update(0, True); assert take() == [] and mb(ST) == 0 and mb(TT, 1) == gc.AE_TTL - 1
q(A('SLOT_POUCHMGR'), pmgr)
unknown.add('Weapon_Sword_Kokiri'); link_update(0, True); c = take()   # (the first item not known: no save yet)
assert [x[0] for x in c] == ['pouch_count'] and c[0][2] == 'Weapon_Sword_Kokiri' and mb(ST) == 0
unknown.discard('Weapon_Sword_Kokiri')
print('all equipment: not for other actors (TTL kept); waits while the pouch is not ready or no save is loaded')
setmb(mbo['MB_CMD'], 3)   # (and a base command in the same update: its hook runs after this one)
link_update(1, True); c = take()
assert c[-1][0] == 'wm_set_time' and mb(mbo['MB_STATUS']) == 0x301; c = c[:-1]
counted = [x[2] for x in c if x[0] == 'pouch_count']
assert counted == [nm for _, nm in gc.ALL_EQUIP], counted
assert all(x[1] == pmgr and x[3] == 0 and x[4] == 0 for x in c if x[0] == 'pouch_count')
given = [(x[1], x[2]) for x in c if x[0] == 'pouch_edit']; assert all(x[3] for x in c if x[0] == 'pouch_edit')
held = ('Weapon_Sword_Kokiri', 'Item_Bomb', 'Item_Hookshot')
assert given == [(nm, n) for n, nm in gc.ALL_EQUIP if nm not in held and nm not in unknown], given
songs = [x[1:] for x in c if x[0] == 'gd_set_bool']
assert songs == [(mgr, 1, gc.mm3(('IsGet.' + s).encode())) for s in gc.SONGS], songs
assert songs[0][2] == 0x01c20002   # (IsGet.Item_Melody_ZeldaLullaby, as Hookshot has it)
assert mb(ST) == 1 and mb(TT, 1) == gc.AE_TTL - 3
print('all equipment: %d of %d items given (held ones and one the game does not know skipped), %d songs; the names '
      'from the rodata and from the list as the pouch sees them; the base hook ran after it (time)' % (len(given), len(gc.ALL_EQUIP), len(songs)))
pouch['Item_Bomb'] = 0; pouch['Item_DekuNut'] = 0
for k in range(6): link_update(k & 1, True)
assert take() == [] and mb(ST) == 1
print('all equipment: once: nothing more while it stays on, not even what was used up')
setmb(TT, 3, 1)   # (the cheats turned off: nothing writes the TTL any more)
for k in range(3): link_update(0, True)
assert take() == [] and mb(ST) == 1 and mb(TT, 1) == 0
link_update(0, True); assert take() == [] and mb(ST) == 0
setmb(TT, gc.AE_TTL, 1); link_update(0, True); c = take()
assert [(x[1], x[2]) for x in c if x[0] == 'pouch_edit'] == [('Item_Bomb', 20), ('Item_DekuNut', 20)] and mb(ST) == 1
print('all equipment: off for its TTL, then on again: gives what is missing then (bombs, nuts)')
print('emulation checks passed for', bid)
