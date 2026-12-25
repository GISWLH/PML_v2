// Writes tests/data/reference_v015.csv: output of the published GEE kernel v0.1.5.
//
// The PML() source is run unmodified, one pixel at a time, on a small stand-in for the
// `ee` API. The stand-in keeps full precision, where GEE rounds the bands to 0.01.
//
//   curl -O https://raw.githubusercontent.com/gee-hydro/gee_PML/stable/src/pkg_PMLV2_v0.1.5.js
//   node tests/make_reference.js pkg_PMLV2_v0.1.5.js
const fs = require('fs');
const path = require('path');
const data = path.join(__dirname, 'data');

const valueOf = x => x instanceof Image ? x.value : x instanceof Num ? x.n : +x;

class Num {
    constructor(n) { this.n = n; }
    multiply(x) { return new Num(this.n * x); }
}

// One pixel with named bands. A masked band is NaN.
class Image {
    constructor(bands) { this.bands = bands; }
    get value() { return Object.values(this.bands)[0]; }
    map(f) { return new Image(Object.fromEntries(Object.entries(this.bands).map(([k, v]) => [k, f(v)]))); }
    multiply(x) { return this.map(a => a * valueOf(x)); }
    divide(x) { return this.map(a => a / valueOf(x)); }
    add(x) { return this.map(a => a + valueOf(x)); }
    subtract(x) { return this.map(a => a - valueOf(x)); }
    max(x) { return this.map(a => Math.max(a, valueOf(x))); }
    min(x) { return this.map(a => Math.min(a, valueOf(x))); }
    eq(x) { return this.map(a => +(a === valueOf(x))); }
    lte(x) { return this.map(a => +(a <= valueOf(x))); }
    not() { return this.map(a => +!a); }
    where(test, x) { return this.map(a => test.value ? x : a); }
    updateMask(mask) { return this.map(a => mask.value ? a : NaN); }
    float() { return this; }
    toUint16() { return this; }
    copyProperties() { return this; }
    get() { return 0; }
    rename(names) {
        names = [].concat(names);
        return new Image(Object.fromEntries(Object.values(this.bands).map((v, i) => [names[i], v])));
    }
    select(bands, names) {
        const all = Object.keys(this.bands);
        return new Image(Object.fromEntries([].concat(bands).map((b, i) => {
            const key = typeof b === 'number' ? all[b] : b;
            return [names ? names[i] : key, this.bands[key]];
        })));
    }
    addBands(images) { return new Image(Object.assign({}, this.bands, ...[].concat(images).map(i => i.bands))); }
    expression(text, vars = {}) {
        const { exp, log, pow } = Math;
        const scope = { exp, log, pow, b: name => name === undefined ? this.value : this.bands[name] };
        for (const k in vars) scope[k] = valueOf(vars[k]);
        return new Image({ constant: +Function(...Object.keys(scope), `return (${text})`)(...Object.values(scope)) });
    }
}

class Collection {
    constructor(images) { this.images = images; }
    map(f) { return new Collection(this.images.map(f)); }
    select(bands, names) { return this.map(i => i.select(bands, names)); }
    sum() { return new Image({ sum: this.images.reduce((total, i) => total + i.value, 0) }); }
    first() { return this.images[0]; }
    size() { return this.images.length; }
    filter() { return this; }
    sort() { return this; }
}

class List {
    constructor(items) { this.items = items; }
    map(f) { return new List(this.items.map(f)); }
    get(i) { return this.items[valueOf(i)]; }
}

const ee = {
    Image: x => x instanceof Image ? x
        : Array.isArray(x) ? new Image(Object.fromEntries(x.map((i, k) => ['b' + k, i.value])))
        : new Image({ constant: x }),
    List: Object.assign(items => new List(items), {
        sequence: (from, to) => new List(Array.from({ length: to - from + 1 }, (_, i) => from + i)),
    }),
    Number: x => x instanceof Num ? x : new Num(+x),
    ImageCollection: x => x instanceof List ? new Collection(x.items) : x,
    Date: x => x,
    Filter: { calendarRange: () => null },
};

const mean = v => v.reduce((a, b) => a + b, 0) / v.length;
const modules = {
    pkg_main: { setImgProperties: img => img, global_prop: [] },
    pkg_join: { SaveBest: (a, b) => new Collection(a.images.map((img, i) => img.addBands(b.images[i]))) },
    // Same index rule as function/pkg_movmean.js: steps i - back to i, masked values skipped
    pkg_mov: {
        movmean_lst: (col, n, back) => new Collection(col.images.map((img, i) => {
            const win = col.images.slice(Math.max(0, i - back), i + 1);
            return new Image(Object.fromEntries(Object.keys(img.bands).map(
                k => [k, mean(win.map(w => w.bands[k]).filter(v => !isNaN(v)))])));
        })),
    },
};

const source = fs.readFileSync(process.argv[2], 'utf8');
const kernel = source.slice(source.indexOf('/** PML GLOBAL PARAMETERS */'), source.indexOf('var vis_et'));
const makePML = Function('ee', 'pkg_main', 'pkg_mov', 'pkg_join', 'I_interp', 'options', 'dataset',
    'PML_INPUTS_d8', kernel + '\nreturn PML;');

const es = t => 0.6108 * Math.exp(17.27 * t / (t + 237.3));
const [head, ...lines] = fs.readFileSync(path.join(data, 'forcing.csv'), 'utf8').trim().split(/\r?\n/).map(l => l.split(','));
const rows = lines.map(l => Object.fromEntries(head.map((k, i) => [k, k === 'site' || k === 'Date' ? l[i] : +l[i]])));
for (const r of rows) r.q = 0.622 * r.ea / (r.Pa - 0.378 * r.ea);

const columns = ['GPP', 'Ec', 'Ei', 'Es', 'ET_water'];
const out = [['version', 'site', 'Date', ...columns].join(',')];
for (const version of ['v2', 'v1']) {
    for (const site of new Set(rows.map(r => r.site))) {
        const series = rows.filter(r => r.site === site);
        const bands = version === 'v2' ? columns : columns.slice(1);
        const PML = makePML(ee, modules.pkg_main, modules.pkg_mov, modules.pkg_join, false,
            { is_dynamic_lc: true, bands },
            { ImgCol_land: new Collection([new Image({ land: series[0].Landcover })]) },
            () => new Collection(series.map(r => new Image(r))));
        PML(2019, version === 'v2').images.forEach((img, i) => out.push([version, site, series[i].Date,
            ...columns.map(c => Number.isFinite(img.bands[c]) ? (img.bands[c] / 100).toPrecision(12) : '')].join(',')));
    }
}
fs.writeFileSync(path.join(data, 'reference_v015.csv'), out.join('\n') + '\n');
console.log(out.length - 1, 'rows');
