"""Pull the exefs main (NSO) out of an NSP's program NCA. usage: nsp_main.py <nsp> <prod.keys> <out.nso>"""
import struct, sys
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

nsp, keyf, out = sys.argv[1:4]
keys = {}
for l in open(keyf):
    if '=' in l:
        k, v = l.split('=', 1); keys[k.strip()] = bytes.fromhex(v.strip())
d = open(nsp, 'rb').read()
assert d[:4] == b'PFS0'
n, strsz = struct.unpack_from('<II', d, 4)
ent = 0x10; strt = ent + 0x18 * n; data0 = strt + strsz
files = []
for i in range(n):
    off, size, so = struct.unpack_from('<QQI', d, ent + 0x18 * i)
    name = d[strt + so:d.index(b'\0', strt + so)].decode()
    files.append((name, data0 + off, size))
print(files)

def xts_dec(buf, sector0):
    hk = keys['header_key']; o = bytearray()
    for i in range(len(buf) // 0x200):
        tw = (sector0 + i).to_bytes(16, 'big')
        c = Cipher(algorithms.AES(hk), modes.XTS(tw)).decryptor()
        o += c.update(buf[i * 0x200:(i + 1) * 0x200]) + c.finalize()
    return bytes(o)

for name, off, size in sorted(files, key=lambda f: -f[2]):
    if not name.endswith('.nca'): continue
    nca = d[off:off + size]
    h = xts_dec(nca[:0xC00], 0)
    if h[0x200:0x204] != b'NCA3': print(name, 'not NCA3', h[0x200:0x204]); continue
    ctype = h[0x205]
    print(name, 'content type', ctype)
    if ctype != 0: continue  # program
    kg = max(h[0x206], h[0x220]); kg = kg - 1 if kg > 0 else 0
    kidx = h[0x207]
    kak = keys['key_area_key_%s_%02x' % (['application', 'ocean', 'system'][kidx], kg)]
    ka = Cipher(algorithms.AES(kak), modes.ECB()).decryptor().update(h[0x300:0x340])
    for s in range(4):
        start, end = struct.unpack_from('<II', h, 0x240 + 0x10 * s)
        if not end: continue
        fh = h[0x400 + 0x200 * s:0x600 + 0x200 * s]
        crypt = fh[4]
        print(' section', s, hex(start * 0x200), hex(end * 0x200), 'crypt', crypt)
        sec = nca[start * 0x200:end * 0x200]
        if crypt == 3:
            ctr = fh[0x140:0x148][::-1]
            iv = ctr + ((start * 0x200) >> 4).to_bytes(8, 'big')
            sec = Cipher(algorithms.AES(ka[0x20:0x30]), modes.CTR(iv)).decryptor().update(sec)
        i = sec.find(b'NSO0')
        while i >= 0:
            print('  NSO at', hex(i), sec[i + 0x40:i + 0x48].hex().upper())
            # size from header: last segment file offset + compressed size
            offs = [struct.unpack_from('<I', sec, i + 0x10 + 16 * k)[0] for k in range(3)]
            csz = [struct.unpack_from('<I', sec, i + 0x60 + 4 * k)[0] for k in range(3)]
            end_ = max(o + c for o, c in zip(offs, csz))
            open(out, 'wb').write(sec[i:i + end_]); print('  written', out, end_)
            break
