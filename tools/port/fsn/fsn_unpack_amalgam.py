#!/usr/bin/env python3
"""Unpack the scripts that the Fate/stay night Ultimate Edition patch packs
inside its own startup.tjs and config.tjs.

usage: fsn_unpack_amalgam.py <patch.xp3> <out dir>

The patch stores most of its scripts as one TJS dictionary literal,
global.tjsamalg_<id> = %["name", "content", "name", "content", ...], inside
startup.tjs (and config.tjs) of patch.xp3. This tool reads those two files
from your patch.xp3, decodes them (they are stored compressed, "FE FE 02"),
and writes every packed script to <out dir>/<name>, as UTF-16LE with a byte
order mark like the game's own text files. Nothing is changed in the archive.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'common'))
sys.path.insert(0, os.path.join(HERE, '..', 'fha'))
import xp3lib  # noqa: E402
from fha_full_save import read_text, unescape  # noqa: E402

START = re.compile(r'global\.tjsamalg_[0-9A-Za-z_]+\s*=\s*%\[')
STRING = re.compile(r'''\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)')\s*''', re.S)


def literals(text, pos):
    """Yields the string literals of the list that starts at pos, up to ']'."""
    while True:
        m = STRING.match(text, pos)
        if not m:
            break
        yield unescape(m.group(1) if m.group(1) is not None else m.group(2))
        pos = m.end()
        if text.startswith(',', pos):
            pos += 1
            continue
        break
    if not text[pos:].lstrip().startswith(']'):
        raise ValueError('unexpected text after the packed scripts at %d' % pos)


def main():
    patch, out = sys.argv[1:3]
    written = 0
    with open(patch, 'rb') as f:
        _, entries = xp3lib.read_index(f)
        for e in entries:
            if e['name'].lower() not in ('startup.tjs', 'config.tjs'):
                continue
            text = read_text(bytes(xp3lib.read_raw(f, e)))
            for m in START.finditer(text):
                items = list(literals(text, m.end()))
                if len(items) % 2:
                    raise ValueError('odd number of strings in ' + e['name'])
                for name, content in zip(items[0::2], items[1::2]):
                    parts = [p for p in name.replace('\\', '/').split('/') if p not in ('', '.', '..')]
                    target = os.path.join(out, *parts)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target, 'wb') as w:
                        w.write(b'\xff\xfe' + content.encode('utf-16le'))
                    written += 1
    print('%s: %d packed scripts -> %s' % (patch, written, out))


if __name__ == '__main__':
    main()
