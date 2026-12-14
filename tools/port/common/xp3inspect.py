"""Summarise XP3 archives: entries, protected and compressed files, extensions,
and the first bytes of a few entries.
usage: xp3inspect.py ARCHIVE.xp3 ..."""
import sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xp3lib
for path in sys.argv[1:]:
    with open(path, "rb") as f:
        base, ents = xp3lib.read_index(f)
        ext = collections.Counter(os.path.splitext(e["name"])[1].lower() for e in ents)
        prot = sum(1 for e in ents if e["flags"] & 0x80000000)
        comp = sum(1 for e in ents if any(s[0] & 7 for s in e["segs"]))
        print(f"{path}\n  base=0x{base:x} entries={len(ents)} protected={prot} compressed={comp} ext={dict(ext)}")
        for e in ents[:3] + ents[-2:]:
            raw = xp3lib.read_raw(f, e)
            adler = "--------" if e["adler"] is None else f"{e['adler']:08x}"
            print(f"   {e['name'][:50]:50s} {e['size']:>9} head={bytes(raw[:6]).hex()} adler={adler}")
