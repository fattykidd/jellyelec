"""QR codes, as PNG pictures Kodi can show: for links to open on a phone.

A plain QR code encoder (byte mode, medium error correction, versions 1 to 10, which hold
up to 213 bytes: plenty for a web address), following the QR code standard (ISO/IEC 18004)
as Project Nayuki's QR Code generator library lays it out. It needs nothing but Python, so
it works on the box as it is.

This module's encoder has no Kodi imports, so it can be tested on a PC.
"""

import hashlib
import os
import struct
import zlib

MAX_VERSION = 10

# Medium error correction, by version (index 0 unused): codewords of error correction per
# block, and the number of blocks.
ECC_PER_BLOCK = (None, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26)
BLOCKS = (None, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5)
MEDIUM_FORMAT_BITS = 0  # medium is 0 in the format information (low 1, quartile 3, high 2)

# How a picture is drawn: a module is SCALE pixels, with BORDER modules of white around.
SCALE = 8
BORDER = 4  # the quiet zone the standard asks for
DARK = (14, 16, 22)  # JellyELEC's background, #0E1016
LIGHT = (255, 255, 255)


class TooLong(ValueError):
    """More than a version 10 QR code holds."""


def picture(text, folder):
    """A PNG of text's QR code, in folder, made once and kept. Returns its path.

    The file is named from the text, so a different link is a different file (Kodi keeps
    pictures by name, and would show an old one again)."""
    name = hashlib.sha1(text.encode("utf-8")).hexdigest()[:16] + ".png"
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        temporary = path + ".new"
        with open(temporary, "wb") as file:
            file.write(png(encode(text)))
        os.replace(temporary, path)
    return path


def encode(text):
    """text's QR code, as rows of True (dark) and False (light) modules."""
    data = text.encode("utf-8")
    for version in range(1, MAX_VERSION + 1):
        capacity = _data_codewords(version) * 8
        used = 4 + _count_bits(version) + 8 * len(data)
        if used <= capacity:
            break
    else:
        raise TooLong(f"{len(data)} bytes is too long for a QR code here")
    return _Symbol(version, _codewords(data, version)).modules


def png(modules):
    """modules drawn as a greyscale-free RGB PNG, SCALE pixels a module, BORDER modules of white around."""
    size = (len(modules) + 2 * BORDER) * SCALE
    light_row = bytes(LIGHT) * size
    rows = []
    for y in range(size):
        module_y = y // SCALE - BORDER
        if not 0 <= module_y < len(modules):
            rows.append(b"\x00" + light_row)
            continue
        row = bytearray(b"\x00")
        for x in range(0, size, SCALE):
            module_x = x // SCALE - BORDER
            dark = 0 <= module_x < len(modules) and modules[module_y][module_x]
            row += bytes(DARK if dark else LIGHT) * SCALE
        rows.append(bytes(row))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


# The data ---------------------------------------------------------------------------

def _count_bits(version):
    """Bits for the byte count, in byte mode."""
    return 8 if version <= 9 else 16


def _raw_modules(version):
    """Modules left for data and error correction, once the fixed patterns are drawn."""
    result = (16 * version + 128) * version + 64
    if version >= 2:
        alignments = version // 7 + 2
        result -= (25 * alignments - 10) * alignments - 55
        if version >= 7:
            result -= 36
    return result


def _data_codewords(version):
    return _raw_modules(version) // 8 - ECC_PER_BLOCK[version] * BLOCKS[version]


def _codewords(data, version):
    """The data with its mode, count, padding and error correction, interleaved by block."""
    bits = []

    def append(value, length):
        bits.extend((value >> i) & 1 for i in reversed(range(length)))

    append(0b0100, 4)  # byte mode
    append(len(data), _count_bits(version))
    for byte in data:
        append(byte, 8)
    capacity = _data_codewords(version) * 8
    append(0, min(4, capacity - len(bits)))  # terminator
    append(0, -len(bits) % 8)
    padding = (0xEC, 0x11)
    index = 0
    while len(bits) < capacity:
        append(padding[index % 2], 8)
        index += 1
    words = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]

    blocks_count = BLOCKS[version]
    ecc_length = ECC_PER_BLOCK[version]
    raw_codewords = _raw_modules(version) // 8
    short_blocks = blocks_count - raw_codewords % blocks_count
    short_length = raw_codewords // blocks_count
    divisor = _divisor(ecc_length)
    blocks = []
    start = 0
    for number in range(blocks_count):
        length = short_length - ecc_length + (0 if number < short_blocks else 1)
        block = words[start:start + length]
        start += length
        ecc = _remainder(block, divisor)
        if number < short_blocks:
            block.append(0)  # a gap, skipped when interleaving
        blocks.append(block + ecc)

    result = []
    for i in range(len(blocks[0])):
        for number, block in enumerate(blocks):
            if i != short_length - ecc_length or number >= short_blocks:
                result.append(block[i])
    return result


