import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gamenative
gn = load_gamenative()
rva = int(sys.argv[1],16); n = int(sys.argv[2]) if len(sys.argv)>2 else 60
for ins in gn.disasm(rva, n):
    print('%08x: %s %s' % (ins.address, ins.mnemonic, ins.op_str))
