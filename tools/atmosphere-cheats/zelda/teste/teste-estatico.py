#!/usr/bin/env python3
"""Confere no main do jogo (imagem plana da atualização 131072, feita com o tools/host/o2n_zbic.py do Ounce2NX) o
que o payload e o gerador supõem: as palavras originais dos ganchos e das guardas, a área livre do payload, os
nomes no rodata e as vtables. uso: python3 -I teste-estatico.py <main.bin>"""
import json, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
import importlib.util
sp = importlib.util.spec_from_file_location("gc", os.path.join(HERE, "..", "gerar-cheat.py"))
gc = importlib.util.module_from_spec(sp); sp.loader.exec_module(gc)
m = open(sys.argv[1], "rb").read()
js = json.load(open(os.path.join(HERE, "..", "payload", "payload.json")))
ld = {}
for l in open(os.path.join(HERE, "..", "payload", "link.ld")):
    for k, v in re.findall(r"(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*;", l): ld[k] = int(v, 16)
W = lambda a: struct.unpack_from("<I", m, a)[0]
Q = lambda a: struct.unpack_from("<Q", m, a)[0]
S = lambda a: m[a:m.index(b"\0", a)].decode()
bad = []
def check(ok, what):
    print(("ok   " if ok else "ERRO ") + what)
    if not ok: bad.append(what)
for site, orig, tgt, g, gw in (gc.HOOK_CORE,) + gc.HOOK_SPEED + (gc.HOOK_AE,):
    check(W(site) == orig, "gancho main+0x%x = %08x" % (site, orig))
    check(W(g) == gw, "guarda main+0x%x = %08x" % (g, gw))
    b = js["symbols"][tgt] - site
    check(-(1 << 27) <= b < 1 << 27, "salto até %s ao alcance" % tgt)
check(ld["g_move_go"] == gc.HOOK_CORE[3] and (W(0x2c2172c) >> 5 & 0x3fff) * 4 + 0x2c2172c == ld["g_move_skip"],
      "o tbnz do gancho salta para g_move_skip (main+0x%x)" % ld["g_move_skip"])
# todo o equipamento: o desvio em main+0x2c21724, no caminho único entre a junção main+0x2c2171c e o desvio da base
check(ld["g_ae_back"] == gc.HOOK_AE[3] and [W(a) for a in range(0x2c2171c, 0x2c21730, 4)] ==
      [0x395a9668, 0x910ca277, 0x5280189c, 0xf9000bea, 0x370800e8], "desvio do todo o equipamento entre a junção e o da base")
# (payload/entry.S, ae_hook guarda só x8 e x10): todos os saltos diretos do .text para main+0x2c21710..0x2c2172f são
# os três caminhos da junção, dois logo depois de um bl
import array
TX = array.array("I"); TX.frombytes(m[:0x3c461d0])
def btarget(i, w):
    if w >> 26 & 0x1f == 5: o = w & 0x3ffffff; return i * 4 + (o - ((o & 0x2000000) << 1)) * 4          # b, bl
    if w & 0xff000010 == 0x54000000 or w & 0x7e000000 == 0x34000000:                                  # b.cond, cbz
        o = w >> 5 & 0x7ffff; return i * 4 + (o - ((o & 0x40000) << 1)) * 4
    if w & 0x7e000000 == 0x36000000: o = w >> 5 & 0x3fff; return i * 4 + (o - ((o & 0x2000) << 1)) * 4  # tbz
    return None
ins = sorted((i * 4, t) for i, w in enumerate(TX) if w >> 26 & 0x1f == 5 or w >> 24 == 0x54 or w & 0x7c000000 == 0x34000000
             for t in [btarget(i, w)] if t is not None and 0x2c21710 <= t < 0x2c21730)
