"""Builds process-<lang>.svg: two Blender renders with labels, links and motion drawn on top.

    python process.py fonts DIR                      static bold fonts for the 3D lettering
    blender-python scene_a.py DIR/a.png 160 2        needs `pip install bpy`; about 20 s each on a GPU
    blender-python scene_b.py DIR/b-en.png 160 2 en  the same for zh and ja
    python process.py build DIR                      writes assets/readme/process-<lang>.svg

Set PML_CPU=1 to render without a GPU. The camera shared by the scenes and the labels is in view.py.
"""
import base64, os, sys
import numpy as np, cv2
import kit
from kit import Type, svg
from view import A, B

GL, GD, CY, PILL, PILL2, PCY = '#B4F5A0', '#1F5A2B', '#7DEBFA', '#B9F0A0', '#D3F77F', '#8BEFF5'
STR = {
 'en': dict(title='Processes in the PML_V2 kernel', atm='Atmosphere', couple='coupling', canopy='Canopy', soil='Soil', water='Water',
    rad='NET RADIATION', rest='radiation reaching soil', lc='Land cover sets the parameters', px='one tile, one 500 m pixel',
    leaves='leaves', roots='roots', mean='moving mean'),
 'zh': dict(title='PML_V2 核心中的过程', atm='大气', couple='碳水耦合', canopy='冠层', soil='土壤', water='水体',
    rad='净辐射', rest='到达土壤的辐射', lc='土地覆盖决定参数', px='一块砖代表一个 500 米像元',
    leaves='叶片', roots='根系', mean='滑动平均'),
 'ja': dict(title='PML_V2 コアのプロセス', atm='大気', couple='炭素と水の結合', canopy='樹冠', soil='土壌', water='水面',
    rad='純放射', rest='土壌に届く放射', lc='土地被覆がパラメータを決める', px='タイル1枚が500 mの1画素',
    leaves='葉', roots='根', mean='移動平均')}
kit.CHARS |= set('τ')
for _L in STR.values(): kit.CHARS |= set(''.join(_L.values()))


def plate(png, w, h, q=84):
    """Set the transparent render on the studio grey and return it as a data URI."""
    im = cv2.imread(png, cv2.IMREAD_UNCHANGED).astype(np.float32)/255; H, W = im.shape[:2]; im[..., 3] *= .34+.66*np.clip(im[..., :3].max(2)/.03, 0, 1)      # soften the caught shadow
    t = np.linspace(0, 1, H)[:, None]; g = np.interp(t, [0, .55, 1], [.37, .69, .74])*np.ones((1, W)); bg = np.dstack([g*.995, g, g*.995]).astype(np.float32); a = im[..., 3:]
    out = bg*(1-a)+im[..., :3]*a + np.random.default_rng(1).normal(0, .004, (H, W, 1)); ok, b = cv2.imencode('.webp', (np.clip(out, 0, 1)*255+.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q])
    return 'data:image/webp;base64,'+base64.b64encode(b).decode()