def _multiply(x, y):
    """Multiplication in GF(2^8), modulo x^8 + x^4 + x^3 + x^2 + 1."""
    z = 0
    for i in reversed(range(8)):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def _divisor(degree):
    """The Reed-Solomon generator polynomial's coefficients, highest first, without the leading 1."""
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _multiply(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _multiply(root, 0x02)
    return result


def _remainder(data, divisor):
    result = [0] * len(divisor)
    for byte in data:
        factor = byte ^ result.pop(0)
        result.append(0)
        for i, coefficient in enumerate(divisor):
            result[i] ^= _multiply(coefficient, factor)
    return result


# The symbol -------------------------------------------------------------------------

class _Symbol:
    """One QR code: its fixed patterns, data and the mask that reads most easily."""

    def __init__(self, version, codewords):
        self.version = version
        self.size = version * 4 + 17
        self.modules = [[False] * self.size for _ in range(self.size)]
        self.fixed = [[False] * self.size for _ in range(self.size)]
        self._draw_patterns()
        self._draw_codewords(codewords)
        best = None
        for mask in range(8):
            self._apply_mask(mask)
            self._draw_format(mask)
            penalty = self._penalty()
            if best is None or penalty < best[0]:
                best = (penalty, mask)
            self._apply_mask(mask)  # undo: a mask is its own inverse
        self._apply_mask(best[1])
        self._draw_format(best[1])

    def _set_fixed(self, x, y, dark):
        self.modules[y][x] = dark
        self.fixed[y][x] = True

    def _draw_patterns(self):
        size = self.size
        for i in range(size):  # timing patterns
            self._set_fixed(6, i, i % 2 == 0)
            self._set_fixed(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):  # finders, with their separators
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < size and 0 <= y < size:
                        self._set_fixed(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        positions = self._alignment_positions()
        last = len(positions) - 1
        for i, cx in enumerate(positions):
            for j, cy in enumerate(positions):
                if (i, j) in ((0, 0), (0, last), (last, 0)):
                    continue  # where the finders are
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self._set_fixed(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
        self._draw_format(0)  # reserves the format areas; drawn again with the chosen mask
        if self.version >= 7:
            remainder = self.version
            for _ in range(12):
                remainder = (remainder << 1) ^ ((remainder >> 11) * 0x1F25)
            bits = self.version << 12 | remainder
            for i in range(18):
                dark = (bits >> i) & 1 == 1
                a, b = size - 11 + i % 3, i // 3
                self._set_fixed(a, b, dark)
                self._set_fixed(b, a, dark)

    def _alignment_positions(self):
        if self.version == 1:
            return []
        count = self.version // 7 + 2
        step = (self.version * 8 + count * 3 + 5) // (count * 4 - 4) * 2
        return [6] + sorted(self.size - 7 - i * step for i in range(count - 1))

    def _draw_format(self, mask):
        data = MEDIUM_FORMAT_BITS << 3 | mask
        remainder = data
        for _ in range(10):
            remainder = (remainder << 1) ^ ((remainder >> 9) * 0x537)
        bits = (data << 10 | remainder) ^ 0x5412

        def bit(i):
            return (bits >> i) & 1 == 1

        size = self.size
        for i in range(6):
            self._set_fixed(8, i, bit(i))
        self._set_fixed(8, 7, bit(6))
        self._set_fixed(8, 8, bit(7))
        self._set_fixed(7, 8, bit(8))
        for i in range(9, 15):
            self._set_fixed(14 - i, 8, bit(i))
        for i in range(8):
            self._set_fixed(size - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self._set_fixed(8, size - 15 + i, bit(i))
        self._set_fixed(8, size - 8, True)  # always dark

    def _draw_codewords(self, codewords):
        """In two-module columns, zigzagging up and down from the bottom right."""
        size = self.size
        total = len(codewords) * 8
        i = 0
        right = size - 1
        while right >= 1:
            if right == 6:
                right = 5  # the vertical timing pattern
            upward = (right + 1) & 2 == 0
            for vertical in range(size):
                y = size - 1 - vertical if upward else vertical
                for x in (right, right - 1):
                    if not self.fixed[y][x] and i < total:
                        self.modules[y][x] = (codewords[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1
            right -= 2

    def _apply_mask(self, mask):
        tests = (
            lambda x, y: (x + y) % 2 == 0,
            lambda x, y: y % 2 == 0,
            lambda x, y: x % 3 == 0,
            lambda x, y: (x + y) % 3 == 0,
            lambda x, y: (x // 3 + y // 2) % 2 == 0,
            lambda x, y: x * y % 2 + x * y % 3 == 0,
            lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
            lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
        )
        test = tests[mask]
        for y in range(self.size):
            for x in range(self.size):
                if not self.fixed[y][x] and test(x, y):
                    self.modules[y][x] = not self.modules[y][x]

    def _penalty(self):
        """How hard the symbol is to read (lower is better): long runs of one colour, 2×2
        blocks, and an uneven balance of dark and light. The standard also counts shapes like
        the finders; any mask still reads, so that's left out."""
        size = self.size
        modules = self.modules
        penalty = 0
        for lines in (modules, list(zip(*modules))):
            for line in lines:
                run = 1
                for a, b in zip(line, line[1:]):
                    if a == b:
                        run += 1
                    else:
                        penalty += run - 2 if run >= 5 else 0
                        run = 1
                penalty += run - 2 if run >= 5 else 0
        for y in range(size - 1):
            for x in range(size - 1):
                colour = modules[y][x]
                if colour == modules[y][x + 1] == modules[y + 1][x] == modules[y + 1][x + 1]:
                    penalty += 3
        dark = sum(map(sum, modules))
        total = size * size
        penalty += (abs(dark * 20 - total * 10) + total - 1) // total * 10 - 10 if dark * 20 != total * 10 else 0
        return penalty
