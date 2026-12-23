"""Shared pieces: palette, outlined multilingual text, the logo mark."""
import os, html, functools
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools import subset

FONTS = os.environ.get('PML_FONTS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts'))
INK, WHITE = '#121622', '#F4F1EA'
RED, OCHRE, VIRIDIAN, PINK, CERULEAN, ULTRA = '#E23A24', '#DB9E2C', '#14705A', '#EC92AA', '#4AA0CA', '#1C349E'

FACES = {  # name: (file, variable axes)
    'display': ('Archivo.ttf', dict(wdth=125, wght=800)), 'bold': ('Archivo.ttf', dict(wdth=104, wght=700)),
    'text': ('Archivo.ttf', dict(wdth=100, wght=500)), 'mono': ('JetBrainsMono.ttf', dict(wght=600)),
    'zh': ('NotoSansSC.ttf', dict(wght=500)), 'zh-b': ('NotoSansSC.ttf', dict(wght=800)),
    'ja': ('NotoSansJP.ttf', dict(wght=500)), 'ja-b': ('NotoSansJP.ttf', dict(wght=800))}
CHARS = set()       # CJK characters in use; modules register theirs on import, before any font is subset


class Face:
    def __init__(s, name):
        file, axes = FACES[name]; f = TTFont(os.path.join(FONTS, file))
        if name[:2] in ('zh', 'ja'):
            o = subset.Options(); o.layout_features = ['kern', 'locl']; o.notdef_outline = True
            sb = subset.Subsetter(o); sb.populate(unicodes=[ord(c) for c in CHARS]+list(range(32, 127))); sb.subset(f)
        if axes: f = instancer.instantiateVariableFont(f, axes)
        import io; b = io.BytesIO(); f.save(b); s.tt = TTFont(io.BytesIO(b.getvalue()))
        s.hb = hb.Font(hb.Face(b.getvalue())); s.upm = s.tt['head'].unitsPerEm; s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder(); s.cmap = s.tt.getBestCmap()

    def shape(s, t):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(s.hb, b, {'kern': True})
        return [(s.order[i.codepoint], p.x_advance/s.upm, p.x_offset/s.upm) for i, p in zip(b.glyph_infos, b.glyph_positions)]


@functools.lru_cache(None)
def face(n): return Face(n)


def is_cjk(c): return ord(c) >= 0x2E80 or c in '「」、。・' or 'Α' <= c <= 'ω'      # Archivo has no Greek


class Type:
    """Sets text as outlines; each distinct glyph is stored once per file."""
    def __init__(s, lang='en'): s.lang = lang; s.g = {}

    def runs(s, t, st, lang):
        lg = lang or s.lang; cj = (lg if lg != 'en' else 'zh')+('-b' if st in ('bold', 'display') else '')
        out = []
        for c in t:
            f = cj if is_cjk(c) else st
            if out and out[-1][0] == f and c != ' ' and out[-1][1] != ' ': out[-1][1] += c      # no kerning against spaces
            else: out.append([f, c])
        return out

    def width(s, t, size, st='text', lang=None, track=0):
        return sum(a+track for f, r in s.runs(t, st, lang) for _, a, _ in face(f).shape(r))*size

    def set(s, x, y, t, size, st='text', fill=INK, anchor='start', lang=None, track=0, extra=''):
        w = s.width(t, size, st, lang, track); x -= {'start': 0, 'middle': w/2, 'end': w}[anchor]
        o = [f'<g transform="translate({x:.1f} {y:.1f}) scale({size/100:.4g})" fill="{fill}"{extra}>']; cx = 0
        for f, r in s.runs(t, st, lang):
            F = face(f)
            for gn, adv, off in F.shape(r):
                if gn == '.notdef': raise ValueError(f'{f} has no glyph for part of {r!r}')
                if (f, gn) not in s.g:
                    p = SVGPathPen(F.gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.')); k = 100/F.upm; F.gs[gn].draw(TransformPen(p, (k, 0, 0, -k, 0, 0)))
                    s.g[(f, gn)] = (f'g{len(s.g):x}', p.getCommands())
                i, d = s.g[(f, gn)]
                if d: o.append(f'<use href="#{i}" x="{(cx+off)*100:.1f}"/>')
                cx += adv+track
        return ''.join(o)+'</g>'

    def defs(s): return ''.join(f'<path id="{i}" d="{d}"/>' for i, d in s.g.values() if d)


def mark(stem=INK, over=INK, cls=False):
    """The PML monogram on a 120 grid: P = stem + sun, M = two coupled leaves, L = stem + water."""
    c = (lambda n: f' class="{n}"') if cls else (lambda n: '')
    return (f'<path{c("m-p")} d="M31 8a31 31 0 0 1 0 62Z" fill="{RED}"/>'
            f'<path{c("m-g")} d="M42 90V46A35 44 0 0 1 77 90Z" fill="{VIRIDIAN}"/><path{c("m-e")} d="M112 90V46A35 44 0 0 0 77 90Z" fill="{PINK}"/>'
            f'<path{c("m-o")} d="M42 46A35 44 0 0 1 58.800 51.400A31 31 0 0 1 42 67.900Z" fill="{over}"/>'
            f'<path{c("m-l")} d="M30.500 90H112V112H30.500Z" fill="{ULTRA}"/><path{c("m-s")} d="M8 8H31V112H8Z" fill="{stem}"/><circle{c("m-d")} cx="99" cy="21" r="13" fill="{OCHRE}"/>')


MARK_CSS = ('.m-s{transform-origin:20px 112px;animation:gy .7s cubic-bezier(.2,.8,.2,1) both}.m-l{transform-origin:31px 101px;animation:gx .7s .35s cubic-bezier(.2,.8,.2,1) both}'
            '.m-p{transform-origin:31px 39px;animation:gx .7s .6s cubic-bezier(.2,.8,.2,1) both}.m-g{transform-origin:59px 90px;animation:gy .7s .85s cubic-bezier(.2,.8,.2,1) both}'
            '.m-e{transform-origin:95px 90px;animation:gy .7s 1s cubic-bezier(.2,.8,.2,1) both}.m-o{animation:fi .5s 1.3s both}'
            '.m-d{animation:up 1s 1.3s cubic-bezier(.2,.8,.2,1) both,bob 7s 2.4s ease-in-out infinite}'
            '@keyframes gy{from{transform:scaleY(0)}}@keyframes gx{from{transform:scaleX(0)}}@keyframes fi{from{opacity:0}}@keyframes up{from{transform:translateY(60px);opacity:0}}@keyframes bob{50%{transform:translateY(5px)}}')
STILL = '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'


def svg(w, h, body, css='', defs='', title='', desc=''):
    e = html.escape
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img"><title>{e(title)}</title>'
            +(f'<desc>{e(desc)}</desc>' if desc else '')+(f'<style>{css}{STILL}</style>' if css else '')+(f'<defs>{defs}</defs>' if defs else '')+body+'</svg>\n')