class Layer:
    def __init__(s, V, T, dy): s.V, s.T, s.b, s.dy = V, T, [], dy
    def P(s, p): return s.V(*p) if len(p) == 3 else p
    def face(s, p, t, size, st='text', fill=GD, anchor='middle', ax='x', extra='', track=0):
        """Lettering that lies on a face of the model; size is in hundredths of a world unit."""
        s.b.append(f'<g transform="{s.V.face(*p, ax)}"{extra}>{s.T.set(0, size*.35, t, size, st, fill, anchor, track=track)}</g>')
    def pill(s, p, t, size=30, bg=PILL, fg=GD, st='text', pad=.55, sub=None):
        w = s.T.width(t, size, st)+(s.T.width(sub, size*.62, st) if sub else 0)+size*pad*2; h = size*1.62
        s.b.append(f'<g transform="{s.V.face(*p)}"><rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{size*.42:.1f}" fill="{bg}"/>{s.T.set(-w/2+size*pad, size*.35, t, size, st, fg)}'
                   +(s.T.set(w/2-size*pad, size*.62, sub, size*.62, st, fg, 'end') if sub else '')+'</g>')
    def dots(s, pts, col=GL, w=3.6, head=True, rev=False):
        """Dotted link through screen points (Catmull-Rom), with an open arrowhead; the dots travel."""
        q = [np.array(s.P(p), float) for p in pts]; e = [2*q[0]-q[1]]+q+[2*q[-1]-q[-2]]; d = f'M{q[0][0]:.1f} {q[0][1]:.1f}'
        for i in range(1, len(e)-2): c1, c2 = e[i]+(e[i+1]-e[i-1])/6, e[i+1]-(e[i+2]-e[i])/6; d += f'C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {e[i+1][0]:.1f} {e[i+1][1]:.1f}'
        s.b.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-dasharray="0 {w*2.2:.1f}" class="d"/>')
        if head:
            t = q[-1]-(q[-2] if len(q) == 2 else e[-3]+(q[-1]-e[-3])*.6); t /= np.hypot(*t); n = np.array([-t[1], t[0]]); a, b = q[-1]-t*w*3.6+n*w*2.1, q[-1]-t*w*3.6-n*w*2.1; c = q[-1]+t*w*.6
            s.b.append(f'<path d="M{a[0]:.1f} {a[1]:.1f}L{c[0]:.1f} {c[1]:.1f}L{b[0]:.1f} {b[1]:.1f}L{q[-1][0]-t[0]*w*2:.1f} {q[-1][1]-t[1]*w*2:.1f}Z" fill="{col}"/>')
    def glow(s, p, t, size=32, col='#E3211B', ax='x'):
        w = s.T.width(t, size, 'bold', track=.03)
        s.b.append(f'<g transform="{s.V.face(*p, ax)}"><rect x="{-w/2-12:.1f}" y="{-size*.75:.1f}" width="{w+24:.1f}" height="{size*1.5:.1f}" rx="10" fill="{col}" filter="url(#gl)"/>{s.T.set(0, size*.35, t, size, "bold", "#FFF", "middle", track=.03)}</g>')
    def white(s, p, t, size=36, st='bold', anchor='middle', ax='x'):
        s.face(p, t, size, st, '#FFF', anchor, ax, ' filter="url(#sh)"')
    def sub(s, p, a, b, size=52, fill='#121622', st='text', anchor='middle', extra='', ax='x'):
        """Symbol with a subscript, e.g. E with c."""
        w1, w2 = s.T.width(a, size, st), s.T.width(b, size*.56, st)+size*.05; x = {'middle': -(w1+w2)/2, 'start': 0}[anchor]
        s.b.append(f'<g transform="{s.V.face(*p, ax)}"{extra}>{s.T.set(x, size*.33, a, size, st, fill)}{s.T.set(x+w1+size*.05, size*.52, b, size*.56, st, fill)}</g>')


