"""dong_web.py <việc>: trang.json + web/data/model.json + bản khách -> web/ (index.html + data/, để đăng link) và <mã>_lap_thu_3D.html (một file, mở không cần mạng).
In kết quả so nét khách với mô hình cho từng hướng nhìn khai trong trang.json "nhin"."""
import sys,json,math,html,collections as C,numpy as np
from pathlib import Path
from ezdxf import colors
import doc
CC=Path(__file__).resolve().parent;V=doc.dat(sys.argv[1]);W=V/'web';T=json.loads((V/'trang.json').read_text());M=json.loads((W/'data/model.json').read_text())
r1=lambda v:(lambda q:int(q) if q==int(q) else q)(round(v,1))
def ban_ve():
    D={}
    for k in json.loads((V/'to_ban_ve.json').read_text()):
        d,es=doc.load(k);lts=d.header.get('$LTSCALE',1);G=C.OrderedDict();X=[];hx=lambda c:'#%02x%02x%02x'%tuple(colors.aci2rgb(c or 7))
        for e in es:
            c=doc.mau(d,e)
            if e.dxftype()=='TEXT':
                p=e.dxf.insert;X.append([doc.chu(e).rstrip('\u3000 '),r1(p.x),r1(p.y),r1(e.dxf.height),round(e.dxf.get('width',1),3),r1(e.dxf.rotation),hx(c)]);continue
            pat=tuple(r1(x*lts*e.dxf.get('ltscale',1)) for x in doc.net(d,doc.kieu(d,e)))
            g=G.setdefault((c,pat,2 if c in(1,2,3,7) and not pat else 1),{'l':[],'a':[]})
            if e.dxftype()=='LINE': g['l']+=[r1(v) for p in doc.diem(e) for v in p]
            else:
                a=(e.dxf.start_angle,e.dxf.end_angle) if e.dxftype()=='ARC' else(0,360);g['a']+=[r1(e.dxf.center.x),r1(e.dxf.center.y),round(e.dxf.radius,2),r1(a[0]),r1(a[1])]
        a,b,n=k.partition(' ')
        if n.startswith('A '): a,n=a+' A',n[2:]
        D[a if a not in D else k]={'n':n,'b':[r1(v) for v in doc.khung(es)],'g':[{'c':hx(c),'d':list(p),'w':w,**{x:y for x,y in g.items() if y}} for (c,p,w),g in G.items()],'t':X}
    return D
def so_net():
    """nét khách của mỗi hướng nhìn trên bản lắp -> mm mô hình; so với cạnh mô hình. nhin: {"front":{"khung":[x0,y0,x1,y1],"goc":[X,Y],"tile":[sx,sy]}}: u=(X-gocX)/sx, v=(Y-gocY)/sy"""
    if not T.get('nhin'): print('KHÔNG so được nét khách: trang.json chưa có "nhin"');return {}
    import trimesh;from shapely.geometry import LineString;from shapely.strtree import STRtree
    pr=dict(front=(0,2),back=(0,2),plan=(0,1),bottom=(0,1),left=(1,2),right=(1,2));E=[];cache={}
    for p in M['parts']:
        if p['kind']=='wn':continue
        k=p['mesh']
        if k not in cache:
            v,f=M['meshes'][k];m=trimesh.Trimesh(np.array(v).reshape(-1,3),np.array(f).reshape(-1,3),process=True);cache[k]=m.vertices[m.face_adjacency_edges[m.face_adjacency_angles>math.radians(3)]]
        E.append(cache[k]+np.array(p['off'],float))
    E=np.concatenate(E);out={}
    for n,q in T['nhin'].items():
        d,es=doc.load(q.get('to',T['lap']));b=q['khung'];g=q['goc'];s=q['tile'];i,j=pr[n];A,B=E[:,0][:,(i,j)],E[:,1][:,(i,j)]
        L=[LineString([p,w]) for p,w in zip(A,B) if np.hypot(*(p-w))>.05];S=STRtree(L);seg=[];bad=[];tot=0
        for e in es:
            if e.dxftype()=='TEXT' or doc.mau(d,e) in T.get('mau_kichthuoc',[4]):continue
            p=doc.diem(e,12)
            if not all(b[0]<=x<=b[2] and b[1]<=y<=b[3] for x,y in p):continue
            z=[((x-g[0])/s[0],(y-g[1])/s[1]) for x,y in p];seg.append([round(v,1) for w in z for v in w])
            if e.dxftype()!='LINE' or len(doc.net(d,doc.kieu(d,e)))>2:continue        # đường tâm không so
            l=LineString(z)
            if l.length<8:continue
            N=max(5,int(l.length/20));er=[(lambda t:t.distance(L[S.nearest(t)]))(l.interpolate(c/N,normalized=True)) for c in range(N+1)]
            tot+=l.length
            if np.mean(np.array(er)>1)>.15:bad.append((round(l.length),round(max(er),1),seg[-1]))
        out[n]=seg;print(f'nét khách {n}: {len(seg)} nét, {tot:.0f} mm, lệch quá 1 mm: {len(bad)} nét, {sum(x[0] for x in bad)} mm')
        for x in sorted(bad,reverse=True)[:12]:print('    dài',x[0],'lệch',x[1],x[2])
    return out
