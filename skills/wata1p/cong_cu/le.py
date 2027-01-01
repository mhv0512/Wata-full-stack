"""le.py (wata1p): BỘ BẢN VẼ LẺ, không có bản lắp tổng. Khai mỗi con MỘT lần trong bo.py, từ đó ra cả 3D, tenkai và fugo.
Tọa độ của từng con: x ngang, z cao (gốc = góc dưới trái HÌNH CHIẾU TRƯỚC, nhìn mặt ngoài), y sâu vào trong (0 = mặt ngoài). mm.
bo.py:  from le import *;  B=Bo('999-01','tên việc',...);  c=B.con('10-1','999-01-10','側面パネル',W,H,khach=[...]);  c.vo(...); c.doi(...) ...;  c.guong('10-2')
mo_hinh.py:  from bo import B; B.ra_3d()          chitiet.py:  from bo import B; globals().update(B.ra_tenkai())"""
import sys,json,math,numpy as np
from pathlib import Path
from collections import Counter,OrderedDict
from shapely.geometry import Polygon,Point,box as sbox
from shapely.ops import unary_union
from shapely.affinity import affine_transform
import khoi as K, chitiet_lib as C, doc
from khoi import WN,Manifold,frame,poly,cyl
from chitiet_lib import N,TT,SK,cut,cap_gap,slit_dai,code
Y=(0,1,0)
rd=lambda v:round(float(v),3)
def khoi_thanh(segs,L,t,j,holes=(),notch=()):
    """thanh gập 90 độ cùng chiều. Trục khối: X dọc thanh, Y ngang đoạn thứ j, W = pháp tuyến MẶT NGOÀI của đoạn j (tôn nằm ở W<0).
    holes: (X,Y,d) trên đoạn j. notch: (đoạn 0 hoặc -1, X0, X1) cắt hết đoạn đó trong khoảng X0..X1"""
    b=segs[j];m=K.box(0,L,0,b,-t,0)
    if j>0: m+=K.box(0,L,0,t,-segs[j-1],0)
    if j<len(segs)-1: m+=K.box(0,L,b-t,b,-segs[j+1],0)
    assert j<=1 and len(segs)-j<=2,'thanh_ nhiều hơn 3 đoạn: dùng rieng()'
    for X,V,d in holes: m-=cyl(X,V,d,-t-1,t+2)
    for k,x0,x1 in notch: m-=K.box(x0,x1,-1,t,-999,-t) if k==0 else K.box(x0,x1,b-t,b+1,-999,-t)
    return m
def lat(p):
    """bản trải của con soi gương (勝手違い)"""
    p=dict(p);k=p['k'];sw=dict(L='R',R='L')
    if k=='panel':
        W=p['W'];p['holes']=[(rd(W-x),y,d) for x,y,d in p['holes']]
        p['fh']=[((rd(W-q[0]) if (q[3] if len(q)>3 else 'B') in 'BT' else q[0]),q[1],q[2],(lambda e:sw.get(e,e))(q[3] if len(q)>3 else 'B')) for q in p['fh']]
        p['joint']=[a[0]+sw[a[1]] for a in p['joint']]
        if p['r']: r=C.r4(p['r']);p['r']=(r[0],r[3],r[2],r[1])
    elif k in('gap','tam'):
        L=p['L'] if k=='gap' else p['W'];p['holes']=[(rd(L-x),y,d) for x,y,d in p.get('holes',())]
        if p.get('notch'):
            n=p['notch'];p['notch']=(sw[n[0]],)+tuple(n[1:]) if n[0] in('L','R') else n if n[0]=='LR' else ('M',rd(L-n[2]),rd(L-n[1])) if n[0]=='M' else (L-n[0],)+tuple(n[1:])
    else:
        f=lambda q:(rd(-q[0]),q[1])
        p['bien']=[f(q) for q in p['bien']][::-1]
        p['nep']=[(f(b[0]),f(b[1]))+tuple(b[2:]) for b in p['nep']];p['holes']=[(rd(-x),y,d) for x,y,d in p.get('holes',())]
        p['slit_net']=[tuple([f(q[0]),f(q[1])]+[f(a) for a in q[2:]]) for q in p.get('slit_net',())]
        p['kt']=[(f(q[0]),f(q[1]),q[2] if q[3]==0 else -q[2],q[3],-(q[4] if len(q)>4 else 1) if q[3]==0 else (q[4] if len(q)>4 else 1)) for q in p.get('kt',())]
        p['chu']=[(s,-x-60,y) for s,x,y in p.get('chu',())];p['khoet']=[(rd(-x-w),y,w,h,R) for x,y,w,h,R in p.get('khoet',())];p['cung']=[(rd(-x),y,R) for x,y,R in p.get('cung',())]
        if p.get('canh'): a=dict(p['canh']);a['L'],a['R']=a['R'],a['L'];p['canh']=a
    if p.get('yk'):
        D=0 if k=='tudo' else p['W'] if k in('panel','tam') else p['L'];p['yk']=[(rd(D-q[0]),)+tuple(q[1:5])+(D-q[5]-500 if q[5]<D/2 else q[5],q[6]) for q in p['yk']]
    return p
