"""xuat3d: model.json (hoặc .html có window.MODEL=) -> DXF R2000 -> DWG, rồi đọc ngược để kiểm.
Dùng: python3 -I xuat3d.py <vào> <ra_không_đuôi> [--tools thư_mục_có_dxf2dwg] [--yup] [--scale 1.0] [--note "dòng ghi chú"]"""
import sys, json, re, math, argparse, subprocess, unicodedata
from pathlib import Path
from collections import defaultdict
import numpy as np, ezdxf
from ezdxf.math import Vec3

def load(p):
    s = Path(p).read_text(encoding='utf-8')
    if s.lstrip()[:1] == '<':
        i = s.index('window.MODEL='); return json.JSONDecoder().raw_decode(s[i+13:].lstrip())[0]
    return json.loads(s)

def ascii_name(s):
    s = unicodedata.normalize('NFKD', str(s).replace('đ', 'd').replace('Đ', 'D')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9_-]+', '_', s).strip('_') or 'X'

def prep(vf, yup, sc):
    v = np.array(vf[0], float).reshape(-1, 3)*sc; f = np.array(vf[1], int).reshape(-1, 3)
    if yup: v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]
    u, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True); f = inv.reshape(-1)[f]   # hàn đỉnh trùng
    n = np.cross(u[f[:, 1]]-u[f[:, 0]], u[f[:, 2]]-u[f[:, 0]]); a = np.linalg.norm(n, axis=1)
    ok = a > 1e-9; f, n, a = f[ok], n[ok]/a[ok, None], a[ok]
    ed = defaultdict(list)
    for i, t in enumerate(f):
        for k in range(3): ed[tuple(sorted((int(t[k]), int(t[(k+1) % 3]))))].append(i)
    vis = set()                       # cạnh thật: nơi 2 mặt gãy góc (>15 độ); mặt phẳng và mặt trụ thì ẩn
    for e, l in ed.items():
        if len(l) != 2: vis.add(e); continue
        i, j = sorted(l, key=lambda q: -a[q])
        d = np.abs((u[f[j]]-u[f[i][0]])@n[i]).max()   # tam giác quá hẹp có pháp tuyến không tin được
        if d > .02 and n[i]@n[j] < math.cos(math.radians(15)): vis.add(e)
    return u, f, vis

