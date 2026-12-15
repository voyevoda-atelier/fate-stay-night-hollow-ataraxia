#!/usr/bin/env python3
"""Build patch_zz_android_fix.xp3 for Fate/hollow ataraxia on Android.

The game's own initialize_patch.tjs mounts every patch_*.xp3 found next to
data.xp3, in alphabetical order, and a storage name found in a later archive
wins. This archive is therefore picked up last and replaces individual
scripts of the community pack with fixed copies; the original archives stay
untouched.

Fixes:
  gallerymenulayer.tjs — `_curimage` starts as void. On a PC the mouse or the
    keyboard focus should set it before stop_loadimage() reads it; on a touch
    screen nothing does, `imagetemps[void]` throws "Not a function or invalid
    method/property type" and the gallery stops at the first page turn (the
    box on the screen shows a second error, from the game's error handler).
    It now starts at -1, the value the script itself uses for "no thumbnail
    selected".

Every archive of this pack is read through the "cxdec" filter of
xp3filter.tjs, so the file is encrypted the same way (the transform is a
symmetric XOR keyed by the file's adler32).

usage: fha_make_fix_patch.py <game folder with patch3.xp3 and xp3filter.tjs> <output .xp3>
"""
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import cxdec  # noqa: E402
import xp3lib  # noqa: E402

# (regular expression, replacement) pairs; each expression must match exactly
# once. Only the declaration is targeted, the rest of the line (the script's
# own comment) is kept as it is and annotated.
FIXES = {
    'gallerymenulayer.tjs': [
        (r'(\tvar _curimage)(;\t//\t[^\r\n]*)',
         r'\1 = -1\2 (Android: -1 = none, never void)'),
    ],
}


def main():
    game, out = sys.argv[1:3]
    cx = cxdec.CxDec(os.path.join(game, 'xp3filter.tjs'))
    files = []
    with open(os.path.join(game, 'patch3.xp3'), 'rb') as f:
        _, entries = xp3lib.read_index(f)
        by_name = {e['name'].lower(): e for e in entries}
        for name, edits in FIXES.items():
            e = by_name[name]
            plain = bytes(cx.decode(e['adler'], bytes(xp3lib.read_raw(f, e))))
            assert plain[:2] == b'\xff\xfe', name
            text = plain[2:].decode('utf-16le')
            for pattern, replacement in edits:
                text, count = re.subn(pattern, replacement, text)
                assert count == 1, (name, pattern, count)
            files.append((e['name'], b'\xff\xfe' + text.encode('utf-16le')))

    with open(out, 'wb') as w:
        w.write(xp3lib.MAGIC + struct.pack('<Q', 0))
        index = bytearray()
        for name, plain in files:
            adler = zlib.adler32(plain) & 0xFFFFFFFF
            encrypted = bytes(cx.decode(adler, plain))
            assert bytes(cx.decode(adler, encrypted)) == plain
            packed = zlib.compress(encrypted, 9)
            pos = w.tell()
            w.write(packed)
            uname = name.encode('utf-16le')
            info = struct.pack('<IQQH', 0, len(plain), len(packed), len(uname) // 2) + uname
            segm = struct.pack('<IQQQ', 1, pos, len(plain), len(packed))
            body = (b'info' + struct.pack('<Q', len(info)) + info +
                    b'segm' + struct.pack('<Q', len(segm)) + segm +
                    b'adlr' + struct.pack('<QI', 4, adler))
            index += b'File' + struct.pack('<Q', len(body)) + body
        ioff = w.tell()
        packed_index = zlib.compress(bytes(index), 9)
        w.write(b'\x01' + struct.pack('<QQ', len(packed_index), len(index)) + packed_index)
        w.seek(len(xp3lib.MAGIC))
        w.write(struct.pack('<Q', ioff))

    # read it back the way the game will
    with open(out, 'rb') as f:
        _, entries = xp3lib.read_index(f)
        for e, (name, plain) in zip(entries, files):
            assert bytes(cx.decode(e['adler'], bytes(xp3lib.read_raw(f, e)))) == plain
            print('ok', e['name'], len(plain))


if __name__ == '__main__':
    main()