class Con:
    def __init__(s,bo,ma,to,ten,W,H,**k):
        s.bo,s.ma,s.to,s.ten,s.W,s.H=bo,ma,to,ten,W,H;s.sb=k.get('so_bo',1);s.khach=k.get('khach',[]);s.ghi=k.get('ghi','');s.P=[];s.hoi=[];s.lo=[];s.g0=None;s.t=k.get('t',3.2);s.mat=k.get('mat','SEHC');s.goc_la=None
    # ---- thêm một tấm: p = bản trải (chưa có số), m = khối trong tọa độ của con
    def them(s,p,m,ten,size,tam,wn=(),ex=(0,.5,0),kind='sheet',ghep=None,bien=None):
        """tam = (x,z) điểm trỏ nét dẫn 符号; wn = [(M, gốc mặt trong, hướng đai ốc)]; ghep = khóa gom vòng (cặp áp lưng dùng chung một vòng)"""
        s.P.append(dict(p=p,m=m,ten=ten,size=size,tam=tam,wn=list(wn),ex=ex,kind=kind,ghep=ghep,s=s));return s
    def vo(s,W,H,x=0,z=0,f=65,r=20,holes=(),fh=(),joint='',ten='側面パネル',y=0,tam=None,wn=(),yk=(),ex=(0,0,0),t=None):
        """tấm hộp thường. holes (x,z,d) nhìn mặt ngoài, tính từ góc dưới trái của tấm; wn: M của từng lỗ có đai ốc hàn [(x,z,M)] (tự thêm lỗ)"""
        t=t or s.t;hs=list(holes)+[(a,b,WN[M]) for a,b,M in wn]
        p=C.panel(0,W,H,1,t=t,mat=s.mat,f=f,r=r,joint=joint,holes=hs,fh=list(fh),nm=ten,yk=list(yk))
        m=frame(K.tray(W,H,t,f,r,hs,fh=list(fh)),(x,y,z),(1,0,0),(0,0,1),Y,guong=True)
        s.lo+=[(x+a,z+b) for a,b,_ in hs]
        return s.them(p,m,ten,f'{W:g} × {H:g} × {f:g}',tam or (x+W*.5,z+H*.5),[(M,(x+a,y+t,z+b),Y) for a,b,M in wn],ex)
    def thanh(s,segs,truc,a,b,o,w,khe=True,holes=(),wn=(),notch=(),j=None,ten='補強',tam=None,ghep=None,ex=(0,.5,0),yk=(),t=None):
        """thanh L hoặc C. truc 'x'/'z' = chạy dọc theo x hoặc z từ a tới b (khe=True: trừ khe bằng cut()); w = hướng mặt ngoài của đoạn j;
        o = điểm trên MẶT NGOÀI đoạn j, tại mép đầu đoạn. holes/wn: (x,z,d|M) theo tọa độ con, nằm trên đoạn j. notch: (đoạn, từ, tới) theo x hoặc z"""
        t=t or s.t;j=(1 if len(segs)==3 else 0) if j is None else j;L=cut(rd(b-a)) if khe else rd(b-a);g=(b-a-L)/2;w=np.array(w,float)
        U=np.array((1,0,0) if truc=='x' else (0,0,1),float);V=np.cross(w,U)
        if V.sum()<-.5 and truc=='x': U=-U;V=-V                       # đoạn j luôn chạy theo chiều dương
        o=np.array(o,float);i=0 if truc=='x' else 2;o[i]=a+g if U[i]>0 else b-g
        if V.sum()<-.5: o=o-V*segs[j]                                  # o khai ở mép thấp, gốc khối ở mép cao
        tr=lambda x,z:(float((np.array((x,o[1],z))-o)@U),float((np.array((x,o[1],z))-o)@V))
        hs=[(*tr(x,z),d) for x,z,d in holes]+[(*tr(x,z),WN[M]) for x,z,M in wn]
        if hs: assert abs(w[1])>.9,'lỗ chỉ khai trên đoạn song song mặt tấm'
        if V.sum()<-.5: seg=list(segs)                                  # thứ tự đoạn theo chiều V
        seg=list(segs) if V.sum()>0 else list(segs)
        X=lambda q:float((q-o[i])*U[i])
        nt=[]
        for k,q0,q1 in notch:                                           # khoét chạm đầu thanh thì đo rộng từ đầu thanh thật (đã trừ khe)
            if q0<=a+.01: q0,q1=a-9,q1+g
            if q1>=b-.01: q0,q1=q0-g,b+9
            u,v=sorted((X(q0),X(q1)));nt.append((k,max(-1,u),min(L+1,v)))
        m=frame(khoi_thanh(seg,L,t,j,hs,nt),o,U,V,w)
        pr,_=cap_gap(dict(t=t,segs=seg));d0=0 if j==0 else pr[j-1][0]
        fn=None
        if nt:
            if nt[0][0]==-1: assert not hs;seg=seg[::-1];j=len(seg)-1-j;nt=[(0,L-v,L-u) for k,u,v in nt]      # bản trải lật đầu để đoạn bị khoét nằm dưới
            assert all(k==0 for k,*_ in nt) and len(nt)<=2
            w_=[rd(v-max(u,0)) if u<=0 else rd(L-u) for k,u,v in nt];fn=('LR',w_[0],None) if len(nt)==2 else ('M',rd(nt[0][1]),rd(nt[0][2])) if nt[0][1]>0 and nt[0][2]<L else ('L' if nt[0][1]<=0 else 'R',w_[0],None)
        p=C.gap(0,seg,L,1,t=t,mat=s.mat,nm=ten,holes=[(rd(x),rd(d0+v),d) for x,v,d in hs],yk=list(yk),**({'notch':fn} if fn else {}))
        s.lo+=[(x,z) for x,z,_ in list(holes)+list(wn)]
        bb=m.bounding_box();n='L' if len(segs)==2 else 'C'
        return s.them(p,m,f'{ten} {n}'+'x'.join('%g'%q for q in segs),f"{'x'.join('%g'%q for q in segs)}  L={L:g}"+(f'  (bản khách {rd(b-a):g})' if khe else ''),tam or ((bb[0]+bb[3])/2,(bb[2]+bb[5])/2),
            [(M,(x,o[1]-w[1]*t,z),tuple(-w)) for x,z,M in wn],ex,ghep=ghep)
    def doi(s,truc,tamduong,a,b,h=61.5,r=20,lung=(1,1),**k):
        """cặp C r x h x r áp lưng nhau, lưng ở tamduong, đứng trên mặt trong tấm"""
        G=(truc,tamduong,a);y=s.t
        for q,sg in enumerate((1,-1)):
            w=(sg,0,0) if truc=='z' else (0,0,sg);o=(tamduong,y,0) if truc=='z' else (0,y,tamduong)
            m=(a+b)/2;tam=(tamduong,a+(b-a)*.3) if truc=='z' else (a+(b-a)*.3,tamduong);s.thanh((r,h,r),truc,a,b,o,w,ghep=G,tam=tam,**k)
        return s
    def hop(s,truc,p0,p1,a,b,h=61.5,**k):
        """C úp: lưng rộng p1-p0 quay vào trong nhà, hai chân h đứng trên tấm"""
        y=s.t+h;return s.thanh((h,rd(p1-p0),h),truc,a,b,(p0,y,0) if truc=='z' else (0,y,p0),Y,**k)
    def rieng(s,p,m,ten,size,tam,**k): return s.them(p,m,ten,size,tam,**k)
    def guong(s,ma,**k):
        """con 勝手違い: soi gương qua trục đứng, giữ nguyên số 符号"""
        c=Con(s.bo,ma,s.to,s.ten,s.W,s.H,khach=[],t=s.t,mat=s.mat,so_bo=k.get('so_bo',s.sb),ghi=k.get('ghi','勝手違い'));c.g0=s
        c.P=[dict(q,p=lat(q['p']) if q['p'] else None,m=q['m'].mirror((1,0,0)).translate((s.W,0,0)),tam=(s.W-q['tam'][0],q['tam'][1]),ten=q['ten'].replace('(trái)','(#)').replace('(phải)','(trái)').replace('(#)','(phải)'),
              wn=[(M,(s.W-o[0],o[1],o[2]),(-w[0],w[1],w[2])) for M,o,w in q['wn']],ex=(-q['ex'][0],q['ex'][1],q['ex'][2])) for q in s.P]
        s.bo.C.append(c);return c
    def khoi_rieng(s): return [q for q in s.P if not q['p']]
    def so(s,hieu,n=1):
        """tự đặt số 符号 cho n tấm vừa khai: số nguyên, hoặc chữ như '2L', '2R', 'D' (cửa: theo bài mẫu)"""
        for q in s.P[-n:]: q['hieu']=hieu
        return s
    def danh_so(s):
        """符号 theo thứ tự khai; tấm giống hệt dùng chung số. Tấm đã đặt số bằng so() thì giữ số đó"""
        D=OrderedDict();bo=('no','qty','yk','nm')
        for q in s.P:
            k=(json.dumps({a:b for a,b in q['p'].items() if a not in bo},sort_keys=True,default=str) if q['p'] else q['size'])+q['ten']+str(q.get('hieu',''));q['k']=k
            D.setdefault(k,[]).append(q)
        for n,(k,l) in enumerate(D.items(),1):
            for q in l:q['no']=q.get('hieu',n)
        return D
