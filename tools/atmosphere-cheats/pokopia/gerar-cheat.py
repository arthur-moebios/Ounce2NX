#!/usr/bin/env python3
"""Gera cheats do Atmosphère para o Pokopia (2.0.1 ou 3.0.0) rodando no Ounce2NX.

uso: python3 -I gerar-cheat.py [--jogo 2.0.1|3.0.0|<main do jogo>] <o2n-game.nso> <pasta de saída>

--jogo diz a versão do jogo (sem ele: 2.0.1). Pode ser o próprio arquivo main
do jogo (exefs/main): a versão sai do build ID dele.

Para o Atmosphère, o "main" do título é o runtime do Ounce2NX, e o jogo fica
em outro endereço, sorteado a cada início. O runtime guarda esse endereço numa
variável; cada cheat lê a variável e escreve a partir dela. O nome do arquivo
(build ID) e a posição da variável mudam com a versão do runtime: gere de novo
quando trocar o NSP. Use o build/o2n-game.nso com que o NSP foi empacotado.

As palavras vêm de patches/90-gameplay.ini (2.0.1) ou
patches/90-gameplay-3.0.0.ini (3.0.0), gerados de asm/.
"""
import os, re, struct, sys

TITLE = "0100289584648000"   # title_id do perfil games/pokopia
# (nome no menu, opção do .ini ou None para o original, grupo)
CHEATS = [("Corrida 1.25x", "run:x125", "run"), ("Corrida 1.5x", "run:x150", "run"),
          ("Corrida 2x", "run:x200", "run"), ("Corrida normal (desfaz)", None, "run"),
          ("Coleta 2x", "drops:x2", "drops"), ("Coleta 3x", "drops:x3", "drops"),
          ("Coleta normal (desfaz)", None, "drops"),
          ("Texto na hora", "text:instant", "text"), ("Texto normal (desfaz)", None, "text"),
          ("Criar sem gastar materiais", "craft:keep", "craft"),
          ("Criar sem ter materiais", "craft:free", "craft"),
          ("Criar normal (desfaz)", None, "craft")]

# Tudo o que muda de uma versão do jogo para outra.
#  main_off: o main do jogo depois do rtld (o rtld é o mesmo nas duas: 0x20000)
#  pad: zeros executáveis no fim do texto do main (fim do texto .. início do ro)
#  guard: a instrução seguinte a cada ponto, que ninguém altera: sem ela, nada
#    é escrito (o jogo ainda não carregou, ou é outra versão)
#  save: ponteiro para o save carregado; bag: bolsa própria (130 espaços de 16
#    bytes); slot_vt: o primeiro campo de todo espaço, prova de que é a bolsa;
#  coins: moedas (u32); pp: jogador 1, u16 em +8 e +0xa (um por tipo de mundo);
#  abil: bits 6..9 = habilidades 102..105, que aumentam o PP;
#  tuning: -> -> -> tabela com o PP máximo; pp_max: o campo do máximo sem
#    nenhuma dessas habilidades e com cada uma delas (102..105)
VERSOES = {
    "2.0.1": dict(
        main_build="76A489F3BD3642FA5E18BD83D32C98BACC5F7D0E", ini="90-gameplay.ini",
        main_off=0x20000, pad=(0x2749480, 0x274A000),
        guard={0x6D8C50: 0x1E202008, 0x79761C: 0x7100011F, 0xE95614: 0xA9434FF4,
               0x74F380: 0xD10303FF, 0x74E1BC: 0xAA1503E0, 0x74DF10: 0xD360FC02,
               0xEEE154: 0x2A0003E1, 0xEEE1A0: 0xF9455D08},
        save=0x3561930, bag=0x13D5150, slot_vt=0x322C1D8, coins=0x7416AC, pp=0x250C50,
        abil=0x4A26A8 + 12, tuning=0x3483B70, pp_max=(0x260, 0x280, 0x284, 0x288, 0x28C)),
    "3.0.0": dict(
        main_build="24B7F2793553D9D274609FDD0DB4B90F032C50DB", ini="90-gameplay-3.0.0.ini",
        main_off=0x20000, pad=(0x288F600, 0x2890000),
        guard={0x75B3C0: 0x1E202008, 0x823FA4: 0x7100011F, 0xF8B254: 0xA9434FF4,
               0x7D7020: 0xD10303FF, 0x7D5E3C: 0xAA1503E0, 0x7D5B98: 0xD360FC02,
               0xFE9FD4: 0x2A0003E1, 0xFEA020: 0xF9426108},
        save=0x36E3E78, bag=0x1402620, slot_vt=0x33961F8, coins=0x75F794, pp=0x25D150,
        abil=0x4AEBAC + 12, tuning=0x35FA578, pp_max=(0x264, 0x284, 0x288, 0x28C, 0x290)),
}
SLOTS, COINS_MAX = 130, 999999


