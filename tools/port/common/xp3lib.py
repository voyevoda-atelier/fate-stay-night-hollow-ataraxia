"""Minimal XP3 archive reader for the port tools (handles XP3 embedded after an MZ stub).

It reads unencrypted archives. It does not decrypt anything: encrypted files
need the decryption filter of the game they come from (see fha/cxdec.py for
the hollow ataraxia pack, whose filter is read from the player's copy)."""
import struct, zlib

MAGIC = b"XP3\r\n \n\x1a\x8b\x67\x01"

def find_base(f):
    f.seek(0)
    head = f.read(2)
    if head != b"MZ":
        return 0
    off = 16
    f.seek(0, 2); end = f.tell()
    while off < end:
        f.seek(off)
        chunk = f.read(1 << 20)
        if not chunk: break
        i = 0
        while i + 11 <= len(chunk):
            if chunk[i:i+11] == MAGIC:
                return off + i
            i += 16
        off += (len(chunk) // 16) * 16 if len(chunk) >= 16 else len(chunk)
    raise ValueError("no XP3 magic in MZ file")

def read_index(f):
    base = find_base(f)
    f.seek(base)
    assert f.read(11) == MAGIC
    (ioff,) = struct.unpack("<q", f.read(8))   # signed: MZ-wrapped archives point backwards to a cushion header
    while True:
        f.seek(base + ioff)
        flag = f.read(1)[0]
        if flag == 0x80:           # cushion header
            f.read(8)
            (ioff,) = struct.unpack("<q", f.read(8))
            continue
        if flag & 7 == 1:
            csz, osz = struct.unpack("<QQ", f.read(16))
            idx = zlib.decompress(f.read(csz)); assert len(idx) == osz
        else:
            (osz,) = struct.unpack("<Q", f.read(8)); idx = f.read(osz)
        break
    entries, p = [], 0
    while p < len(idx):
        tag = idx[p:p+4]; (sz,) = struct.unpack_from("<Q", idx, p+4); body = idx[p+12:p+12+sz]; p += 12 + sz
        if tag != b"File": continue
        e = {"segs": [], "adler": None}; q = 0
        while q < len(body):
            t = body[q:q+4]; (s,) = struct.unpack_from("<Q", body, q+4); b = body[q+12:q+12+s]; q += 12 + s
            if t == b"info":
                e["flags"], e["size"], e["arcsize"], n = struct.unpack_from("<IQQH", b, 0)
                e["name"] = b[22:22+n*2].decode("utf-16le")
            elif t == b"segm":
                for k in range(0, len(b), 28):
                    fl, o, osz2, asz = struct.unpack_from("<IQQQ", b, k)
                    e["segs"].append((fl, base + o, osz2, asz))
            elif t == b"adlr":
                (e["adler"],) = struct.unpack_from("<I", b, 0)
        entries.append(e)
    return base, entries

def read_raw(f, e):
    out = bytearray()
    for fl, o, osz, asz in e["segs"]:
        f.seek(o); d = f.read(asz)
        if fl & 7 == 1: d = zlib.decompress(d)
        assert len(d) == osz
        out += d
    return out