class Bo:
    def __init__(s,ma,ten,mota='',khongve='',cachdung='',bo_dau=None,rong=20000,ho=450):
        s.ma,s.ten,s.mota,s.khongve,s.cachdung,s.rong,s.ho=ma,ten,mota,khongve,cachdung,rong,ho;s.C=[];s.NAT={};s.bd=bo_dau
    def con(s,ma,to,ten,W,H,**k): c=Con(s,ma,to,ten,W,H,**k);s.C.append(c);return c
    def tieu(s,c): return f"{s.ma}-{c.ma}"+(f'({c.ghi[:1]})' if c.ghi[:2] in('R ','L ') else '')
    def mx(s,c,n): return code(s.tieu(c),dict(no=n))
    def ra_3d(s,viec='.'):
        doc.dat(viec);x=z=h=0.;K.parts.clear();mau=['#4f83b5','#2f9a8c','#7a6fb0','#b98a3c','#c4694f','#6d8f3f','#a8577f','#4a7f9c'];tc=list(OrderedDict.fromkeys(c.to for c in s.C));cum=[];hoi=[];loi=0
        for c in s.C:                                   # xếp hàng: từ trái sang, hết hàng thì xuống; không con nào chạm con nào
            if s.bd: C.bo_dau(s.bd)
            c.danh_so();bb=[q['m'].bounding_box() for q in c.P];x0,x1,z0,z1=min(b[0] for b in bb),max(b[3] for b in bb),min(b[2] for b in bb),max(b[5] for b in bb)
            if x and x+x1-x0>s.rong: x=0.;z-=h+s.ho;h=0.
            off=(round(x-x0,1),0.,round(z-z1,1));c.off=off;c.bb=(x0,z0,x1,z1);x+=x1-x0+s.ho;h=max(h,z1-z0)
            cum.append([c.ma,f"{c.ma} {c.ten}"+(f' {c.ghi}' if c.ghi else '')+(f' ×{c.sb}' if c.sb>1 else ''),mau[tc.index(c.to)%len(mau)],1 if c.P[0]['kind']=='steel' else 0]);seen=Counter();sl=Counter(q['no'] for q in c.P)
            for q in c.P:
                p=q['p'];seen[q['no']]+=1;id_=s.mx(c,q['no']);f=p['cut'] if p else None
                ten=q['ten']+(f" — {seen[q['no']]}/{sl[q['no']]}" if sl[q['no']]>1 else '')
                K.add(id_,ten,c.ma,q['m'],(f"{p['mat']} t{p['t']:g}" if p else q.get('mat','SS400')),q['size'],f'{f[1]:g} × {f[0]:g}' if f else 'thép hình',C.so_nep(p) if p else 0,q['ex'],q['kind'],off,c.to)
                for M,o,w in q['wn']:
                    w=np.array(w,float);u=np.array((0,0,1.)) if abs(w[2])<.5 else np.array((1.,0,0));K.add(f'WN M{M}',f'Đai ốc hàn M{M}',c.ma,frame(K.nut(M,0,0,0),o,np.cross(u,w),u,w),'mô phỏng',f'M{M}',ex=q['ex'],kind='wn',off=off,src=c.to)
            for t,g,pt,huong in c.hoi: hoi.append([f'{c.ma}: {t}',g,[round(pt[i]+off[i],1) for i in range(3)],huong,c.ma])
            loi+=s.so_khach(c)
        K.xuat(viec)
        T=dict(le=1,ma=s.ma,ten=s.ten,mota=s.mota,lap=s.C[0].to,cum=cum,hoi=hoi,khongve=s.khongve,cachdung=s.cachdung)
        (Path(viec)/'trang.json').write_text(json.dumps(T,ensure_ascii=False,indent=1));print(len(s.C),'con,',len(tc),'tờ; so với bản khách:',loi,'chỗ lệch')
    def so_khach(s,c):
        """so nét và tâm lỗ của con với hình chiếu trước (front) và sau (back) trên tờ khách. khach=[('front',X,Y),('back',X,Y)]: góc DƯỚI TRÁI của hình, tỉ lệ 1:1"""
        import trimesh;from shapely.geometry import LineString;from shapely.strtree import STRtree
        if not c.khach: return 0
        E=[]
        for q in c.P:
            me=q['m'].to_mesh();m=trimesh.Trimesh(me.vert_properties[:,:3],me.tri_verts,process=True);E.append(m.vertices[m.face_adjacency_edges[m.face_adjacency_angles>.05]][:,:,(0,2)])
        E=np.concatenate(E);L=[LineString(e) for e in E if np.hypot(*(e[0]-e[1]))>.05];S=STRtree(L);d,es=doc.load(c.to);loi=0;lo={(round(float(a),1),round(float(b),1)) for a,b in c.lo};thay=set()
        for v,X,Y0 in c.khach:
            tr=(lambda x,y:(x-X,y-Y0)) if v=='front' else (lambda x,y:(c.W-(x-X),y-Y0));x0,z0,x1,z1=c.bb;bad=[];tot=0
            for e in es:
                t=e.dxftype();cl=doc.mau(d,e)
                if t=='TEXT' or cl==4 or cl==8 and t!='CIRCLE': continue
                if t=='CIRCLE':
                    a=tr(e.dxf.center.x,e.dxf.center.y)
                    if x0<a[0]<x1 and z0<a[1]<z1 and 2*e.dxf.radius<60:
                        n=[l for l in lo if math.dist(l,a)<.7]
                        if n: thay.update(n)
                        elif cl!=8 and (round(a[0],1),round(a[1],1)) not in getattr(c,'bo_lo',()): loi+=1;print(f'  {c.ma} {v}: khách có vòng φ{2*e.dxf.radius:g} tại',tuple(round(q,1) for q in a),'mà mình không có lỗ')
                    continue
                z=[tr(*q) for q in doc.diem(e,8)]
                if not all(x0-.6<=a<=x1+.6 and z0-.6<=b<=z1+.6 for a,b in z) or len(doc.net(d,doc.kieu(d,e)))>2: continue
                l=LineString(z)
                if l.length<15: continue
                if t=='LINE' and l.length<33 and doc.kieu(d,e)!='Continuous' and any(Polygon([(a-.8,b-.8),(a+.8,b-.8),(a+.8,b+.8),(a-.8,b+.8)]).intersects(l) for a,b in lo): continue   # dấu tâm lỗ
                n=max(5,int(l.length/20));er=[(lambda p:p.distance(L[S.nearest(p)]))(l.interpolate(i/n,normalized=True)) for i in range(n+1)];tot+=l.length
                if np.mean(np.array(er)>1)>.15: bad.append((round(l.length),round(max(er),1),[tuple(round(q,1) for q in a) for a in(z[0],z[-1])]))
            bad=[b for b in bad if not any(all(x[0]-1<=p[0]<=x[2]+1 and x[1]-1<=p[1]<=x[3]+1 for p in b[2]) for x in getattr(c,'bo_vung',()))]
            loi+=len(bad);print(f'{c.ma} {v}: nét khách {tot:.0f} mm, lệch quá 1 mm: {len(bad)}');[print('    dài',*b) for b in sorted(bad,reverse=True)[:12]]
        for l in sorted(lo-thay): loi+=1;print(f'  {c.ma}: mình có lỗ tại {l} mà tờ khách không có vòng')
        return loi
    # ---------- tenkai và fugo
    def ra_tenkai(s):
        if s.bd: C.bo_dau(s.bd)
        F=[];VT={};M={};NOTE={};NV={};DEM={};S3={};KT=[];V=Path('.').resolve() if doc.VIEC is None else doc.VIEC;doc.dat(V)
        A=json.loads((V/'to_ban_ve.json').read_text())
        for c in s.C:
            D=c.danh_so();ps=[]
            for k,l in D.items():
                q=l[0]
                if not q['p']: KT.append(s.mx(c,q['no']));VT.setdefault(c.to,set()).add(q['no']);continue
                p=dict(q['p'],no=q['no'],qty=len(l)*c.sb);ps.append(p);kt_dt(s.mx(c,q['no']),p,q['m'])
                if c.sb>1:S3[s.mx(c,q['no'])]=1/c.sb
            if ps: F.append((s.tieu(c),c.to,c.ten,ps))
            ns=[D[k][0]['no'] for k in D];vong=lambda i:chr(0x2460+i-1) if isinstance(i,int) and i<=20 else str(i);n=max(i for i in ns if isinstance(i,int));chu=[i for i in ns if not isinstance(i,int)]
            goc=s.mx(c,1)[:-2];NOTE.setdefault(c.to,[]).append(f"{s.tieu(c).split('-',2)[-1]}：{goc}-"+(gon(ns,vong) if chu else '①'+(f'～{vong(n)}' if n>1 else '')))
            if c.sb>1:DEM[c.to]=c.sb;NV[c.to]=f'Số lượng: {c.sb} bộ'
            if c.g0 is None: M[c.to]=dat_vong(c,s)
        for c in s.C:
            if c.g0 is not None: NV[c.to]='1 bộ theo bản vẽ + 1 bộ đối xứng'
        return dict(MA=s.ma,TEN=s.ten,F=F,M=M,NOTE=NOTE,NOTE_VN=NV,NOTE_AT=s.NAT,DEM=DEM,SO_TAM_3D=S3,KHONG_TRAI=KT,VONG_THEP=VT,CON=s.C)
