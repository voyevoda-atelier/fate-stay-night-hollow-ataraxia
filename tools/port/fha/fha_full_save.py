#!/usr/bin/env python3
"""Build a fully unlocked Fate/hollow ataraxia progress from a save folder the
game itself created.

Usage: fha_full_save.py <scripts dir> <save dir in> <save dir out> [ticket no] [target ticket no]

With a target ticket number different from the source one, the completed
ticket is written to that other slot and the source slot is left as it is.

<scripts dir> holds the game's text scripts, one sub-folder per archive,
named after the archive (data, patch, patch2, patch3, patch_lang_english).
Extract them from your own copy with
  common/xp3extract.py --filter <game>/xp3filter.tjs <scripts dir> <game>/data.xp3 \
      <game>/patch.xp3 <game>/patch2.xp3 <game>/patch3.xp3 <game>/patch_lang_english.xp3
Script files are read as the game stores them (UTF-16 with a byte order mark,
Kirikiri's simple-crypt "FE FE" modes) or as UTF-8.

The input save folder must contain ticket<no>.bmp and datasu.ksd written by
the game; they are read, never modified. The output folder gets:

  ticket<no>.bmp  same thumbnail, ticket flags completed: every scene of every
                  flowchart marked as read, every gallery picture, music track,
                  sound and wallpaper unlocked, every flag a scene can raise
                  set to the value that scene gives it.
  datasu.ksd      system flags completed with a "read" mark for every page of
                  every scenario file, so skipping read text works everywhere.

Everything else in both files is kept as the game wrote it.
"""
import os
import re
import struct
import sys
import zlib

ARCHIVE_PRIORITY = ('patch_lang_english', 'patch3', 'patch2', 'patch', 'data')


# --- TJS data literal ("(const) %[ ... ]") reader / writer --------------------
class Void:
    def __repr__(self):
        return 'void'


VOID = Void()
TOKEN = re.compile(r'''\s*(?:(\(const\))|(%\[)|(\[)|(\])|(=>)|(,)|"((?:[^"\\]|\\.)*)"|'''
                   r'''(void)|(-?(?:0x[0-9a-fA-F]+|\d+\.\d*(?:[eE][-+]?\d+)?|\d+))|(\w+))''')
ESCAPES = {'n': '\n', 'r': '\r', 't': '\t', '\\': '\\', '"': '"', "'": "'", '0': '\0'}