def panel_a(T, L):
    s = Layer(A, T, 0); f = -.31
    s.sub((-4.52, 0, 2.86), 'CO', '2', 62, GD, 'bold'); s.face((1.45, 0, 3.0), L['atm'], 60, 'text', '#2F6B3C')
    s.sub((-4.18, -.55, -.98), 'G', 'c', 66, GD, 'bold', extra=' filter="url(#wh)"'); s.face((-2.85 if T.lang != 'ja' else -2.78, .3, -1.42), L['couple'], {'en': 40, 'zh': 36, 'ja': 27}[T.lang], 'text', '#0B5573')
    for x, a, b, z in ((.62, 'E', 'c', 54), (1.78, 'E', 'i', 54), (3.55, 'E', 's', 54), (5.02, 'ET', 'water', 33)): s.sub((x, f, -.35), a, b, z, '#0C2F38')
    s.face((1.2, -.43, -2.32), L['canopy'], 40, 'bold', '#12330A'); s.face((1.2, -.43, -2.76), 'LAI', 28, 'text', '#12330A'); s.white((3.57, -.5, -2.40), L['soil'], 42); s.white((5.03, -.43, -2.40), L['water'], 34)
    s.glow((-1.15, -.2, -3.2), L['rad'], 25); s.sub((-.98, -.2, -2.62), 'R', 'n', 50, '#FFFFFF', 'bold', extra=' filter="url(#sh)"')
    s.white((2.63, -.31, -2.02), 'τ', 40); s.pill((2.66, -.25, 1.92), 'Prcp', 25, PCY); s.pill((-1.85, -.3, 1.88), 'VPD', 25, PILL2)
    s.dots([(-2.0, -.42, 1.66), (-2.1, -.42, 1.36)]); s.dots([(-2.32, -.3, 1.95), (-3.2, -.3, 1.95), (-3.95, -.55, 1.45)])
    s.dots([(.06, -.42, -1.95), (-.75, -.42, -1.75), (-1.35, -.42, -1.1), (-1.62, -.42, -.36)]); s.dots([(-4.05, -.55, -1.5), (-3.3, -.42, -2.3), (-1.9, -.42, -2.35), (-.55, -.42, -1.55), (.2, -.31, -.86)], CY); s.dots([(-2.95, -.43, .0), (-3.35, -.5, -.35), (-3.82, -.55, -.72)])
    s.dots([(2.28, f, -.62), (2.62, f, -1.05), (3.02, -.42, -1.62)], CY); s.face((2.32, f, -1.22), 'Pi', 30, 'bold', CY)
    s.pill((3.3, -.42, -3.45), L['mean'], 24, PILL2); m = 3.3+(T.width(L['mean'], 24, 'text')+24*1.1)/200+.06; s.dots([(m, -.42, -3.45), ((m+4.36)/2+.12, -.42, -3.3), (4.36, -.42, -2.9), (4.36, -.42, -1.6), (3.98, -.31, -.76)], GL)
    return ''.join(s.b)


def panel_b(T, L):
    s = Layer(B, T, 0); y = -1.85; w = lambda p, a, b, z=52: s.sub(p, a, b, z, '#FFF', 'bold', extra=' filter="url(#sh)"')
    # carbon side
    s.pill((-6.55, y, 6.90), 'CO', 46, PILL, GD, 'bold', sub='2'); s.pill((-3.05, y, 7.50), 'VPD', 38, PILL2); s.pill((-1.35, y, 7.30), 'T', 38, PILL2, sub='avg'); s.pill((.15, y, 7.15), 'PAR', 38, PILL2); s.pill((1.55, y, 6.80), 'LAI', 38)
    for x, z, t in ((-1.2, 6.95, .1), (.2, 6.8, .7), (1.45, 6.45, 1.2)): s.dots([(x, y, z), (t, -2.05, 5.95)])
    s.dots([(-2.55, y, 7.20), (-1.4, y, 6.55), (-.25, -2.05, 5.87)]); s.dots([(-3.2, y, 7.15), (-3.45, y, 6.15), (-3.3, y, 4.95)])
    s.pill((-3.25, y, 4.61), 'G', 40, PCY, '#0B4A5C', 'bold', sub='c'); s.dots([(-.2, -2.1, 4.70), (-1.5, y, 4.10), (-2.7, y, 4.37)])
    s.pill((-3.2, y, 3.02), 'G', 36, PCY, '#0B4A5C', 'bold', sub='a'); s.dots([(-3.62, y, 3.1), (-4.3, y-.7, 3.3), (-5.0, y-.3, 3.62)], CY); s.dots([(-3.6, y, 4.35), (-4.0, y-.5, 4.05), (-4.9, y-.3, 3.89)], CY)
    w((-6.75, y, 4.12), 'E', 'c', 58); s.white((-.42, y, 3.5), L['leaves'], 40); s.white((-1.1, y, .42), L['roots'], 36); s.white((-4.85, -1.75, .55), L['water'], 44)
    # water side
    w((-6.35, -1.25, 2.1), 'ET', 'water', 46); w((1.55, -1.4, 3.3), 'E', 's', 58); w((3.35, -1.4, 5.0), 'E', 'i', 58)
    s.pill((4.1, -.6, 6.95), 'Prcp', 40, PCY, '#0B4A5C'); s.pill((1.35, -1.8, .78), 'Pi', 38, PCY, '#0B4A5C', 'bold'); s.pill((1.2, -1.8, .2), L['mean'], 34, PILL2); s.dots([(2.95, -1.8, 1.5), (2.5, -1.8, 1.1), (1.85, -1.8, .82)], CY); s.dots([(1.12, -1.8, 1.08), (1.02, -1.75, 1.42)], CY)
    # radiation
    s.glow((7.55, -1.3, 8.95), L['rad'], 36); w((7.75, -1.3, 5.3), 'R', 'n', 62)
    for i, (n, z) in enumerate((('Rs', 8.05), ('Rln', 7.4), ('Albedo', 6.75), ('Emiss', 6.1))): s.pill((8.35-.0*i, -1.3, z+.1), n, 32, '#FFC9BC', '#7A1712')
    s.white((3.8, -2.0, 1.08), 'τ', 54); s.white((5.0, -1.95, .5), L['rest'], 32, anchor='middle')
    s.white((.2, -3.5, -.62), L['lc'], 56); s.face((.2, -3.5, -1.2), L['px'], 34, 'text', '#DADBE2')
    return ''.join(s.b)


