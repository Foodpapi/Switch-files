import sys, re
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
for pat in [b'\xD2\x80\x00\x1C', b'\xBA\x1C\x00\x00\x00', b'\xBA\x02\x00\x00\x00', b'\x48\x8D\x82\xA0\x02\x00\x00', b'\x3B\x51\x10', b'\x39\x51\x10', b'\x48\x83\xF9\x1C', b'\x48\x83\xF8\x1C', b'\x48\x83\xF9\x02', b'\x48\x83\xF8\x02']:
    print('=== pat', pat.hex())
    for m in re.finditer(re.escape(pat), data):
        print('  rva=%08x off=%d' % (m.start(), m.start()))
