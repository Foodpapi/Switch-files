import sys, struct, pickle
sys.path.insert(0,'.')
stubs = pickle.load(open('plt_stubs.pkl','rb'))
stubset = set(k for k,v in stubs.items() if k is not None)
print('stubs:', len(stubset))
data = open('eternia_parts/GameNative_00000000_rx.bin','rb').read()
n = len(data)
targets = {}
for t in stubset:
    targets.setdefault(t, [])
for rva in range(0, min(n, 0x46c000+0x2000)-4, 4):
    w = struct.unpack_from('<I', data, rva)[0]
    if (w & 0xFF800000) == 0x14000000:
        imm = ((w >> 24) & 0x3FF) << 21 | (w & 0xFFFFFF)
        if imm & (1<<20): imm -= (1<<21)
        t = rva + 4 + imm
        if t in targets:
            print('BL to %08x (stub %s) from %08x' % (t, hex(t), rva))
