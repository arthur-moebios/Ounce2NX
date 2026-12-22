#!/usr/bin/env python3
"""Imagem plana do main do jogo (exefs/main da atualização 131072, o formato do Switch 2), para os testes.
uso: python3 -I main-plano.py <exefs/main> main.bin [<Ounce2NX>/tools/host]"""
import os, struct, sys
sys.path.insert(0, sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/o2n-w-sync/tools/host"))
import o2n_zbic
d = o2n_zbic.normalize(open(sys.argv[1], "rb").read())
assert d[:4] == b"NSO0" and struct.unpack_from("<I", d, 12)[0] & 7 == 0
img = bytearray()
for k in range(3):
    off, mem, size = struct.unpack_from("<III", d, 0x10 + 16 * k)
    img += bytes(mem - len(img)) + d[off:off + size]
bid = d[0x40:0x48].hex()
print("main", bid, "(esperado e0f3ccfa...)" if not bid.startswith("e0f3ccfa") else "")
open(sys.argv[2], "wb").write(img)