LE=T.get('le');D=ban_ve();LN={} if LE else so_net();dump=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
srcs={p['src'] for p in M['parts']}|{T['lap']}
if srcs-set(D): sys.exit(f'src không có tờ bản vẽ: {srcs-set(D)}; các khóa: {list(D)}')
g={c[0] for c in T['cum']};gp={p['g'] for p in M['parts']}
if gp-g: sys.exit(f'cụm chưa khai trong trang.json: {gp-g}')
T['cum']=[c for c in T['cum'] if c[0] in gp]
P=[np.array(M['meshes'][p['mesh']][0]).reshape(-1,3)+p['off'] for p in M['parts'] if p['kind']!='wn'];lo=np.min([p.min(0) for p in P],0);hi=np.max([p.max(0) for p in P],0)
bb=[[round(float(v),1) for v in lo],[round(float(v),1) for v in hi]]
ac=[(a['id'],b['id']) for i,j,*_ in M['clash'] for a,b in [(M['parts'][i],M['parts'][j])]]
if ac and not any('va chạm' in (q[0]+q[1]).lower() or 'chạm' in q[0].lower() for q in T['hoi']): print('CẢNH BÁO: có va chạm nhưng "hoi" chưa ghi:',ac[:5])
J=dict(ma=T['ma'],ten=T['ten'],lap=T['lap'],cum=T['cum'],hoi=T['hoi'],bb=bb,xa=round(float(np.linalg.norm(hi-lo))/500,3))
if LE:                                          # từng con riêng: khung bao của mỗi con, hệ số tách rời theo bề sâu
    U={}
    for p,q in zip([p for p in M['parts'] if p['kind']!='wn'],P): U.setdefault(p['g'],[]).append((q.min(0),q.max(0)))
    J.update(le=1,ub={k:[np.min([a for a,_ in v],0).round(1).tolist(),np.max([b for _,b in v],0).round(1).tolist()] for k,v in U.items()},xa=6)
(W/'data/lines.json').write_text(dump(LN));(W/'data/drawings.json').write_text(dump(D))
e=html.escape;h=(CC/'web.html').read_text();ti=(f"3D từng con {T['ten']} {T['ma']}" if LE else f"Lắp thử 3D {T['ten']} {T['ma']}")
for a,b in dict(__TITLE__=e(ti),__SEARCH__=e(f"{'3D từng con, không lắp ghép' if LE else 'Bản lắp thử 3D'} {T['ten']}, bản vẽ {T['ma']}. {T.get('mota','')}"),__H1__=e(f"{T['ten']} {T['ma']}"),__SUB__=e(T.get('mota','')+(f" · {len(T['cum'])} con" if LE else f" · khung bao {hi[0]-lo[0]:g} × {hi[1]-lo[1]:g} × {hi[2]-lo[2]:g} mm".replace('.0 ',' '))),
    __KHONGVE__=e(T.get('khongve','')),__CACHDUNG__=e(T.get('cachdung','')),__GHIMA__=e(T.get('ghima',''))+' ').items(): h=h.replace(a,b)
h=h.replace('/*JOB*/',dump(J).replace('</','<\\/')+';');(W/'index.html').write_text(h)
js=lambda s:s.replace('</script','<\\/script');a=h.index('<!--LIBS-->');b=h.index('<!--/LIBS-->')
o=h[:a]+'<script>'+js((CC/'three.min.js').read_text())+'</script><script>'+js((CC/'OrbitControls.js').read_text())+'</script>'+h[b:]
o=o.replace('<!--DATA-->','<script>window.MODEL='+js((W/'data/model.json').read_text())+';window.LINES='+js(dump(LN))+';window.DRAWINGS='+js(dump(D))+'</script>')
(V/f"{T['ma'].replace(' ','_')}{'_3D_tung_con' if LE else '_lap_thu_3D'}.html").write_text(o);print('trang:',ti,'| khung bao',bb,'| va chạm',len(M['clash']),'|',len(M['parts']),'chi tiết,',len(D),'tờ bản vẽ')