def circles(u, vis):                  # vòng kín cách đều tâm = mép lỗ, để bắt tâm và đo đường kính
    nb = defaultdict(set)
    for a, b in vis: nb[a].add(b); nb[b].add(a)
    seen = set(); out = []
    for s in list(nb):
        if s in seen: continue
        st = [s]; comp = {s}
        while st:
            for q in nb[st.pop()]:
                if q not in comp: comp.add(q); st.append(q)
        seen |= comp
        if len(comp) < 16 or any(len(nb[q]) != 2 for q in comp): continue
        p = u[list(comp)]; c = p.mean(0); r = np.linalg.norm(p-c, axis=1)
        w, vec = np.linalg.eigh((p-c).T@(p-c))
        if np.ptp(r) < .05 and w[0] < 1e-2*len(p): out.append((c, r.mean(), vec[:, 0]))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--tools')
    ap.add_argument('--yup', action='store_true'); ap.add_argument('--scale', type=float, default=1.); ap.add_argument('--note', action='append', default=[])
    A = ap.parse_args(); M = load(A.src); out = Path(A.out); dxf = f'{out}.dxf'
    d = ezdxf.new('R2000', units=4); d.header['$MEASUREMENT'] = 1; m = d.modelspace()
    d.layers.add('LO-TRON', color=1); d.layers.add('CHUTHICH', color=1)
    pal = [150, 190, 130, 40, 50, 20, 8, 200, 90, 30]; gcol = {}; done = {}; lo = np.full(3, 1e9); hi = -lo; nh = 0
    for p in M['parts']:
        g = str(p.get('g', '')); wn = p.get('kind') == 'wn'; ly = ascii_name(p['id'])
        if ly not in d.layers: d.layers.add(ly, color=250 if wn else gcol.setdefault(g, pal[len(gcol) % len(pal)]))
        k = p['mesh']
        if k not in done:
            u, f, vis = prep(M['meshes'][k], A.yup, A.scale); nm = f'P{k+1:03d}_{ly}'; b = d.blocks.new(nm)
            for t in f:
                inv = 4                     # tam giác: cạnh 3 suy biến; bit 1, 2, 8 = ba cạnh thật
                for q in range(3):
                    if tuple(sorted((int(t[q]), int(t[(q+1) % 3])))) not in vis: inv |= (1, 2, 8)[q]
                b.add_3dface([tuple(u[i]) for i in t], dxfattribs={'layer': '0', 'invisible_edges': inv})
            done[k] = (nm, circles(u, vis), u.min(0), u.max(0))
        nm, cs, a, z = done[k]; o = np.array(p.get('off', (0, 0, 0)), float)*A.scale
        if A.yup: o = np.array([o[0], -o[2], o[1]])
        m.add_blockref(nm, tuple(o), dxfattribs={'layer': ly}); lo = np.minimum(lo, a+o); hi = np.maximum(hi, z+o)
        if not wn:
            for c, r, n in cs:
                e = m.add_circle((0, 0), r, dxfattribs={'layer': 'LO-TRON', 'extrusion': tuple(n)}); e.dxf.center = e.ocs().from_wcs(Vec3(c+o)); nh += 1
    h = max(hi-lo)/60
    for i, s in enumerate([out.name, 'AI TAO - CHUA KY SU DUYET - KHONG DUNG DE CAT']+A.note):
        s = unicodedata.normalize('NFKD', s.replace('đ', 'd').replace('Đ', 'D')).encode('ascii', 'ignore').decode()
        m.add_text(s, height=h, dxfattribs={'layer': 'CHUTHICH', 'insert': (lo[0], lo[1]-h*(6+1.8*i), lo[2])})
    vp = d.set_modelspace_vport(height=float(np.linalg.norm(hi-lo))*1.15, center=(0, 0)); vp.dxf.target = tuple((lo+hi)/2); vp.dxf.direction = (-1500, -2500, 1300)
    d.saveas(dxf)
    print('chi tiết', len(M['parts']), '| khung bao', np.round(lo, 2), np.round(hi, 2), '| cỡ', np.round(hi-lo, 2), '| mép lỗ', nh)
    if A.tools:
        T = Path(A.tools).resolve(); dwg = f'{out}.dwg'; bk = f'{out}_back.dxf'
        for c in ([T/'dxf2dwg', '--as', 'r2000', '-y', '-o', dwg, dxf], [T/'dwg2dxf', '-y', '-o', bk, dwg]):
            subprocess.run([str(x) for x in c], check=True, capture_output=True)
        a, b = ezdxf.readfile(dxf), ezdxf.readfile(bk); bad = n = 0
        for x in a.blocks:
            if not x.name.startswith('P'): continue
            X, Y = list(x), list(b.blocks[x.name]); bad += len(X) != len(Y)
            for e, g in zip(X, Y):
                n += 1; bad += e.dxf.invisible_edges != g.dxf.invisible_edges or any(e.dxf.get(q).distance(g.dxf.get(q)) > 1e-6 for q in ('vtx0', 'vtx1', 'vtx2', 'vtx3'))
        I = lambda q: [(e.dxf.name, e.dxf.layer, e.dxf.insert.round(4)) for e in q.modelspace().query('INSERT')]
        C = lambda q: [(e.dxf.center.round(4), round(e.dxf.radius, 4)) for e in q.modelspace().query('CIRCLE')]
        good = not bad and I(a) == I(b) and C(a) == C(b); Path(bk).unlink()
        print('đọc ngược DWG:', n, 'mặt, sai', bad, '|', 'KHỚP' if good else 'KHÔNG KHỚP, KHÔNG GIAO DWG NÀY')
        sys.exit(not good)
main()
