"""Builds architecture-<lang>-<theme>.svg: an exploded isometric view of the pipeline.

Solid blocks are code in this repository. Glass is what the repository does not contain.
Sheets above each input are the images that arrive in one 8-day window.
"""
import numpy as np
import kit
from kit import *

STR = {
 'en': dict(title='PML_V2 architecture', inp='Inputs', inp1='Five scripts extend each archive to 2022.', inp2='One sheet is one image in an 8-day window.',
    GLDAS='GLDAS 2.1, 3-hourly, averaged by pkg_agg.js', Albedo='MCD43A3, daily, averaged by pkg_agg.js', LAI='MCD15A3H, every 4 days', Emiss='MOD11A2, every 8 days', Land='MCD12Q1, yearly, last map reused',
    join='Matches images by time into one stack', core='Model kernel', core1='Glass marks code outside this', core2='repository, drawn from the', core3='public v0.1.5 source.',
    couple=['Photosynthesis sets canopy', 'conductance, and with it', 'transpiration.'], soil=['Soil evaporation is limited by', 'recent rainfall, averaged with', 'pkg_movmean.js.'], par=['Land cover class', 'selects parameters'],
    out='Outputs', out1='500 m, 8-day', GPP='gross primary production', Ec='transpiration', Es='soil evaporation', Ei='canopy interception', ETw='water, snow and ice', qc='interpolation flags',
    export='Drive, Cloud Storage or GEE asset', trend='linear trend and t value'),
 'zh': dict(title='PML_V2 模型架构', inp='输入', inp1='五个脚本把各数据集延长到 2022 年。', inp2='一张薄片代表 8 天窗口内的一景影像。',
    GLDAS='GLDAS 2.1，3 小时，由 pkg_agg.js 聚合', Albedo='MCD43A3，逐日，由 pkg_agg.js 聚合', LAI='MCD15A3H，每 4 天', Emiss='MOD11A2，每 8 天', Land='MCD12Q1，逐年，沿用最后一期',
    join='按时间匹配影像，合成一组输入', core='模型核心', core1='玻璃部分不在本仓库中，', core2='依据公开的 v0.1.5', core3='源码绘制。',
    couple=['光合作用决定冠层导度，', '冠层导度再决定', '植被蒸腾。'], soil=['土壤蒸发受近期降水限制，', '降水由 pkg_movmean.js', '作滑动平均。'], par=['按土地覆盖类型', '选取参数'],
    out='输出', out1='500 米，8 天', GPP='总初级生产力', Ec='植被蒸腾', Es='土壤蒸发', Ei='冠层截留蒸发', ETw='水体、冰雪蒸发', qc='插值质量标记',
    export='导出到 Drive、Cloud Storage 或 GEE asset', trend='线性趋势与 t 值'),
 'ja': dict(title='PML_V2 モデル構成', inp='入力', inp1='5本のスクリプトが各データを2022年まで延長。', inp2='薄板1枚が、8日間に得られる画像1枚にあたる。',
    GLDAS='GLDAS 2.1、3時間ごと、pkg_agg.jsで集約', Albedo='MCD43A3、毎日、pkg_agg.jsで集約', LAI='MCD15A3H、4日ごと', Emiss='MOD11A2、8日ごと', Land='MCD12Q1、年1回、最新版を流用',
    join='時刻で画像を対応づけ、1組に束ねる', core='モデルのコア', core1='ガラスの部分は本リポジトリに', core2='含まれず、公開版 v0.1.5 の', core3='ソースに基づく。',
    couple=['光合成が群落コンダクタンスを', '決め、それが蒸散量を', '決める。'], soil=['土壌蒸発は直近の降水量で', '制限される。平均には', 'pkg_movmean.js を使う。'], par=['土地被覆の分類で', 'パラメータを選択'],
    out='出力', out1='500 m、8日ごと', GPP='総一次生産', Ec='植生の蒸散', Es='土壌蒸発', Ei='樹冠遮断蒸発', ETw='水面・雪氷の蒸発', qc='補間の品質フラグ',
    export='Drive、Cloud Storage、GEE assetへ出力', trend='線形トレンドとt値')}
for _L in STR.values(): kit.CHARS |= set(''.join(''.join(v) for v in _L.values()))
C30, S30 = .8660254, .5
LX = 622                      # label column


def shade(h, f):
    c = [int(h[i:i+2], 16) for i in (1, 3, 5)]
    c = [v*f if f <= 1 else v+(255-v)*(f-1) for v in c]; return '#'+''.join(f'{int(round(min(255, v))):02x}' for v in c)


