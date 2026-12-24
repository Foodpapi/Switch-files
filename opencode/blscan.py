import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
n = len(data)
targets = {}
for t in [0x6bf50, 0x73eb0, 0x6c260, 0x6be70, 0x213e0, 0x245780]:
    targets[t] = []
for rva in range(0, n-4, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0xFF800000) == 0x14000000:
        imm = ((w >> 24) & 0x3FF) << 21 | (w & 0xFFFFFF)
        if imm & (1<<20): imm -= (1<<21)
        t = rva + 4 + imm
        if t in targets:
            print('BL to %08x from %08x' % (t, rva))
    if (w & 0xFF800000) == 0xD61F0000 or (w & 0xFF800000) == 0xD63F0000:
        pass
# also B.w / B (imm32) targets
for rva in range(0, n-4, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0xFF800000) in (0xD2800000,):
        pass
