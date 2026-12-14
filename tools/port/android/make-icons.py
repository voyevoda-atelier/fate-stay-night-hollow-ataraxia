#!/usr/bin/env python3
"""Launcher icons with the game titles enlarged to fill the tile.

Fate/stay night: the title logo zoomed so that "Fate" and "stay night" span
the visible area (the emblem's horns run off the edges), without the
[Réalta Nua] line. Fate/hollow ataraxia: "Fate", "hollow" and "ataraxia" on
three staggered lines over the red blade, each with a white halo.

Every density is rendered straight from the HD title-screen layers of the
games (one downscale, no sharpening). Those layers are NOT part of this
repository: extract them yourself from your own copy of each game into the
folder named by the ICON_SRC environment variable:

  $ICON_SRC/hd3200/back.png, $ICON_SRC/hd3200/logo_ps2.png   (Fate/stay night HD patch)
  $ICON_SRC/fha/tl_bg.png, tl_swlogo.png, tl_fatelogo.png, tl_halogo.png
                                                         (Fate/hollow ataraxia title screen)

Layouts are written in the 288-unit visible area of the 432-unit adaptive
canvas. Previews go to $ICON_SRC/v3 (or ICON_OUT); --export also copies the
icons into platforms/android/app/res and res-fha of this repository.

usage: ICON_SRC=<folder> make-icons.py [--export]   (without --export: previews only)
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.environ.get('ICON_SRC') or sys.exit('ICON_SRC must name the folder holding the extracted title layers')
OUT = os.environ.get('ICON_OUT') or SRC + '/v3'
RES = {'fsn': REPO + '/platforms/android/app/res',
       'fha': REPO + '/platforms/android/app/res-fha'}
DENSITIES = [('mdpi', 108, 48), ('hdpi', 162, 72), ('xhdpi', 216, 96),
             ('xxhdpi', 324, 144), ('xxxhdpi', 432, 192)]
HALO = "alphaextract,gblur=sigma={s},lut=y='clip(val*2.6\\,0\\,235)',format=gray"


def ff(*args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)


def r(value):
    return int(round(value))


def background(game, canvas, path):
    sigma = max(2, r(34 * canvas / 432))
    if game == 'fsn':
        ff('-i', SRC + '/hd3200/back.png', '-vf',
           f'crop=2400:2400:400:0,scale={canvas}:{canvas}:flags=lanczos,gblur=sigma={sigma},'
           'eq=brightness=-0.02:saturation=1.05,vignette=PI/6,format=rgb24', '-frames:v', '1', path)
    else:
        ff('-i', SRC + '/fha/tl_bg.png', '-vf',
           f'crop=1200:1200:200:0,scale={canvas}:{canvas}:flags=lanczos,gblur=sigma={sigma},'
           'eq=saturation=1.1,vignette=PI/6,format=rgb24', '-frames:v', '1', path)


# The test phone's launcher shows a tighter window than the nominal 288 of 432 units
# (about 264), so the whole foreground layout is shrunk around the centre.
SAFE = 0.90


def foreground(game, canvas, path):
    inner = r(canvas * SAFE)
    if inner != canvas:
        tmp = path + '.inner.png'
        draw_foreground(game, inner, tmp)
        off = (canvas - inner) // 2
        ff('-i', tmp, '-vf', f'format=rgba,pad={canvas}:{canvas}:{off}:{off}:color=black@0',
           '-frames:v', '1', path)
        os.remove(tmp)
    else:
        draw_foreground(game, canvas, path)


def draw_foreground(game, canvas, path):
    k = canvas / 432
    empty = f'color=c=black@0:s={canvas}x{canvas},format=rgba'
    if game == 'fsn':
        width = r(414 * k)
        height = r(414 * k * 1142 / 1824)
        x, y = r((72 - 65) * k), r(72 * k)
        ff('-f', 'lavfi', '-i', empty, '-i', SRC + '/hd3200/logo_ps2.png', '-filter_complex',
           "[1]crop=1824:1142:0:0,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
           f"a='alpha(X,Y)*clip((H-Y)/16,0,1)',scale={width}:{height}:flags=lanczos[l];"
           f'[0][l]overlay={x}:{y}:format=auto', '-frames:v', '1', path)
        return
    # (source index, crop or None, width in units, source w, source h, x, y) — drawn in this order
    layers = [(3, '677:354:509:0', 252, 677, 354, 26, 158),   # ataraxia
              (3, '509:354:0:0', 180, 509, 354, 8, 72),       # hollow
              (2, None, 150, 526, 354, 82, 8)]                # Fate, on top
    blade = r(310 * k)
    chain = [f'[1]scale={blade}:{blade}:flags=lanczos[b]',
             f'[0][b]overlay={r((72 + 19) * k)}:{r((72 - 27) * k)}:format=auto[c0]']
    sigma = max(0.6, 2 * k)
    for i, (src, crop, units, sw, sh, x, y) in enumerate(layers):
        w, h = r(units * k), r(units * k * sh / sw)
        pre = f'crop={crop},' if crop else ''
        chain += [f'[{src}]{pre}scale={w}:{h}:flags=lanczos,split[t{i}][m{i}]',
                  f'[m{i}]' + HALO.format(s=sigma) + f'[g{i}]',
                  f'color=c=white:s={w}x{h},format=rgba[w{i}]',
                  f'[w{i}][g{i}]alphamerge[h{i}]',
                  f'[c{2 * i}][h{i}]overlay={r((72 + x) * k)}:{r((72 + y) * k)}:format=auto[c{2 * i + 1}]',
                  f'[c{2 * i + 1}][t{i}]overlay={r((72 + x) * k)}:{r((72 + y) * k)}:format=auto[c{2 * i + 2}]']
    last = f'[c{2 * len(layers)}]'
    ff('-f', 'lavfi', '-i', empty, '-i', SRC + '/fha/tl_swlogo.png', '-i', SRC + '/fha/tl_fatelogo.png',
       '-i', SRC + '/fha/tl_halogo.png', '-filter_complex', ';'.join(chain), '-map', last,
       '-frames:v', '1', path)


def render(game, canvas, prefix):
    foreground(game, canvas, prefix + '-fg.png')
    background(game, canvas, prefix + '-bg.png')
    ff('-i', prefix + '-fg.png', '-vf', "format=rgba,geq=r=255:g=255:b=255:a='alpha(X,Y)'",
       '-frames:v', '1', prefix + '-mono.png')
    ff('-i', prefix + '-bg.png', '-i', prefix + '-fg.png', '-filter_complex', '[0][1]overlay=0:0',
       '-frames:v', '1', prefix + '-full.png')


def main():
    export = '--export' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    for game in ('fsn', 'fha'):
        for name, adaptive, legacy in DENSITIES:
            if not export and name != 'xxxhdpi':
                continue
            base = f'{OUT}/{game}-{name}'
            render(game, adaptive, base)
            big = legacy * 3 // 2
            render(game, big, base + '-l')
            off = (big - legacy) // 2
            ff('-i', base + '-l-full.png', '-vf', f'crop={legacy}:{legacy}:{off}:{off}',
               '-frames:v', '1', base + '-legacy.png')
            for suffix in ('fg', 'bg', 'mono', 'full'):
                os.remove(f'{base}-l-{suffix}.png')
            if export:
                target = f'{RES[game]}/mipmap-{name}'
                os.makedirs(target, exist_ok=True)
                for suffix, dest in (('fg', 'ic_launcher_foreground'), ('bg', 'ic_launcher_background'),
                                     ('mono', 'ic_launcher_monochrome'), ('legacy', 'ic_launcher')):
                    subprocess.run(['cp', f'{base}-{suffix}.png', f'{target}/{dest}.png'], check=True)
        # preview: visible 288 units of the xxxhdpi canvas, rounded-square mask
        mask = ("format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':"
                "a='if(lte(pow(abs(X-144)/144,4)+pow(abs(Y-144)/144,4),1),255,0)'")
        ff('-f', 'lavfi', '-i', 'color=c=0x202020:s=288x288', '-i', f'{OUT}/{game}-xxxhdpi-full.png',
           '-filter_complex', f'[1]crop=288:288:72:72,{mask}[m];[0][m]overlay=0:0',
           '-frames:v', '1', f'{OUT}/{game}-preview.png')
    print('exported' if export else 'previews only', '->', OUT)


if __name__ == '__main__':
    main()
