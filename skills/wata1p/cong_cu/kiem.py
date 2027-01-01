"""kiem.py <việc> <đọc_ngược.dxf> <ra.dxf.hang.json>: đọc lại DWG đã giao, đối chiếu với chitiet.py, số vòng 符号, mô hình 3D và lỗ trên bản khách."""
import sys,math,json,re
from collections import Counter,defaultdict
import ezdxf,numpy as np,doc
V=doc.dat(sys.argv[1]);sys.path.insert(0,str(V))
from chitiet_lib import N,code,r4
import chitiet as CT
from chitiet import F,M
d=ezdxf.readfile(sys.argv[2]);m=d.modelspace();H=json.load(open(sys.argv[3]));un=lambda s:re.sub(r'\\U\+([0-9A-F]{4})',lambda q:chr(int(q[1],16)),s)
ok=bad=0;canh=[]
def rep(c,*t):
    global ok,bad
    if c: ok+=1
    else: bad+=1;print('SAI',*t)
near=lambda a,b,e=.3:len(a)==len(b) and all(min((math.dist(p,q) for q in b),default=9)<e for p in a)
G=[e for e in m if e.dxf.layer=='0' and e.dxf.color==3 and e.dxftype() in('LINE','CIRCLE','ARC')]
Tx=[(un(e.dxf.text),e.dxf.insert,e) for e in m.query('TEXT')];lab=Counter(s for s,_,e in Tx if e.dxf.layer=='_8-9_文字')
qty={};P={};LO={};per=defaultdict(Counter)
for ti,to,nm,ps in F:
    for p in ps:
        c=code(ti,p);rep(c not in P,c,'trùng mã');P[c]=p;qty[c]=p['qty'];per[to][p['no']]+=p['qty'];fx,y0,y1=H['hang'][c]
        rep(lab[c]>=1,c,'thiếu chữ mã');lx=fx+H['LX']
        xy=lambda e:(e.dxf.start.x,e.dxf.start.y) if e.dxftype()=='LINE' else (e.dxf.center.x,e.dxf.center.y)
        g=[e for e in G if fx<xy(e)[0]<lx-20 and y0-1<=xy(e)[1]<=y1+1];ls=[e for e in g if e.dxftype()=='LINE'];cc=[e for e in g if e.dxftype()=='CIRCLE']
        nd=Counter((round(q.x,1),round(q.y,1)) for e in ls for q in(e.dxf.start,e.dxf.end))+Counter((round(q.x,1),round(q.y,1)) for e in g if e.dxftype()=='ARC' for q in(e.start_point,e.end_point));rep(ls and all(v==2 for v in nd.values()),c,'biên dạng hở hoặc chồng nét')
        if not ls: continue
        x=[q.x for e in ls for q in(e.dxf.start,e.dxf.end)];y=[q.y for e in ls for q in(e.dxf.start,e.dxf.end)];w,h=max(x)-min(x),max(y)-min(y);rep(abs(h-p['cut'][0])<.06 and abs(w-p['cut'][1])<.06,c,'khổ',round(w,2),round(h,2),'khai',p['cut'])
        dm=[e.dxf.actual_measurement for e in m.query('DIMENSION') if fx<e.dxf.defpoint.x<lx and y0-25<=e.dxf.defpoint.y<=y1+25]
        for q in(w,h): rep(any(abs(q-z)<.06 for z in dm),c,'không có kích thước tổng',round(q,2))
        so=[float(s) for s,q,e in Tx if e.dxf.layer=='0' and lx+800<q.x<fx+H['W'] and y0-40<=q.y<=y1+40 and re.fullmatch(r'[\d.]+',s)]     # chữ số trên 曲げ図
        if p['k']=='panel': rep(sorted(so)==sorted([p['W'],p['H']]+[p['f']]*4+(list(r4(p['r'])) if p['r'] else [])),c,'曲げ図',so)
        elif p['k']=='gap':
            an=p.get('ang') or [90]*(len(p['segs'])-1);s=sum(so)-sum(N[p['t']]*(180-a)/90 for a in an);rep(abs(s-h)<.06,c,'Σ曲げ図 - Σ伸び =',s,'khổ',h)
        LO[c]=[(e.dxf.center.x-min(x),max(y)-e.dxf.center.y,2*e.dxf.radius) for e in cc];rep(len(cc)==len(p.get('holes',()))+len(p.get('fh',())),c,'số lỗ')
        for a,b,D in LO[c]: rep(all(-.01<=v for v in(a-D/2,w-a-D/2,b-D/2,h-b-D/2)),c,'lỗ ra ngoài mép')
