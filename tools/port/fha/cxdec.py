"""Offline reader for Fate/hollow ataraxia archives.

Python transcription of the generic Kirikiri `cxdec` scheme as implemented by
the `cxdec` class of the xp3filter.tjs that a Kirikiroid2 game pack ships (the
filter Kirikiroid2 and this engine run to read the game). No game data is
stored here: the 4 KiB control block and the two boundary constants
(`(hash & MASK) + OFFSET`) are read from that xp3filter.tjs file at run time.
You need your own copy of the game and of its filter.
"""
import re

M32 = 0xFFFFFFFF
(MOV_VAL, MOV_REG, NOT, NEG, INC, DEC, ADD_VAL, SUB_VAL, XOR_VAL, ADD_REG, SUB_REG,
 PUSH, POP, SHR_REG, SHL_REG, IMUL_REG, LOAD_ARG, INTERLACE, TABLE_ECB) = range(19)
BOUNDARY = re.compile(r'\(\s*hash\s*&\s*(0x[0-9a-fA-F]+|\d+)\s*\)\s*\+\s*(0x[0-9a-fA-F]+|\d+)')


class CxDec:
    def __init__(self, filter_tjs_path, mask=None, offset=None):
        text = open(filter_tjs_path, 'rb').read().decode('utf-16')
        block = text[text.index('tempBlock'):text.index('address_list = [')]
        raw = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{1,2})', block)]
        assert len(raw) >= 4096, len(raw)
        self.ecb = [raw[i] | raw[i + 1] << 8 | raw[i + 2] << 16 | raw[i + 3] << 24 for i in range(0, 4096, 4)]
        if mask is None or offset is None:
            m = BOUNDARY.search(text[text.index('function cxdec_decode'):])
            assert m, 'boundary "(hash & MASK) + OFFSET" not found in ' + filter_tjs_path
            mask = int(m.group(1), 0) if mask is None else mask
            offset = int(m.group(2), 0) if offset is None else offset
        self.mask, self.offset = mask, offset
        self.programs = {}
        self.seed = 0

    # --- program generator -------------------------------------------------
    def rand(self):
        seed = self.seed
        self.seed = (1103515245 * seed + 12345) & M32
        return (self.seed ^ (seed << 16) ^ (seed >> 16)) & M32

    def push(self, x, n, inst):
        x[0] += n
        if x[0] > 128:
            return False
        x.append(inst)
        return True

    def first_stage(self, x):
        r = self.rand() % 3
        if r == 2:
            x[0] += 7
            if x[0] > 128:
                return False
            return self.push(x, 4, (MOV_VAL, self.ecb[self.rand() & 0x3FF]))
        if r == 0:
            x[0] += 1
            if x[0] > 128:
                return False
            return self.push(x, 4, (MOV_VAL, self.rand()))
        return self.push(x, 2, (LOAD_ARG,))

    def branch(self, x, stage):
        return self.stage1(x, stage) if self.rand() & 1 else self.stage0(x, stage)

    def stage0(self, x, stage):
        if stage == 1:
            return self.first_stage(x)
        stage -= 1
        if not self.branch(x, stage):
            return False
        r = self.rand() & 7
        if r == 0: return self.push(x, 2, (NOT,))
        if r == 2: return self.push(x, 2, (NEG,))
        if r == 3: return self.push(x, 1, (INC,))
        if r == 1: return self.push(x, 1, (DEC,))
        if r == 5: return self.push(x, 21, (INTERLACE,))
        if r == 6:
            x[0] += 1
            if x[0] > 128: return False
            return self.push(x, 4, (XOR_VAL, self.rand()))
        if r == 7:
            add = self.rand() & 1
            x[0] += 1
            if x[0] > 128: return False
            return self.push(x, 4, (ADD_VAL if add else SUB_VAL, self.rand()))
        return self.push(x, 13, (TABLE_ECB,))          # r == 4

    def stage1(self, x, stage):
        if stage == 1:
            return self.first_stage(x)
        stage -= 1
        if not self.push(x, 1, (PUSH,)): return False
        if not self.branch(x, stage): return False
        if not self.push(x, 2, (MOV_REG,)): return False
        if not self.branch(x, stage): return False
        r = self.rand() % 6
        if r == 2: ok = self.push(x, 2, (ADD_REG,))
        elif r == 5: ok = self.push(x, 2, (SUB_REG,))
        elif r == 3: ok = self.push(x, 2, (NEG,)) and self.push(x, 2, (ADD_REG,))
        elif r == 4: ok = self.push(x, 3, (IMUL_REG,))
        elif r == 1: ok = self.push(x, 9, (SHL_REG,))
        else: ok = self.push(x, 9, (SHR_REG,))
        return ok and self.push(x, 1, (POP,))

    def build(self, seed):
        self.seed = seed
        x = None
        for stage in range(5, 0, -1):
            x = [9]
            if self.stage1(x, stage) and x[0] + 6 <= 128:
                break
        return x

    # --- program interpreter -----------------------------------------------
    def run(self, x, arg):
        reg = reg2 = 0
        stack = []
        for inst in x[1:]:
            op = inst[0]
            if op == MOV_VAL: reg = inst[1]
            elif op == LOAD_ARG: reg = arg
            elif op == MOV_REG: reg2 = reg
            elif op == NOT: reg ^= M32
            elif op == NEG: reg = -reg & M32
            elif op == INC: reg = (reg + 1) & M32
            elif op == DEC: reg = (reg - 1) & M32
            elif op == ADD_VAL: reg = (reg + inst[1]) & M32
            elif op == SUB_VAL: reg = (reg - inst[1]) & M32
            elif op == XOR_VAL: reg ^= inst[1]
            elif op == ADD_REG: reg = (reg + reg2) & M32
            elif op == SUB_REG: reg = (reg - reg2) & M32
            elif op == PUSH: stack.append(reg2)
            elif op == POP: reg2 = stack.pop()
            elif op == SHR_REG: reg >>= reg2 & 0xF
            elif op == SHL_REG: reg = (reg << (reg2 & 0xF)) & M32
            elif op == IMUL_REG: reg = (reg * reg2) & M32
            elif op == TABLE_ECB: reg = self.ecb[reg & 0x3FF]
            elif op == INTERLACE: reg = ((reg & 0xAAAAAAAA) >> 1) | ((reg & 0x55555555) << 1)
        return reg & M32

    def keys(self, h):
        index = h & 0x7F
        if index not in self.programs:
            self.programs[index] = self.build(index)
        x = self.programs[index]
        h >>= 7
        return self.run(x, h), self.run(x, h ^ M32)

    def _decode(self, h, offset, buf, start, length):
        r0, r1 = self.keys(h)
        k8, k9, k10 = (r0 >> 8) & 0xFF, (r0 >> 16) & 0xFF, r0 & 0xFF
        key1, key2 = r1 >> 16, r1 & 0xFFFF
        if key1 == key2:
            key2 += 1
        if not k10:
            k10 = 1
        if offset <= key2 < offset + length:
            buf[start + key2 - offset] ^= k9
        if offset <= key1 < offset + length:
            buf[start + key1 - offset] ^= k8
        table = bytes(i ^ k10 for i in range(256))
        buf[start:start + length] = bytes(buf[start:start + length]).translate(table)

    def decode(self, h, data, offset=0):
        """Decode `data` (bytes at file offset `offset`) of the file whose index hash is h."""
        buf = bytearray(data)
        boundary = (h & self.mask) + self.offset
        start, length = 0, len(buf)
        if offset < boundary:
            n = min(length, boundary - offset)
            self._decode(h, offset, buf, 0, n)
            offset += n; start = n; length -= n
        if length:
            self._decode((h >> 16) ^ h, offset, buf, start, length)
        return buf
