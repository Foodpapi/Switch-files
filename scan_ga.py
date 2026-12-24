import sys
sys.path.insert(0,'opencode')
import re_tools
ga = re_tools.load_gameassembly()
data = ga.data
pats = [
 ('guard 3B 51 10', b'\x3B\x51\x10'),
 ('mov [rdi+10],1', b'\xC7\x47\x10\x01\x00\x00\x00'),
 ('cmp rcx,2', b'\x48\x83\xF9\x02'),
 ('cmp rax,2', b'\x48\x83\xF8\x02'),
 ('mov edx,2', b'\xBA\x02\x00\x00\x00'),
 ('mov eax,2', b'\xB8\x02\x00\x00\x00'),
 ('cmp rcx,0x1c', b'\x48\x83\xF9\x1C'),
 ('cmp rax,0x1c', b'\x48\x83\xF8\x1C'),
 ('mov edx,0x1c', b'\xBA\x1C\x00\x00\x00'),
 ('mov eax,0x1c', b'\xB8\x1C\x00\x00\x00'),
 ('lea rax,[rdx+0x2a0]', b'\x48\x8D\x82\xA0\x02\x00\x00'),
 ('mov w1,#1', b'\xD2\x80\x00\x01'),
]
for name,p in pats:
    offs=[]; i=data.find(p)
    while i>=0:
        offs.append(i); i=data.find(p,i+1)
    print(name, [hex(o) for o in offs][:20], 'count', len(offs))
