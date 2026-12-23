"""Clay-model kit for Blender: rounded blocks, ribbon arrows, soil, stomata, trees."""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = random.Random(4)
hexc = lambda h: tuple((lambda c: c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2], 16)/255) for i in (1, 3, 5))+(1.,)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, col, rough=.55, bump=0., scale=40., col2=None, trans=0., alpha=1., emit=0., spec=.4, attr=False, coat=0., mott=.0, mscale=6., kind='noise'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(col); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['Alpha'].default_value = alpha; b.inputs['Coat Weight'].default_value = coat; b.inputs['IOR'].default_value = 1.35 if trans else 1.45
    if emit: b.inputs['Emission Color'].default_value = hexc(col); b.inputs['Emission Strength'].default_value = emit
    tc = N.new('ShaderNodeTexCoord')
    if attr:
        a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; L.new(a.outputs['Color'], b.inputs['Base Color'])
    elif col2:
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = mscale; t.inputs['Detail'].default_value = 8; r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[1].position = .66
        r.color_ramp.elements[0].color = hexc(col); r.color_ramp.elements[1].color = hexc(col2); L.new(tc.outputs['Object'], t.inputs['Vector']); L.new(t.outputs['Fac'], r.inputs['Fac']); L.new(r.outputs['Color'], b.inputs['Base Color'])
    if bump:
        t = N.new('ShaderNodeTexNoise' if kind == 'noise' else 'ShaderNodeTexVoronoi'); t.inputs['Scale'].default_value = scale
        if kind == 'noise': t.inputs['Detail'].default_value = 5
        p = N.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .06; L.new(tc.outputs['Object'], t.inputs['Vector']); L.new(t.outputs[0], p.inputs['Height']); L.new(p.outputs['Normal'], b.inputs['Normal'])
    return m


def link(o, m=None, smooth=True):
    bpy.context.scene.collection.objects.link(o)
    if m: o.data.materials.append(m)
    if smooth and o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
    return o


def meshobj(name, vs, fs, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); return link(bpy.data.objects.new(name, me), m, smooth)


def bevel(o, w, seg=5, ang=40):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(ang); b.harden_normals = False
    for p in o.data.polygons: p.use_smooth = True
    return o


def box(x0, x1, y0, y1, z0, z1, m, r=.1, seg=6):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    o = meshobj('box', v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m)
    if r: bevel(o, r, seg)
    return o


def slab(x0, x1, y0, y1, z0, z1, m, rc=.25, r=.05, axis='y'):
    """Block whose silhouette corners are rounded by rc and whose edges are softened by r."""
    pts = []
    a0, a1, b0, b1 = (x0, x1, z0, z1) if axis == 'y' else (x0, x1, y0, y1)
    for cx, cy, s in ((a1-rc, b1-rc, 0), (a0+rc, b1-rc, 90), (a0+rc, b0+rc, 180), (a1-rc, b0+rc, 270)):
        for i in range(9): t = math.radians(s+i*90/8); pts.append((cx+rc*math.cos(t), cy+rc*math.sin(t)))
    return prism(pts, (y0, y1) if axis == 'y' else (z0, z1), m, r, axis)


def prism(pts, ext, m, r=.04, axis='y', cols=None):
    n = len(pts); P = (lambda p, e: (p[0], e, p[1])) if axis == 'y' else (lambda p, e: (p[0], p[1], e))
    v = [P(p, ext[0]) for p in pts]+[P(p, ext[1]) for p in pts]
    f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]
    o = meshobj('prism', v, f, m); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if r: bevel(o, r, 4, 50)
    return o


