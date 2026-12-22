#!/usr/bin/env python3
"""Gera os cheats do Atmosphère para o Zelda: Ocarina of Time (Switch 2, atualização 131072, main e0f3ccfa)
rodando no Ounce2NX: as ferramentas de depuração do Hookshot (porte de PC) refeitas como código do jogo.

uso: python3 -I gerar-cheat.py <o2n-game.nso> <pasta de saída> [--info]

Para o Atmosphère, o "main" do título é o runtime do Ounce2NX; o jogo fica em memória que o runtime aloca, num
endereço sorteado a cada início, guardado numa variável do runtime (g_b.dst). Cada cheat lê essa variável. O nome
do arquivo (build ID) e a posição da variável mudam a cada build do runtime: gere de novo com o build/o2n-game.nso
com que o NSP foi empacotado. O código (payload/payload.bin, de payload/*.c e *.S) não muda com o runtime.

--info mostra o que foi achado no runtime e o tamanho de cada cheat (em opcodes; o Atmosphère aceita até 256 por
cheat e 1024 somando os ligados).
"""
import json, os, struct, sys

TITLE = "01003B3F305EA000"   # program id do NSP do Ounce2NX para o Zelda (perfil games/oot-test)
MAIN_OFF = 0x20000           # o main do jogo depois do rtld (imagem do rtld da 131072: 0x20000)
HERE = os.path.dirname(os.path.abspath(__file__))

# Pontos do jogo (main da 131072). Cada um: (ponto, palavra original, destino no payload, guarda, palavra da guarda).
# A guarda é a instrução seguinte, que nada muda: sem ela igual, nada é escrito (jogo ainda não carregado ou outra
# versão). Conferidos no main por teste/teste-estatico.py.
HOOK_CORE = (0x2c2172c, 0x370800e8, "zc_hook", 0x2c21730, 0xbd400280)       # atualização do Link (f_82c415e0)
HOOK_SPEED = ((0x935428, 0x52a84e09, "zc_speed1", 0x93542c, 0x1e270121),    # velocidade do Link (f_809552f0)
              (0x9354e0, 0x52a84e09, "zc_speed2", 0x9354e4, 0x1e270121))
GUARD = HOOK_CORE[3:]
HOOK_AE = (0x2c21724, 0x5280189c, "ae_hook", 0x2c21728, 0xf9000bea)          # (todo o equipamento: mesma função)

# Botões (máscaras do HID do Atmosphère)
A, B, X, Y, L3, R3, L, R, ZL, ZR, PLUS, MINUS = (1 << i for i in range(12))
LEFT, UP, RIGHT, DOWN = 1 << 12, 1 << 13, 1 << 14, 1 << 15
SL_LEFT, SL_UP, SL_RIGHT, SL_DOWN = 1 << 16, 1 << 17, 1 << 18, 1 << 19
MOD = ZL | ZR
K_TIME, K_ITEMS = MOD | RIGHT, MOD | R3   # (viajar, trocar idade e voo não têm atalho: valem enquanto ligados)

