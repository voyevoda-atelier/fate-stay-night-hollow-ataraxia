"""Merge several XP3 archives into one plain XP3 (segments copied verbatim, first input wins on a name clash).
usage: xp3merge.py [--dry] OUT IN1 IN2 ..."""
import sys, os, struct, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xp3lib

args = sys.argv[1:]
dry = args and args[0] == "--dry"
if dry: args = args[1:]
out, inputs = args[0], args[1:]

chosen, order, same, differ = {}, [], 0, []
handles = []
for path in inputs:
    f = open(path, "rb"); handles.append(f)
    _, ents = xp3lib.read_index(f)
    for e in ents:
        if e["name"].startswith("$$$"): continue          # tool-facing warning entry, not game data
        k = e["name"].lower()
        if k in chosen:
            o = chosen[k][1]
            if (o["size"], o["adler"]) == (e["size"], e["adler"]): same += 1
            else: differ.append((e["name"], chosen[k][0], o["size"], path, e["size"]))
            continue
        chosen[k] = (path, e, f); order.append(k)
print(f"{os.path.basename(out)}: {len(order)} unique files, {same} identical duplicates, {len(differ)} conflicts")
for d in differ[:15]: print("   conflict:", d)
if dry: sys.exit(0)

BUF = 8 << 20
with open(out, "wb") as w:
    w.write(xp3lib.MAGIC + struct.pack("<Q", 0))
    index = bytearray()
    for k in order:
        path, e, f = chosen[k]
        segm = bytearray(); arc = 0
        for fl, o, osz, asz in e["segs"]:
            pos = w.tell(); f.seek(o); left = asz
            while left:
                d = f.read(min(BUF, left)); assert d; w.write(d); left -= len(d)
            segm += struct.pack("<IQQQ", fl & 7, pos, osz, asz); arc += asz
        name = e["name"].encode("utf-16le")
        info = struct.pack("<IQQH", 0, e["size"], arc, len(name) // 2) + name
        body = b"info" + struct.pack("<Q", len(info)) + info + b"segm" + struct.pack("<Q", len(segm)) + bytes(segm)
        if e["adler"] is not None:
            body += b"adlr" + struct.pack("<QI", 4, e["adler"])
        index += b"File" + struct.pack("<Q", len(body)) + body
    ioff = w.tell()
    c = zlib.compress(bytes(index), 9)
    w.write(b"\x01" + struct.pack("<QQ", len(c), len(index)) + c)
    w.seek(len(xp3lib.MAGIC)); w.write(struct.pack("<Q", ioff))
print(f"   wrote {out} ({os.path.getsize(out)} bytes)")