def unescape(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            n = s[i + 1]
            if n == 'x':
                m = re.match(r'[0-9a-fA-F]{1,4}', s[i + 2:])
                out.append(chr(int(m.group(0), 16)))
                i += 2 + len(m.group(0))
                continue
            out.append(ESCAPES.get(n, n))
            i += 2
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def escape(s):
    out = []
    for c in s:
        if c in '\\"':
            out.append('\\' + c)
        elif c == '\n':
            out.append('\\n')
        elif c == '\r':
            out.append('\\r')
        elif c == '\t':
            out.append('\\t')
        elif ord(c) < 0x20:
            out.append('\\x%02x' % ord(c))
        else:
            out.append(c)
    return ''.join(out)


def parse(text):
    tokens = []
    pos = 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip() == '':
                break
            raise ValueError('cannot read TJS data at %d: %r' % (pos, text[pos:pos + 40]))
        tokens.append(m)
        pos = m.end()
    index = 0

    def value():
        nonlocal index
        m = tokens[index]
        index += 1
        if m.group(1):                      # (const) prefix
            return value()
        if m.group(2):                      # dictionary
            d = {}
            while not tokens[index].group(4):
                key = unescape(tokens[index].group(7))
                assert tokens[index + 1].group(5), 'expected =>'
                index += 2
                d[key] = value()
                if tokens[index].group(6):
                    index += 1
            index += 1
            return d
        if m.group(3):                      # array
            a = []
            while not tokens[index].group(4):
                a.append(value())
                if tokens[index].group(6):
                    index += 1
            index += 1
            return a
        if m.group(7) is not None:
            return unescape(m.group(7))
        if m.group(8):
            return VOID
        if m.group(9):
            t = m.group(9)
            return float(t) if ('.' in t or 'e' in t.lower()) and not t.lower().startswith(('0x', '-0x')) else int(t, 0)
        word = m.group(10)
        if word in ('string', 'int', 'real'):   # type annotation: `string "..."`
            return value()
        raise ValueError('unexpected token %r' % m.group(0))

    return value()


def dump(v, depth=0):
    pad = ' ' * depth
    if isinstance(v, dict):
        inner = ',\n'.join('%s "%s" => %s' % (pad, escape(k), dump(x, depth + 1)) for k, x in v.items())
        return '(const) %[\n' + inner + ('\n' if inner else '') + pad + ']'
    if isinstance(v, list):
        inner = ',\n'.join('%s %s' % (pad, dump(x, depth + 1)) for x in v)
        return '(const) [\n' + inner + ('\n' if inner else '') + pad + ']'
    if isinstance(v, str):
        return '"%s"' % escape(v)
    if v is VOID or v is None:
        return 'void'
    if isinstance(v, bool):
        return '1' if v else '0'
    return repr(v)


def read_text(data):
    """Decodes a Kirikiri text file (plain, BOM, or FE FE simple-crypt modes)."""
    if data[:2] == b'\xfe\xfe':
        mode = data[2]
        if mode == 2:
            csize, _ = struct.unpack('<QQ', data[5:21])
            return zlib.decompress(data[21:21 + csize]).decode('utf-16le')
        chars = [data[i] | data[i + 1] << 8 for i in range(5, len(data) - 1, 2)]
        if mode == 0:
            chars = [c ^ (((c & 0xfe) << 8) ^ 1) if c >= 0x20 else c for c in chars]
        else:
            chars = [((c & 0xaaaa) >> 1) | ((c & 0x5555) << 1) for c in chars]
        return ''.join(map(chr, chars))
    if data[:2] == b'\xff\xfe':
        return data[2:].decode('utf-16le')
    if data[:3] == b'\xef\xbb\xbf':
        data = data[3:]
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return data.decode('cp932')


def write_text(text):
    return b'\xff\xfe' + text.encode('utf-16le')


# --- game lists ---------------------------------------------------------------
def versions(root, name):
    """Every version of a script file, highest-priority archive first."""
    found = []
    for archive in ARCHIVE_PRIORITY:
        base = os.path.join(root, archive)
        for folder, _, files in os.walk(base):
            for f in files:
                if f.lower() == name.lower():
                    found.append(os.path.join(folder, f))
    return found


def lines_of(path):
    """Lines of a script file, whatever its encoding (see read_text)."""
    text = read_text(open(path, 'rb').read()).replace('\r\n', '\n').replace('\r', '\n')
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return lines


def list_literal(root, file_name, variable):
    """Strings of the array literal `variable = [ ... ]` in the highest-priority
    version of a script file."""
    pattern = re.compile(re.escape(variable) + r'\s*=\s*\[(.*?)\]', re.S)
    for path in versions(root, file_name):
        m = pattern.search('\n'.join(lines_of(path)))
        if m:
            return [unescape(s) for s in re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))]
    return []


def all_files(root, extension):
    """name -> path for every script of that type, highest priority wins."""
    out = {}
    for archive in reversed(ARCHIVE_PRIORITY):
        for folder, _, files in os.walk(os.path.join(root, archive)):
            for f in files:
                if f.lower().endswith(extension):
                    out[f] = os.path.join(folder, f)
    return out


