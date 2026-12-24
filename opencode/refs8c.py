import sys
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
for t in [0x8cdba8, 0x1550d20, 0x1550d58, 0x8d22a0, 0x21970, 0x73eb0]:
    print('=== target', hex(t))
    for rva, kind, reg in gn.find_adrp_add_refs(t):
        print('  rva=%08x %s x%d' % (rva, kind, reg))
