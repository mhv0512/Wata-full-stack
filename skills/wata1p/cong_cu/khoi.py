"""khoi.py: khối tôn để dựng 3D lắp thử. Trục: x ngang, y sâu (0 = mặt trước), z cao, mm.
mo_hinh.py của từng việc: from khoi import *; gọi add(...) cho từng chi tiết; cuối file: xuat().
Chạy: python3 mo_hinh.py  (trong thư mục việc) -> web/data/model.json, in va chạm."""
import numpy as np, json, math, itertools, sys
from pathlib import Path
from manifold3d import Manifold, CrossSection, Mesh
SK={1.6:.2,2.3:.2,3.2:.3,4.5:.3}               # sukima góc gấp. Người dùng cho t2.3 và t3.2; t1.6, t4.5 là suy ra (要確認)
TT={1.6:(.5,1.8),2.3:(1,2.5),3.2:(1.5,3.5),4.5:(2,5)}  # thò, thụt ở góc hộp (bảng viết tay thothut_sukima.jpg)
WN={4:7,5:7,6:9,8:11,10:13,12:15,16:19,20:24,24:28}   # lỗ trên tôn cho đai ốc hàn
NUT={4:(7,3.2),5:(8,4),6:(10,5),8:(13,6.5),10:(17,8),12:(19,10),16:(24,13),20:(30,16),24:(36,18)}   # đối cạnh, cao: chỉ để mô phỏng
def box(x0,x1,y0,y1,z0,z1): return Manifold.cube([x1-x0,y1-y0,z1-z0]).translate([x0,y0,z0])
def poly(pts,h):                               # đùn đa giác (u,v) theo w
    p=np.array(pts,float); a=sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))
    return CrossSection([p[::-1] if a<0 else p]).extrude(h)
def cyl(u,v,d,w0=-60,w1=120): return Manifold.cylinder(w1-w0,d/2,d/2,40).translate([u,v,w0])
def frame(m,o,U,V,W,guong=False):                          # đặt khối: gốc o, trục u v w của khối theo U V W (phải là hệ thuận)
    A=np.array([U,V,W],float); assert guong or np.linalg.det(A)>.99,'hệ trục ngược tay: chi tiết sẽ bị soi gương (cố ý thì guong=True)'
    return m.transform(np.array([[U[i],V[i],W[i],o[i]] for i in range(3)],float))
def tray(W,H,t=2.3,f=50,r=20,holes=(),sk=None,fh=()):
    """tấm hộp: mặt ngoài w=0, mép gập f vào trong, 返り r (0 = không có; hoặc (v=0, u=W, v=H, u=0) từng cạnh). holes: (u,v,đường kính).
    fh: (vị trí u hoặc v, khoảng từ mặt ngoài, đường kính, cạnh) với cạnh 'B' v=0, 'R' u=W, 'T' v=H, 'L' u=0"""
    a,b=TT[t]; m=box(0,W,0,H,0,t)
    m+=box(a,W-a,0,t,0,f)+box(a,W-a,H-t,H,0,f)+box(0,t,b,H-b,0,f)+box(W-t,W,b,H-b,0,f)
    if r:
        c=(SK[t] if sk is None else sk)/math.sqrt(2)      # khe đo vuông góc đường vát 45 độ, đều suốt chiều dài
        B,R,T_,L=(r,)*4 if isinstance(r,(int,float)) else r;s=SK[t] if sk is None else sk
        def dau(q,ro,rn):                                  # biên lá ở một góc: (dọc mép, sâu vào). Lá dài hơn lá bên cạnh thì vát 45 độ rồi đi thẳng, cách đầu lá kia đúng sukima
            return [(q,0),(q,q-c)]+([(ro+c,ro)] if ro+c<=rn+s else [(rn+s,rn+s-c),(rn+s,ro)])
        def la(D,q,ro,n0,n1): return dau(q,ro,n0)+[(D-x,y) for x,y in dau(q,ro,n1)][::-1]
        for p in (la(W,a,B,L,R),[(x,H-y) for x,y in la(W,a,T_,L,R)],[(y,x) for x,y in la(H,b,L,B,T_)],[(W-y,x) for x,y in la(H,b,R,B,T_)]):
            m+=poly(p,t).translate([0,0,f-t])
    for u,v,d in holes: m-=cyl(u,v,d,-1,t+1)
    for q,g,d,*e in fh:
        o,V_=dict(B=((q,-1,g),(0,1,0)),T=((q,H+1,g),(0,-1,0)),L=((-1,q,g),(1,0,0)),R=((W+1,q,g),(-1,0,0)))[e[0] if e else 'B']
        m-=Manifold.cylinder(t+2,d/2,d/2,40).transform(np.array([[((1,0,0) if V_[1] else (0,1,0))[i],(0,0,1)[i],V_[i],o[i]] for i in range(3)],float))
    return m
