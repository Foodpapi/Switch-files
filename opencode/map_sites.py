#!/usr/bin/env python3
import sys, re
sys.path.insert(0, '/c/Users/Peter\ Allegro/Documents/GitHub/Switch-files/opencode')
from re_tools import load_gamenative

gn = load_gamenative()

pats = {
 'Count':      'C7 47 10 01 00 00 00',
 'StickCmp1':  '48 83 F9 02',
 'StickCmp2':  '48 83 F8 02',
 'StickMovEdx': 'BA 02 00 00 00',
 'StickMovEax': 'BA 02 00 00 00',
 'RemapCmp1':  '48 83 F9 1C',
 'RemapCmp2':  '48 83 F8 1C',
 'RemapLea':   '48 8D 82 A0 02 00 00',
 'LatchGuard': '3B 51 10',
 'RemapGuard': '3B 51 10',
}
for name, p in pats.items():
    b = bytes.fromhex(p.replace(' ', ''))
    print('===', name, p)
    for m in re.finditer(re.escape(b), gn.data):
        rva = m.start()
        print('  rva=%08x off=%d' % (rva, rva))