def gon(ns,v):
    """[1,'2L','2R',3,4,5,6,'D'] -> ①・2L・2R・③～⑥・D"""
    o=[]
    for i in ns:
        if isinstance(i,int) and o and isinstance(o[-1][-1],int) and o[-1][-1]==i-1: o[-1].append(i)
        else: o.append([i])
    return '・'.join('～'.join(v(i) for i in(q if len(q)<2 else(q[0],q[-1]))) for q in o)
def kt_dt(c,p,m):
    """diện tích bản trải so với thể tích khối 3D: bắt lỗi khai trải khác khối"""
    t=p['t'];n=N.get(t,0);k=p['k']
    if k=='gap':
        A=p['cut'][0]*p['L'];bl=len(p['segs'])-1;B=bl*p['L'];h=cap_gap(p)[0][0][0];nt=p.get('notch')
        if nt and nt[0]=='M': A-=(nt[2]-nt[1])*h;B-=nt[2]-nt[1]
        elif nt and nt[0] in('L','R','LR'): w=nt[1]*(2 if nt[0]=='LR' else 1);A-=w*h;B-=w
    elif k=='panel': return
    elif k=='tam': A=p['W']*p['H'];B=0
    else: A=Polygon(p['bien']).area-sum(w*h-(4-math.pi)*R*R for x,y,w,h,R in p.get('khoet',()));B=p.get('dai_nep',0)
    A-=sum(math.pi*q[2]**2/4 for q in list(p.get('holes',())));V=m.volume()/t;e=V-(n-t)*B-A
    if abs(e)>max(60,.004*A): print('CẢNH BÁO diện tích',c,p['nm'],f'trải {A:.0f} mm2, từ khối 3D {V-(n-t)*B:.0f}, lệch {e:.0f}',file=sys.stderr)
