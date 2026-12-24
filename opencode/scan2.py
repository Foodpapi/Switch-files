import sys, re, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
data = gn.data
for pat in [b'\xD2\x80\x00\x01', b'\xD2\x80\x00\x02', b'\xD2\x80\x00\x04', b'\xD2\x80\x03\x04']:
    print('=== pat', pat.hex())
    for m in re.finditer(re.escape(pat), data):
        print('  rva=%08x off=%d' % (m.start(), m.start()))