# Destinos: a tabela oot_destinations do Hookshot (host/hos_main.c, build e0f3ccfa): mapa da criança, mapa do adulto
# (None: não há), ponto de chegada e evento de chegada (iguais nas duas idades em todos estes).
DEST = [
    ("Floresta Kokiri", "KokiriForest_Child", "KokiriForest_Adult", "LostWoodBridge_FrontOfHyruleField", "Dm_SY_BancChangeArrive"),
    ("Campo de Hyrule", "HyruleField_Child", "HyruleField_Adult", "HyruleField_FrontOfLostWoodBridge", "Dm_SY_BancChangeArrive"),
    ("Vila Kakariko", "KakarikoVillage_Child", "KakarikoVillage_Adult", "KakarikoVillage_Entrance", "Dm_SY_BancChangeArrive_KakarikoVillage_01"),
    ("Mercado", "Market_Child", "Market_Adult", "Market_Entrance", "Dm_SY_BancChangeArrive_Market_02"),
    ("Castelo de Hyrule (adulto: de Ganon)", "HyruleCastle", "GanonCastle", None, None),
    ("Bosque Perdido", "LostWood_Child", "LostWood_Adult", "LostWood_FrontOfSacredForestMeadow", "Dm_SY_BancChangeArrive_LostWood"),
    ("Prado Sagrado", "SacredForestMeadow_Child", "SacredForestMeadow_Adult", "OutsideOfForestTemple", "Dm_SY_BancChangeArrive_SacredForestMeadow_01"),
    ("Lago Hylia", "HyruleField_Child", "HyruleField_Adult", "LakeHylia_FromGerudoValley", "Dm_SY_BancChangeArrive_LakeHylia_02"),
    ("Cemiterio", "Graveyard_Child", "Graveyard_Adult", "GraveYard_KakarikoSide", "Dm_SY_BancChangeArrive_Graveyard_01"),
    ("Trilha da Montanha da Morte", "DeathMountainTrail_Child", "DeathMountainTrail_Adult", "MountainTrail_KakarikoSide", "Dm_SY_BancChangeArrive_DeathMountainTrail_01"),
    ("Cratera da Montanha da Morte", "DeathMountainCrater_Child", "DeathMountainCrater_Adult", "Crater_GoronCitySide", "DeathMountainCrater_Arrive"),
    ("Cidade Goron", "GoronCity_Child", "GoronCity_Adult", "GoronCity_MountainTrailSide", "Dm_SY_BancChangeArrive_GoronCity_01"),
    ("Rio Zora", "ZoraRiver_Child", "ZoraRiver_Adult", "ZoraRiver_Entrance", "Dm_SY_BancChangeArrive"),
    ("Dominio Zora", "ZoraDomain_Child", "ZoraDomain_Adult", "ZoraDomain_FromZoraRiver", "Dm_SY_BancChangeArrive"),
    ("Fonte Zora", "ZoraFountain_Child", "ZoraFountain_Adult", "ZoraFountain_FromZoraDomain", "Dm_SY_BancChangeArrive"),
    ("Vale Gerudo", "GerudoValley_Child", "GerudoValley_Adult", "GerudoValley_Entrance", "FromHyruleField_ArriveGerudoValley"),
    ("Fortaleza Gerudo (so adulto)", None, "GerudoFortress_Adult", "GerudoFortress_FromHountedWasteland", "Dm_SY_BancChangeArrive_GerudoFortress_02"),
    ("Deserto Assombrado", "HountedWasteland_Child", "HountedWasteland_Adult", "HountedWasteland_FromGerudoFortress", "FromGerudoFortress_ArriveWateland"),
    ("Colosso do Deserto", "DesertColossus_Child", "DesertColossus_Adult", "DesertColossus_FromHountedWasteland", "Dm_SY_BancChangeArrive_DesertColossus_01"),
    ("Arvore Deku (dentro)", "InsideTheDekuTree", "InsideTheDekuTree", "Entrance", "Dm_SY_BancChangeArrive_InsideTheDekuTree_01"),
    ("Caverna dos Dodongos", "DodongoCavern", "DodongoCavern", "DodongoCavern_MountainTrailSide", "Dm_SY_BancChangeArrive"),
    ("Barriga do Jabu-Jabu", "InsideJabuJabuBelly", "InsideJabuJabuBelly", "InsideJabuJabuBelly_FromZoraFountain", "Dm_SY_BancChangeArrive"),
    ("Templo da Floresta", "ForestTemple", "ForestTemple", "ForestTemple", "Dm_SY_BancChangeArrive"),
    ("Templo do Fogo", "FireTemple", "FireTemple", "FireTemple", "Dm_SY_BancChangeArrive"),
    ("Templo da Agua", "WaterTemple", "WaterTemple", "WaterTemple_FromLakeHylia", "SageOfWater_Arrival_WaterTemple"),
    ("Templo das Sombras", "ShadowTemple", "ShadowTemple", "Entrance", "ShadowTemple_Arrive"),
    ("Templo do Espirito", "SpiritTemple", "SpiritTemple", "SpiritTemple_FromRightHand", "Dm_SY_BancChangeArrive"),
    ("Fundo do Poco", "BottomOfTheWell", "BottomOfTheWell", "Well_KakarikoSide", "Dm_SY_BancChangeArrive"),
    ("Caverna de Gelo", "IceCavern", "IceCavern", "IceCavern_FromZoraFountain", "SageOfWater_Arrival_IceCavern"),
    ("Campo de Treino Gerudo", "GerudoTrainingGround", "GerudoTrainingGround", "GerudoTrainingGround_FromGerudoFortress", "FromGerudoFortress_ArriveTrainingGround"),
    ("Castelo de Ganon (dentro)", "InsideGanonCastle", "InsideGanonCastle", "Entrance", "Dm_SY_BancChangeArrive_InsideGanonCastle_01"),
]
# O castelo tem ponto e evento diferentes por idade: dois cheats.
DEST[4:5] = [("Castelo de Hyrule (crianca)", "HyruleCastle", None, "HyruleCastle_Entrance", "Dm_SY_BancChangeArrive_HyruleCastle_01"),
             ("Castelo de Ganon (adulto, fora)", None, "GanonCastle", "GanonCastleEntrance", "Dm_SY_BancChangeArrive_GanonCastle_01")]

