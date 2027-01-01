"""tenkai.py <việc> <ra.dxf>: chitiet.py -> 展開図 DXF R2000 đúng nét mẫu Watanabe. Chữ đỏ tiếng Việt; VN=0 nếu cần tiếng Nhật.
Đổi ra DWG bằng ra_dwg.py. Các loại chi tiết (k) xem chitiet_lib.py."""
import sys,math,os,json
from pathlib import Path
import doc
V_=doc.dat(sys.argv[1]);sys.path.insert(0,str(V_))
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from chitiet_lib import N,TT,SK,code,cap_gap,slit_dai,r4
from chitiet import MA,TEN,F,M,NOTE
import chitiet as CT
SL=getattr(CT,'NOTE_VN',{});NAT=getattr(CT,'NOTE_AT',{});MR=getattr(CT,'R',11)
OUT=sys.argv[2]
d=ezdxf.new('R2000');d.encoding='cp932';d.header['$DWGCODEPAGE']='ANSI_932'
d.header['$LTSCALE']=2.0;d.header['$INSUNITS']=4;d.header['$MEASUREMENT']=1
LT8='_8-9_文字'
VN=os.environ.get('VN','1')=='1'   # chữ đỏ bằng tiếng Việt (style VN = Arial)
def lay(n,c): d.layers.add(n,color=c) if n not in d.layers else None
d.layers.get('0').dxf.color=3
lay('SUNPO',3);lay(LT8,7);lay('1',7);lay('KYAKU',7);lay('FUGO',1);lay('Defpoints',7)
d.linetypes.add('DOT',[2.5,0.625,-1.875],description='. . . . .')
d.linetypes.add('PHAS',[15.0,10.0,-1.0,1.0,-1.0,1.0,-1.0],description='____ _ _ ____')
s=d.styles.get('Standard');s.dxf.font='MS PMincho.ttf';s.dxf.width=0.8
s.set_extended_font_data('MS PMincho')
s=d.styles.add('SIMP',font='romans.shx');s.dxf.bigfont='extfont.shx';s.dxf.width=0.7
s=d.styles.add('KYAKU',font='msgothic.ttc');s.set_extended_font_data('MS Gothic')
if VN: s=d.styles.add('VN',font='arial.ttf');s.set_extended_font_data('Arial')
b=d.blocks.new('_OPEN30')
for q in((-1,.26794919),(-1,-.26794919),(-1,0)): b.add_line((0,0),q,dxfattribs=dict(layer='0',color=0,linetype='BYBLOCK'))
ds=d.dimstyles.new('S10',dxfattribs=dict(dimscale=10,dimasz=2,dimexo=.6,dimdli=6,dimexe=.5,dimtih=0,dimtoh=0,dimtad=1,dimzin=8,dimtxt=3,dimcen=.09,dimlfac=1,dimgap=.5,dimtofl=1,dimclrd=4,dimclre=4,dimclrt=4,dimdec=1,dimtdec=1,dimlunit=2,dimdsep=46,dimatfit=3,dimtxsty='SIMP',dimblk='_OPEN30',dimldrblk='_OPEN30'))
d.header['$DIMSTYLE']='S10'
m=d.modelspace()
class V:
    """vẽ với gốc dời (ox,oy)"""
    def __init__(s,ox,oy): s.o=(ox,oy);s.b=[1e9,1e9,-1e9,-1e9]
    def p(s,x,y): return (s.o[0]+x,s.o[1]+y)
    def g(s,x,y): s.b=[min(s.b[0],x),min(s.b[1],y),max(s.b[2],x),max(s.b[3],y)]
    def ln(s,a,b,c=3,lt=None,layer='0',lts=1): 
        s.g(*a);s.g(*b)
        at=dict(layer=layer,color=c)
        if lt: at['linetype']=lt
        if lts!=1: at['ltscale']=lts
        m.add_line(s.p(*a),s.p(*b),dxfattribs=at)
    def poly(s,pts,close=True):
        for a,b in zip(pts,pts[1:]+(pts[:1] if close else [])): s.ln(a,b)
    def dot(s,a,b): s.ln(a,b,7,'DOT',lts=2)
    def phas(s,a,b): s.ln(a,b,4,'PHAS')
    def circ(s,x,y,dia): m.add_circle(s.p(x,y),dia/2,dxfattribs=dict(layer='0',color=3))
    def tx(s,t,x,y,h=50,c=7,layer='0',al=TA.BOTTOM_CENTER,w=None,st='Standard'):
        e=m.add_text(t,height=h,dxfattribs=dict(layer=layer,color=c,style=st,**({'width':w} if w else {})));e.set_placement(s.p(x,y),align=al)
        n=sum(1 if ord(q)<256 else 2 for q in t)*h*.42;s.g(x,y+h)
        s.g(x+(n if al==TA.BOTTOM_LEFT else n/2),y)
    def dim(s,p1,p2,pos,ang,side=1,small=None):
        """kích thước thẳng: ang 0 ngang (pos=y), 90 dọc (pos=x). side: chữ nhỏ thò về phía +1/-1"""
        i=0 if ang==0 else 1
        a,b=(p1,p2) if p1[i]<=p2[i] else (p2,p1)
        L=b[i]-a[i];t=('%.1f'%L).rstrip('0').rstrip('.');w=sum(9 if q=='.' else 22 for q in t)
        X=lambda u,v:s.p(u,v) if ang==0 else s.p(v,u)      # u dọc theo kích thước, v vuông góc (toạ độ pos)
        up=20 if ang==0 else -20
        B=d.blocks.new_anonymous_block('D');A=dict(layer='SUNPO',color=4,lineweight=-2)
        def bl(u1,v1,u2,v2): B.add_line(X(u1,v1),X(u2,v2),dxfattribs=A);
        def ex(q):
            v=q[1-i];sg=1 if pos>=v else -1
            if abs(pos-v)>8: bl(q[i],v+6*sg,q[i],pos+5*sg)
        ex(a);ex(b)
        u0,u1=a[i],b[i];rot=0 if ang==0 else 90
        def ar(u,r): B.add_blockref('_OPEN30',X(u,pos),dxfattribs=dict(layer='SUNPO',color=4,linetype='Continuous',xscale=20,yscale=20,zscale=20,rotation=(rot+r)%360))
        user=0
        if L>=w+60:
            bl(u0+20,pos,u1-20,pos);ar(u0,180);ar(u1,0);tu=(u0+u1)/2
            ext=(u0,u1)
        else:
            bl(u0,pos,u1,pos);ar(u0,0);ar(u1,180)
            if L>=w+2: bl(u0-20,pos,u0-40,pos);bl(u1+20,pos,u1+40,pos);tu=(u0+u1)/2;ext=(u0-40,u1+40)
            elif side>0: bl(u0-20,pos,u0-40,pos);bl(u1+20,pos,u1+40+w,pos);tu=u1+40+w/2;user=128;ext=(u0-40,u1+40+w)
            else: bl(u1+20,pos,u1+40,pos);bl(u0-20,pos,u0-40-w,pos);tu=u0-40-w/2;user=128;ext=(u0-40-w,u1+40)
        for u in ext: s.g(*((u,pos+up) if ang==0 else (pos+up,u)))
        mid=X(tu,pos+up)
        B.add_mtext('\\A1;'+t,dxfattribs=dict(layer='SUNPO',color=4,style='SIMP',char_height=30,insert=mid,attachment_point=5,rotation=rot))
        for q in(X(a[i],a[1-i]),X(b[i],b[1-i]),X(u1,pos)): B.add_point(q,dxfattribs=dict(layer='Defpoints'))
        m.new_entity('DIMENSION',dict(layer='SUNPO',color=4,linetype='Continuous',geometry=B.name,dimstyle='S10',dimtype=32+user,attachment_point=5,
            defpoint=X(u1,pos),defpoint2=X(a[i],a[1-i]),defpoint3=X(b[i],b[1-i]),text_midpoint=mid,angle=rot,actual_measurement=L))
        return L
    def dia(s,x,y,D,th=35,ln=0):
        """kích thước đường kính kiểu bài mẫu"""
        t='%g'%D;w=24+22*len(t);c,n=math.cos(math.radians(th)),math.sin(math.radians(th));r=D/2
        X=lambda k,q=0:s.p(x+k*c-q*n,y+k*n+q*c)
        B=d.blocks.new_anonymous_block('D');A=dict(layer='SUNPO',color=4,lineweight=-2)
        e=r+25+ln+w
        for k1,k2 in((r+20,e),(-r-20,-r-40),(-r,r)): B.add_line(X(k1),X(k2),dxfattribs=A)
        for k,rr in((r,180),(-r,0)): B.add_blockref('_OPEN30',X(k),dxfattribs=dict(layer='SUNPO',color=4,linetype='Continuous',xscale=20,yscale=20,zscale=20,rotation=(th+rr)%360))
        mid=X(e-w/2,20);rt=th if -90<th<=90 else th-180
        if rt!=th: mid=X(e-w/2,-20)
        B.add_mtext('\\A1;\\U+2205'+t,dxfattribs=dict(layer='SUNPO',color=4,style='SIMP',char_height=30,insert=mid,attachment_point=5,rotation=rt))
        for k in(r,-r): B.add_point(X(k),dxfattribs=dict(layer='Defpoints'))
        m.new_entity('DIMENSION',dict(layer='SUNPO',color=4,linetype='Continuous',geometry=B.name,dimstyle='S10',dimtype=3+32+128,attachment_point=5,
            defpoint=X(r),defpoint4=X(-r),text_midpoint=mid,actual_measurement=D,leader_length=0))
        s.g(x+e*c,y+e*n)
