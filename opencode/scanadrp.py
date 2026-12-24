import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
n=len(data)
target_pages = {0x8cd000, 0x155000, 0x8d0000, 0x2000, 0x8000}
for rva in range(0, n-8, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0x9F000000) == 0x90000000:
        immlo = (w >> 29) & 3
        immhi = (w >> 5) & 0x7FFFF
        imm = (immhi << 2) | immlo
        if imm & (1<<20): imm -= (1<<21)
        pc_page = (rva & ~0xFFF) + (imm << 12)
        if (pc_page & ~0xFFF) in target_pages:
            print('adrp rva=%08x page=%08x rd=%d' % (rva, pc_page, w & 0x1F))