EV_TRAVEL = "Dm_SY_BancChangeGo"   # o evento da viagem (o do Hookshot; vai na caixa postal com o destino)

# Itens para andar por tudo (nomes do editor de inventário do Hookshot, gpu/vk/oot_cheat_items.h), dados só se o
# Link não tem nenhum: (quantidade, nome)
ITEMS = [(1, "Item_Longshot"), (1, "Armor_Adult_HoverBoot"), (1, "Armor_Adult_HeavyBoot"), (1, "Armor_Adult_Zora"),
         (1, "Armor_Adult_Goron"), (1, "Item_Scale_Gold"), (1, "Armor_Adult_Gauntlet_Gold"), (1, "Item_Hammer"),
         (1, "Item_Ocarina_Time"), (1, "Item_GlassTruth"), (1, "Item_BombBag_Large"), (20, "Item_Bomb")]
# Todo o equipamento (payload/allequip.c, sem base nem atalho): cada conteúdo da bolsa que o Link não tem, uma vez por
# ativação, do editor de inventário do Hookshot (gpu/vk/oot_cheat_items.h); de criança e de adulto. Das melhorias, só a
# maior (como em ITEMS); o menor antes do maior onde vão os dois. (quantidade, nome)
ALL_EQUIP = [(1, "Weapon_Sword_Kokiri"), (1, "Weapon_Sword_Master"), (1, "Weapon_Sword_Biggoron"),
             (1, "Weapon_Shield_Deku"), (1, "Weapon_Shield_Hylian"), (1, "Weapon_Shield_Mirror"),
             (1, "Armor_Adult_Goron"), (1, "Armor_Adult_Zora"), (1, "Armor_Adult_HeavyBoot"), (1, "Armor_Adult_HoverBoot"),
             (1, "Weapon_Range_SlingShot"), (1, "Item_BulletBag_Large"), (30, "Item_DekuSeed"),
             (1, "Weapon_Range_Bow"), (1, "Item_Quiver_Large"), (30, "Item_Arrow_Normal"),
             (1, "Item_Arrow_Fire"), (1, "Item_Arrow_Ice"), (1, "Item_Arrow_Light"), (1, "Item_Boomerang"),
             (1, "Item_Hookshot"), (1, "Item_Longshot"), (1, "Item_Hammer"), (1, "Item_GlassTruth"),
             (1, "Item_DinFire"), (1, "Item_FaroreWind"), (1, "Item_NayruLove"),
             (1, "Item_FairyBless_MP"), (1, "Item_FairyBless_MPDouble"), (1, "Item_FairyBless_DefenseDouble"),
             (1, "Item_BombBag_Large"), (20, "Item_Bomb"), (20, "Item_Bombchu"), (10, "Item_DekuStick"),
             (20, "Item_DekuNut"), (4, "Item_Bottle"), (1, "Item_Ocarina_Time"),
             (1, "Item_Gauntlet_Goron"), (1, "Armor_Adult_Gauntlet_Gold"), (1, "Item_Scale_Gold"),
             (1, "Item_Token_Gerudo")]
# As canções (também do editor): a flag salva IsGet.<nome> (MurmurHash3 de 32 bits, semente 0), com o setter do jogo
SONGS = ["Item_Melody_ZeldaLullaby", "Item_Melody_EponaSong", "Item_Melody_SariaSong", "Item_Melody_SunSong",
         "Item_Melody_TimeSong", "Item_Melody_StormSong", "Item_Melody_ForestMinuet", "Item_Melody_FireBolero",
         "Item_Melody_WaterSerenade", "Item_Melody_ShadowNocturne", "Item_Melody_SpiritRequiem",
         "Item_Melody_LightPrelude"]
