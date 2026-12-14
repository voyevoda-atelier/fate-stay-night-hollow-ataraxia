#!/usr/bin/env python3
"""Extract files from XP3 archives, one sub-folder per archive.

usage: xp3extract.py [--filter XP3FILTER.tjs] [--ext .ks,.tjs,...] [--all] OUT ARCHIVE.xp3 ...

Each ARCHIVE goes to OUT/<archive name without .xp3>/, keeping the paths
stored in the archive. By default only the text files the progress tools
read are extracted (.ks .tjs .fcf .txt .csv .ksc); --ext picks other
extensions, --all extracts everything.

Files are written exactly as stored (after decompression). Archives that are
encrypted need --filter: the path of the game's own xp3filter.tjs implementing
the generic "cxdec" scheme (the Fate/hollow ataraxia community pack ships
one); the keys are read from that file by fha/cxdec.py. Other encryption
schemes are not supported.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'fha'))
import xp3lib  # noqa: E402

TEXT = '.ks,.tjs,.fcf,.txt,.csv,.ksc'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--filter', help="the game's xp3filter.tjs (cxdec scheme)")
    ap.add_argument('--ext', default=TEXT, help='comma-separated extensions (default %(default)s)')
    ap.add_argument('--all', action='store_true', help='extract every file')
    ap.add_argument('out')
    ap.add_argument('archives', nargs='+')
    args = ap.parse_args()
    exts = tuple(x.strip().lower() for x in args.ext.split(',') if x.strip())
    cx = None
    if args.filter:
        import cxdec
        cx = cxdec.CxDec(args.filter)
    for path in args.archives:
        stem = os.path.splitext(os.path.basename(path))[0]
        count = 0
        with open(path, 'rb') as f:
            _, entries = xp3lib.read_index(f)
            for e in entries:
                name = e['name'].replace('\\', '/')
                if name.startswith('$$$') or not name or name.endswith('/'):
                    continue  # tool-facing warning entry, not game data
                if not args.all and not name.lower().endswith(exts):
                    continue
                parts = [p for p in name.split('/') if p not in ('', '.', '..')]
                target = os.path.join(args.out, stem, *parts)
                data = bytes(xp3lib.read_raw(f, e))
                if cx is not None:
                    data = bytes(cx.decode(e['adler'], data))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, 'wb') as w:
                    w.write(data)
                count += 1
        print(f'{path}: {count} files -> {os.path.join(args.out, stem)}')


if __name__ == '__main__':
    main()
