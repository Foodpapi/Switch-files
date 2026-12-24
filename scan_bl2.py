import sys, re, json
sys.path.insert(0,'opencode')
import re_tools
from capstone import *
gn = re_tools.load_gamenative()
data = gn.data
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = False
CODE_END = 0x46c000
ins_at = {}
for rva in range(0, CODE_END-8, 4):
    chunk = data[rva:rva+8]
    lst = list(md.disasm(chunk, rva))
    if lst and lst[0].size % 4 == 0:
        ins_at[rva] = lst[0]
print('aligned insns:', len(ins_at))
targets = {}
for rva, ins in ins_at.items():
    if ins.mnemonic.startswith('b'):
        m = re.match(r'#\s*([0-9a-f]+)', ins.op_str)
        if m:
            t = int(m.group(1), 16)
            targets.setdefault(t, []).append(rva)
for t in (0x6c260, 0x6be50, 0x213e0, 0x213e8):
    print(hex(t), [hex(x) for x in targets.get(t, [])][:12])
json.dump({hex(k): [hex(x) for x in v] for k,v in targets.items()}, open('targets.json','w'))