# Os nomes que o rodata do main já tem (texto terminado em zero, conferido por teste/teste-estatico.py): o cheat só
# aponta para eles; os outros vão escritos depois da lista, sem o "Item_" (que o código põe: AE_PREFIX)
RODATA = {"Weapon_Sword_Kokiri": 0x3f14340, "Weapon_Sword_Master": 0x3f14355, "Weapon_Sword_Biggoron": 0x3f1437e,
          "Weapon_Shield_Deku": 0x3f143af, "Weapon_Shield_Hylian": 0x3f143c3, "Weapon_Shield_Mirror": 0x3f143d9,
          "Armor_Adult_Goron": 0x3f1441b, "Armor_Adult_Zora": 0x3f1442e, "Armor_Adult_HeavyBoot": 0x3f1455f,
          "Armor_Adult_HoverBoot": 0x3f14548, "Item_BulletBag_Large": 0x3f14010, "Weapon_Range_Bow": 0x3e11925,
          "Item_Quiver_Large": 0x3f1403a, "Item_Arrow_Fire": 0x3dcee2d, "Item_Arrow_Ice": 0x3d00ab9,
          "Item_Arrow_Light": 0x3d99e39, "Item_Boomerang": 0x3d4c24b, "Item_BombBag_Large": 0x3f14026,
          "Item_Bomb": 0x3cef69b, "Item_Bombchu": 0x3cef6a5, "Item_DekuStick": 0x3dda23d, "Item_DekuNut": 0x3d0c0bf,
          "Item_Ocarina_Time": 0x3f13e35, "Armor_Adult_Gauntlet_Gold": 0x3f13ec4, "Item_Scale_Gold": 0x3f13e83,
          "Item_Token_Gerudo": 0x3f13e94}
AE_PREFIX_S = "Item_"
AE_TTL = 150        # atualizações do Link sem os cheats até poder dar de novo (~5 s)
AE_LIST_END = 0x484d000   # fim da página do rodata (a lista vai de AE_LIST até aqui)
TTL = 30            # atualizações do Link que um recurso contínuo dura sem o cheat (~1 s)
TTL_ONE = 45        # o mesmo para viajar e trocar idade: desligado por mais que isso (~1,5 s), ligar de novo refaz
FLY_STEP = 0.35     # voo: unidades do jogo por atualização do Link (~10 m/s a 30 por segundo)
OPS_MAX = 0x100


