import sys, struct
sys.path.insert(0,'.')
from re_tools import load_gameassembly
ga = load_gameassembly()
rva = int(sys.argv[1],16); n = int(sys.argv[2]) if len(sys.argv)>2 else 40
for ins in ga.disasm(rva, n):
    print('%08x: %s %s' % (ins.address, ins.mnemonic, ins.op_str))
