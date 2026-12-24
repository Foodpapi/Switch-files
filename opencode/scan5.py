import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
n = len(data)
for rva in range(0, n-8, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    # cmp reg, [mem+disp8] : 3A/3B, modrm mod=01 reg=X rm=001 -> modrm & 0xC0 == 0x40, rm = modrm&7 == 1, reg any
    if (w & 0xFF800000) in (0x3A000000, 0x3B000000, 0x3C000000, 0x3D000000):
        modrm = (w >> 16) & 0xFF
        if (modrm & 0xC0) == 0x40 and (modrm & 7) == 1:
            nextb = data[rva+2] if rva+2 < n else 0
            print('rva=%08x modrm=%02x disp=%02x' % (rva, modrm, nextb))
