"""Logo lockups, band glyphs and section dividers."""
import os
import numpy as np, cv2
import kit
from kit import *
import painting as pt
from hero import uri

NAMES = dict(en='Coupled ET and GPP model', zh='蒸散发与总初级生产力耦合模型', ja='蒸発散・総一次生産の結合モデル')
kit.CHARS |= set(''.join(NAMES.values()))
GREY = '#8D93A0'


def logos(out):
    os.makedirs(out, exist_ok=True)
    for dark in (0, 1):
        stem = WHITE if dark else INK; over = INK
        open(f'{out}/mark-{"dark" if dark else "light"}.svg', 'w').write(svg(120, 120, mark(stem, over), title='PML_V2'))
        for lg, n in NAMES.items():
            T = Type(lg); a = T.set(136, 78, 'PML_V2', 66, 'display', stem); b = T.set(138, 110, n, 21 if lg == 'en' else 20, 'text', stem)
            w = int(max(136+T.width('PML_V2', 66, 'display'), 138+T.width(n, 21, 'text'))+10)
            open(f'{out}/logo-{lg}-{"dark" if dark else "light"}.svg', 'w').write(svg(w, 124, mark(stem, over)+a+b, '', T.defs(), f'PML_V2 · {n}'))


def glyphs(out):
    """Six small compositions cut from the same shapes as the logo, one per output band."""
    up = '@keyframes a{0%{transform:translateY(5px);opacity:0}35%,70%{opacity:1}100%{transform:translateY(-6px);opacity:0}}.a{animation:a 3.6s ease-in-out infinite}'
    G = {
     'gpp': (f'<path d="M6 42V14A28 28 0 0 1 34 42Z" fill="{VIRIDIAN}"/><circle class="s" cx="35" cy="13" r="7" fill="{RED}"/>', '.s{animation:s 5s ease-in-out infinite}@keyframes s{50%{transform:translate(-4px,4px)}}'),
     'ec': (f'<path d="M42 42V20A22 22 0 0 0 20 42Z" fill="{PINK}"/><path class="a" d="M8 16h5v18H8z" fill="{PINK}"/><path class="a" style="animation-delay:-1.2s" d="M18 8h5v14h-5z" fill="{PINK}"/>', up),
     'es': (f'<path d="M6 30H42V42H6Z" fill="{OCHRE}"/><path class="a" d="M12 26a6 6 0 0 1 12 0Z" fill="{OCHRE}"/><path class="a" style="animation-delay:-1.8s" d="M26 22a5 5 0 0 1 10 0Z" fill="{OCHRE}"/>', up),
     'ei': (f'<path d="M6 42A36 36 0 0 1 42 24V42Z" fill="{VIRIDIAN}"/><circle class="a" cx="16" cy="20" r="6" fill="{CERULEAN}"/><circle class="a" style="animation-delay:-1.500s" cx="31" cy="14" r="5" fill="{CERULEAN}"/>', up),
     'et_water': (f'<path d="M6 24H42V42H6Z" fill="{ULTRA}"/><path class="w" d="M10 31h14M22 36h14" stroke="{CERULEAN}" stroke-width="2.500"/><circle class="a" cx="24" cy="15" r="6" fill="{CERULEAN}"/>', up+'.w{animation:w 4s ease-in-out infinite}@keyframes w{50%{transform:translateX(4px)}}'),
     'qc': (f'<path d="M6 6h17v17H6zM25 25h17v17H25z" fill="{GREY}"/><path class="q" d="M25 6h17v17H25z" fill="{OCHRE}"/><path class="q" style="animation-delay:-2s" d="M6 25h17v17H6z" fill="{CERULEAN}"/>', '.q{animation:q 4s ease-in-out infinite}@keyframes q{50%{opacity:.35}}')}
    for k, (b, c) in G.items(): open(f'{out}/band-{k}.svg', 'w').write(svg(48, 48, b, c, title=k).replace('viewBox="0 0 48 48"', 'viewBox="4 4 40 40"'))


def stroke_layer(w, h, seed, a, b, y=.5, width=.44):
    """One brush stroke on transparent ground: painted over black and over white, the difference is its alpha."""
    r = []
    for bg in (0., 1.):
        C = pt.Canvas(1.0, seed); C.W, C.H = w, h; C.c = np.full((h, w, 3), bg, np.float32); C.h = np.zeros((h, w), np.float32)
        for i, (lo, dr) in enumerate([(1.2, .34), (1.05, .42)]):
            C.stroke([(14+i*30, h*y+i*5), (w*.33, h*(y-.06)), (w*.66, h*(y+.07)), (w-20-i*120, h*(y-.02))], h*width*(1-.3*i), pt.P[a], pt.P[b], load=lo, dry=dr, thick=1.1, pick=0)
        r.append(C)
    al = 1-np.clip((r[1].c-r[0].c).mean(2), 0, 1); col = r[0].c/np.maximum(al[..., None], .02); r[0].c = np.clip(col, 0, 1)
    return np.dstack([r[0].light(.8), al]).astype(np.float32)


def dividers(out):
    for i, (a, b, c, e, x, w) in enumerate([('ultra', 'cerulean', 'ochre', 'orange', 190, 62), ('viridian', 'sap', 'pink', 'white', 640, 46), ('red', 'orange', 'cerulean', 'white', 330, 74), ('ochre', 'orange', 'ultra', 'cerulean', 760, 52)]):
        S = stroke_layer(1500, 66, 40+i, a, b); C = pt.Canvas(1.5, 60+i); q = C.slab(0, 0, w, 24, pt.P[c], pt.mix(c, e, .35), .02, .2)
        body = (f'<image x="0" y="0" width="1000" height="44" preserveAspectRatio="none" href="{uri(S, 80)}"/>'
                f'<g class="k"><image x="{x+q["x"]:.1f}" y="{22+q["y"]:.1f}" width="{q["w"]:.1f}" height="{q["h"]:.1f}" href="{uri(q["rgba"], 84)}"/></g>')
        d = 260 if x < 500 else -260
        open(f'{out}/divider-{i+1}.svg', 'w').write(svg(1000, 44, body, f'.k{{animation:k 14s cubic-bezier(.6,0,.4,1) infinite alternate}}@keyframes k{{to{{transform:translateX({d}px)}}}}', title=''))


def build(assets):
    logos(assets+'/logo'); glyphs(assets+'/readme'); dividers(assets+'/readme')
