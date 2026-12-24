#!/usr/bin/env python3
"""Helpers to analyse the raw Switch memory dumps (ARM64 GameNative/GameAssembly)."""
import struct, re, os, sys
from capstone import *
from capstone.arm64 import *

PARTS = os.path.join(os.path.dirname(__file__), 'eternia_parts')

class Module:
    def __init__(self, name, files):
        # files: list of (rva, filename, perms)
        self.name = name
        self.segs = []
        self.data = bytearray()
        for rva, fn, perm in files:
            d = open(os.path.join(PARTS, fn), 'rb').read()
            self.segs.append((rva, rva + len(d), perm, fn))
            if len(self.data) < rva + len(d):
                self.data.extend(b'\x00' * (rva + len(d) - len(self.data)))
            self.data[rva:rva + len(d)] = d
        self.rx_end = None
        for rva, end, perm, fn in self.segs:
            if perm == 'rx':
                self.rx_end = end
        self.md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        self.md.detail = True

    def seg_of(self, rva):
        for rva0, end, perm, fn in self.segs:
            if rva0 <= rva < end:
                return rva - rva0, fn, perm
        return None

    def read(self, rva, n):
        return bytes(self.data[rva:rva+n])

    def u32(self, rva): return struct.unpack_from('<I', self.data, rva)[0]
    def s32(self, rva): return struct.unpack_from('<i', self.data, rva)[0]
    def u64(self, rva): return struct.unpack_from('<Q', self.data, rva)[0]
    def u16(self, rva): return struct.unpack_from('<H', self.data, rva)[0]
    def s16(self, rva): return struct.unpack_from('<h', self.data, rva)[0]

    def cstring(self, rva, maxlen=256):
        d = self.data[rva:rva+maxlen]
        z = d.find(b'\x00')
        if z >= 0: d = d[:z]
        return d.decode('latin-1')

    def disasm(self, rva, count=1, addr_base=0):
        code = self.read(rva, count*4)
        out = []
        for i, ins in enumerate(self.md.disasm(code, (addr_base + rva) if addr_base else rva)):
            out.append(ins)
            if len(out) >= count: break
        return out

    def adrp_target(self, pc, insn):
        # compute target of adrp using capstone operand
        if insn.id != ARM64_INS_ADRP: return None
        op = insn.operands[1]
        return op.imm & 0xFFFFFFFFFFFFFFFF

    def find_adrp_add_refs(self, target, add_lo12=True):
        """Find instructions referencing target via ADRP+ADD/LDR/STR (returns list of (rva, insn, reg, kind))."""
        res = []
        page = target & ~0xFFF
        lo12 = target & 0xFFF
        n = self.rx_end or len(self.data)
        for rva in range(0, n - 8, 4):
            w = self.u32(rva)
            # ADRP: op=1, bits 31 = 1 for xD? mask 0x9F000000 == 0x90000000
            if (w & 0x9F000000) == 0x90000000:
                # decode page
                immlo = (w >> 29) & 3
                immhi = (w >> 5) & 0x7FFFF
                imm = (immhi << 2) | immlo
                if imm & (1 << 20): imm -= (1 << 21)
                pc_page = (rva & ~0xFFF) + (imm << 12)
                if pc_page != page: continue
                rd = w & 0x1F
                w2 = self.u32(rva + 4)
                # ADD (immediate), 64-bit: 0x91000000 mask 0xFF800000
                if (w2 & 0xFF800000) == 0x91000000 and ((w2 >> 5) & 0x1F) == rd and (w2 & 0x1F) == rd:
                    imm12 = (w2 >> 10) & 0xFFF
                    shift = (w2 >> 22) & 3
                    off = imm12 << (12 if shift == 1 else 0)
                    if off == lo12:
                        res.append((rva, 'add', rd))
                # ADD 32-bit (0x11000000) - address could be 32 bit? skip
                # LDR/STR unsigned offset 64-bit: size=11 -> 0xF9400000 mask 0xFFC00000, opc etc
                if (w2 & 0xFFC00000) in (0xF9400000, 0xF9000000):
                    imm12 = (w2 >> 10) & 0xFFF
                    # unscaled? scale 8
                    if imm12 * 8 == lo12:
                        res.append((rva, 'ldrstr', rd))
                if (w2 & 0xFFC00000) in (0xB9400000, 0xB9000000):  # 32-bit ldr/str
                    imm12 = (w2 >> 10) & 0xFFF
                    if imm12 * 4 == lo12:
                        res.append((rva, 'ldrstr32', rd))
        return res

    def find_string_xrefs(self, target, limit=100):
        return self.find_adrp_add_refs(target)[:limit]

    def find_all_strings(self, pattern):
        res = []
        for m in re.finditer(pattern, self.data):
            res.append((m.start(), m.group().decode('latin-1')))
        return res


def load_gamenative():
    return Module('GameNative', [
        (0x0, 'GameNative_00000000_rx.bin', 'rx'),
        (0x46c000, 'GameNative_0046c000_r.bin', 'r'),
        (0x669000, 'GameNative_00669000_r.bin', 'r'),
        (0x7d8000, 'GameNative_007d8000_rw.bin', 'rw'),
        (0x7dd000, 'GameNative_007dd000_rw.bin', 'rw'),
        (0x8cd000, 'GameNative_008cd000_rw.bin', 'rw'),
    ])

def load_gameassembly():
    return Module('GameAssembly', [
        (0x0, 'GameAssembly_00000000_rx.bin', 'rx'),
        (0x3b80000, 'GameAssembly_03b80000_r.bin', 'r'),
        (0x4d22000, 'GameAssembly_04d22000_rw.bin', 'rw'),
        (0x4ff2000, 'GameAssembly_04ff2000_rw.bin', 'rw'),
    ])

if __name__ == '__main__':
    gn = load_gamenative()
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'strref':
        s = sys.argv[2].encode()
        pos = gn.data.find(s)
        while pos >= 0:
            print('string at', hex(pos))
            for rva, kind, reg in gn.find_adrp_add_refs(pos):
                ins = gn.disasm(rva, 2)
                print('  ref', hex(rva), kind, 'x%d' % reg, '; '.join('%08x %s %s' % (i.bytes.hex() if False else struct.unpack('<I', i.bytes)[0], i.mnemonic, i.op_str) for i in ins))
            pos = gn.data.find(s, pos+1)
    elif cmd == 'dis':
        rva = int(sys.argv[2], 16)
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        for ins in gn.disasm(rva, n):
            print('%08x: %08x  %-8s %s' % (ins.address, struct.unpack('<I', ins.bytes)[0], ins.mnemonic, ins.op_str))
