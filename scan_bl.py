import sys, re, json
sys.path.insert(0,'opencode')
import re_tools
from capstone import *
gn = re_tools.load_gamenative()
data = gn.data
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = False
CODE_END = 0x46c000
blmap = {}
for base in range(0, CODE_END, 0x400):
    code = data[base:base+0x400]
    for ins in md.disasm(code, base):
        if ins.mnemonic.startswith('b') or ins.mnemonic.startswith('bl'):
            m = re.match(r'#\s*([0-9a-f]+)', ins.op_str)
            if m:
                t = int(m.group(1), 16)
                blmap.setdefault(t, []).append(ins.address)
json.dump({hex(k): [hex(x) for x in v] for k,v in blmap.items()}, open('blmap.json','w'))
for t in (0x6c260, 0x6be50, 0x213e0, 0x213e8, 0x6c260):
    if t in blmap:
        print(hex(t), [hex(x) for x in blmap[t]][:12])
print('total targets', len(blmap))