check(ins == [(0x2c21678, 0x2c21710), (0x2c216e8, 0x2c2171c), (0x2c2170c, 0x2c21714), (0x2c21880, 0x2c2171c)] and
      W(0x2c216dc) >> 26 == 0x25 and W(0x2c21874) >> 26 == 0x25 and [W(a) for a in (0x2c216e0, 0x2c216e4, 0x2c2187c, 0x2c21878)] ==
      [0xb90033ff, 0xaa1703ea, 0xb90033ff, 0xaa1703ea] and [W(a) for a in range(0x2c2170c, 0x2c2171c, 4)] ==
      [0x14000002, 0xf81e83bf, 0x52800028, 0xb90033e8],
      "os únicos saltos para a junção main+0x2c2171c..0x2c2172f: %s" % ", ".join("0x%x->0x%x" % x for x in ins))
check(m[0x484c080:0x484d000] == bytes(0x484d000 - 0x484c080), "fim da página do rodata (main+0x484c080..0x484d000) zerado")
G = gc.Gen.__new__(gc.Gen); G.sym = js["symbols"]
lst = gc.Gen.ae_list(G)
check(0x484c080 <= js["symbols"]["AE_LIST"] and js["symbols"]["AE_LIST"] + len(lst) <= gc.AE_LIST_END,
      "a lista do todo o equipamento (%d bytes) cabe em main+0x%x..0x%x" % (len(lst), js["symbols"]["AE_LIST"], gc.AE_LIST_END))
check(S(ld["AE_PREFIX"]) == gc.AE_PREFIX_S and m[ld["AE_PREFIX"] - 1] == 0, '"Item_" em main+0x%x' % ld["AE_PREFIX"])
for n, a in sorted(gc.RODATA.items(), key=lambda x: x[1]):
    check(S(a) == n and m[a - 1] == 0, '"%s" em main+0x%x' % (n, a))
check(all(name in gc.RODATA or name.encode() + b"\0" not in m for _, name in gc.ALL_EQUIP),
      "os nomes escritos pelo cheat não estão no main (os que estão vão em RODATA)")
check(ld["g_speed1_back"] == 0x93542c and ld["g_speed2_back"] == 0x9354e4, "voltas da velocidade")
lo, hi = js["base"], 0x3c47000
check(m[lo - 0x10:hi] == bytes(hi - lo + 0x10), "área livre main+0x%x..0x%x zerada (fim do .text)" % (lo, hi))
check(lo + len(open(os.path.join(HERE, "..", "payload", "payload.bin"), "rb").read()) <= hi, "o payload cabe")
for k, s in (("S_NEXTBANC", "NextBanc"), ("S_NEXTSTART", "NextStartPos"), ("S_BOOTEVENT", "BootEventName"),
             ("S_CHECKAIR", "IsCheckAir"), ("S_SCRIPT", "Script")):
    check(S(ld[k]) == s and m[ld[k] - 1] == 0, '"%s" em main+0x%x' % (s, ld[k]))
check(Q(ld["VT_CTRL"] + 0xe8) == ld["cct_change_position"], "vtable do controlador: +0xe8 = change_position")
for k in ("VT_ACTOR", "VT_PLAYER", "VT_VIEW", "VT_LINK"):
    check(0x484d000 <= ld[k] < 0x4d46b80 and ld["CAVE"] < 0x4d46b80 and Q(ld[k]) < 0x3c461d0, "%s aponta para código" % k)
for k in [k for k in ld if k.startswith("SLOT_")]:
    check(0x484d000 <= ld[k] < 0x4ea0000, "%s no .data/.bss" % k)
for k in ("ev_make_arg", "ev_request", "ev_set_link", "ev_release_link", "gd_get_bool", "gd_set_bool", "wm_set_time",
          "cct_change_position", "pouch_edit", "pouch_count"):   # funções: no .text, depois de um ret/salto ou de zeros
    p = W(ld[k] - 4)
    check(ld[k] < 0x3c461d0 and W(ld[k]) != 0 and (p == 0xd65f03c0 or p >> 26 == 5 or p == 0 or p == 0xd503201f),
          "%s main+0x%x começa uma função" % (k, ld[k]))
print("\n%d erro(s)" % len(bad)); sys.exit(1 if bad else 0)