def smoothpath(pts, rad=.45, step=.05):
    """Polyline with filleted corners, resampled evenly. Points may be 3D."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P)-1):
        a, b, c = P[i-1], P[i], P[i+1]; r = min(rad, (a-b).length*.49, (c-b).length*.49); p0, p1 = b+(a-b).normalized()*r, b+(c-b).normalized()*r
        for j in range(13): t = j/12; out.append(p0*(1-t)**2+b*2*t*(1-t)+p1*t*t)
    out.append(P[-1]); q = [out[0]]; acc = 0
    for a, b in zip(out, out[1:]):
        L = (b-a).length
        while acc+L >= step and L > 1e-9: a = a+(b-a)*((step-acc)/L); L = (b-a).length; q.append(a); acc = 0
        acc += L
    if (q[-1]-out[-1]).length > step*.3: q.append(out[-1])
    else: q[-1] = out[-1]
    return q


def ribbon(pts, w, m, y=(-.1, .1), c0=None, c1=None, head=1.9, hl=1.5, rad=.45, r=.035, tail=1., cut=(0., 1.)):
    """Flat, bevelled arrow in the XZ plane. Colour runs from c0 to c1 along its length."""
    q = smoothpath([(p[0], 0, p[1]) for p in pts], rad); n = len(q); HL = w*hl*head/1.9 if head else 0; L = [0]
    for a, b in zip(q, q[1:]): L.append(L[-1]+(b-a).length)
    T = L[-1]; body = [i for i in range(n) if L[i] <= T-HL] if head else list(range(n)); lf, rt = [], []
    for i in body:
        t = (q[min(i+1, n-1)]-q[max(i-1, 0)]).normalized(); nn = Vector((-t.z, 0, t.x)); s = w/2*(tail+(1-tail)*min(1, L[i]/T*1.6)); lf.append(q[i]+nn*s); rt.append(q[i]-nn*s)
    vs = [(p.x, e, p.z) for e in y for k in zip(lf, rt) for p in k]; k = len(body)*2; fs = []; par = [L[i]/T for i in body for _ in (0, 1)]*2
    for i in range(len(body)-1):
        a = 2*i; fs += [(a, a+1, a+3, a+2), (k+a, k+a+2, k+a+3, k+a+1), (a, a+2, k+a+2, k+a), (a+1, k+a+1, k+a+3, a+3)]
    fs.append((0, k, k+1, 1)); e = k-2
    if head:
        t = (q[-1]-q[body[-1]]).normalized(); nn = Vector((-t.z, 0, t.x)); b0 = q[body[-1]]; hw = w*head/2; A = [b0+nn*hw, q[-1], b0-nn*hw]; s = len(vs)
        vs += [(p.x, e_, p.z) for e_ in y for p in A]; par += [.97, 1, .97]*2
        fs += [(e, e+1, s+2, s+1, s), (k+e+1, k+e, s+3, s+4, s+5), (s, s+1, s+4, s+3), (s+1, s+2, s+5, s+4), (e, s, s+3, k+e), (e+1, k+e+1, s+5, s+2)]
    else: fs.append((e, e+1, k+e+1, k+e))
    o = meshobj('ribbon', vs, fs, m); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if c0: paint(o, par, c0, c1 or c0, cut)
    return bevel(o, r, 3, 35)


def paint(o, par, c0, c1, cut=(0., 1.)):
    a, b = hexc(c0), hexc(c1); la = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    for i, t in enumerate(par): t = min(1, max(0, (t-cut[0])/(cut[1]-cut[0]))); t = t*t*(3-2*t); la.data[i].color = [a[j]*(1-t)+b[j]*t for j in range(3)]+[1]


def tube(pts, r, m, rad=.4, c0=None, c1=None, taper=None, res=12):
    q = smoothpath(pts, rad, .06); cu = bpy.data.curves.new('tube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res//2; cu.use_fill_caps = True; s = cu.splines.new('POLY'); s.points.add(len(q)-1)
    for i, p in enumerate(q): s.points[i].co = (*p, 1); s.points[i].radius = 1 if not taper else taper(i/(len(q)-1))
    s.use_smooth = True; return link(bpy.data.objects.new('tube', cu), m)


def disc(x, z, r, y0, y1, m, b=.06):
    return prism([(x+r*math.cos(i*math.tau/64), z+r*math.sin(i*math.tau/64)) for i in range(64)], (y0, y1), m, b)


def ball(x, y, z, r, m, sub=3):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); me = bpy.data.meshes.new('ball'); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new('ball', me), m); o.location = (x, y, z); return o


# usage: scene.py OUT.png SAMPLES SCALE [LANG]; bold-<lang>.ttf sits beside OUT.png (process.py fonts)
_a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OUT, SAMPLES, SCALE, LANG = os.path.abspath(_a[0]), int(_a[1]), float(_a[2]), (_a+['en'])[3]


def text3d(s, x, y, z, size, m, depth=.1, rot=(90, 0, 0), font='bold-en.ttf', align='CENTER', bev=0.):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth; cu.align_x = align; cu.align_y = 'CENTER'; cu.bevel_depth = bev
    cu.font = bpy.data.fonts.load(os.path.join(os.path.dirname(OUT), font), check_existing=True)
    o = link(bpy.data.objects.new('txt', cu), m); bpy.context.view_layer.update(); cu.size *= size*.74/o.dimensions.y      # by measured height: Blender's own scale varies with the font
    o.location = (x, y, z); o.rotation_euler = [math.radians(a) for a in rot]; return o


def engrave(o, s, x, y, z, size, m, depth=.09, rot=(90, 0, 0)):
    """Cut lettering into a block; the cut keeps its own darker material."""
    t = text3d(s, x, y, z, size, m, depth, rot); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(t.evaluated_get(dg)); c = link(bpy.data.objects.new('cut', me)); c.matrix_world = t.matrix_world.copy(); bpy.context.view_layer.update()
    c.location = t.location; c.rotation_euler = t.rotation_euler; bpy.data.objects.remove(t); c.hide_render = True; c.display_type = 'WIRE'
    b = o.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'; return o


def rough(o, amp, scale, cuts=40, seed=0., fine=.35):
    """Subdivide and push the surface around with noise, for soil and bark."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True); bm.normal_update()
    for v in bm.verts:
        p = v.co*scale+Vector((seed, seed, seed)); d = noise.fractal(p, 1., 2., 4)+fine*(.5-noise.voronoi(p*1.7)[0][0]); v.co += v.normal*amp*d
    bm.to_mesh(o.data); bm.free(); o.data.update()
    for p in o.data.polygons: p.use_smooth = True
    return o