def dat_vong(c,bo):
    """tự đặt vòng 符号: trỏ vào tấm trên hình chiếu sau (thấy rõ 補強) nếu có, không thì hình trước; tìm chỗ trống ít đè nét nhất"""
    d,es=doc.load(c.to);X0,Y0,X1,Y1=doc.khung(es);u=(X1-X0)/1980;px=lambda x,y:((x-X0)/u,(Y1-y)/u);O=[];seg=[]
    for e in es:
        if e.dxftype()=='TEXT':
            n=sum(.5 if ord(q)<256 or 0xff61<=ord(q)<=0xff9f else 1 for q in doc.chu(e))*e.dxf.height*1.35;r=math.radians(e.dxf.rotation);a=px(e.dxf.insert.x,e.dxf.insert.y);ux,uy=math.cos(r)/u,-math.sin(r)/u;h=e.dxf.height
            O+=[(a[0]+ux*n*i/4-(-uy)*0+(uy*h*.5),a[1]+uy*n*i/4-(ux*h*.5)) for i in range(5)]
        elif e.dxftype()=='LINE': seg.append((px(e.dxf.start.x,e.dxf.start.y),px(e.dxf.end.x,e.dxf.end.y)))
        else: z=e.dxf.center;O.append(px(z.x,z.y))
    SA=np.array([a for a,b in seg]);SB=np.array([b for a,b in seg]);O=np.array(O or [(-99,-99)]);V=dict((v,(X,Y)) for v,X,Y in c.khach);R=11;out=[];dat=[];net=[]
    def dseg(p): 
        d_=SB-SA;l=(d_**2).sum(1)+1e-9;t=np.clip(((p-SA)*d_).sum(1)/l,0,1);return np.hypot(*(SA+d_*t[:,None]-p).T)
    G=OrderedDict()
    for q in c.P: G.setdefault((q['no'],q['ghep'] if q['ghep'] is not None else id(q)),[]).append(q)
    for (no,_),l in G.items():
        q=l[0];v=q.get('hinh') or ('back' if 'back' in V and q is not c.P[0] and not q.get('ngoai') else 'front');X,Y_=V[v];x,z=q['tam'];T=np.array(px(X+(x if v=='front' else c.W-x),Y_+z));best=None;ex=f'x{len(l)}' if len(l)>1 else ''
        for r in(34,46,60,76,95):
            for k in range(24):
                a=k*math.pi/12+.13;p=T+r*np.array((math.cos(a),math.sin(a)));pp=p+np.array((26,0)) if ex else p
                if not(20<p[0]<1950 and 20<p[1]<1360): continue
                cost=r*.12+6*(np.hypot(*(O-p).T)<R+9).sum()+2.2*(dseg(p)<R+2).sum()+40*sum(math.dist(p,w)<2*R+8 or math.dist(pp,w)<2*R+4 or (abs(w[1]-p[1])<2*R and 0<p[0]-w[0]<62) for w in dat)
                if ex: cost+=5*(np.hypot(*(O-pp).T)<R+6).sum()+1.5*(dseg(pp)<R-2).sum()
                for a_,b_ in net:                     # nét dẫn không cắt nhau, không chui qua vòng khác
                    f=lambda p1,p2,p3:(p2[0]-p1[0])*(p3[1]-p1[1])-(p2[1]-p1[1])*(p3[0]-p1[0])
                    if f(T,p,a_)*f(T,p,b_)<0 and f(a_,b_,T)*f(a_,b_,p)<0: cost+=25
                for w in dat:
                    w=np.array(w);t=np.clip(((w-T)@(p-T))/((p-T)@(p-T)),0,1);cost+=25*(math.dist(T+(p-T)*t,w)<R+3)
                if best is None or cost<best[0]: best=(cost,p)
        p=best[1];dat.append(tuple(p));net.append((T,p));out.append((no,(round(p[0]),round(p[1])),(round(T[0]),round(T[1])),ex))
    c.bo.NAT[c.to]=(30,1290);B=np.concatenate([O]+[np.linspace(a,b,max(2,int(math.dist(a,b)/15))) for a,b in seg]+[np.array(dat)])      # chỗ trống cho dòng ghi mã
    for y in range(1290,300,-60):
        x=next((x for x in range(30,1500,40) if not ((B[:,0]>x-25)&(B[:,0]<x+330)&(B[:,1]>y-60)&(B[:,1]<y+50)).any()),None)
        if x is not None: c.bo.NAT[c.to]=(x,y);break
    return out
# ---------- tấm có cạnh đặc biệt (lá gập ra ngoài, lá chỉ có một đoạn, mép hai độ cao, khoét)
def hop_tay_nam(con,x_ngoai,x_lung,x_canh,z0,z1,lo=None,h=45.5,r=20,c=5,hieu=('2L','2R',3),tam=None,ten='補強 取っ手箱'):
    """hộp quanh tay nắm cửa theo bài mẫu (2L, 2R, 3): 2 thanh L ngang (trên 2L, dưới 2R, là hai tấm đối xứng nhau) và 1 thanh L đứng.
    x_ngoai = đầu lá ngoài cùng (góc vát C), x_lung = mặt lưng thanh đứng quay vào hộp, x_canh = mặt chặn phía mép cửa (chừa 1 mm), z0..z1 = lòng hộp.
    lo = (x, khoảng từ mặt ngoài cửa của lỗ, chiều dày cả cửa, đường kính). Bụng thanh ngang dừng cách mặt lưng thanh đứng 0.3, thanh đứng ngắn hơn lòng hộp 1 mm."""
    t=con.t;n=N[t];s=1 if x_canh>x_ngoai else -1;e=x_canh-s;w=x_lung+s*.3;L=abs(e-x_ngoai);Lw=abs(e-w);B_=r+h-n;y=t+h;X=lambda a:x_ngoai+s*a;st=L-Lw
    for tren in(1,0):
        zm,d=(z1,1) if tren else (z0,-1);q=[(X(a),b) for a,b in((c,r),(L,r),(L,0),(0,0),(0,r-c))]        # lá: b = khoảng từ bụng
        m=frame(poly(q,t),(0,y-t,zm),(1,0,0),(0,0,d),Y,guong=True)+K.box(min(w,e),max(w,e),t,y,min(zm,zm+d*t),max(zm,zm+d*t))
        f=lambda a,b:(rd(L-a if s>0 else a),rd(B_-b if tren else b))           # bản trải nhìn mặt ngoài (mặt quay vào hộp): 2L lá ở trên, 2R lá ở dưới
        g=lambda *l:[f(*q) for q in l];hs=[];kt=[]
        if lo:
            m-=frame(cyl(lo[0],lo[1],lo[3],-10,10),(0,0,zm),(1,0,0),(0,1,0),(0,0,1));a=abs(lo[0]-x_ngoai);b=B_-h+(lo[2]-lo[1]);hs=[(*f(a,b),lo[3])]
            kt+=[(*g((L,B_),(a,b)),(-65 if tren else B_+65),0),(*g((L,B_),(L,b)),(L+80 if s<0 else -80),90,(-1 if s<0 else 1))]
        kt+=[(*g((st,B_),(L,B_)),(-135 if tren else B_+135),0),(*g((0,r),(L,0)),(B_+75 if tren else -75),0),(*g((L,0),(L,B_)),(L+150 if s<0 else -150),90),(*g((L,0),(L,r)),(L+215 if s<0 else -215),90)]
        nep=[tuple(g((st,r-n/2),(L,r-n/2)))];bien=g((c,0),(L,0),(L,B_),(st,B_),(st,r),(0,r),(0,c));px=f(0,0)
        p=C.tudo(0,bien,1,t=t,mat=con.mat,nm=ten+' 横',nep=nep,segs=(r,h) if tren else (h,r),holes=hs,kt=kt,slit_net=[tuple(g((st,r),(st,r-n)))],chu=[(f'C{c:g}',px[0]+(8 if s>0 else -60),px[1]+(8 if tren else -38))],dai_nep=Lw)
        con.rieng(p,m,ten+' 横',f'{h:g}x{r:g}  L={L:g}',(tam or ((x_lung+x_canh)/2,0))[0:1]+((z1+r/2) if tren else (z0-r/2),)).so(hieu[0 if tren else 1])
    con.thanh((r,h) if s>0 else (h,r),'z',z0,z1,(min(x_ngoai,x_lung),y,0),Y,j=0 if s>0 else 1,ten=ten+' 縦',tam=((x_ngoai+x_lung)/2,(tam or (0,z1-64))[1])).so(hieu[2])
