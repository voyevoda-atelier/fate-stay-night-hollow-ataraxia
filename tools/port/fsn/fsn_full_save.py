#!/usr/bin/env python3
"""Build a fully unlocked Fate/stay night (Ultimate Edition) system file from
one the game itself created.

Usage: fsn_full_save.py <scripts dir> <datasu.ksd in> <datasu.ksd out>

<scripts dir> holds the game's text scripts, extracted from your own copy:
  common/xp3extract.py <scripts dir> <game>/data.xp3 <game>/etc.xp3 \
      <game>/patch.xp3 <game>/patch_lang_english.xp3
  fsn/fsn_unpack_amalgam.py <game>/patch.xp3 <scripts dir>/amalgam/patch
(the Ultimate Edition keeps most of its scripts packed inside patch.xp3's
startup.tjs; the second command unpacks them). The archives must not be
encrypted: the encrypted archives of the original edition are not supported. Script files are read as the game stores
them (UTF-16, Kirikiri's "FE FE" modes) or as UTF-8.
The input file is read, never modified.
In this game every unlock is global and lives in datasu.ksd:

  route endings and Last Episode flags, Tiger Dojo stamps,
  Servant status sheets and weapon list,
  flowchart scenes, gallery pictures, music, sounds, movies,
  and one "read" mark per page of every scenario file.

Everything else (settings, play data) is kept as the game wrote it.
"""
import os
import re
import sys

# TJS dictionary reader/writer and script reader: defined in fha/fha_full_save.py.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fha'))
from fha_full_save import VOID, dump, lines_of, parse, read_text, write_text  # noqa: E402


def walk(root, extension):
    for folder, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith(extension):
                yield f, os.path.join(folder, f)


def unlock_leaves(node):
    """Status entries: non-zero means known, bit 2 means already looked at."""
    if isinstance(node, dict):
        for key, value in node.items():
            node[key] = unlock_leaves(value)
        return node
    if isinstance(node, list):
        return [unlock_leaves(value) for value in node]
    if node is VOID or isinstance(node, (int, float)):
        return 3
    return node


def main():
    scripts, path_in, path_out = sys.argv[1:4]
    sf = parse(read_text(open(path_in, 'rb').read()))
    report = {}

    # 1. endings, Last Episode and every other story flag the scripts raise
    flags = {'gセイバークリア', 'g凛グッド', 'g凛トゥルー', 'g凛クリア',
             'g桜ノーマル', 'g桜トゥルー', 'g桜クリア', 'gレアルタ'}
    setter = re.compile(r'''sf(?:\.|\[\s*['"])(g[^\x00-\x7f][^\s=;,'"\]\)&|!+]*)['"]?\]?\s*=\s*(?:true|1)\b''')
    for extension in ('.ks', '.tjs'):
        for _, path in walk(scripts, extension):
            for line in lines_of(path):
                if 'sf' in line:
                    flags.update(setter.findall(line))
    # "read" flags that are not ending flags but unlock gallery sections
    # (anotherギャラリー.txt: hot-spring pictures, Last Episode pictures)
    flags.update({'タイガー道場すぺしゃる読了', 'ラストエピソード読了'})
    for flag in sorted(flags):
        if not sf.get(flag) or sf.get(flag) is VOID:
            sf[flag] = 1
    report['story flags'] = len(flags)
    # 40 stamps exist; the menu has no room for more (a 41st one crashes it)
    for i in range(1, 41):
        sf['gタイガー道場%d' % i] = 1
    sf.pop('gタイガー道場41', None)
    report['tiger dojo stamps'] = 40

    # 2. Servant status sheets and weapons (structure already in the file)
    for key in ('servant', 'weapon'):
        if isinstance(sf.get(key), dict):
            unlock_leaves(sf[key])
            report[key] = len(sf[key])

    # 3. flowchart scenes
    scenes = 0
    for name, path in walk(scripts, '.fcf'):
        chart = name[:-4]
        for line in lines_of(path):
            m = re.match(r"(\d+);SCENE'", line)
            if m:
                key = 'trail_%s-%02d' % (chart, int(m.group(1)))
                if not sf.get(key) or sf.get(key) is VOID:
                    sf[key] = 1
                    scenes += 1
    report['flowchart scenes added'] = scenes

    # 4. galleries
    pictures = sf.get('displayedPictures')
    if not isinstance(pictures, dict):
        pictures = sf['displayedPictures'] = {}
    before = len(pictures)
    for name, path in walk(scripts, '.txt'):
        if not name.endswith('ギャラリー.txt'):
            continue
        for line in lines_of(path):
            if not line or line[0] == '#':
                continue
            for item in line.split('\t'):
                item = item.strip().lower()
                if item:
                    pictures.setdefault(item, 1)
    report['pictures added'] = len(pictures) - before

    # The gallery keeps the page layout it built the first time it was opened
    # (sf.imagenames / sf.imagecount) and never rereads its lists after that,
    # so sections unlocked here would stay invisible. Drop the cached layouts;
    # the game rebuilds them from the lists on the next visit. (This also
    # forgets thumbnails the player rearranged by hand; the clipboard,
    # sf.gallerysnap, is kept.)
    for key in ('imagenames', 'imagecount'):
        if key in sf:
            del sf[key]
            report['dropped cache'] = report.get('dropped cache', '') + key + ' '

    # 5. music, sounds, movies
    for key, list_name in (('playedMusic', '音楽一覧.txt'), ('playedSE', '効果音一覧.txt')):
        played = sf.get(key)
        if not isinstance(played, dict):
            played = sf[key] = {}
        for name, path in walk(scripts, '.txt'):
            if name != list_name:
                continue
            for line in lines_of(path):
                if not line or line[0] == ';':
                    continue
                item = line.split('\t')[0].strip()
                if item:
                    played.setdefault(item, 1)
                    played.setdefault(os.path.splitext(item)[0], 1)
        report[key] = len(played)
    movies = sf.get('playedMovie')
    if not isinstance(movies, dict):
        movies = sf['playedMovie'] = {}
    movie_name = re.compile(r'"([\w-]+\.(?:mpg|mp4|wmv|ogv|webm))"')
    for name, path in walk(scripts, '.tjs'):
        if 'movie' in name.lower():
            for line in lines_of(path):
                for item in movie_name.findall(line):
                    movies.setdefault(item, 1)
    report['movies'] = len(movies)

    # 6. one "read" mark per page label of every scenario file
    pages = 0
    seen_files = set()
    for name, path in walk(scripts, '.ks'):
        if name in seen_files:
            continue
        seen_files.add(name)
        base = name[:-3]
        for line in lines_of(path):
            m = re.match(r'\*([^|\s]+)', line)
            if m:
                key = 'trail_%s_%s' % (base, m.group(1))
                if not sf.get(key) or sf.get(key) is VOID:
                    sf[key] = 1
                    pages += 1
    report['page marks added'] = pages
    sf['sawPrologue'] = 1

    os.makedirs(os.path.dirname(os.path.abspath(path_out)), exist_ok=True)
    with open(path_out, 'wb') as f:
        f.write(write_text(dump(sf)))
    for key, value in report.items():
        print('%-24s %s' % (key, value))


if __name__ == '__main__':
    main()
