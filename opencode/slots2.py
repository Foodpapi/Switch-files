import sys
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
base = 0x4c80e01000
for a in [0x4c816ceba8,0x4c82351d58,0x4c82351d20,0x4c82351d38,0x4c82351d48,0x4c82351d28,0x4c82351d18,0x4c816d32a0,0x4c80e22970,0x4c80e74eb0]:
    rva = a - base
    print(hex(a), 'rva=%08x' % rva)