def gap(segs,L,t,ang=None,up=None):
    """thanh gập bất kỳ (kích thước NGOÀI), chạy dài L theo w. segs: các đoạn; ang: góc trong tại từng nếp (90 mặc định);
    up: +1/-1 chiều gập từng nếp. Mặt ngoài đi qua (0,0) theo +u. Trả (khối, điểm mặt ngoài)"""
    n=len(segs)-1; ang=ang or [90]*n; up=up or [1]*n
    if len(set(up))==1: d=[0]*n                # mọi nếp cùng chiều: đường khai báo là mặt ngoài
    else: raise ValueError('gập hai chiều: tự dựng bằng poly()')
    P=[(0.,0.)];h=0.
    for i,s in enumerate(segs):
        P.append((P[-1][0]+s*math.cos(h),P[-1][1]+s*math.sin(h)))
        if i<n: h+=up[i]*math.radians(180-ang[i])
    q=[];s=up[0] if n else 1;hs=[math.atan2(b[1]-a[1],b[0]-a[0]) for a,b in zip(P,P[1:])]
    for i,p in enumerate(P):                   # đường trong: dời t về phía lòng, giao nhau ở phân giác
        if i in(0,len(P)-1): k=hs[0 if i==0 else -1];q.append((p[0]-s*t*math.sin(k),p[1]+s*t*math.cos(k)))
        else:
            a,b=hs[i-1],hs[i];m=(a+b)/2;l=t/math.cos((b-a)/2);q.append((p[0]-s*l*math.sin(m),p[1]+s*l*math.cos(m)))
    return poly(P+q[::-1],L),P
def Lbar(axis,a,b,c0,c1,web,t=2.3,h=47.5,z=50.0):
    """補強 L trong tấm sâu z: cánh c0..c1 phẳng với miệng, bụng cao h ở phía 'lo' hoặc 'hi'; mỗi đầu trừ 0.5"""
    a+=.5;b-=.5
    bx=lambda p,q,w0,w1: box(a,b,p,q,w0,w1) if axis=='u' else box(p,q,a,b,w0,w1)
    return bx(c0,c1,z-t,z)+(bx(c0,c0+t,z-h,z) if web=='lo' else bx(c1-t,c1,z-h,z))
def Cbar(axis,a,b,c0,w=50,t=2.3,h=47.5,z=50.0): return Lbar(axis,a,b,c0,c0+w,'lo',t,h,z)+Lbar(axis,a,b,c0,c0+w,'hi',t,h,z)
def arc(cx,cy,r,a0,a1,n=6): return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def angle(L,A=50,B=50,t=6,r1=6.5,r2=4.5):       # thép V, góc tại (0,0), chạy theo w (mặc định L50x50x6 JIS)
    return poly([(0,0),(A,0)]+arc(A-r2,t-r2,r2,0,90)+arc(t+r1,t+r1,r1,270,180)+arc(t-r2,B-r2,r2,0,90)+[(0,B)],L)
def chan(L,H=75,B=40,t1=5,t2=7):               # thép C, lưng ở v=0, dốc trong 5 độ
    s=math.tan(math.radians(5));h=H/2;t0=t2+B/2*s;te=t2-B/2*s
    return poly([(-h,0),(h,0),(h,B),(h-te,B),(h-t0+t1*s,t1),(-h+t0-t1*s,t1),(-h+te,B),(-h,B)],L)
def nut(d,u,v,w0):
    af,h=NUT[d];R=af/math.sqrt(3)
    return (Manifold.cylinder(h,R,R,6)-Manifold.cylinder(h+2,d/2,d/2,24).translate([0,0,-1])).translate([u,v,w0])
parts=[]
def add(id,name,g,m,mat,size,blank='—',bends=0,ex=(0,0,0),kind='sheet',off=(0,0,0),src=''):
    """id = mã như trong tenkai; name = 'Tên' hoặc 'Tên — cột 1, lá 2' / 'Tên (trái)' cho từng cái giống nhau; g = mã cụm trong trang.json;
    kind: sheet | steel (thép hình, tấm dày) | perf (パンチング) | wn (đai ốc hàn); ex = hướng tách rời; src = khóa tờ bản vẽ"""
    parts.append(dict(id=str(id),name=name,g=str(g),m=m,mat=mat,size=size,blank=blank,bends=bends,ex=ex,kind=kind,off=off,src=src))
def xuat(viec='.'):
    out=Path(viec)/'web/data';out.mkdir(parents=True,exist_ok=True)
    for p in parts:
        assert not p['m'].is_empty(),p['id'];p['w']=p['m'].translate(p['off']);p['bb']=p['w'].bounding_box()
    b=np.array([p['bb'] for p in parts if p['kind']!='wn']);print('khung bao',b[:,:3].min(0),b[:,3:].max(0),'chi tiết',len(parts))
    clash=[]
    for i,j in itertools.combinations(range(len(parts)),2):
        A,B=parts[i]['bb'],parts[j]['bb']
        if any(A[k]>=B[k+3]-1e-3 or B[k]>=A[k+3]-1e-3 for k in range(3)): continue
        x=parts[i]['w']^parts[j]['w'];v=x.volume()
        if v>.5:
            bb=x.bounding_box();clash.append((i,j,v,list(bb)));print('VA CHẠM',parts[i]['id'],parts[i]['name'],'|',parts[j]['id'],parts[j]['name'],round(v,1),'mm3 tại',np.round(bb,1))
    print('va chạm',len(clash));meshes=[];mid={};inst=[]
    for p in parts:
        k=id(p['m'])
        if k not in mid:
            me=p['m'].to_mesh();mid[k]=len(meshes);meshes.append([np.round(me.vert_properties[:,:3],3).ravel().tolist(),me.tri_verts.ravel().tolist()])
        inst.append({q:p[q] for q in('id','name','g','mat','size','blank','bends','ex','kind','off','src')}|{'mesh':mid[k],'t':round(2*p['m'].volume()/max(p['m'].surface_area(),1e-9),2)})
    json.dump({'meshes':meshes,'parts':inst,'clash':clash},open(out/'model.json','w'),separators=(',',':'),ensure_ascii=False)
