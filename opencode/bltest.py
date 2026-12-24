import struct
d = open('eternia_parts/GameNative_00000000_rx.bin','rb').read()
print(len(d))
rva = 0x214ac
w = struct.unpack_from('<I', d, rva)[0]
print('%08x' % w)
imm = ((w >> 24) & 0x3FF) << 21 | (w & 0xFFFFFF)
print('imm=%x' % imm)
if imm & (1<<20): imm -= (1<<21)
print('target=%08x' % (rva+4+imm))