class Scene:
    def __init__(s, lang, dark):
        s.L = STR[lang]; s.T = Type(lang); s.b = []; s.dark = dark; s.o = (0, 0)
        s.fg = '#ECEAE4' if dark else INK; s.sub = '#A9AFBC' if dark else '#4C5362'; s.line = '#6D7585' if dark else '#8D93A0'
        s.tool = '#D9D6CD' if dark else '#232838'; s.plate = '#1D2430' if dark else '#ECEBF0'; s.toolText = INK if dark else WHITE

    def p(s, x, y, z=0): return s.o[0]+(x-y)*C30, s.o[1]+(x+y)*S30-z
    def poly(s, pts, fill, extra=''):
        extra = extra or f' stroke="{fill}" stroke-width=".6"'      # closes hairline gaps between faces
        s.b.append('<path d="M'+'L'.join(f'{a:.1f} {b:.1f}' for a, b in pts)+f'Z" fill="{fill}"{extra}/>')
    def add(s, t): s.b.append(t)

    def box(s, x, y, z, w, d, h, col, tone=(1.12, 1, .74), extra=''):
        a = lambda *q: s.p(*q)
        s.poly([a(x, y+d, z+h), a(x+w, y+d, z+h), a(x+w, y+d, z), a(x, y+d, z)], shade(col, tone[1]), extra)
        s.poly([a(x+w, y, z+h), a(x+w, y+d, z+h), a(x+w, y+d, z), a(x+w, y, z)], shade(col, tone[2]), extra)
        s.poly([a(x, y, z+h), a(x+w, y, z+h), a(x+w, y+d, z+h), a(x, y+d, z+h)], shade(col, tone[0]), extra)

    def ontext(s, x, y, z, t, size, fill, st='bold', side='left'):
        """Text lying on a face: 'left' runs along x on the front face, 'top' along x on the upper face."""
        X, Y = s.p(x, y, z); m = {'left': f'{C30} {S30} 0 1', 'top': f'{C30} {S30} {-C30} {S30}'}[side]
        s.add(f'<g transform="matrix({m} {X:.1f} {Y:.1f})">{s.T.set(0, 0, t, size, st, fill, "middle")}</g>')

    def label(s, x, y, name, sub, st='mono', gap=22):
        s.add(s.T.set(x, y, name, 17, st, s.fg)); s.add(s.T.set(x, y+gap, sub, 15, 'text', s.sub))

    def lead(s, x0, y0, x1):
        s.add(f'<path d="M{x0:.1f} {y0:.1f}H{x1:.1f}" stroke="{s.line}" fill="none"/><circle cx="{x0:.1f}" cy="{y0:.1f}" r="2.500" fill="{s.line}"/>')

    def drop(s, x, y0, y1, col, i=0, n=2):
        """A vertical stream with packets falling along it."""
        s.add(f'<path d="M{x:.1f} {y0:.1f}V{y1:.1f}" stroke="{col}" stroke-width="2" stroke-dasharray="2 6" fill="none" class="f"/>')
        for j in range(n):
            s.add(f'<g style="--h:{y1-y0-8:.0f}px;animation-delay:{-(i*.53+j*2.6/n):.2f}s" class="k"><path d="M{x:.1f} {y0:.1f}l6 3.500v6l-6 3.500l-6-3.500v-6z" fill="{col}"/></g>')