def mm3(data, seed=0):
    """MurmurHash3 x86 de 32 bits (os nomes das flags do jogo)"""
    c1, c2, h, n, M = 0xcc9e2d51, 0x1b873593, seed, len(data), 0xFFFFFFFF
    rotl = lambda x, r: (x << r | x >> (32 - r)) & M
    for i in range(0, n // 4 * 4, 4):
        h = (rotl(h ^ (rotl(int.from_bytes(data[i:i + 4], "little") * c1 & M, 15) * c2 & M), 13) * 5 + 0xe6546b64) & M
    t = int.from_bytes(data[n // 4 * 4:], "little")
    if n & 3: h ^= rotl(t * c1 & M, 15) * c2 & M
    h ^= n; h ^= h >> 16; h = h * 0x85ebca6b & M; h ^= h >> 13; h = h * 0xc2b2ae35 & M
    return h ^ h >> 16


def die(m):
    sys.exit("gerar-cheat: " + m)


# --- O runtime ---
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
    segs = []
    for k in range(3):
        off, mem, size = struct.unpack_from("<III", f, 0x10 + 16 * k)
        c = struct.unpack_from("<I", f, 0x60 + 4 * k)[0]
        part = lz4(f[off:off + c], size) if flags >> k & 1 else f[off:off + size]
        img += bytes(mem - len(img)) + part
        segs.append((mem, size))
    bss = struct.unpack_from("<I", f, 0x3C)[0]
    return f[0x40:0x48].hex().upper(), bytes(img), segs, bss


def base_var(img, text):
    """O endereço de g_b.dst: o que o código soma ao imprimir 'mapped ... at' (como no gerador do Pokopia)."""
    W = struct.unpack_from("<%dI" % (text // 4), img)
    s = img.find(b"mapped %-8s at 0x%lx\0")
    if s < 0: die("este runtime não tem a mensagem esperada")

    def page(i):
        v = (W[i] >> 5 & 0x7FFFF) << 2 | W[i] >> 29 & 3
        return (i * 4 & ~0xFFF) + ((v - (1 << 21) if v >> 20 else v) << 12)
    isadrp = lambda w: w & 0x9F000000 == 0x90000000
    isadd = lambda w: w & 0xFFC00000 == 0x91000000
    isldr = lambda w: w & 0xFFC00000 == 0xF9400000

    def regbase(i, reg):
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
            if isldr(W[i]) and W[i + 1] & 0xFFE0FC00 == 0x8B000000 and \
                    W[i + 1] & 31 == x and x in (W[i + 1] >> 5 & 31, W[i + 1] >> 16 & 31):
                b = regbase(i, W[i] >> 5 & 31)
                if b is not None: found.add(b + (W[i] >> 10 & 0xFFF) * 8)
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


def self_pointer(img):
    """Uma palavra que o carregador soma ao endereço do runtime (a primeira entrada do DT_RELR): (onde, valor no
    arquivo). Na memória ela vale runtime + valor; é assim que o cheat acha o endereço absoluto da caixa postal."""
    mod0 = struct.unpack_from("<I", img, 4)[0]
    if img[mod0:mod0 + 4] != b"MOD0": die("o runtime não tem MOD0")
    dyn = mod0 + struct.unpack_from("<i", img, mod0 + 4)[0]
    tags = {}
    for i in range(dyn, len(img) - 16, 16):
        t, v = struct.unpack_from("<QQ", img, i)
        if t == 0: break
        tags[t] = v
    if 0x24 not in tags or not tags.get(0x23): die("o runtime não tem DT_RELR")
    where = struct.unpack_from("<Q", img, tags[0x24])[0]
    if where & 1: die("DT_RELR começa com um mapa de bits")
    return where, struct.unpack_from("<Q", img, where)[0]


def mailbox_at(segs, bss, need):
    """A caixa postal: o fim da última página do runtime, depois do .bss (o carregador zera e ninguém usa)."""
    end = segs[2][0] + segs[2][1] + bss
    page_end = (end + 0xFFF) & ~0xFFF
    at = page_end - ((need + 0xFF) & ~0xFF)
    if at < ((end + 15) & ~15): die("sobra só 0x%x bytes depois do .bss do runtime (precisa 0x%x)" % (page_end - end, need))
    return at


# --- Opcodes do Atmosphère (dmnt_cheat_vm). R15 = main do jogo, R0 = 0 sempre (nenhum cheat o usa) ---
def h32(v): return "%08X" % (v & 0xFFFFFFFF)
def q64(v): return "%08X %08X" % (v >> 32 & 0xFFFFFFFF, v & 0xFFFFFFFF)
def setr(r, v): return "400%X0000 %s" % (r, q64(v))
def addr(r, s, v): return "980%X%X100 %s" % (r, s, q64(v & 0xFFFFFFFFFFFFFFFF))     # Rr = Rs + v
def addi(r, v): return "780%X0000 %s" % (r, h32(v))                                  # Rr += v (32 bits)
def ldmain(r, a): return "580%X0000 %s" % (r, h32(a))                                # Rr = [runtime + a] (64)
def ifreg(w, c, s, r, off): return "C0%X%X%X2%X0 %s" % (w, c, s, r, h32(off))      # se Rs <c> [Rr + off]
def st_inc(r, v): return "680%X1000 %s" % (r, q64(v))                               # [Rr] = v; Rr += 8
def st32(r, v): return "640%X0000 %s" % (r, q64(v))                                  # [Rr] = v (32 bits)
def mb8(off, v): return "01000000 %s %s" % (h32(off), h32(v))                        # [runtime + off] = v
def mb32(off, v): return "04000000 %s %s" % (h32(off), h32(v))
def store_reg(w, s, r, off): return "A%X%X%X0200 %s" % (w, s, r, h32(off))         # [Rr + off] = Rs
def store_main(w, s, off): return "A%X%X00400 %s" % (w, s, h32(off))                # [runtime + off] = Rs
def keys(mask): return "8%07X" % mask                                                # se mask apertado
def edge(mask): return "C4000000 %s" % q64(mask)                                     # se mask acabou de fechar
END, ELSE = "20000000", "21000000"
EQ, NE = 5, 6


class Gen:
    def __init__(self, rt_path):
        self.bid, img, segs, bss = nso(rt_path)
        self.var = base_var(img, segs[0][1])
        self.rel_at, self.rel_val = self_pointer(img)
        js = json.load(open(os.path.join(HERE, "payload", "payload.json")))
        self.bin = open(os.path.join(HERE, "payload", "payload.bin"), "rb").read()
        self.base, self.sec, self.sym, self.mbo = js["base"], js["sections"], js["symbols"], js["mailbox"]
        self.mb = mailbox_at(segs, bss, self.mbo["MB_SIZE"])

    def word(self, off, n=8):
        i = off - self.base
        return int.from_bytes(self.bin[i:i + n], "little")

    def head(self):
        """R15 = main do jogo; e a guarda: só segue com o jogo certo carregado (fecha com END)"""
        g, w = GUARD
        return [ldmain(15, self.var), addi(15, MAIN_OFF), setr(13, w), ifreg(4, EQ, 13, 15, g)]

    def mb_reg(self, r):
        """Rr = endereço absoluto da caixa postal"""
        return [ldmain(r, self.rel_at), addr(r, r, self.mb - self.rel_val)]

    def nonzero(self, lo, hi, skip=()):
        return [a for a in range(lo, hi, 8) if a not in skip and self.word(a)]

    def write_block(self, qs, val=None):
        """Escreve as palavras qs do payload (só as não nulas: a memória começa zerada), o marcador por último: a
        primeira delas; nada se ele já está lá. (código, marcador (endereço, valor)). val: o valor de cada palavra
        (padrão: a do payload.bin)"""
        val = val or self.word
        mark = (qs[0], val(qs[0]))
        out = [setr(13, mark[1]), ifreg(8, NE, 13, 15, mark[0])]
        at = None
        for a in qs[1:] + qs[:1]:
            if a != at: out.append(addr(2, 15, a))
            out.append(st_inc(2, val(a)))
            at = a + 8
        return out + [END], mark

    def strings(self, items):
        """[(deslocamento na caixa postal, bytes)] escritos de 8 em 8 a partir de R1 (absoluto)"""
        out, at = self.mb_reg(1), 0
        for off, data in items:
            data = data + bytes(-len(data) % 8)
            if off != at: out.append(addi(1, off - at))
            for k in range(0, len(data), 8):
                out.append(st_inc(1, int.from_bytes(data[k:k + 8], "little")))
            at = off + len(data)
        return out

    def hook(self, site, orig, target):
        b = 0x14000000 | ((self.sym[target] - site) >> 2 & 0x3FFFFFF)
        return [setr(13, orig), ifreg(4, EQ, 13, 15, site), addr(2, 15, site), st32(2, b), END]

    def install_core(self):
        """O núcleo em partes de até OPS_MAX opcodes; a última, com todas as partes já na memória, escreve o endereço
        da caixa postal (MBPTR) e liga o gancho na atualização do Link"""
        lo, size = self.sec["core"]
        mbptr = self.sym["MBPTR"]
        qs = self.nonzero(lo, lo + size, skip=(mbptr,))

        def build(chunks):
            parts, marks = [], []
            for c in chunks:
                body, mark = self.write_block(c)
                parts.append(self.head() + body)
                marks.append(mark)
            last = parts[-1]
            for a, v in marks:   # todas as partes na memória
                last += [setr(13, v), ifreg(8, EQ, 13, 15, a)]
            last += self.mb_reg(1) + [store_reg(8, 1, 15, mbptr)] + self.hook(*HOOK_CORE[:3]) + [END] * len(marks)
            return [p + [END] for p in parts]
        chunks, rest = [], qs
        while True:   # cada parte o mais cheia possível; a última leva também o bloco do gancho
            if all(count(p) <= OPS_MAX for p in build(chunks + [rest])):
                parts = build(chunks + [rest])
                break
            k = 1
            while k < len(rest) - 1 and count(self.head() + self.write_block(rest[:k + 1])[0]) + 1 <= OPS_MAX: k += 1
            chunks.append(rest[:k])
            rest = rest[k:]
        n = len(parts)
        # (os nomes lembram de desligar: com elas ligadas quase nada mais cabe nos 1024 opcodes, e passando disso o
        # Atmosphère não roda cheat nenhum)
        return [("Instalar base %d/%d (%s, depois desligar)" % (i + 1, n, "liga o gancho" if i == n - 1 else "ligar as %d" % n), p)
                for i, p in enumerate(parts)]

    def ae_list(self):
        """Os bytes de AE_LIST (payload/allequip.c): os itens, as canções e os nomes que o rodata não tem"""
        base, at = self.sym["AE_STRBASE"], self.sym["AE_LIST"]
        strs, words = bytearray(), []
        if ALL_EQUIP[0][1] != "Weapon_Sword_Kokiri": die("o primeiro item é o teste de save carregado (allequip.c)")
        at_strs = at + 4 * (len(ALL_EQUIP) + len(SONGS) + 2)
        for n, name in ALL_EQUIP:
            if not 0 < n < 128 or len(name) >= 0x5f: die("item inválido: %r" % name)
            if name in RODATA:
                off, pre = RODATA[name], 0
            else:
                pre = int(name.startswith(AE_PREFIX_S))
                off = at_strs + len(strs)
                strs += name[len(AE_PREFIX_S) * pre:].encode() + b"\0"
            if not 0 <= off - base < 1 << 24: die("nome fora do alcance: %r" % name)
            words.append(pre << 31 | n << 24 | off - base)
        songs = [mm3(("IsGet." + s).encode()) for s in SONGS]
        if 0 in songs: die("hash nulo")
        data = b"".join(struct.pack("<I", w) for w in words + [0] + songs + [0]) + strs
        if at + len(data) > AE_LIST_END: die("a lista não cabe")
        return data + bytes(-len(data) % 8)

    def install_allequip(self):
        """Todo o equipamento: o bloco (payload/allequip.c) e a lista, em partes de até OPS_MAX opcodes, ligadas
        juntas; a última, com todas as partes na memória, escreve AE_MBPTR e liga o desvio em main+0x2c21724. Todas
        mantêm o MB_AE_TTL enquanto ligadas."""
        lo, size = self.sec["allequip"]
        mbptr, at = self.sym["AE_MBPTR"], self.sym["AE_LIST"]
        words = {a: self.word(a) for a in self.nonzero(lo, lo + size, skip=(mbptr,))}
        data = self.ae_list()
        for k in range(0, len(data), 8):
            v = int.from_bytes(data[k:k + 8], "little")
            if v: words[at + k] = v
        qs, val = sorted(words), words.get
        site, orig, target, g, gw = HOOK_AE
        ttl = [mb8(self.mb + self.mbo["MB_AE_TTL"], AE_TTL)]

        def build(chunks):
            parts, marks = [], []
            for c in chunks:
                body, mark = self.write_block(c, val)
                parts.append(self.head() + body)
                marks.append(mark)
            last = parts[-1]
            for a, v in marks:   # todas as partes na memória
                last += [setr(13, v), ifreg(8, EQ, 13, 15, a)]
            last += self.mb_reg(1) + [store_reg(8, 1, 15, mbptr), setr(13, gw), ifreg(4, EQ, 13, 15, g)] + \
                self.hook(site, orig, target) + [END] * (len(marks) + 1)
            return [p + [END] + ttl for p in parts]
        chunks, rest = [], qs
        while True:
            if all(count(p) <= OPS_MAX for p in build(chunks + [rest])):
                parts = build(chunks + [rest])
                break
            k = 1
            while k < len(rest) - 1 and count(self.head() + self.write_block(rest[:k + 1], val)[0]) + 1 + len(ttl[0].split()) <= OPS_MAX: k += 1
            chunks.append(rest[:k])
            rest = rest[k:]
        n = len(parts)
        if n == 1: return [("Todo o equipamento (so ligar)", parts[0])]
        return [("Todo o equipamento %d/%d (so ligar)" % (i + 1, n), p) for i, p in enumerate(parts)]

    def install_module(self, name, then=()):
        """Escreve o módulo (com a guarda); then: o que o cheat faz só com o módulo já inteiro na memória (o TTL ou o
        comando: o núcleo chama o módulo sem conferir)"""
        lo, size = self.sec[name]
        body, (a, v) = self.write_block(self.nonzero(lo, lo + size))
        if not then: return self.head() + body + [END]
        return self.head() + body + [setr(13, v), ifreg(8, EQ, 13, 15, a)] + list(then) + [END, END]

    def cmd(self, mask, c):
        return [edge(mask), mb32(self.mb + self.mbo["MB_CMD"], c), END]

    def keys_word(self):
        """MB_KEYS: bit 0 esquerda, 1 cima, 2 direita, 3 baixo (analógico esquerdo), 4 L, 5 R"""
        out = [setr(4, 0)]
        for bit, m in enumerate((SL_LEFT, SL_UP, SL_RIGHT, SL_DOWN, L, R)):
            out += [keys(m), addi(4, 1 << bit), END]
        return out + [store_main(4, 4, self.mb + self.mbo["MB_KEYS"])]

    def ttl(self, field, n=TTL):
        return [mb8(self.mb + self.mbo[field], n)]

    def cheats(self):
        M = lambda f: self.mb + self.mbo[f]
        f32 = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
        out = self.install_core()
        for k, (name, child, adult, start, boot) in enumerate(DEST):
            s = [(self.mbo["MB_BANC_C"], (child or "").encode() + b"\0"),
                 (self.mbo["MB_BANC_A"], (adult or "").encode() + b"\0"),
                 (self.mbo["MB_START"], start.encode() + b"\0"), (self.mbo["MB_BOOT"], boot.encode() + b"\0"),
                 (self.mbo["MB_EVNAME"], EV_TRAVEL.encode() + b"\0")]
            for off, d in s:
                lim = {self.mbo["MB_BANC_C"]: 32, self.mbo["MB_BANC_A"]: 32, self.mbo["MB_EVNAME"]: 24}.get(off, 48)
                if len(d) > lim: die("nome longo demais: %r" % d)
            # (o número do destino antes do TTL: o núcleo viaja quando o TTL volta ou o número muda)
            out.append(("Viajar: %s" % name, self.strings(s) + [mb8(M("MB_TV_KEY"), k + 1)] +
                        self.ttl("MB_TV_TTL", TTL_ONE)))
        out.append(("Trocar idade (com um destino ligado)", self.ttl("MB_AGE_TTL", TTL_ONE)))
        out.append(("Hora do dia +3h (ZL+ZR+Direita)",
                    self.install_module("mod_time", self.cmd(K_TIME, self.mbo["CMD_TIME"]))))
        out.append(("Voo livre (enquanto ligado)", self.keys_word() + [mb32(M("MB_FLYSPEED"), f32(FLY_STEP))] +
                    self.install_module("mod_fly", self.ttl("MB_TTL_FLY"))))
        spd = self.install_module("mod_speed")[:-1]   # (o gancho de velocidade dentro da guarda)
        for site, orig, target, g, w in HOOK_SPEED:
            spd += [setr(13, w), ifreg(4, EQ, 13, 15, g)] + self.hook(site, orig, target) + [END]
        spd += [END]
        for x in (1.5, 2.0, 3.0):
            out.append(("Velocidade %gx (andando)" % x, spd + self.keys_word() + self.ttl("MB_TTL_SPEED") +
                        [mb32(M("MB_SPEED"), f32(x))]))
        out.append(("Vida infinita", self.install_module("mod_life", self.ttl("MB_TTL_LIFE"))))
        for v, w in ((200, "inicial"), (500, "media"), (1000, "grande")):
            out.append(("Rupias %d (carteira de %s)" % (v, w), [mb32(M("MB_RUPEES"), v)] +
                        self.install_module("mod_rupee", self.ttl("MB_TTL_RUPEE"))))
        lst = b"".join(bytes([n]) + s.encode() + b"\0" for n, s in ITEMS) + b"\0"
        if len(lst) > 0x1F0: die("lista de itens longa demais")
        out.append(("Itens para explorar (ZL+ZR+R3)", self.strings([(self.mbo["MB_ITEMS"], lst)]) +
                    self.install_module("mod_items", self.cmd(K_ITEMS, self.mbo["CMD_ITEMS"]))))
        out += self.install_allequip()   # (no fim: a ordem dos outros não muda)
        return out


def count(lines):
    return sum(len(l.split()) for l in lines)


def write(out_dir, g, cheats):
    d = os.path.join(out_dir, "atmosphere", "contents", TITLE, "cheats")
    os.makedirs(d, exist_ok=True)
    for n, l in cheats:
        if len(n) > 63 or "[" in n or "]" in n: die("nome inválido: " + n)
        if count(l) > OPS_MAX: die("%s: %d opcodes (máximo %d)" % (n, count(l), OPS_MAX))
    path = os.path.join(d, g.bid + ".txt")
    with open(path, "w", newline="\n") as f:
        f.write("\n\n".join("[%s]\n%s" % (n, "\n".join(l)) for n, l in cheats) + "\n")
    with open(os.path.join(d, "toggles.txt"), "w", newline="\n") as f:   # começam desligados
        f.write("".join("[%s]\nfalse\n" % n for n, _ in cheats))
    return path


def main(argv):
    info = "--info" in argv
    argv = [a for a in argv if a != "--info"]
    if len(argv) != 2: sys.exit(__doc__)
    g = Gen(argv[0])
    cheats = g.cheats()
    path = write(argv[1], g, cheats)
    print("runtime %s: g_b.dst em main+0x%x, caixa postal em main+0x%x, base por main+0x%x\n%s" % (
        g.bid, g.var, g.mb, g.rel_at, path))
    if info:
        for n, l in cheats: print("%4d  %s" % (count(l), n))


if __name__ == "__main__":
    main(sys.argv[1:])