def main():
    scripts, save_in, save_out = sys.argv[1:4]
    ticket_no = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    target_no = int(sys.argv[5]) if len(sys.argv) > 5 else ticket_no
    ticket_name = 'ticket%d.bmp' % ticket_no

    raw = open(os.path.join(save_in, ticket_name), 'rb').read()
    assert raw[:2] == b'BM', 'not a ticket file'
    bmp_size = struct.unpack('<I', raw[2:6])[0]
    tf = parse(read_text(raw[bmp_size:]))
    sf = parse(read_text(open(os.path.join(save_in, 'datasu.ksd'), 'rb').read()))
    report = {}

    # 1. scenes: the replay menu and the completion rate use the scene list,
    #    the flowchart viewer uses every SCENE node of every flowchart.
    scene_keys = set()
    for path in versions(scripts, 'シーン一覧.txt'):
        for line in lines_of(path):
            cols = line.split('\t')
            if not line or line[0] == '#' or len(cols) < 5 or not cols[4].strip().isdigit():
                continue
            scene_keys.add('trail_%s-%02d' % (cols[3], int(cols[4])))
    flags = {}
    for name, path in all_files(scripts, '.fcf').items():
        chart = name[:-4]
        for line in lines_of(path):
            m = re.match(r"(\d+);SCENE'", line)
            if not m:
                continue
            scene_keys.add('trail_%s-%02d' % (chart, int(m.group(1))))
            # "<flag>//<value>//3" entries are the flags this scene sets
            for flag, value in re.findall(r"(?:^|[':])(?:\d+:)?([^':/]+)//(-?\d+)//3", line):
                flags[flag] = max(flags.get(flag, 0), int(value))
    for key in sorted(scene_keys):
        if not tf.get(key) or tf.get(key) is VOID:
            tf[key] = 1
    report['scenes'] = len(scene_keys)

    # 2. flags raised by scenes, plus the ones the title and extra menus test
    for name in ('進行フラグ一覧.txt',):
        for path in versions(scripts, name):
            for line in lines_of(path):
                if line and line[0] != '#':
                    flags.setdefault(line.strip(), 1)
    for flag in ('夜の聖杯戦争クリア', 'トラぶる花札道中記', '風雲イリヤ城', '開運遠坂神社',
                 'ir_gohoubi_cg1', 'ir_gohoubi_cg2'):
        flags[flag] = max(flags.get(flag, 0), 1)
    # flags the "Another" map checks before it opens (checkAnotherFlag in init.tjs)
    another = list_literal(scripts, 'init.tjs', 'anotherflag')
    for flag in another:
        flags[flag] = max(flags.get(flag, 0), 1)
    report['another map flags'] = len(another)
    for flag, value in flags.items():
        current = tf.get(flag)
        if not isinstance(current, (int, float)) or current < value:
            tf[flag] = value
    tf['playCount'] = max(tf.get('playCount', 0) if isinstance(tf.get('playCount'), int) else 0, 2)
    report['flags'] = len(flags)

    # 3. galleries
    pictures = tf.get('displayedPictures')
    if not isinstance(pictures, dict):
        pictures = tf['displayedPictures'] = {}
    count = 0
    for name in ('hollowギャラリー.txt', 'anotherギャラリー.txt'):
        for path in versions(scripts, name):
            for line in lines_of(path):
                if not line or line[0] == '#':
                    continue
                for item in line.split('\t'):
                    item = item.strip().lower()
                    if item and not pictures.get(item):
                        pictures[item] = 1
                        count += 1
    for item in ('ir_gohoubi_cg1', 'ir_gohoubi_cg2'):
        pictures.setdefault(item, 1)
    report['pictures added'] = count

    # 4. music and sound test
    for key, name in (('playedMusic', '音楽一覧.txt'), ('playedSE', '効果音一覧.txt')):
        played = tf.get(key)
        if not isinstance(played, dict):
            played = tf[key] = {}
        for path in versions(scripts, name):
            for line in lines_of(path):
                if not line or line[0] == ';':
                    continue
                item = line.split('\t')[0].strip()
                if item:
                    played.setdefault(item, 1)
                    played.setdefault(os.path.splitext(item)[0], 1)
        report[key] = len(played)

    # 5. wallpapers
    count = 0
    for path in versions(scripts, '壁紙リスト.txt'):
        for line in lines_of(path):
            item = line.split('\t')[0]
            if item and item[0] != '#':
                tf['wp-' + item] = 1
                count += 1
    report['wallpapers'] = count

    # 6. system flags: one "read" mark per page label of every scenario file
    pages = 0
    for name, path in all_files(scripts, '.ks').items():
        base = name[:-3]
        for line in lines_of(path):
            m = re.match(r'\*([^|\s]+)', line)
            if m:
                key = 'trail_%s_%s' % (base, m.group(1))
                if not sf.get(key) or sf.get(key) is VOID:
                    sf[key] = 1
                    pages += 1
    report['page marks added'] = pages

    # per-ticket entries of the system file, so that the ticket menu can
    # show the target slot (play time, last play date, in-game date)
    if target_no != ticket_no:
        for key in ('playTime', 'lastPlayDatetime', 'gameDate', 'gameTimezone', 'ticketComment'):
            values = sf.get(key)
            if not isinstance(values, list):
                values = sf[key] = []
            while len(values) <= target_no:
                values.append(VOID)
            if ticket_no < len(values) and values[ticket_no] is not VOID:
                values[target_no] = values[ticket_no]
        if sf['playTime'][target_no] is VOID:
            sf['playTime'][target_no] = 0
        if sf['lastPlayDatetime'][target_no] is VOID:
            import time
            sf['lastPlayDatetime'][target_no] = list(time.localtime()[:6])

    os.makedirs(save_out, exist_ok=True)
    with open(os.path.join(save_out, 'ticket%d.bmp' % target_no), 'wb') as f:
        f.write(raw[:bmp_size] + write_text(dump(tf)))
    with open(os.path.join(save_out, 'datasu.ksd'), 'wb') as f:
        f.write(write_text(dump(sf)))
    for key, value in report.items():
        print('%-18s %s' % (key, value))


if __name__ == '__main__':
    main()