def build(lang, dark):
    s = Scene(lang, dark); L = s.L; T = s.T; H = 1512; f = s.p
    bone = '#C9C6BC' if dark else '#D5D1C6'; lift = lambda c: shade(c, 1.3) if dark else c
    head = lambda y, t, *ls: (s.add(T.set(LX, y, t, 30, 'bold', s.fg)), [s.add(T.set(LX, y+28+j*22, l, 15.5, 'text', s.sub)) for j, l in enumerate(ls)])
    note = lambda y, ls: [s.add(T.set(LX, y+j*22, l, 15.5, 'text', s.fg)) for j, l in enumerate(ls)]
    def leader(px, py, ly, bend=46): s.add(f'<path d="M{px:.1f} {py:.1f}L{LX-bend} {ly:.1f}H{LX-12}" stroke="{s.line}" fill="none"/><circle cx="{px:.1f}" cy="{py:.1f}" r="2.500" fill="{s.line}"/>')
    cols = [('GLDAS', RED, 64, 1), ('Albedo', bone, 8, 1), ('LAI', VIRIDIAN, 2, 0), ('Emiss', '#A9A6CE', 1, 0), ('Land', OCHRE, 1, 0)]
    # ---- inputs -------------------------------------------------------------------
    head(32, L['inp'], L['inp1'], L['inp2'])
    top = (112, 182); STEP, B = 100, 72; s.o = top
    s.box(-24, -18, -10, STEP*4+B+48, B+36, 10, s.plate, (1.0, .94, .86) if not dark else (1.25, 1.0, .8))
    foot = []
    for i, (k, c, n, agg) in enumerate(cols):
        x = STEP*i; s.box(x, 0, 0, B, B, 46, c)
        s.ontext(x+B/2, B, 16, k, 17 if len(k) < 6 else 16, INK if k in ('Albedo', 'Emiss', 'Land') else WHITE)
        z = 62
        if agg: s.box(x+6, 6, z, B-12, B-12, 9, s.tool); z += 24
        g0 = len(s.b); gap = {64: 1.25, 8: 5.2, 2: 13}.get(n, 10)
        for j in range(n):
            q = [f(x+4, 4, z), f(x+B-4, 4, z), f(x+B-4, B-4, z), f(x+4, B-4, z)]
            if n == 64: s.poly(q, shade(c, 1.0 if j % 8 else .7) if j < 63 else shade(c, 1.18))
            else: s.poly(q, shade(c, 1.1), f' stroke="{shade(c, .62)}" stroke-width=".8" fill-opacity=".92"')
            z += gap
        body = ''.join(s.b[g0:]); s.b[g0:] = [f'<g class="b" style="animation-delay:{-i*1.3}s">{body}</g>']
        foot.append((f(x+B/2, B+18, -10), c)); px, py = f(x+B-4, 4, z-gap)
        ly = 126+i*56; s.label(LX, ly, f'filter{k}.js', L[k]); leader(px-6, py, ly-5)
    # ---- join: one beam under four of the five columns; land cover goes past it -----------
    s.o = (top[0], top[1]+186); N = STEP*3+B-6
    for i, ((x, y), c) in enumerate(foot[:4]): s.drop(x, y+3, f(STEP*i+B/2, B+18, 34)[1]-18, '#9C978A' if i == 1 else c, i, 1)
    lx, ly0 = 489, top[1]+262
    G, HZ = 262, 176; core = (320, 790)
    roof = lambda x: core[1]-HZ+abs(x-core[0])/C30*S30
    streams = [(x, c) for x, (_, c, _, _) in zip((306, 330, 354, 378), cols)]; streams[1] = (330, '#9C978A')
    s.o = core
    glass = '#9FC4DA' if dark else '#7FB2CF'
    # ---- kernel: radiation, canopy, soil and water as stacked planes in a glass room ------------
    s.poly([f(0, 0, 0), f(G, 0, 0), f(G, 0, HZ), f(0, 0, HZ)], glass, ' fill-opacity=".10"'); s.poly([f(0, 0, 0), f(0, G, 0), f(0, G, HZ), f(0, 0, HZ)], glass, ' fill-opacity=".18"')
    s.box(0, 0, -30, G, G, 30, OCHRE, (1.06, 1, .74))
    w0 = 150
    s.poly([f(w0, w0, 0), f(G, w0, 0), f(G, G, 0), f(w0, G, 0)], shade(ULTRA, 1.14)); s.poly([f(G, w0, 0), f(G, G, 0), f(G, G, -20), f(G, w0, -20)], shade(ULTRA, .74)); s.poly([f(w0, G, 0), f(G, G, 0), f(G, G, -20), f(w0, G, -20)], ULTRA)
    for j in range(3):
        p0, p1 = f(168+j*8, 172+j*26), f(222+j*8, 172+j*26); s.add(f'<path d="M{p0[0]:.1f} {p0[1]:.1f}L{p1[0]:.1f} {p1[1]:.1f}" stroke="{CERULEAN}" stroke-width="2.500" class="w" style="animation-delay:{-j*.9}s"/>')
    rr = np.random.default_rng(8); U = 40; leaves = []
    for a_ in range(6):
        for b_ in range(6):
            x, y = 12+a_*U, 12+b_*U
            if (x > w0-46 and y > w0-46) or (a_, b_) in ((0, 5), (1, 5), (2, 3), (4, 1), (0, 2)): continue
            leaves.append((x, y, 66+rr.uniform(-9, 9), rr.uniform(.84, 1.16)))
    for x, y, z, t in leaves: s.poly([f(x+3, y+3), f(x+U-6, y+3), f(x+U-6, y+U-6), f(x+3, y+U-6)], shade(OCHRE, .80))      # shadow on the soil
    for j, (x, y) in enumerate([(104, 144), (184, 64), (24, 104)]):          # light that reaches the ground
        p0, p1 = f(x+8, y+8, 132), f(x+8, y+8, 2); s.add(f'<path d="M{p0[0]:.1f} {p0[1]:.1f}V{p1[1]:.1f}" stroke="{RED}" stroke-width="2.500" stroke-dasharray="5 5" class="fd"/>')
    for i, (x, y, z, t) in enumerate(leaves):
        g0 = len(s.b); s.box(x, y, z, U-6, U-6, 8, VIRIDIAN, (1.12*t if t < 1 else 1.0+.16*t, .92, .66)); body = ''.join(s.b[g0:]); s.b[g0:] = [f'<g class="l" style="animation-delay:{-(x+y)/90:.2f}s">{body}</g>']
    for j, (x, y) in enumerate([(30, 70), (70, 30), (110, 100), (60, 110), (110, 60)]):
        p0, p1 = f(x, y, 140), f(x, y, 80); s.add(f'<path d="M{p0[0]:.1f} {p0[1]:.1f}V{p1[1]:.1f}" stroke="{RED}" stroke-width="2.500" stroke-dasharray="5 5" class="fd"/>')
    s.add('<g class="b">'); s.box(16, 16, 138, 108, 108, 9, RED); s.ontext(70, 78, 147, 'Rn', 30, WHITE, 'bold', 'top'); s.add('</g>')
    def flux(x, y, z0, z1, col, name, up=True, side=1):
        a, b = f(x, y, z0), f(x, y, z1); t, u = (b, a) if up else (a, b); d = -1 if up else 1
        s.add(f'<path d="M{u[0]:.1f} {u[1]:.1f}V{t[1]-d*10:.1f}" stroke="{col}" stroke-width="7" stroke-dasharray="11 5" class="{"u" if up else "f2"}"/><path d="M{t[0]-10:.1f} {t[1]-d*11:.1f}h20l-10 {d*15}z" fill="{col}"/>')
        s.add(T.set(b[0]+side*15, b[1]+8, name, 17, 'mono', s.fg, 'start' if side > 0 else 'end', extra=f' stroke="{"#17222D" if dark else "#F1F7FA"}" stroke-width="34" stroke-linejoin="round" paint-order="stroke"'))
    s.poly([f(0, G, HZ), f(G, G, HZ), f(G, G, 0), f(0, G, 0)], glass, ' fill-opacity=".08"'); s.poly([f(G, 0, HZ), f(G, G, HZ), f(G, G, 0), f(G, 0, 0)], glass, ' fill-opacity=".14"')
    edge = [((0, 0, HZ), (G, 0, HZ)), ((G, 0, HZ), (G, G, HZ)), ((G, G, HZ), (0, G, HZ)), ((0, G, HZ), (0, 0, HZ)), ((0, G, 0), (0, G, HZ)), ((G, G, 0), (G, G, HZ)), ((G, 0, 0), (G, 0, HZ))]
    s.add('<path d="'+''.join('M%.1f %.1fL%.1f %.1f' % (*f(*a), *f(*b)) for a, b in edge)+f'" stroke="{glass}" stroke-width="1.500" fill="none"/>')
    flux(26, 232, 2, 232, OCHRE, 'Es'); flux(66, 186, 78, 190, lift(VIRIDIAN), 'GPP', up=False, side=-1)
    flux(226, 226, 4, 150, lift(ULTRA), 'ET_water'); flux(190, 60, 76, 170, PINK, 'Ec'); flux(236, 36, 76, 206, CERULEAN, 'Ei')
    # streams entering through the roof, then the beam that feeds them
    s.o = (top[0], top[1]+186)
    for i, (x, c) in enumerate(streams): s.drop(x, f((x-top[0])/C30+58, 58, 0)[1]-4, roof(x)+16, c, i, 1)
    s.drop(lx, ly0, roof(lx)+22, OCHRE, 2, 3)
    s.box(-10, 14, 0, N, 44, 36, s.tool); s.ontext(N/2-10, 58, 11, 'pkg_join.js', 21, s.toolText, 'mono')
    jx, jy = f(N-10, 36, 20); s.label(LX, jy+6, 'pkg_join.js', L['join']); s.add(f'<path d="M{jx:.1f} {jy:.1f}H{LX-12}" stroke="{s.line}" fill="none"/><circle cx="{jx:.1f}" cy="{jy:.1f}" r="2.500" fill="{s.line}"/>')
    note(jy+72, L['par']); s.add(f'<path d="M{lx+8} {jy+67:.1f}H{LX-12}" stroke="{s.line}" fill="none"/>')
    head(718, L['core'], L['core1'], L['core2'], L['core3'])
    s.o = core; note(844, L['couple']); px, py = f(G-14, 30, 70); leader(px, py, 839); note(936, L['soil']); px, py = f(G, 96, -14); leader(px, py, 931)
    # ---- outputs ----------------------------------------------------------------------------
    out = [('GPP', VIRIDIAN, 'GPP'), ('Ec', PINK, 'Ec'), ('Es', OCHRE, 'Es'), ('Ei', CERULEAN, 'Ei'), ('ET_water', ULTRA, 'ETw'), ('qc', '#8D93A0', 'qc')]
    head(1042, L['out'], L['out1']); oy = 1034; s.o = (112, oy+190)
    s.box(-6, 22, 0, 488, 44, 36, s.tool); s.ontext(238, 66, 11, 'pkg_export.js', 21, s.toolText, 'mono'); e1 = f(482, 44, 20)
    s.o = (112, oy+128); s.box(-6, 22, 0, 488, 44, 36, s.tool); s.ontext(238, 66, 11, 'pkg_trend.js', 21, s.toolText, 'mono'); e2 = f(482, 44, 20)
    s.o = (112, oy)
    for i, (n, c, k) in enumerate(out):
        x = i*82; cx, cy = f(x+33, 65, 7); floor = core[1]+G+30-abs(cx-core[0])/C30*S30
        if n != 'qc' or True: s.drop(max(cx, 98), floor+4, cy-4, lift(c), i, 1 if i > 2 else 2)
    for i, (n, c, k) in enumerate(out):
        x = i*82; g0 = len(s.b); s.box(x, 0, 0, 66, 130, 7, c); rr = np.random.default_rng(i+2)
        for a in range(4):
            for b in range(8):
                v = rr.random()
                if v < .62: s.poly([f(x+1+a*16, 1+b*16, 7), f(x+17+a*16, 1+b*16, 7), f(x+17+a*16, 17+b*16, 7), f(x+1+a*16, 17+b*16, 7)], shade(c, .78+v*.75))
        px, py = f(x+60, 6, 7); ly = 1112+i*42; s.add(T.set(LX, ly, n, 17, 'mono', s.fg)); s.add(T.set(LX+104, ly, L[k], 15.5, 'text', s.sub)); leader(px, py, ly-5)
    for (x, y), n, k in ((e2, 'pkg_trend.js', 'trend'), (e1, 'pkg_export.js', 'export')):
        s.label(LX, y+6, n, L[k]); s.add(f'<path d="M{x:.1f} {y:.1f}H{LX-12}" stroke="{s.line}" fill="none"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.500" fill="{s.line}"/>')
    css = ('.f{animation:fl 1.2s linear infinite}@keyframes fl{to{stroke-dashoffset:-16}}.u{animation:fu 1.6s linear infinite}@keyframes fu{to{stroke-dashoffset:-32}}.f2{animation:fd 1.6s linear infinite}@keyframes fd{to{stroke-dashoffset:32}}'
           '.k{animation:kd 2.6s linear infinite}@keyframes kd{0%{opacity:0}12%{opacity:1}85%{opacity:1}100%{transform:translateY(var(--h));opacity:0}}'
           '.b{animation:bb 6s ease-in-out infinite}@keyframes bb{50%{transform:translateY(-5px)}}.l{animation:ll 5s ease-in-out infinite}@keyframes ll{50%{transform:translateY(-6px)}}.fd{animation:fe 1s linear infinite}@keyframes fe{to{stroke-dashoffset:-10}}.w{animation:ww 4s ease-in-out infinite}@keyframes ww{50%{transform:translate(9px,5px)}}')
    return svg(1000, H, ''.join(s.b), css, T.defs(), L['title'], ' '.join([L['inp1'], L['inp2'], L['join'], *L['couple'], *L['soil']]))


def build_all(out):
    for lang in STR:
        for dark in (False, True): open(f'{out}/architecture-{lang}-{"dark" if dark else "light"}.svg', 'w').write(build(lang, dark))