class Canh:
    """một cạnh của tấm. f = cao mép, hoặc [(từ,tới,cao)]; a=(đầu, cuối) chừa góc; la = (r, chiều, từ, tới, vát đầu, vát cuối): chiều +1 gập vào trong, -1 gập ra ngoài;
    them = đoạn gập tiếp sau lá (cùng chiều với nếp lá); khoet = [(từ,tới,sâu)] khoét ở mép ngoài lá; en = 伸び riêng của nếp 'them' (cửa: lá 13 chấn khuôn V16, 伸び 5), ghi_en = chữ ghi cạnh nếp đó. Vị trí tính dọc cạnh: B,T từ trái; L,R từ dưới"""
    def __init__(s,f,a,la=None,them=0,khoet=(),en=None,ghi_en=''): s.f=f if isinstance(f,list) else [(None,None,f)];s.a=a;s.la=la;s.them=them;s.khoet=khoet;s.en=en;s.ghi_en=ghi_en
def tam_db(con,W,H,canh,x=0,z=0,holes=(),wn=(),fh=(),khoet=(),ten='',yk=(),ex=(0,0,0),tam=None,cua=False):
    """cua=True: góc theo bài mẫu tấm cửa (của người dùng): đường vát 45 độ của lá kéo thẳng tới hết đầu mép, góc ngoài bậc vát C1, không xẻ スリット ở góc.
    Cũng dùng cua=True cho tấm có lá gập ra ngoài quanh ô trống (tấm quanh ô cửa sổ); lá ra ngoài chỉ có một đoạn thì có nét vàng ngang vùng gấp ở hai đầu lá"""
    t=con.t;n=N[t];cs=SK[t]/math.sqrt(2);xe=[];nep=[];M=K.box(0,W,0,t,0,H);hs=list(holes)+[(a,b,WN[m]) for a,b,m in wn];kt=[];dn=0
    ca,cb,cc,cd=[canh[k].a for k in 'BTLR']
    goc=[sbox(0,0,ca[0],cc[0]),sbox(W-ca[1],0,W,cd[0]),sbox(0,H-cc[1],cb[0],H),sbox(W-cb[1],H-cd[1],W,H)]
    flat=sbox(0,0,W,H)
    for g in goc: flat=flat.difference(g)
    tf=dict(B=(1,0,0,-1,0,0),T=(1,0,0,1,0,H),L=(0,-1,1,0,0,0),R=(0,1,1,0,W,0))           # (s,d) -> (x,y) trải
    E={}
    for k,c in canh.items():
        D=W if k in 'BT' else H;s0,s1=c.a[0],D-c.a[1];f2=lambda g,k=k:affine_transform(g,tf[k])
        def khoi(a,b,v0,v1,y0,y1,k=k):                # s a..b, v sâu vào từ mép ngoài, y cao
            return K.box(a,b,y0,y1,v0,v1) if k=='B' else K.box(a,b,y0,y1,H-v1,H-v0) if k=='T' else K.box(v0,v1,y0,y1,a,b) if k=='L' else K.box(W-v1,W-v0,y0,y1,a,b)
        fm=max(q[2] for q in c.f);top=0
        for a,b,f in c.f:
            a=s0 if a is None else max(a,s0);b=s1 if b is None else min(b,s1);flat=flat.union(f2(sbox(a,-.01,b,f-n)));M+=khoi(a,b,0,t,0,f);top=max(top,f-n)
        nep.append((k,-n/2,0,D,n));dn+=s1-s0
        if c.la:
            r,ch,a,b,v0,v1=c.la;a,b=(max(a,s0),min(b,s1)) if ch>0 else (a,b);T=fm-n;EE=T+r-n;Kc=cs-T+n;f=fm
            lo=lambda d:max(a,Kc+d) if v0 else a;hi=lambda d:min(b,D-Kc-d) if v1 else b
            dk=sorted({T-.01,EE}|({min(max(a-Kc,T-.01),EE)} if v0 else set())|({min(max(D-b-Kc,T-.01),EE)} if v1 else set()))
            if v0: assert Kc+T<=s0+.01 or True
            g=Polygon([(lo(q),q) for q in dk]+[(hi(q),q) for q in dk[::-1]])
            n2=c.en or n
            if c.them: g=g.union(sbox(a,EE-.01,b,EE+c.them-n2))
            for a_,b_,s_ in c.khoet: g=g.difference(sbox(a_,EE-s_,b_,EE+1));kt.append((k,a_,b_,s_,EE))
            if cua and ch>0:                             # vát lá kéo dài qua vùng gấp cho tới đầu mép
                for v_,e0,m_ in((v0,s0,lambda q:q),(v1,D-s1,lambda q:D-q)):
                    q0=e0-Kc
                    if v_ and q0<T: flat=flat.difference(f2(Polygon([(m_(e0-9),q0),(m_(e0),q0),(m_(Kc+T+1),T+1),(m_(e0-9),T+1)])))
            if cua and ch<0 and len(c.f)==1:
                for v in (a,b):
                    if s0+.1<v<s1-.1: xe.append((f2(Point(v,T)),f2(Point(v,T-n))))
            flat=flat.union(f2(g))
            if cua and len(c.f)>1:                       # mép bậc: góc ngoài C1, nét vàng ngang vùng gấp ở chỗ lá bắt đầu
                for a_,b_,f_ in c.f:
                    if f_==fm: X=a_ if b_ is None else b_;h_=[q[2] for q in c.f if q[1 if b_ is None else 0]==X][0]-n;xe.append((f2(Point(X,h_)),f2(Point(X,h_-n))));continue
                    x_=max(a_ if a_ is not None else s0,s0) if c.f[-1][2]==fm else min(b_ if b_ is not None else s1,s1);d_=1 if c.f[-1][2]==fm else -1;flat=flat.difference(f2(Polygon([(x_-d_,f_-n+1),(x_+d_,f_-n+1),(x_+d_,f_-n),(x_,f_-n-1),(x_-d_,f_-n-1)])))
            vt=((-cs if v0 else None),)
            L0=(lambda v:max(a,v+cs)) if v0 else (lambda v:a);H1=(lambda v:min(b,D-v-cs)) if v1 else (lambda v:b)
            if ch>0:
                vs=sorted({0,r}|({min(max(a-cs,0),r)} if v0 else set())|({min(max(D-b-cs,0),r)} if v1 else set()));pg=[(L0(v),v) for v in vs]+[(H1(v),v) for v in vs[::-1]]
                q=poly(pg,t)                          # (s,v,w)
                o,U,VV=dict(B=((0,f-t,0),(1,0,0),(0,0,1)),T=((0,f-t,H),(1,0,0),(0,0,-1)),L=((0,f-t,0),(0,0,1),(1,0,0)),R=((W,f-t,0),(0,0,1),(-1,0,0)))[k]
                M+=frame(q,o,U,VV,Y,guong=True)
                for a_,b_,s_ in c.khoet: M-=khoi(a_,b_,r-s_,r+1,f-t-1,f+1)
            else:
                M+=khoi(a,b,t-r,t,f-t,f)
                if c.them: M+=khoi(a,b,t-r,2*t-r,f-c.them,f)
            nep.append((k,T-n/2,a if cua and not v0 else -50,b if cua and not v1 else D+50,n));dn+=hi(T)-lo(T);top=EE
            if c.them: nep.append((k,EE-n2/2,-50,D+50,n2));top=EE+c.them-n2;dn+=b-a
        E[k]=top
    for a,b,d in hs: M-=frame(cyl(a,b,d,-1,t+2),(0,0,0),(1,0,0),(0,0,1),Y,guong=True)
    FH=[]
    for q,g,d,k in fh:
        o,w=dict(B=((q,g,-1),(0,0,1)),T=((q,g,H+1),(0,0,-1)),L=((-1,g,q),(1,0,0)),R=((W+1,g,q),(-1,0,0)))[k];u=(0,1,0);M-=frame(Manifold.cylinder(t+2,d/2,d/2,40),o,np.cross(u,w),u,w)
        FH.append({'B':(q,n-g,d),'T':(q,H-n+g,d),'L':(n-g,q,d),'R':(W-n+g,q,d)}[k])
    for a,b,w,h,R in khoet:
        o=box_r(w,h,R,t+2);M-=frame(o,(a,-1,b),(1,0,0),(0,0,1),Y,guong=True)
    flat=flat.simplify(.02);assert flat.geom_type=='Polygon',flat.geom_type
    flat=Polygon([(rd(a),rd(b)) for a,b in flat.exterior.coords]);bien=[tuple(q) for q in flat.exterior.coords[:-1]]
    def duong(k,d,s0,s1):
        q={'B':((s0,-d),(s1,-d)),'T':((s0,H+d),(s1,H+d)),'L':((-d,s0),(-d,s1)),'R':((W+d,s0),(W+d,s1))}[k];return q
    nz=[(*duong(*q[:4]),q[4]) for q in nep]
    # kích thước
    x0,y0,x1,y1=flat.bounds;ks=[];tren=lambda xx,sd:max((b for a,b in bien if abs(a-xx)<1),default=0) if sd>0 else min((b for a,b in bien if abs(a-xx)<1),default=0)
    def ch(pts,pos,ang):
        i=0 if ang==0 else 1;pts=sorted(pts,key=lambda q:q[i]);w=[]
        for p in pts:
            if not w or p[i]-w[-1][i]>.3: w.append(p)
        ks.extend((p,q,pos,ang,-1 if j==0 else 1) for j,(p,q) in enumerate(zip(w,w[1:])))
    ben=lambda v,i,lon:max((q for q in bien if abs(q[i]-v)<.05),key=lambda q:q[1-i]*(1 if lon else -1),default=None)
    yb=y0-75;xr=x1+75;xl=x0-75;yt=y1+70
    if hs: ch([(0,0)]+[(a,b) for a,b,_ in hs]+[(W,0)],yb,0);yb-=75;ch([(W,0)]+[(a,b) for a,b,_ in hs]+[(W,H)],xr,90);xr+=100
    fb=[q for q,f in zip(FH,fh) if f[3] in 'B'];ft=[q for q,f in zip(FH,fh) if f[3]=='T'];fl=[q for q,f in zip(FH,fh) if f[3]=='L'];fr=[q for q,f in zip(FH,fh) if f[3]=='R']
    if fb: ch([(0,0)]+[q[:2] for q in fb]+[(W,0)],yb,0);yb-=75
    if ft: ch([(0,H)]+[q[:2] for q in ft]+[(W,H)],yt,0);yt+=75
    if fl: ch([(0,0)]+[q[:2] for q in fl]+[(0,H)],xl,90);xl-=95
    if fr: ch([(W,0)]+[q[:2] for q in fr]+[(W,H)],xr,90);xr+=100
    for k,c in canh.items():                          # đoạn ngoài của từng mép: lá, mép, và vị trí lá một phần
        f=max(q[2] for q in c.f);T=f-n;l=[(-n,T)]
        if c.la: l.append((T-n,T+c.la[0]-n))
        if c.them: n2=c.en or n;l.append((T+c.la[0]-n-n2,T+c.la[0]-n-n2+c.them))
        m0=(max(c.la[2],0)+min(c.la[3],W if k in 'BT' else H))/2 if c.la else 0
        for i,(a,b) in enumerate(l):
            if k in 'BT': q=lambda d:(0 if i==0 else max(m0,0),-d if k=='B' else H+d);ks.append((q(a),q(b),xl-65*i,90,(-1 if k=='B' else 1)*(1 if i else -1)))
            else: q=lambda d:(-d if k=='L' else W+d,0);ks.append((q(a),q(b),yb-65*i,0,(-1 if k=='L' else 1)*(1 if i else -1)))
        D=W if k in 'BT' else H
        if c.la and (not c.la[4] and not c.la[5] or c.khoet):
            e=dict(B=-E['B'],T=H+E['T'],L=-E['L'],R=W+E['R'])[k];pt=[0,D]+([c.la[2]] if not c.la[4] else [])+([c.la[3]] if not c.la[5] else [])+[v for q in c.khoet for v in q[:2]];pt=[min(max(v,0),D) for v in pt]
            if k in 'BT': ch([(v,e) for v in pt],yt if k=='T' else yb-150,0)
            else: ch([(e,v) for v in pt],xr if k=='R' else xl-150,90)
            if k=='T': yt+=75
            if k=='R': xr+=100
        if len(c.f)>1:
            for a,b,f in c.f:
                if b is not None and a is None: q=lambda d:(0,-d if k=='B' else H+d);ks.append((q(-n),q(f-n),xl-210,90,1 if k=='T' else -1));ch([(0,y0 if k=='B' else y1),(b,y0 if k=='B' else y1)],yb-225 if k=='B' else yt,0)
    yb-=225 if not any(len(c.f)>1 for c in canh.values()) else 300;xl-=260
    ks+=[((0,0),(W,0),yb,0),((0,0),(0,H),xl,90)];yb-=80;xl-=85
    px0,px1=[q for q in bien if abs(q[0]-x0)<.01][0],[q for q in bien if abs(q[0]-x1)<.01][0];py0,py1=[q for q in bien if abs(q[1]-y0)<.01][0],[q for q in bien if abs(q[1]-y1)<.01][0]
    ks+=[(px0,px1,yb,0),(py0,py1,xl,90)]
    for a,b,w,h,R in khoet: ks+=[((0,b),(a,b),b+h*.5,0),((a,b+h),(a+w,b+h),b+h+55,0),((a,0),(a,b),a-60,90),((a,b),(a,b+h),a-60,90)]
    sl=[]                                             # スリット: hai nếp của L và R (gập sau), theo lá của B/T ở góc đó
    if cua: sl=[((a.x,a.y),(b.x,b.y)) for a,b in xe]
    for k in '' if cua else 'LR':
        for kk,y_ in(('B',0),('T',1)):
            c=canh[kk];S=slit_dai(c.la[0]) if c.la and c.la[1]>0 and canh[k].la and canh[k].la[1]>0 and c.la[4 if k=='L' else 5] else 0
            if not S: continue
            T=max(q[2] for q in canh[k].f)-n;a=canh[k].a[1 if y_ else 0]
            for d in(-n/2,T-n/2): X=-d if k=='L' else W+d;y=lambda q:H-q if y_ else q;sl.append(((X,y(a if d<0 else max(a,cs-T+n+d))),(X,y((a if d<0 else max(a,cs-T+n+d))+S)))+(((X-10,y(a+S+15)-(30 if y_ else 0)),) if d<0 else ()))
    cv={k:[max(q[2] for q in c.f)]+([c.la[0]*c.la[1]] if c.la else [])+([c.them] if c.them else []) for k,c in canh.items()}
    p=C.tudo(0,bien,1,t=t,mat=con.mat,nm=ten,nep=nz,holes=hs+FH,slit_net=sl,kt=ks,khoet=list(khoet),canh=cv,mat_ngoai=(W,H),tu_cat=True,ghi_en={k:c.ghi_en for k,c in canh.items() if c.ghi_en},dai_nep=dn,yk=list(yk),chu=[(f'4-R{R:g}',a+w+20,b+h+15) for a,b,w,h,R in khoet])
    con.lo+=[(x+a,z+b) for a,b,_ in hs]
    return con.them(p,M.translate((x,0,z)),ten,f'{W:g} × {H:g} × {max(q[2] for c in canh.values() for q in c.f):g}',tam or (x+W/2,z+H/2),[(m,(x+a,t,z+b),Y) for a,b,m in wn],ex)
