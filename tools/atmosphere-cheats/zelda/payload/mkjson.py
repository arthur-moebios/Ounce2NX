# payload.json: the sections and symbols gerar-cheat.py needs, from payload.elf (run by build.sh)
import json, subprocess, sys
secs, syms = {}, {}
for l in subprocess.run(['aarch64-linux-gnu-readelf', '-SW', 'payload.elf'], capture_output=True, text=True).stdout.splitlines():
    p = l.replace('[ ', '[').split()
    if len(p) > 5 and p[1].startswith(('.core', '.mod_', '.allequip')):
        secs[p[1][1:]] = [int(p[3], 16), int(p[5], 16)]
for l in subprocess.run(['aarch64-linux-gnu-nm', 'payload.elf'], capture_output=True, text=True).stdout.splitlines():
    a, t, n = l.split()
    if n in ('zc_hook', 'zc_speed1', 'zc_speed2', 'MBPTR', 'mod_fly', 'mod_time', 'mod_items', 'mod_life', 'mod_rupee', 'CAVE',
             'ae_hook', 'AE_MBPTR', 'AE_LIST', 'AE_STRBASE', 'AE_PREFIX'):
        syms[n] = int(a, 16)
mb = {}
for l in open('mb.h'):
    p = l.split()
    if len(p) >= 3 and p[0] == '#define' and p[1].startswith(('MB_', 'CMD_')): mb[p[1]] = int(p[2], 0)
json.dump({'base': syms['CAVE'], 'sections': secs, 'symbols': syms, 'mailbox': mb}, open('payload.json', 'w'), indent=1, sort_keys=True)
