import sys, re, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative, Module
gn = load_gamenative()
data = gn.data
n = len(data)
# find ADRP with target page 0x2000 (InputObject base 0x213e0)
for rva in range(0, n-8, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0x9F000000) == 0x90000000:
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1<<20): imm -= (1<<21)
        pc_page = (rva & ~0xFFF) + (imm << 12)
        if (pc_page & ~0xFFF) == 0x2000:
            print('adrp rva=%08x page=%08x rd=%d' % (rva, pc_page, w & 0x1F))
