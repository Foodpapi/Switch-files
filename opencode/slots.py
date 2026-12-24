import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
for a in [0x7d5ff8,0x7d6560,0x7d6568,0x7d6570,0x7d6578,0x7d6580,0x7d6590,0x7d5fc8,0x7d8518,0x7d8e50,0x7d7ff8]:
    try:
        v = gn.u64(a)
        print(hex(a), '->', hex(v) if v else v)
    except Exception as e:
        print(hex(a), 'ERR', e)