def panel(v,p):
    W,H,t=p['W'],p['H'],p['t'];J=p['joint'];n=N[t];F_=p['f'];th,c=TT[t];T=F_-n;rr=r4(p['r']) if p['r'] else (0,)*4
    RB,RR,RT,RL=rr;EB,ER,ET,EL=[T+q-n if q else T for q in rr]
    a={k:c if k in J else th for k in('BL','BR','TL','TR')}; cs=SK[t]/math.sqrt(2)   # khe sukima đo vuông góc đường 45 độ
    K=cs-T+n                                     # đường vát 45 độ: dọc mép = K + độ sâu khai triển
    def lx(y,q,rn): return max(q,min(K-y,rn+SK[t]))                 # biên lá tại cao độ y (âm, tính từ mặt gấp ngoài). Lá bên cạnh ngắn hơn: đi thẳng, cách đầu lá kia đúng sukima
    def goc(q,ro,E,rn):                          # các điểm ở một đầu mép: (dọc mép, sâu âm)
        if not ro: return [(q,c if q==th else c),(q,-E)]
        o=[(q,K-q)]
        return o+([(ro+cs,-E)] if ro+cs<=rn+SK[t] else [(rn+SK[t],K-rn-SK[t]),(rn+SK[t],-E)])
    if not p['r']:                            # mép gập đơn, không có 返り
        E=T;pts=[(a['BL'],c),(a['BL'],-E),(W-a['BR'],-E),(W-a['BR'],c),(W+E,c),(W+E,H-c),(W-a['TR'],H-c),(W-a['TR'],H+E),(a['TL'],H+E),(a['TL'],H-c),(-E,H-c),(-E,c)];tip=0
    else:
        pts=[(a['BL'],c)]+goc(a['BL'],RB,EB,RL)+[(W-x,y) for x,y in goc(a['BR'],RB,EB,RR)][::-1]+[(W-a['BR'],c)]
        pts+=[(W-y,x) for x,y in goc(c,RR,ER,RB)]+[(W-y,H-x) for x,y in goc(c,RR,ER,RT)][::-1]+[(W-a['TR'],H-c)]
        pts+=[(W-x,H-y) for x,y in goc(a['TR'],RT,ET,RR)]+[(x,H-y) for x,y in goc(a['TL'],RT,ET,RL)][::-1]+[(a['TL'],H-c)]
        pts+=[(y,H-x) for x,y in goc(c,RL,EL,RT)]+[(y,x) for x,y in goc(c,RL,EL,RB)][::-1]
    v.poly(pts)
    # đầu mép ngoài cùng của từng lá, để đặt chân kích thước đúng trên nét
    eB,eT=(lx(-EB,a['BL'],RL),lx(-ET,a['TL'],RL)) if p['r'] else (a['BL'],a['TL'])
    eL,eR=(lx(-EL,c,RB),lx(-ER,c,RB)) if p['r'] else (c,c)
    # đường gấp
    for s_,kl,kr,rn in((0,'BL','BR',RB),(1,'TL','TR',RT)):
        Y=lambda y:H-y if s_ else y
        v.dot((a[kl],Y(0)),(W-a[kr],Y(0)));v.dot((0,Y(n)),(W,Y(n)));v.phas((a[kl],Y(n/2)),(W-a[kr],Y(n/2)))
        X=lambda y:W-y if s_ else y
        v.dot((X(0),c),(X(0),H-c));v.dot((X(n),0),(X(n),H));v.phas((X(n/2),0),(X(n/2),H))
        if not p['r']: continue
        for y,f in((-T,v.dot),(-T+n,v.dot),(-T+n/2,v.phas)):
            f((lx(y,a[kl],RL),Y(y)),(W-lx(y,a[kr],RR),Y(y)));f((X(y),lx(y,c,RB)),(X(y),H-lx(y,c,RT)))
    for s_,rn in((0,RB),(1,RT)):       # スリット trên hai nếp của mép đứng (gập sau), từ mép biên vào trong, dài theo 返り của mép ngang ở góc đó
        S=p.get('slit') or slit_dai(rn)
        if not S: continue
        Y=lambda y:H-y if s_ else y
        for X_ in([n/2,-T+n/2,W-n/2,W+T-n/2] if p['r'] else [n/2,W-n/2]): v.ln((X_,Y(c)),(X_,Y(c+S)),2)
        for X_,k in((-EL/2,'L'),(W+ER/2,'R')):       # chữ tránh lỗ trên mép gần góc
            d_=c+S+15+(75 if any((q[3] if len(q)>3 else 'B')==k and abs((H-q[0] if s_ else q[0])-(c+S+30))<75 or (q[3] if len(q)>3 else 'B')==('T' if s_ else 'B') and (q[0] if k=='L' else W-q[0])<60 for q in p['fh']) else 0)
            v.tx('スリット',X_,H-d_-30 if s_ else d_,30,2)
    top=H+ET+60;lft=-EL-60;bot=-EB-60;rgt=W+ER
    hs=p['holes'];fh={k:sorted(q[:3] for q in p['fh'] if (q[3] if len(q)>3 else 'B')==k) for k in 'BRTL'}
    xs=sorted({h[0] for h in hs});ys=sorted({h[1] for h in hs})
    for x,y,D in hs: v.circ(x,y,D)
    PT=dict(B=lambda q,g:(q,n-g),T=lambda q,g:(q,H-n+g),L=lambda q,g:(n-g,q),R=lambda q,g:(W-n+g,q))
    for k,l in fh.items():
        for q,g,D in l: v.circ(*PT[k](q,g),D)
    def chuoi(q,pos,ang):
        for i,(u,w) in enumerate(zip(q,q[1:])): v.dim(u,w,pos,ang,side=-1 if i==0 else 1)
    # kích thước: trên = lỗ + mép, dưới = mặt + tổng, trái = mặt + tổng
    y1=bot-55
    if hs:
        dense=len(xs)>3
        yy=y1 if (dense or max(ys)<H/2) else top
        pick=(lambda x:min(h[1] for h in hs if h[0]==x)) if yy==y1 else (lambda x:max(h[1] for h in hs if h[0]==x))
        chuoi([(0.,c if yy==y1 else H-c)]+[(x,pick(x)) for x in xs]+[(W,c if yy==y1 else H-c)],yy,0)
        if yy==y1: y1-=75
        else: top+=75
    if fh['B']: chuoi([(0,c)]+[PT['B'](q,g) for q,g,D in fh['B']]+[(W,c)],y1,0);y1-=75
    if fh['T']: chuoi([(0,H-c)]+[PT['T'](q,g) for q,g,D in fh['T']]+[(W,H-c)],top,0)
    if p['r']:
        v.dim((-EL,eL),(-T+n,lx(-T+n,c,RB)),y1,0,side=-1);v.dim((W+T-n,lx(-T+n,c,RB)),(W+ER,eR),y1,0,side=1)
        y1-=65
    v.dim((-T,lx(-T,c,RB) if p['r'] else c),(n,0),y1,0);v.dim((W-n,0),(W+T,lx(-T,c,RB) if p['r'] else c),y1,0)
    y1-=60;v.dim((0,c),(W,c),y1,0);y1-=75;v.dim((-EL,eL),(W+ER,eR),y1,0)
    x1=lft
    if fh['L']: chuoi([(a['BL'],0)]+[PT['L'](q,g) for q,g,D in fh['L']]+[(a['TL'],H)],x1-20,90);x1-=95
    if p['r']: v.dim((eB,-EB),(a['BL'],-T+n),x1-55,90,side=-1);v.dim((a['TL'],H+T-n),(eT,H+ET),x1-55,90,side=1)
    v.dim((a['BL'],-T),(0,n),x1-110,90);v.dim((0,H-n),(a['TL'],H+T),x1-110,90)
    v.dim((a['BL'],0),(a['TL'],H),x1-185,90);v.dim((eB,-EB),(eT,H+ET),x1-260,90)
    x2=rgt+70
    if fh['R']: chuoi([(W-a['BR'],0)]+[PT['R'](q,g) for q,g,D in fh['R']]+[(W-a['TR'],H)],x2,90);x2+=95
    if hs:                                # cao độ lỗ: cột bên phải tấm
        xe=xs[-1] if len(ys)==1 else max(xs,key=lambda x:sum(h[0]==x for h in hs))
        chuoi([(W-1.,0.)]+[(xe,y) for y in ys]+[(W-1.,H)],x2,90)
    for k,l in fh.items():                # cách mặt ngoài: ghi ở lỗ giữa của từng nhóm
        if not l: continue
        for g in sorted({q[1] for q in l}):
            lg=[q for q in l if q[1]==g];q=lg[len(lg)//2][0];P_=PT[k](q,g);O=PT[k](q,0);I=PT[k](q,F_)
            if k in 'BT': v.dim(P_,(O[0]+.1,O[1]),q+90,90,side=1 if k=='B' else -1)
            else: v.dim(P_,(O[0],O[1]+.1),q+90,0,side=1 if k=='L' else -1)
    for x,y,D in hs: v.dia(x,y,D,215 if x>W-150 else 35)
    for k,l in fh.items():
        for q,g,D in l: v.dia(*PT[k](q,g),D,dict(B=145 if q>150 else 35,T=215 if q>150 else 325,L=35,R=145)[k])
    
def strip(v,p):
    """thanh chạy ngang dài L, gập theo segs (đáy = đoạn đầu). notch: ('L'|'R', rộng, None) cắt hết đoạn đầu ở một đầu; (tâm, rộng, sâu) khoét ở mép đoạn đầu"""
    Lx=p['L'];pr,B=cap_gap(p);nt=p.get('notch');h0=pr[0][0] if pr else B;s0,s1=0,Lx
    if not nt: v.poly([(0,0),(Lx,0),(Lx,B),(0,B)])
    elif nt[0]=='LR': s0,s1=nt[1],Lx-nt[1];v.poly([(s0,0),(s1,0),(s1,h0),(Lx,h0),(Lx,B),(0,B),(0,h0),(s0,h0)])
    elif nt[0]=='M': v.poly([(0,0),(nt[1],0),(nt[1],h0),(nt[2],h0),(nt[2],0),(Lx,0),(Lx,B),(0,B)])
    elif nt[0]=='L': s0=nt[1];v.poly([(nt[1],0),(Lx,0),(Lx,B),(0,B),(0,h0),(nt[1],h0)])
    elif nt[0]=='R': s1=Lx-nt[1];v.poly([(0,0),(Lx-nt[1],0),(Lx-nt[1],h0),(Lx,h0),(Lx,B),(0,B)])
    else:
        x0,x1=nt[0]-nt[1]/2,nt[0]+nt[1]/2;assert nt[2]<h0,'khoét chạm vùng gấp';v.poly([(0,0),(x0,0),(x0,nt[2]),(x1,nt[2]),(x1,0),(Lx,0),(Lx,B),(0,B)])
    for i,(a,b) in enumerate(pr):
        u,w=(s0,s1) if i==0 else(0,Lx)
        for u,w in ([(0,nt[1]),(nt[2],Lx)] if i==0 and nt and nt[0]=='M' else [(u,w)]): v.dot((u,a),(w,a));v.dot((u,b),(w,b));v.phas((u,(a+b)/2),(w,(a+b)/2))
        if i==0 and nt and nt[0]=='M':
            for X_ in nt[1:]: v.ln((X_,a),(X_,a+p.get('xe',b-a)),2)   # xe: nét vàng dài bằng độ dày
        if i==0 and (s0 or s1<Lx):
            for X_ in [q for q in(s0,s1) if 0<q<Lx]: v.ln((X_,a),(X_,b),2)   # nét vàng: đoạn đầu bị cắt, xẻ ngang vùng gấp DOT tới DOT
    v.dim((0,B),(Lx,B),B+70,0);v.dim((Lx,0),(Lx,B),Lx+80,90)
    sg=[(0 if i==0 else pr[i-1][0],pr[i][1] if i<len(pr) else B) for i in range(len(pr)+1)] if pr else []
    m_=len(sg)
    for i,(a,b) in enumerate(sg): v.dim((0,a),(0,b),(-125 if i==0 else -60) if m_==2 else -60-65*(i%2 if m_<4 else i),90,side=1 if i>=m_/2 else -1)
    if nt and nt[0]=='LR': v.dim((0,h0),(s0,0),-60,0,side=1);v.dim((s1,0),(Lx,h0),-60,0,side=-1)
    elif nt and nt[0]=='M': v.dim((0,0),(nt[1],0),-60,0,side=-1);v.dim((nt[1],0),(nt[2],0),-60,0);v.dim((nt[2],0),(Lx,0),-60,0)
    elif nt and nt[0]=='L': v.dim((0,h0),(nt[1],0),-60,0,side=1)
    elif nt and nt[0]=='R': v.dim((Lx-nt[1],0),(Lx,h0),-60,0,side=-1)
    elif nt:
        v.dim((0,0),(x0,0),-65,0);v.dim((x0,0),(x1,0),-65,0);v.dim((x1,0),(Lx,0),-65,0);v.dim((x1,0),(x1,nt[2]),x1+60,90,side=-1)
    lo(v,p.get('holes',()),Lx,B,-65 if not nt else -140)
def lo(v,hs,W,B,y0):
    """lỗ + kích thước định vị theo hàng và cột"""
    if not hs: return
    xs,ys=sorted({h[0] for h in hs}),sorted({h[1] for h in hs})
    for x,y,D in hs: v.circ(x,y,D);v.dia(x,y,D,215 if x>W-150 else 35)
    q=[(0,0)]+[(x,min(h[1] for h in hs if h[0]==x)) for x in xs]+[(W,0)]
    for i,(a,b) in enumerate(zip(q,q[1:])): v.dim(a,b,y0,0,side=-1 if i==0 else 1)
    q=[(W-1.,0)]+[(max(h[0] for h in hs if h[1]==y),y) for y in ys]+[(W-1.,B)]
    for i,(a,b) in enumerate(zip(q,q[1:])): v.dim(a,b,W+155,90,side=-1 if i==0 else 1)
def tudo(v,p):
    """hình tự do trong tọa độ khai triển: bien (đa giác), nep [(p1,p2[,伸び])] = đường TÂM nếp, slit, holes, kt [(p1,p2,vị trí,góc[,phía])]"""
    b_=[tuple(q) for q in p['bien']];tam=p.get('cung',())
    thuoc=lambda a,b:next((i for i,(x,y,R) in enumerate(tam) if abs(math.dist(a,(x,y))-R)<.02 and abs(math.dist(b,(x,y))-R)<.02 and math.dist(a,b)<R*.6),None)
    for a,b in zip(b_,b_[1:]+b_[:1]):
        if thuoc(a,b) is None: v.ln(a,b)
    for i,(x,y,R) in enumerate(tam):             # cạnh nằm trên vòng tròn khai trong cung: vẽ thành ARC thật
        e=[q for a,b in zip(b_,b_[1:]+b_[:1]) if thuoc(a,b)==i for q in(a,b)];ends=[q for q in dict.fromkeys(e) if e.count(q)==1];assert len(ends)==2,(i,len(ends))
        g=[math.degrees(math.atan2(q[1]-y,q[0]-x))%360 for q in ends];g=g if (g[1]-g[0])%360<180 else g[::-1];m.add_arc(v.p(x,y),R,g[0],g[1],dxfattribs=dict(layer='0',color=3))
    for x,y,w,h,R in p.get('khoet',()):          # lỗ chữ nhật góc R
        for a,b in(((x+R,y),(x+w-R,y)),((x+w,y+R),(x+w,y+h-R)),((x+w-R,y+h),(x+R,y+h)),((x,y+h-R),(x,y+R))): v.ln(a,b)
        for cx,cy,a0 in((x+R,y+R,180),(x+w-R,y+R,270),(x+w-R,y+h-R,0),(x+R,y+h-R,90)): m.add_arc(v.p(cx,cy),R,a0,a0+90,dxfattribs=dict(layer='0',color=3))
    if p.get('tu_cat'):                          # nếp khai là đường thẳng dài: tự cắt theo biên
        from shapely.geometry import Polygon,LineString
        g=Polygon(p['bien'])
        for a,b,n in p['nep']:
            l=math.dist(a,b);ux,uy=-(b[1]-a[1])/l*n/2,(b[0]-a[0])/l*n/2
            for k,f in((0,v.phas),(1,v.dot),(-1,v.dot)):
                q=g.buffer(.02).intersection(LineString([(a[0]+k*ux,a[1]+k*uy),(b[0]+k*ux,b[1]+k*uy)]))
                for z in getattr(q,'geoms',[q]):
                    if z.geom_type=='LineString' and z.length>1: z=list(z.coords);f(z[0],z[-1])
    for b in () if p.get('tu_cat') else p.get('nep',()):
        (x0,y0),(x1,y1)=b[:2];n=b[2] if len(b)>2 and b[2] else N[p['t']];l=math.dist(b[0],b[1]);ux,uy=-(y1-y0)/l*n/2,(x1-x0)/l*n/2
        k0,k1=b[3] if len(b)>3 else (0,0);dx,dy=(x1-x0)/l*n/2,(y1-y0)/l*n/2      # đầu nếp vát: dịch dọc nếp k0, k1 mm cho mỗi mm lệch ngang
        v.phas((x0,y0),(x1,y1))
        for s_ in(1,-1): v.dot((x0+s_*(ux+k0*dx),y0+s_*(uy+k0*dy)),(x1+s_*(ux+k1*dx),y1+s_*(uy+k1*dy)))
    for q in p.get('slit_net',()):
        v.ln(tuple(q[0]),tuple(q[1]),2)
        if len(q)>2: v.tx('スリット',*q[2],30,2)
    for x,y,D in p.get('holes',()): v.circ(x,y,D);v.dia(x,y,D,p.get('goc_lo',35))
    for q in p.get('kt',()): v.dim(tuple(q[0]),tuple(q[1]),q[2],q[3],side=q[4] if len(q)>4 else 1)
    for s_,x,y in p.get('chu',()): v.tx(s_,x,y,30,4,'SUNPO',TA.BOTTOM_LEFT)
def flat(v,p):
    k=p['k']
    if k=='panel': panel(v,p)
    elif k=='gap': strip(v,p)
    elif k=='tudo': tudo(v,p)
    elif k=='tam':
        W,H=p['W'],p['H'];v.poly([(0,0),(W,0),(W,H),(0,H)]);v.dim((0,H),(W,H),H+70,0);v.dim((0,0),(0,H),-70,90);lo(v,p.get('holes',()),W,H,-65)
    else: raise SystemExit(('loại lạ',k))
FL,LP=116.2,58
def tri(v,x,y,o):
    q=[(x-20,y+40),(x+20,y+40),(x,y)] if o=='d' else [(x-40,y+20),(x-40,y-20),(x,y)]
    for a,b in zip(q,q[1:]+q[:1]): v.ln(a,b,6)
def fold(v,p):
    """曲げ図, gốc = tâm"""
    k=p['k'];g='%g'
    if k=='panel':
        W,H=p['W'],p['H'];f_=g%p['f'];q4=r4(p['r'] or 0);w,h=(1130,693) if W>=H else (693,1130)
        if H<200:h=330
        if W<200:w=330
        v.ln((-w/2,0),(w/2,0));v.ln((0,-h/2),(0,h/2))
        for s in(-1,1):
            x=s*w/2;v.ln((x,0),(x,-FL));v.tx(f_,x+s*48,-85)
            y=s*h/2;v.ln((0,y),(FL,y));v.tx(f_,FL/2,y+(12 if s>0 else -65))
            if p['r']: v.ln((x,-FL),(x-s*LP,-FL));v.tx(g%q4[3 if s<0 else 1],x-s*36,-FL-62);v.ln((FL,y),(FL,y-s*LP));v.tx(g%q4[0 if s<0 else 2],FL+45,y-s*LP/2-25)
        tw=len(g%W)*21
        v.tx(g%W,-w/2+20+tw/2 if w<1000 else -374,15);tri(v,-w/2+tw+60 if w<1000 else -374+tw/2+45,14,'d')
        ty=h*.27 if h>400 else 105
        v.tx(g%H,-15-len(g%H)*11,ty+30);tri(v,-6,ty,'r');return
    if p.get('canh'):                            # tấm cạnh đặc biệt: mỗi cạnh [mép, lá (âm = gập ra ngoài), đoạn sau lá]
        W,H=p['mat_ngoai'];w,h=(1130,693) if W>=H else (693,1130)
        v.ln((-w/2,0),(w/2,0));v.ln((0,-h/2),(0,h/2))
        for k,(o,u,i_) in dict(L=((-w/2,0),(0,-1),(1,0)),R=((w/2,0),(0,-1),(-1,0)),B=((0,-h/2),(1,0),(0,1)),T=((0,h/2),(1,0),(0,-1))).items():
            c=p['canh'][k];A=lambda a,b:(o[0]+u[0]*a+i_[0]*b,o[1]+u[1]*a+i_[1]*b);v.ln(A(0,0),A(FL,0));q=A(FL/2,-45 if k in 'LR' else -30);v.tx(g%c[0],q[0],q[1]-25)
            if len(c)>1:
                e=LP if c[1]>0 else -LP*1.3;v.ln(A(FL,0),A(FL,e));q=A(FL+40,e/2);v.tx(g%abs(c[1]),q[0]+(25 if k in 'BT' else 0),q[1]-25)
                if len(c)>2: v.ln(A(FL,e),A(FL-50,e));q=A(FL-30,e-40);v.tx(g%c[2],q[0],q[1]-25)
                if k in p.get('ghi_en',{}): q=A(FL,e);m.add_circle(v.p(*q),20,dxfattribs=dict(layer='0',color=1));z=1 if q[0]>0 else -1;f=(q[0]+z*90,q[1]-110);v.ln((q[0]+z*13,q[1]-15),f,4);v.ln(f,(f[0]+z*260,f[1]),4);v.tx(p['ghi_en'][k],f[0]+z*130,f[1]+8,50,1)   # 伸び riêng của nếp này
        tw=len(g%W)*21;v.tx(g%W,-w/2+20+tw/2 if w<1000 else -374,15);tri(v,-w/2+tw+60 if w<1000 else -374+tw/2+45,14,'d');ty=h*.27;v.tx(g%H,-15-len(g%H)*11,ty+30);tri(v,-6,ty,'r');return
    # mặt cắt bất kỳ: segs + góc + chiều gập, vẽ mặt ngoài ở ngoài
    sg=p.get('segs')
    if not sg or len(sg)<2: return
    n=len(sg)-1;an=p.get('ang') or [90]*n;up=p.get('up') or [1]*n
    mx=max(sg);l=[252 if q>.99*mx else max(120*q/mx,70) for q in sg];P=[(0.,0.)];hd=[0.]
    for i in range(n): hd.append(hd[-1]+up[i]*math.radians(180-an[i]))
    j=max(range(n+1),key=lambda i:(sg[i],-abs(i-n/2)));j=1 if n==2 and sg[0]==sg[2] else j;      # C hai cánh bằng nhau: bụng dựng đứng, ▽ ở bụng như bài mẫu
    r0=(-math.pi/2 if up[0]>0 else math.pi/2)-hd[j];hd=[a+r0 for a in hd]
    for a,q in zip(hd,l): P.append((P[-1][0]+q*math.cos(a),P[-1][1]+q*math.sin(a)))
    cx,cy=(min(q[0] for q in P)+max(q[0] for q in P))/2,(min(q[1] for q in P)+max(q[1] for q in P))/2;P=[(x-cx,y-cy) for x,y in P];v.poly(P,False)
    for i,(a,b) in enumerate(zip(P,P[1:])):
        s=up[0] if i==0 else up[i-1];nx,ny=s*math.sin(hd[i]),-s*math.cos(hd[i]);t=g%sg[i];k_=22+abs(nx)*len(t)*11+abs(ny)*8
        v.tx(t,(a[0]+b[0])/2+nx*k_,(a[1]+b[1])/2+ny*k_-25)
        if i==j and up[0]==s:                      # ▽ ở mặt ngoài 表面
            m_=((a[0]*3+b[0])/4+nx*5,(a[1]*3+b[1])/4+ny*5);ex,ey=-ny*20,nx*20;q=[m_,(m_[0]+nx*40+ex,m_[1]+ny*40+ey),(m_[0]+nx*40-ex,m_[1]+ny*40-ey)]
            for a_,b_ in zip(q,q[1:]+q[:1]): v.ln(a_,b_,6)
    for i in range(n):
        if an[i]!=90:
            x,y=P[i+1];d_=math.hypot(x,y) or 1;v.tx('%g°'%an[i],x+x/d_*150,y+y/d_*110-20,40);v.tx('伸び%.3g'%(N[p['t']]*(180-an[i])/90),x+x/d_*150,y+y/d_*110-58,30,7,LT8)
W_=5996;LX=3371;FX=5080   # rộng khung mẫu; tự nới khi có tấm dài hơn 2800
def yk(v,x,y,r,t,tx,ty):
    m.add_circle(v.p(x,y),r,dxfattribs=dict(layer='0',color=1));st='VN' if VN else 'Standard'
    v.tx('Cần xác nhận lại' if VN else '要確認',tx,ty,50,1,LT8,TA.BOTTOM_LEFT,st=st)
    for k,l in enumerate(t.split('\n')): v.tx(l,tx,ty-65-60*k,40,1,LT8,TA.BOTTOM_LEFT,st=st)
def customer(i,ox,oytop):
    """bản khách + 符号 đỏ, dưới khung"""
    sd,es=doc.load(i);X0,_,X1,Y1=doc.khung(es);cw=W_-216;k=cw/(X1-X0);ox+=108
    q=lambda x,y:(ox+(x-X0)*k,oytop+(y-Y1)*k)
    gs=sd.header.get('$LTSCALE',1)
    def ltp(n):
        if n.upper() in('BYLAYER','CONTINUOUS','BYBLOCK'): return 'Continuous'
        if n not in d.linetypes and n in sd.linetypes:
            t=[(g.code,g.value) for g in sd.linetypes.get(n).pattern_tags.tags];pat=[b for a,b in t if a==49];tot=sum(abs(a) for a in pat)
            d.linetypes.add(n,[tot]+list(pat))
        return n
    for e in es:
        t=e.dxftype();A=dict(layer='KYAKU',color=doc.mau(sd,e) or 7)
        if t!='TEXT':
            lt=ltp(doc.kieu(sd,e));A['linetype']=lt
            if lt!='Continuous':A['ltscale']=e.dxf.get('ltscale',1)*gs*k/2
        if t=='LINE': m.add_line(q(e.dxf.start.x,e.dxf.start.y),q(e.dxf.end.x,e.dxf.end.y),dxfattribs=A)
        elif t=='CIRCLE': m.add_circle(q(e.dxf.center.x,e.dxf.center.y),e.dxf.radius*k,dxfattribs=A)
        elif t=='ARC': m.add_arc(q(e.dxf.center.x,e.dxf.center.y),e.dxf.radius*k,e.dxf.start_angle,e.dxf.end_angle,dxfattribs=A)
        elif t=='TEXT':
            A.update(style='KYAKU',rotation=e.dxf.rotation,width=e.dxf.get('width',1));x=m.add_text(e.dxf.text.replace('\n',' '),height=e.dxf.height*k,dxfattribs=A);x.dxf.insert=q(e.dxf.insert.x,e.dxf.insert.y)
    px=cw/1980;P=lambda a:(ox+a[0]*px,oytop-a[1]*px);r=MR*px
    for no,c,t,ex in M.get(i,[]):
        A=dict(layer='FUGO',color=1);C=P(c)
        m.add_circle(C,r,dxfattribs=A);m.add_text(str(no),height=r*1.2,dxfattribs=dict(A,style='Standard',width=.8)).set_placement(C,align=TA.MIDDLE_CENTER)
        if ex:m.add_text(ex,height=r*1.2,dxfattribs=dict(A,style='Standard',width=.8)).set_placement((C[0]+r*1.4,C[1]),align=TA.MIDDLE_LEFT)
        if t:
            T=P(t);L=math.dist(C,T);u=((T[0]-C[0])/L,(T[1]-C[1])/L);m.add_line((C[0]+u[0]*r,C[1]+u[1]*r),T,dxfattribs=A)
    nx,ny=NAT.get(i,(20,1980*(Y1-doc.khung(es)[1])/(X1-X0)+45))      # chỗ ghi chú: mặc định dưới tờ khách
    if VN and i in SL: m.add_text(SL[i],height=60,dxfattribs=dict(layer='FUGO',color=1,style='VN')).set_placement(P((nx,ny-34)),align=TA.BOTTOM_LEFT)
    for j,s in enumerate(NOTE.get(i,[])): m.add_text(s.split('　')[0] if VN else s,height=70,dxfattribs=dict(layer='FUGO',color=1,style='KYAKU')).set_placement(P((nx,ny+32*j)),align=TA.BOTTOM_LEFT)
def do(p):
    """khung bao của một hình trải, đo bằng bản vẽ nháp rồi xóa"""
    n0=len(m);nb={b.name for b in d.blocks};v=V(0,0);flat(v,p)
    for e in list(m)[n0:]: m.delete_entity(e)
    for q in [q.name for q in d.blocks if q.name not in nb]: d.blocks.delete_block(q,safe=False)
    return v.b
def place(p,ti,fx,y):
    """vẽ một hàng bắt đầu từ cao độ y (trên), trả về cao độ đáy"""
    # đo khung bao bằng một bản vẽ nháp
    b=do(p)
    h=b[3]-b[1];hf=1050 if p['k']=='panel' and p['W']>=p['H'] else 1500 if p['k']=='panel' else 420
    if p.get('canh'): hf=1500
    if p['k']=='panel' and p['H']<200:hf=620
    bend=p['k']=='panel' or len(p.get('segs') or ())>1 or bool(p.get('canh'))
    if not bend:hf=0
    H=max(h,hf,330);cy=y-H/2
    ox=fx+max(130-b[0],1560-(b[0]+b[2])/2);oy=cy-(b[1]+b[3])/2
    v=V(ox,oy);flat(v,p)
    assert ox+b[2]<fx+LX-40,(p,ox+b[2]-fx)
    w=V(fx+LX,cy);n=N.get(p['t']);t='%g'%p['t']
    if bend: assert n,(p,'chưa có 伸び cho độ dày này')
    A=dict(h=60,c=7,layer=LT8,al=TA.BOTTOM_LEFT)
    rows=[code(ti,p),p.get('nhan') or f"{p['mat']} t={t}"+(f' 伸び{n:g}' if bend else '')]
    if p['t']==4.5 and bend: rows.append('V25')
    for j,s in enumerate(rows): w.tx(s,0,60-112*j,**A)
    if bend: fold(V(fx+FX+(120 if p['k']=='panel' else 0),cy),p)
    for x,yy,r,ja,vn,tx,ty in p.get('yk',()): yk(v,x,yy,r,vn if VN else ja,tx,ty)      # vòng đỏ 要確認
    HANG[code(ti,p)]=[fx,y-H,y];return y-H
rong=0
for *_,ps in F:
    for p in ps: b=do(p);rong=max(rong,130-b[0]+b[2])
if rong>LX-60: LX+=math.ceil((rong-LX+60)/100)*100;FX=LX+1709;W_=LX+2625;print('nới khung',W_)
n_=len(F);x0=0.
m.add_mtext('{\\W1;'+MA+' '+TEN+'}',dxfattribs=dict(layer=LT8,color=2,style='Standard',char_height=500,width=0,insert=(W_*n_/2,1000),attachment_point=5))
bots=[];HANG={}
for ti,i,nm,ps in F:
    y=-748-130
    m.add_mtext('{\\W1;'+ti+'}',dxfattribs=dict(layer=LT8,color=7,style='Standard',char_height=200,width=0,insert=(x0+W_/2,-374),attachment_point=5))
    m.add_line((x0,-748.4),(x0+W_,-748.4),dxfattribs=dict(layer='0',color=1))
    for p in ps: y=place(p,ti,x0,y)-150
    bots.append(y-150);x0+=W_
B=min(min(bots),-7190.6)
for j,(ti,i,nm,ps) in enumerate(F):
    x0=j*W_
    m.add_lwpolyline([(x0,0),(x0+W_,0),(x0+W_,B),(x0,B)],close=True,dxfattribs=dict(layer='0',color=4))
    m.add_text('AI làm, cần kiểm bản vẽ (kỹ sư chưa duyệt, chưa kiểm thì không được cắt)' if VN else 'AI作成・要検図（技術者未承認、確認前の切断不可）',height=60,dxfattribs=dict(layer=LT8,color=1,style='VN' if VN else 'Standard')).set_placement((x0+80,B+60),align=TA.BOTTOM_LEFT)
    customer(i,x0,B-250)
d.header['$EXTMIN']=(0,B-4500,0);d.header['$EXTMAX']=(n_*W_,1300,0)
d.set_modelspace_vport(height=20000,center=(n_*W_/2,B/2-1500))
print('đáy khung',B,[round(b) for b in bots]);a=d.audit();print('audit',len(a.errors),len(a.fixes))
# ezdxf ghi ký tự < U+0100 ngoài cp932 thành '\\xe0' (AutoCAD không hiểu): tự đổi sang \\U+XXXX
def ok(c):
    try: c.encode('cp932');return True
    except UnicodeEncodeError: return False
for e in m.query('TEXT'): e.dxf.text=''.join(c if ok(c) else '\\U+%04X'%ord(c) for c in e.dxf.text)
d.saveas(OUT);Path(OUT+'.hang.json').write_text(json.dumps(dict(W=W_,LX=LX,hang=HANG),ensure_ascii=False))