def die(m):
    sys.exit("gerar-cheat: " + m)


def lz4(s, n):
    o, i = bytearray(), 0
    while i < len(s):
        t = s[i]; i += 1; l = t >> 4
        if l == 15:
            while True:
                b = s[i]; i += 1; l += b
                if b != 255: break
        o += s[i:i + l]; i += l
        if i >= len(s): break
        d = s[i] | s[i + 1] << 8; i += 2; m = t & 15
        if m == 15:
            while True:
                b = s[i]; i += 1; m += b
                if b != 255: break
        for _ in range(m + 4): o.append(o[-d])
    if len(o) != n: die("NSO corrompido")
    return bytes(o)


def nso(path):
    f = open(path, "rb").read()
    if f[:4] != b"NSO0": die("%s não é um NSO" % path)
    flags, img = struct.unpack_from("<I", f, 0xC)[0], bytearray()
    for k in range(3):
        off, mem, size = struct.unpack_from("<III", f, 0x10 + 16 * k)
        c = struct.unpack_from("<I", f, 0x60 + 4 * k)[0]
        part = lz4(f[off:off + c], size) if flags >> k & 1 else f[off:off + size]
        img += bytes(mem - len(img)) + part
    text = struct.unpack_from("<I", f, 0x18)[0]
    return f[0x40:0x48].hex().upper(), bytes(img), text


