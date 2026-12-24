import sys, struct, re
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
vals = [0x4c816ceba8,0x4c82351d58,0x4c82351d20,0x4c82351d38,0x4c82351d48,0x4c82351d28,0x4c82351d18,0x4c816d32a0,0x4c80e22970,0x4c80e74eb0,0x4c80e01000]
for v in vals:
    b = struct.pack('<Q', v)
    for m in re.finditer(re.escape(b), data):
        print('val %08x at rva=%08x' % (v, m.start()))
