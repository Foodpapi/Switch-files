import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
n = len(data)
# find BL (imm26) targeting given functions, and also record all branch targets
import capstone
md = None
targets = {}
for t in [0x6bf50, 0x73eb0, 0x6c260, 0x6be70, 0x213e0, 0x245780, 0x6bbd0, 0x6ca90, 0x1b1de08]:
    targets.setdefault(t, [])
for rva in range(0, min(n, 0x46c000+0x1000)-4, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0xFF800000) == 0x14000000:
        imm = ((w >> 24) & 0x3FF) << 21 | (w & 0xFFFFFF)
        if imm & (1<<20): imm -= (1<<21)
        t = rva + 4 + imm
        if t in targets:
            print('BL to %08x from %08x' % (t, rva))