def box_r(w,h,R,d):
    from khoi import arc;return poly(arc(R,R,R,180,270)+arc(w-R,R,R,270,360)+arc(w-R,h-R,R,0,90)+arc(R,h-R,R,90,180),d)
def tam_phang(con,bien,t,o,U,V,ten,size=None,holes=(),wn=(),tam=None,mat='SS400',kt=(),chu=(),cung=(),yk=(),kind='sheet',ex=(0,.5,0),**k):
    """tấm phẳng bất kỳ: bien = đa giác (u,v) nhìn MẶT NGOÀI; đặt tại gốc o, trục U,V; bề dày đi về phía -(U x V). holes (u,v,d), wn (u,v,M)"""
    hs=list(holes)+[(a,b,WN[m]) for a,b,m in wn];U,V=np.array(U,float),np.array(V,float);w=np.cross(U,V);m=poly(bien,t).translate((0,0,-t))
    for a,b,d in hs: m-=cyl(a,b,d,-t-1,t+2)
    x=[q[0] for q in bien];y=[q[1] for q in bien];W,H=rd(max(x)-min(x)),rd(max(y)-min(y));cn=len(bien)==4 and len(set(map(rd,x)))==2 and len(set(map(rd,y)))==2
    p=C.tam(0,W,H,1,t=t,mat=mat,holes=hs,nm=ten,yk=list(yk)) if cn else C.tudo(0,bien,1,t=t,mat=mat,nm=ten,holes=hs,kt=list(kt) or [((min(x),min(y)),(max(x),min(y)),min(y)-70,0),((min(x),min(y)),(min(x),max(y)),min(x)-75,90)],chu=list(chu),cung=list(cung),yk=list(yk))
    o=np.array(o,float);g=lambda a,b:o+U*a+V*b
    if abs(w[1])>.9: con.lo+=[(g(a,b)[0],g(a,b)[2]) for a,b,_ in hs]
    c=g((max(x)+min(x))/2,(max(y)+min(y))/2);return con.them(p,frame(m,o,U,V,w),ten,size or f'{W:g} × {H:g} × t{t:g}',tam or (c[0],c[2]),[(m_,tuple(g(a,b)-w*t),tuple(-w)) for a,b,m_ in wn],ex,kind,**k)