def base_var(img, text):
    """O endereço de g_b.dst: o que o código soma ao imprimir 'mapped ... at'."""
    W = struct.unpack_from("<%dI" % (text // 4), img)
    s = img.find(b"mapped %-8s at 0x%lx\0")
    if s < 0: die("este runtime não tem a mensagem esperada")

    def page(i):  # adrp em i -> página
        v = (W[i] >> 5 & 0x7FFFF) << 2 | W[i] >> 29 & 3
        return (i * 4 & ~0xFFF) + ((v - (1 << 21) if v >> 20 else v) << 12)
    isadrp = lambda w: w & 0x9F000000 == 0x90000000
    isadd = lambda w: w & 0xFFC00000 == 0x91000000
    isldr = lambda w: w & 0xFFC00000 == 0xF9400000

    def regbase(i, reg):  # valor de reg antes de i, por adrp + add
        for a in range(i - 1, max(0, i - 60), -1):
            if isadd(W[a]) and W[a] & 31 == reg:
                src = W[a] >> 5 & 31
                for p in range(a - 1, max(0, a - 60), -1):
                    if isadrp(W[p]) and W[p] & 31 == src:
                        return page(p) + (W[a] >> 10 & 0xFFF)
                return None
        return None
    refs = [i for i in range(len(W) - 12) if isadrp(W[i]) and any(
        isadd(W[k]) and W[k] >> 5 & 31 == W[i] & 31 and
        page(i) + (W[k] >> 10 & 0xFFF) == s for k in range(i + 1, i + 12))]
    found = set()
    for r in refs:
        for i in range(r, min(r + 40, len(W) - 1)):
            x = W[i] & 31
            # ldr xN,[base,#imm] ; add xN,xN,xM
            if isldr(W[i]) and W[i + 1] & 0xFFE0FC00 == 0x8B000000 and \
                    W[i + 1] & 31 == x and x in (W[i + 1] >> 5 & 31, W[i + 1] >> 16 & 31):
                b = regbase(i, W[i] >> 5 & 31)
                if b is not None: found.add(b + (W[i] >> 10 & 0xFFF) * 8)
    # Segunda prova: src e dst carregados juntos, para mapear o código.
    ok = set()
    for i in range(len(W) - 1):
        if isldr(W[i]) and isldr(W[i + 1]) and W[i] >> 5 & 31 == W[i + 1] >> 5 & 31 and \
                (W[i] >> 10 & 0xFFF) == (W[i + 1] >> 10 & 0xFFF) - 1 and W[i] & 31 == 2 and W[i + 1] & 31 == 1:
            b = regbase(i, W[i] >> 5 & 31)
            if b is not None: ok.add(b + (W[i + 1] >> 10 & 0xFFF) * 8)
    both = found & ok
    if len(both) != 1: die("não achei a variável com certeza (%s / %s)" % (
        sorted(map(hex, found)), sorted(map(hex, ok))))
    return both.pop()


def load_ini(path):
    patches, orig, code = {}, {}, {}
    for l in open(path):
        m = re.match(r"patch = @(\S+) main\+0x(\w+) 0x(\w+) (\S+)", l)
        if m:
            a = int(m[2], 16)
            orig[a] = int(m[3], 16)
            patches.setdefault(m[1], {})[a] = m[4]
        elif l.startswith("code = "):
            t = l.split()[2:]
            for i, w in enumerate(t[1:]): code[int(t[0][5:], 16) + 4 * i] = w
    return patches, orig, code


def b_to(site, target):
    return 0x14000000 | (target - site) >> 2 & 0x3FFFFFF


def build(ini, V):
    patches, orig, code = load_ini(ini)
    (PAD, PAD_END), GUARD = V["pad"], V["guard"]
    if set(GUARD) != set(orig): die("os pontos de %s não são os da tabela" % ini)
    lo = min(code)
    if PAD + max(code) + 4 - lo > PAD_END: die("o código não cabe no fim do texto")
    at = lambda c: PAD + c - lo
    groups = {}
    for opt, p in patches.items(): groups.setdefault(opt.split(":")[0], set()).update(p)
    out = []
    for name, opt, group in CHEATS:
        lines = []
        for site in sorted(groups[group]):
            new, body = orig[site], []
            tok = patches[opt].get(site) if opt else None
            if tok and tok.startswith("b:cave+"):
                c = int(tok[7:], 16)
                new = b_to(site, at(c))
                words = []
                while not words or words[-1] >> 26 != 5:  # até o desvio de volta
                    t = code[c]
                    words.append(b_to(at(c), int(t[7:], 16)) if t.startswith("b:main+") else int(t, 16))
                    c += 4
                if len(words) & 1: words.append(0xD503201F)
                body.append("400E0000 00000000 %08X" % at(int(tok[7:], 16)))
                body.append("980EE0F0")  # R14 += R15
                body += ["680E1000 %08X %08X" % (words[k + 1], words[k]) for k in range(0, len(words), 2)]
            elif tok:
                new = int(tok, 16)
            lines += ["400D0000 00000000 %08X" % GUARD[site], "C045D2F0 %08X" % (site + 4),
                      "400C0000 00000000 %08X" % new, "C046C2F0 %08X" % site] + body + \
                     ["A4CF0200 %08X" % site, "20000000", "20000000"]
        out.append((name, lines))
    return out


# --- Cheats de dados: bolsa, moedas e PP. R15 = main do jogo. ---
q = lambda v: "%08X %08X" % (v >> 32, v & 0xFFFFFFFF)
load = lambda t, r, b, a: "5%d0%X2%X%02X %08X" % (t, r, b, a >> 32, a & 0xFFFFFFFF)
store = lambda t, r, b, a: "A%d%X%X020%X %08X" % (t, r, b, a >> 32, a & 0xFFFFFFFF)
setr = lambda r, v: "400%X0000 %s" % (r, q(v))
math = lambda op, r, a, v: "98%X%X%X100 %s" % (op, r, a, q(v))   # 0 soma, 4 >>, 5 e
iff = lambda c, r, v: "C08%d%X400 %s" % (c, r, q(v))             # 2 >=, 3 <, 5 ==, 6 !=
END = "20000000"


def with_save(V, body):
    """R1 = save, R2 = bolsa; só roda com um save carregado e reconhecido."""
    return [load(8, 1, 15, V["save"]), iff(6, 1, 0), math(0, 2, 1, V["bag"]), load(8, 3, 2, 0),
            math(0, 4, 15, V["slot_vt"]), "C0853540"] + body + [END, END]


def bag99(V, least):
    return with_save(V, [setr(7, 99), "300E0000 %08X" % SLOTS,
                      load(8, 3, 2, 8),                        # item (u32) e quantidade (u8)
                      math(5, 5, 3, 0x1FFF), iff(6, 5, 0),     # há um item
                      math(4, 6, 3, 32), math(5, 6, 6, 0xFF),
                      iff(2, 6, least), iff(3, 6, 99), store(1, 7, 2, 12), END, END, END,
                      math(0, 2, 2, 16), "310E0000"])


def coins(V):
    C = V["coins"]
    return with_save(V, [setr(3, 0), load(4, 3, 1, C), iff(3, 3, COINS_MAX),
                         setr(7, COINS_MAX), store(4, 7, 1, C), END])


def pp(V):
    PP, M = V["pp"], V["pp_max"]
    body = [load(8, 8, 15, V["tuning"]), load(8, 8, 8, 0), load(8, 8, 8, 0),
            setr(9, 0), load(2, 9, 1, V["abil"]), setr(7, 0), load(4, 7, 8, M[0])]
    for bit, off in zip((6, 7, 8, 9), M[1:]):
        body += [math(5, 10, 9, 1 << bit), iff(6, 10, 0), load(4, 7, 8, off), END]
    body += [iff(2, 7, 1), iff(3, 7, 10000)]                   # um máximo plausível
    for off in (8, 10):
        body += [setr(3, 0), load(2, 3, 1, PP + off), "C0833570", store(2, 7, 1, PP + off), END]
    return with_save(V, body + [END, END])


def data_cheats(V):
    return [("Bolsa: todos os itens x99", bag99(V, 1)),
            ("Bolsa: x99 so onde ja tem 2 ou mais", bag99(V, 2)),
            ("Moedas 999999", coins(V)), ("PP sempre cheio", pp(V))]


def versao(arg):
    """A versão do jogo: '2.0.1', '3.0.0' ou o arquivo main do jogo (pelo build ID)."""
    if arg in VERSOES: return arg
    if not os.path.isfile(arg): die("versão do jogo desconhecida: %s (%s)" % (arg, ", ".join(VERSOES)))
    f = open(arg, "rb").read(0x60)
    if f[:4] != b"NSO0": die("%s não é um NSO" % arg)
    bid = f[0x40:0x54].hex().upper()
    for v, V in VERSOES.items():
        if V["main_build"] == bid: return v
    die("main do jogo com build ID %s: versão sem tabela" % bid)


def write(out, bid, var, v):
    V = VERSOES[v]
    ini = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patches", V["ini"])
    head = ["580F0000 %08X" % var, "780F0000 %08X" % V["main_off"]]  # R15 = main do jogo
    d = os.path.join(out, "atmosphere", "contents", TITLE, "cheats")
    os.makedirs(d, exist_ok=True)
    cheats = data_cheats(V) + build(ini, V)
    with open(os.path.join(d, bid + ".txt"), "w", newline="\n") as f:
        f.write("\n\n".join("[%s]\n%s" % (n, "\n".join(head + l)) for n, l in cheats) + "\n")
    with open(os.path.join(d, "toggles.txt"), "w", newline="\n") as f:  # começam desligados
        f.write("".join("[%s]\nfalse\n" % n for n, _ in cheats))
    return os.path.join(d, bid + ".txt")


def main(argv):
    v = "2.0.1"
    if argv[:1] == ["--jogo"] and len(argv) > 1: v, argv = versao(argv[1]), argv[2:]
    if len(argv) != 2: sys.exit(__doc__)
    bid, img, text = nso(argv[0])
    var = base_var(img, text)
    path = write(argv[1], bid, var, v)
    print("jogo %s, runtime %s, variável em main+0x%x\n%s" % (v, bid, var, path))


if __name__ == "__main__":
    main(sys.argv[1:])