# số vòng trên bản khách x số bộ = số lượng
for to,q in per.items():
    k=getattr(CT,'DEM',{}).get(to,1);cn=Counter()
    for no,_,_,ex in M.get(to,[]):
        if no in getattr(CT,'VONG_THEP',{}).get(to,()): continue      # thép hình: có vòng, không trải
        cn[no]+=int(ex[1:]) if ex[1:].isdigit() else 1
    if not k: canh.append(f'{to}: DEM=0, tự đếm vòng {dict(cn)} với số lượng {dict(q)}');continue
    if len([1 for f in F if f[1]==to])>1: q=Counter({a:max(p['qty'] for f in F if f[1]==to for p in f[3] if p['no']==a) for a in q})   # L/R chung một tờ
    rep({a:b*k for a,b in cn.items()}==dict(q),to,'số vòng',dict(cn),'x',k,'khác số lượng',dict(q))
# 3D: cùng mã, cùng số lượng, cùng kích thước ngoài
J=V/'web/data/model.json'
if J.exists():
    J=json.loads(J.read_text());mp=getattr(CT,'MA3D',{});cn=Counter();kt={}
    for p in J['parts']:
        if p['kind']=='wn': continue
        c=mp.get(p['id'],p['id']);c=c.get(p['g']) if isinstance(c,dict) else c;cn[c]+=1;v=np.array(J['meshes'][p['mesh']][0]).reshape(-1,3);kt.setdefault(c,v.max(0)-v.min(0))
    kh=getattr(CT,'KHONG_TRAI',())                       # thép hình và chi tiết chỉ có trong 3D
    for c in cn:
        if c not in P and c not in kh: rep(False,'3D có',c,'nhưng tenkai không có (khai KHONG_TRAI nếu là thép hình)')
    for c,p in P.items():
        n=qty[c]*getattr(CT,'SO_TAM_3D',{}).get(c,1);rep(cn[c]==n,c,'3D có',cn[c],'cái, tenkai',n)
        if c in kt:
            for z in((p['W'],p['H'],p['f']) if p['k']=='panel' else (p['L'],) if p['k']=='gap' else (p['W'],p['H']) if p['k']=='tam' else ()): rep(any(abs(z-u)<1.05 for u in kt[c]),c,'kích thước 3D',np.round(kt[c],1),'thiếu',z)
else: canh.append('chưa có mô hình 3D để đối chiếu')
# lỗ so với tâm vòng tròn trên bản khách: LO_KHACH={mã:(tờ,(X trái,Y trên) của mặt tấm theo tọa độ bản vẽ, tỉ lệ, soi gương)}
lk=getattr(CT,'LO_KHACH',{})
for c,(to,(X,Y),k,mir) in lk.items():
    p=P[c];a={(round((e.dxf.center.x-X)/k,2),round((Y-e.dxf.center.y)/k,2)) for e in doc.load(to)[1] if e.dxftype()=='CIRCLE'};a=[q for q in a if .5<q[0]<p['W']-.5 and .5<q[1]<p['H']-.5]
    q=r4(p['r'] or 0) if p['k']=='panel' else 0;bx,by=(0,0) if p['k']!='panel' else (p['f']+q[3]-2*N[p['t']],p['f']+q[2]-2*N[p['t']]) if p['r'] else (p['f']-N[p['t']],)*2;h=[(x-bx,y-by) for x,y,_ in LO[c] if 0<x-bx<p['W'] and 0<y-by<p['H']]   # lỗ trên mép (fh) nằm ở hình chiếu khác, phải tự so
    if mir: a=[(p['W']-x,y) for x,y in a]
    rep(near(h,a) if len(a)==len(h) else all(min((math.dist(q,z) for z in a),default=9)<.3 for q in h) ,c,'lỗ',h,'bản khách',a)
    if len(a)!=len(h): canh.append(f'{c}: bản khách có {len(a)} vòng tròn trong mặt tấm, tenkai {len(h)} lỗ')
thieu=[c for c in P if LO.get(c) and P[c]['k'] in('panel','tam') and c not in lk]
if thieu and not hasattr(CT,'CON'): canh.append(f'chưa so lỗ với bản khách (LO_KHACH): {thieu}')
for q in canh: print('CẢNH BÁO',q)
print(len(P),'mã,',sum(qty.values()),'tấm | đúng',ok,'sai',bad);sys.exit(bool(bad))
