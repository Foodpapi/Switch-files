import sys, re, json
sys.path.insert(0,'opencode')
import re_tools
from capstone import *
gn = re_tools.load_gamenative()
data = gn.data
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
md.detail = False

def scan_region(start, end, maxskip=16):
    rva = start
    res = []
    while rva < end - 4:
        found = False
        for off in range(0, maxskip):
            chunk = data[rva+off:rva+off+16]
            if len(chunk) < 4: break
            it = next(md.disasm(chunk, rva+off), None)
            if it is not None and it.size >= 4 and it.size % 4 == 0:
                res.append((it.address, it))
                rva = it.address + it.size
                found = True
                break
        if not found:
            rva += 4
    return res

CODE_START = 0x0
CODE_END = 0x46c000
ins_list = scan_region(CODE_START, CODE_END)
print('insns:', len(ins_list))

IMMS = {1, 2, 0x1c, 0x2a0, 28}
hits = []
for a, ins in ins_list:
    s = ins.mnemonic + ' ' + ins.op_str
    interesting = False
    for m in re.finditer(r'#(-?\d+|0x[0-9a-f]+)', s):
        v = m.group(1)
        try:
            iv = int(v, 0) if not v.startswith('0x') else int(v, 16)
        except Exception:
            continue
        if iv in IMMS:
            interesting = True
            break
    if '3B 51 10' in ins.bytes.hex():
        interesting = True
    if '3B 51' in ins.bytes.hex():
        interesting = True
    if interesting:
        hits.append((a, ins.bytes.hex(), ins.mnemonic, ins.op_str))

for a, b, m, o in hits:
    print('%08x: %-24s %s   ; %s' % (a, b, m, o))