def pebbles(n, place, mats, r0=.03, r1=.08, seed=1):
    """Scatter small rounded stones; place() returns a position."""
    rr = random.Random(seed); protos = []
    for i in range(8*len(mats)):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); s = Vector((rr.uniform(.7, 1.2), rr.uniform(.7, 1.2), rr.uniform(.55, .95)))
        for v in bm.verts: v.co = Vector((v.co.x*s.x, v.co.y*s.y, v.co.z*s.z))*(1+.28*noise.noise(v.co*1.4+Vector((i*7., 0, 0))))
        me = bpy.data.meshes.new('peb'); bm.to_mesh(me); bm.free(); me.materials.append(mats[i % len(mats)]); [setattr(p, 'use_smooth', True) for p in me.polygons]; protos.append(me)
    for i in range(n):
        p = place(rr); o = bpy.data.objects.new('p', rr.choice(protos)); bpy.context.scene.collection.objects.link(o); k = r0+(r1-r0)*rr.random()**2.2; o.scale = (k, k, k); o.location = p; o.rotation_euler = [rr.uniform(0, 6.3) for _ in range(3)]


def stoma(X, Y, Z, w, h, mt, mg, hole=.27, t=.2, turn=-32):
    """Epidermis tile facing +X: pavement cells with raised seams around one open stoma."""
    x = y = z = 0.
    rr = random.Random(5); pts = [Vector((rr.uniform(-w/2, w/2), rr.uniform(-h/2, h/2))) for _ in range(9)]; pts = [p for p in pts if p.length > hole*1.9]
    n = 110; vs, fs = [], []
    for j in range(n+1):
        for i in range(n+1):
            u, v = -w/2+w*i/n, -h/2+h*j/n; r = math.hypot(u/.82, v); d = sorted((Vector((u, v))-p).length for p in pts); seam = d[1]-d[0]
            e = min(w/2-abs(u), h/2-abs(v)); q = t/2*min(1, (max(e, 0)/.1)**.5)*(1-.55*math.exp(-(seam/.035)**2)) if r > hole*1.55 else t/2*(1.0+.55*math.sin(math.pi*min(1, max(0, (r-hole)/(hole*.6)))))
            if r < hole: q = -t/2
            vs.append((x+q, y+u, z+v))
    for j in range(n):
        for i in range(n):
            a = j*(n+1)+i; c = [a, a+1, a+n+2, a+n+1]
            if all(math.hypot((-w/2+w*(k % (n+1))/n)/.82, -h/2+h*(k//(n+1))/n) < hole*.98 for k in c): continue
            fs.append(c)
    o = meshobj('stoma', vs, fs, mt, True); 
    ring = [(x+t*.02, y+.82*hole*1.02*math.cos(a), z+hole*1.02*math.sin(a)) for a in [i*math.tau/40 for i in range(41)]]
    c = tube(ring, .055, mg, rad=.02)
    back = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]; v = [(x-t/2, y+a, z+b) for a, b in back]+[(x-.01, y+a, z+b) for a, b in back]; e = meshobj('rim', v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mt)
    for q in (o, c, e): q.location = (X, Y, Z); q.rotation_euler = (0, 0, math.radians(turn))
    return o


def studio(view, png, samples=64, scale=2., world=.55, key=4.2, catch=None):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'NONE' if os.environ.get('PML_CPU') else 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type != 'CPU'
    c.device = 'CPU' if os.environ.get('PML_CPU') else 'GPU'; c.samples = samples; c.use_denoising = True; c.max_bounces = 8; c.transparent_max_bounces = 16; c.caustics_refractive = False; c.caustics_reflective = False
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = view.scale; cam.data.clip_end = 200
    t = Vector(view.r)*view.c[0]+Vector(view.u)*view.c[1]; cam.location = t+Vector(view.d)*40; cam.rotation_euler = (math.pi/2-view.el, 0, view.az)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.93, .97, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = world
    def area(loc, to, size, e, col=(1, 1, 1)):
        l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(to)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area((-7, -11, 12), (0, 0, 0), 5, 260*key, (1, .97, .92)); area((11, -9, 5), (0, 0, 0), 7, 70*key, (.86, .93, 1)); area((2, 9, 11), (0, 0, 0), 6, 110*key)
    if catch: o = catch(); o.is_shadow_catcher = True
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = .16; sc.render.resolution_x = int(view.w*scale); sc.render.resolution_y = int(view.h*scale); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = png
    bpy.ops.render.render(write_still=True)
