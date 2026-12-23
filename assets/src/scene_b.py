"""Panel (b): the processes solved by the PML_V2 kernel, on a base of 500 m land cover pixels."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bkit import *
import view
reset(); rr = random.Random(11); U = rr.uniform
rib = mat('rib', '#FFFFFF', .42, attr=True); st = mat('st', '#7FC48C', .5, .2, 30, '#97D79C', mscale=5); rg = mat('rg', '#C4EFB4', .4); gpp = mat('gpp', '#5DB963', .65, .8, 60, '#74C877', mscale=8); inkg = mat('inkg', '#1B5230', .7)
water = mat('water', '#3DB2DE', .12, trans=.3, alpha=.86, spec=.6); wtop = mat('wtop', '#63CBEA', .12, .35, 7, spec=.7); drop = mat('drop', '#6FD3EE', .12, emit=.15); bead = mat('bead', '#9BE08B', .3, emit=.1)
sd = mat('sd', '#54423A', .95, .6, 20, '#3A2C26', mscale=5); turf = mat('turf', '#4F9A3A', .8, .7, 60, '#6CB24A', mscale=7); bark = mat('bark', '#6B5444', .9, .5, 30); root = mat('root', '#E9DFC4', .6)
P = [mat('p1', '#7A6458', .9), mat('p2', '#4F3D35', .95), mat('p3', '#94806F', .85), mat('p4', '#66503F', .9)]
# ---- base: one tile per 500 m pixel --------------------------------------------------
tm = [mat(f't{i}', c, .62, .12, 14) for i, c in enumerate(('#77787F', '#7E7F87', '#70717A', '#83838C'))]; lc = [mat('l0', '#6F8F6C', .62, .12, 14), mat('l1', '#A08F63', .62, .12, 14), mat('l2', '#5F86A0', .62, .12, 14)]
X0, X1, Y0, Y1 = -7, 7.4, -3.5, 2.9; nx, ny = 18, 8; dx, dy = (X1-X0)/nx, (Y1-Y0)/ny
box(X0+.05, X1-.05, Y0+.05, Y1-.05, -1.55, -.03, mat('grout', '#4B4C54', .8), 0)
for i in range(nx):
    for j in range(ny):
        x, y = X0+i*dx, Y0+j*dy
        if x > -6.0 and x+dx < 6.2 and y > -1.2 and y+dy < 1.4: continue
        box(x+.015, x+dx-.015, y+.015, y+dy-.015, -.2, U(-.012, .02), rr.choice(lc) if rr.random() < .30 else rr.choice(tm), .035, 2)
for k in range(3):
    z = -1.55+k*.45
    for i in range(nx): box(X0+i*dx+.015, X0+(i+1)*dx-.015, Y0, Y0+.1, z+.015, z+.435, rr.choice(tm), .03, 2)
    for j in range(ny): box(X1-.1, X1, Y0+j*dy+.015, Y0+(j+1)*dy-.015, z+.015, z+.435, rr.choice(tm), .03, 2)
# ---- soil and open water ---------------------------------------------------------------
SX, SY, ST = (-3.3, 6.2), (-1.7, 1.6), 1.35
s = box(*SX, *SY, 0, ST, sd, 0); rough(s, .09, 1.7, 60, 2.)
def soil(r):
    f = r.random(); x, y, z = r.uniform(*SX), r.uniform(*SY), r.uniform(.02, ST)
    return (x, SY[0]-r.uniform(0, .05), z) if f < .5 else (SX[1]+.03, y, z) if f < .6 else (r.uniform(-3.3, 1.5), y, ST+.02)

def clear(r):
    while True:
        p = soil(r)
        if not (p[2] > ST and -1.75 < p[0] < .55 and p[1] < -.62): return p
pebbles(5200, clear, P, .02, .085); text3d(dict(en='SOIL', zh='土壤', ja='土壌')[LANG], -.62, -1.16, ST+.10, .86 if LANG == 'en' else 1.3, mat('st3', '#C9B39F', .85, .4, 30), .09 if LANG == 'en' else .05, (0, 0, 0), f'bold-{LANG}.ttf', bev=.012 if LANG == 'en' else .004)
slab(-6.3, -3.36, -1.7, 1.6, 0, 1.22, water, .12, .05, 'z'); t = box(-6.24, -3.42, -1.64, 1.54, 1.16, 1.2, wtop, .0); rough(t, .035, 1.3, 40, 5.)
# ---- turf and forest ---------------------------------------------------------------------
g = slab(1.55, 6.12, -1.62, 1.52, ST-.03, ST+.17, turf, .35, .07, 'z')
needle = [mat('n0', '#1F5A32', .7, .4, 40), mat('n1', '#2B6E38', .7, .4, 40), mat('n2', '#3C8240', .7, .4, 40)]
def conifer(x, y, z, h):
    tube([(x, y, z-.05), (x, y, z+h*.98)], .035*h, bark, taper=lambda t: 1-.85*t); n = 9; m = rr.choice(needle)
    for i in range(n):
        f = i/(n-1); r = h*.235*(1-f*.9)*U(.92, 1.08); zz = z+h*(.17+.78*f); k = 15; vs = [(x, y, zz+h*.12)]; ph = U(0, 6)
        for a in range(2*k): q = r*(1 if a % 2 == 0 else .62)*U(.88, 1.1); th = ph+a*math.pi/k; vs.append((x+q*math.cos(th), y+q*math.sin(th), zz-(.055*h if a % 2 == 0 else 0)*U(.6, 1.2)))
        meshobj('n', vs, [(0, 1+a, 1+(a+1) % (2*k)) for a in range(2*k)]+[tuple(range(2*k, 0, -1))], m)
lf = [mat('lf0', '#4E8F2E', .6, .7, 14), mat('lf1', '#62A238', .6, .7, 14), mat('lf2', '#3D7C28', .6, .7, 14)]
def broad(x, y, z, h):
    tube([(x, y, z-.05), (x+.03*h, y, z+h*.6)], .045*h, bark, taper=lambda t: 1-.5*t); m = rr.choice(lf)
    for i in range(9):
        a = U(0, 6.28); r = U(0, .24)*h; o = ball(x+r*math.cos(a), y+r*math.sin(a), z+h*U(.55, .9), h*U(.15, .23), m, 4)
        for v in o.data.vertices: v.co *= 1+.22*noise.noise(v.co*9/h+Vector((i, x, y)))+.10*noise.noise(v.co*24/h)
for x, y, h, k in [(2.0, 1.0, 1.9, 0), (2.75, .55, 2.3, 0), (3.5, 1.1, 2.5, 0), (4.3, .8, 2.1, 0), (5.1, 1.05, 2.4, 0), (5.75, .6, 1.8, 0), (2.1, -.15, 1.35, 1), (3.3, -.05, 1.9, 0), (4.05, -.1, 1.6, 1), (4.95, .05, 2.0, 0), (5.7, -.45, 1.5, 0), (2.8, -.85, 1.15, 1), (3.75, -.95, 1.3, 0), (4.7, -.95, 1.25, 1), (5.55, -1.2, 1.0, 0), (1.95, -1.05, .8, 0)]: (broad if k else conifer)(x, y, ST+.15, h)
# ---- the plant: roots, stem, leaves ----------------------------------------------------------
px, py = -2.15, -1.72
def branch(p, d, L, r, n):
    q = [Vector(p)]
    for i in range(5): d = (d+Vector((U(-.35, .35), U(-.05, .03), U(-.25, .18)))).normalized(); w = q[-1]+d*L/5; w.y = min(w.y, SY[0]-.09); w.z = max(.1, w.z); q.append(w)
    tube([tuple(v) for v in q], r, root, .1, taper=lambda t: 1-.7*t, res=6)
    if n:
        for i in (2, 3, 4): branch(q[i], (d+Vector((U(-1, 1), 0, U(-.7, .2)))).normalized(), L*.6, r*.6, n-1)
for a in (-1.35, -.8, -.3, .15, .6, 1.2): branch((px, py-.02, ST-.12), Vector((math.sin(a), -.03, -math.cos(a)*.75)).normalized(), .85, .042, 2)
stem = mat('stem', '#3BA7B5', .3, coat=.3); tube([(px, py, ST-.2), (px, py, 3.2), (px+.03, py, 4.45)], .085, stem, taper=lambda t: 1.15-.35*t)
def leaf(p, yaw, pitch, L, W, roll=0., cols=('#3F9A35', '#86CF5A')):
    n, k = 26, 12; vs, col, fs = [], [], []; ca = [hexc(c) for c in cols]
    for i in range(n+1):
        t = i/n; w = W*(math.sin(math.pi*t**.82)**.85)*(1-.12*t)
        for j in range(-k, k+1):
            u = j/k; y = u*w/2; z = .30*abs(y)+.16*L*math.sin(math.pi*t*.9)-.10*L*t*t+.012*math.sin((t*13-abs(u)*3.2)*math.tau/1.5)*L; vs.append((t*L, y, z))
            v = max(math.exp(-(u/.05)**2), .55*math.exp(-(((t*11-abs(u)*3.0) % 1-.5)/.12)**2)); col.append([ca[0][c]*(1-v)+ca[1][c]*v for c in range(3)]+[1])
    m = 2*k+1
    for i in range(n):
        for j in range(m-1): a = i*m+j; fs.append((a, a+1, a+m+1, a+m))
    o = meshobj('leaf', vs, fs, mat('leafm', '#FFFFFF', .38, attr=True, coat=.25), True); la = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, c in enumerate(col): la.data[i].color = c
    o.modifiers.new('s', 'SOLIDIFY').thickness = .025; o.location = p; o.rotation_euler = (math.radians(roll), math.radians(-pitch), math.radians(yaw)); return o
top = (px+.03, py, 4.4)
leaf(top, -12, 26, 1.95, 1.1, 42); leaf((px, py, 3.5), 158, 24, 1.35, .8, -40); leaf((px, py, 2.75), 6, 16, 1.4, .8, 42); leaf(top, 118, 50, 1.3, .8, -24)
# ---- stomata, carbon in, water out ---------------------------------------------------------------
sx = -4.35
for k in (0, 1): stoma(sx, py, 3.8+k*1.62, 1.5, 1.56, st, rg, .27, .22)
def R3(pts, w, a, b, y, **k): return ribbon(pts, w, rib, (py+y-.08, py+y+.08), a, b, **k)
R3([(-6.75, 6.55), (-6.75, 5.42), (-2.55, 5.42), (-2.05, 4.9)], .24, '#EFFBE0', '#6CCB6E', 0, rad=.7)
R3([(-2.2, 4.35), (-2.75, 3.8), (-6.2, 3.8)], .24, '#3BA7B5', '#8BE8F6', 0, rad=.5)
for i in range(16): ball(-5.0-U(0, 1.6), py+U(-.3, .1), 3.8+U(-.34, .34), U(.04, .075), drop, 2)
for i in range(12): ball(U(-6.5, -2.9), py+U(-.35, .1), 5.42+U(-.32, .32), U(.045, .08), bead, 2)
# ---- GPP -----------------------------------------------------------------------------------------------
gy = (-2.05, -1.05); b = slab(-.15, 1.75, *gy, 4.45, 5.7, gpp, .08, .06); engrave(b, 'GPP', .85, gy[0], 5.06, .78, inkg, .1)
def hexa(x, z, r, y): prism([(x+r*math.cos(i*math.pi/3), z+r*math.sin(i*math.pi/3)) for i in range(6)], y, gpp, .025)
r = .165
for c in range(9):
    for q in range(8):
        x, z = -.28-c*r*1.52, 4.54+q*r*1.75+(c % 2)*r*.875
        if rr.random() < 1.05-c*.19 and z < 5.7: y = U(-.25, .2); hexa(x-U(0, .05)*c, z+U(-.05, .05)*c*.5, r*.95, (gy[0]+y+.05, gy[0]+y+.75-c*.05))
# ---- evaporation ------------------------------------------------------------------------------------------
def up(x, y, z0, z1, a='#2E9FB8', b='#8BE8F6', w=.34): ribbon([(x, z0), (x, z1)], w, rib, (y-.08, y+.08), a, b, head=2.0); [ball(x+U(-.3, .3), y+U(-.25, .05), U(z0+.2, z1), U(.04, .07), drop, 2) for _ in range(9)]
up(-5.3, -1.2, 1.2, 2.95); up(1.0, -1.35, ST, 3.55, '#8A6A55'); up(2.75, -1.35, 2.6, 5.2)
# ---- cloud, rain ----------------------------------------------------------------------------------------------
cl = mat('cl', '#EEF3F6', .9, .3, 5)
for x, z, q in [(3.1, 6.95, .55), (3.75, 7.2, .75), (4.55, 7.1, .68), (5.2, 6.87, .48), (4.1, 6.8, .6), (2.65, 6.8, .34), (5.55, 6.75, .3)]:
    o = ball(x, .3+U(-.2, .2), z, q, cl, 4); o.scale = (1, .8, .85)
    for v in o.data.vertices: v.co *= 1+.13*noise.noise(v.co*3+Vector((x, 0, 0)))+.05*noise.noise(v.co*9)
for i in range(46):
    o = ball(U(2.8, 5.3), U(-.9, .8), U(3.9, 6.3), U(.035, .055), drop, 2); o.scale = (.75, .75, 1.7)
for i in range(26): ball(U(1.9, 5.9), U(-1.6, -.9), U(1.75, 2.7), U(.03, .05), drop, 2)
# ---- radiation: down as Rs and Rln, back up as reflection and emission ----------------------------------------------
ribbon([(7.05, 8.1), (7.05, 2.35), (5.95, 2.35)], .42, rib, (-1.45, -1.2), '#F06A58', '#961311', rad=.8, head=1.9)
ribbon([(3.35, 1.95), (3.35, .55)], .24, rib, (-2.0, -1.86), '#A11917', '#D8483C', head=2.1)
def catch(): return meshobj('floor', [(-60, -60, -1.56), (60, -60, -1.56), (60, 60, -1.56), (-60, 60, -1.56)], [(0, 1, 2, 3)], mat('cat', '#B5B5B5', 1))
studio(view.B, OUT, SAMPLES, SCALE, catch=catch)