CSS = '.d{animation:d 1s linear infinite}@keyframes d{to{stroke-dashoffset:-15.8}}'
DEFS = ('<filter id="gl" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="7"/></filter><filter id="sh" x="-10%" y="-30%" width="120%" height="170%"><feDropShadow dx="0" dy="2" stdDeviation="2.500" flood-color="#000" flood-opacity=".55"/></filter>'
        '<filter id="wh" x="-40%" y="-40%" width="180%" height="180%"><feDropShadow dx="0" dy="0" stdDeviation="6" flood-color="#FFF"/><feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#FFF"/></filter>')


def build(out, a_png, b_png, langs=STR, q=84):
    ua = plate(a_png, A.w, A.h, q)
    for lg in langs:
        if b_png: ub = plate(b_png.format(lg), B.w, B.h, q)
        T, L = Type(lg), STR[lg]; pa, pb = panel_a(T, L), panel_b(T, L); G = 22; H = A.h+(G+B.h if b_png else 0)
        body = f'<image width="{A.w}" height="{A.h}" href="{ua}"/>{pa}{T.set(16, 34, "(a)", 24, "bold", "#FFF")}'
        if b_png: body += f'<g transform="translate(0 {A.h+G})"><image width="{B.w}" height="{B.h}" href="{ub}"/>{pb}{T.set(16, 34, "(b)", 24, "bold", "#FFF")}</g>'
        open(f'{out}/process-{lg}.svg', 'w').write(svg(A.w, H, body, CSS, DEFS+T.defs(), L['title']))


def fonts(d):
    # Blender fills overlapping strokes even-odd, so overlaps are merged (needs `pip install skia-pathops`).
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    for lg, f in (('en', 'Archivo'), ('zh', 'NotoSansSC'), ('ja', 'NotoSansJP')):
        t = TTFont(f"{os.environ['PML_FONTS']}/{f}.ttf", recalcBBoxes=False); s = subset.Subsetter(); s.populate(text='GPPSOIL土壤壌'); s.subset(t)
        instancer.instantiateVariableFont(t, {a.axisTag: (700 if lg == 'en' else 500) if a.axisTag == 'wght' else a.defaultValue for a in t['fvar'].axes}, inplace=True, overlap=instancer.OverlapMode.REMOVE); t.save(f'{d}/bold-{lg}.ttf')


if __name__ == '__main__':
    cmd, d = sys.argv[1:3]
    if cmd == 'fonts': fonts(d)
    else: build(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'readme'), f'{d}/a.png', d+'/b-{}.png', q=80)