def thep(con,m,ten,size,tam,ex=(0,0,0),**k):
    """thép hình: chỉ có trong 3D, không trải"""
    return con.them(None,m,ten,size,tam,ex=ex,kind='steel',**k)
def chan_jis(H,B,t1,t2,r1,r2):
    """mặt cắt thép C JIS (dốc trong 5 độ): (ngang 0..H, sâu 0..B), lưng ở sâu 0. Trả đa giác và hàm bề dày cánh tại độ sâu y"""
    s=math.tan(math.radians(5));g=lambda y:t2-(y-(t1+(B-t1)/2))*s;rad=math.radians;q=[]
    # góc trong r1 giữa bụng và cánh, góc mũi r2
    f1=lambda y:y;cy=t1+r1;n_=math.cos(rad(5));cx=g(cy)+r1/n_            # tâm r1: cách mặt dốc r1
    a=[(cx+r1*math.cos(rad(v)),cy+r1*math.sin(rad(v))) for v in np.linspace(270,175,8)]
    ey=B-r2;ex=g(ey)-r2/n_;b=[(ex+r2*math.cos(rad(v)),ey+r2*math.sin(rad(v))) for v in np.linspace(-5,90,8)]
    half=a+b+[(0,B),(0,0)];return [(x,y) for x,y in half]+[(H-x,y) for x,y in half[::-1]],g
