"""chitiet_lib.py: quy tắc trải tôn Watanabe và các hàm khai chi tiết dùng trong chitiet.py.
Mỗi chi tiết là một dict. k = 'panel' (hộp 4 mép, có hoặc không 返り), 'gap' (thanh gập chạy dài), 'tam' (tấm phẳng), 'tudo' (hình tự do)."""
import math
N={1.6:3.0,2.3:4.0,3.2:5.4,4.5:7.0,6.0:9.0}                # 伸び 90 độ, bảng Watanabe. Góc khác: N*(180-góc)/90. t4.5 là khuôn V25
TT={1.6:(.5,1.8),2.3:(1.,2.5),3.2:(1.5,3.5),4.5:(2.,5.)}    # thò, thụt góc hộp
SK={1.6:.2,2.3:.2,3.2:.3,4.5:.3}                             # sukima; t1.6 và t4.5 là suy ra
def slit_dai(r):                                             # dài スリット góc theo 返り của mép bên cạnh (đo ở bài mẫu, t2.3)
    return 0 if r<30 else 12 if r<=35 else 27 if r<=50 else 38
def cut(span):                                               # 補強 giữa hai mép: trừ khe 1 mm; .5 thì trừ .5 (607.5->607, 1035->1034)
    return span-1 if span==int(span) else math.floor(span)
def punch(v):                                                # パンチング: bội 5 mm (Pachingu.jpg)
    b=math.floor(v/5)*5;r=v-b;return b if r<=2.5 else b+5
def cap_gap(p):
    """[(DOT gần, DOT xa)] của từng nếp và tổng khổ trải theo segs, ang"""
    n0=N[p['t']] if len(p['segs'])>1 else 0;an=p.get('ang') or [90]*(len(p['segs'])-1);o=[];y=0.
    for i,s in enumerate(p['segs']):
        y+=s
        if i<len(an): n=n0*(180-an[i])/90;o.append((round(y-n,3),round(y,3)));y-=n
    return o,round(y,3)
def r4(r):                                                   # 返り theo cạnh: một số, hoặc (dưới, phải, trên, trái)
    return (r,)*4 if isinstance(r,(int,float)) else tuple(r)
def panel(no,W,H,qty,t=2.3,mat='SEHC',f=50,r=20,joint='',holes=(),fh=(),nm='',**k):
    """tấm hộp, W x H kích thước ngoài. joint: 'TL TR BL BR' = góc giáp tấm bên cạnh, lấy thụt cả hai phía.
    holes: (x từ trái, y từ DƯỚI, đường kính), nhìn MẶT NGOÀI. fh: lỗ trên mép (vị trí từ trái hoặc từ dưới, khoảng từ mặt ngoài, đường kính[, cạnh 'B' 'R' 'T' 'L', mặc định 'B']).
    r: một số, hoặc (dưới, phải, trên, trái) khi 返り từng cạnh khác nhau (quy tắc góc đo ở bài mẫu 01-2-1-1, 01-2-2-1-1)"""
    if r: r=r4(r);assert all(r),'chưa hỗ trợ tấm có cạnh 返り 0 lẫn cạnh có 返り'
    ew,eh=(2*f+r[1]+r[3]-4*N[t],2*f+r[0]+r[2]-4*N[t]) if r else (2*f-2*N[t],)*2
    return dict(k='panel',no=no,W=W,H=H,t=t,mat=mat,qty=qty,f=f,r=r,joint=joint.split(),holes=list(holes),fh=list(fh),nm=nm,cut=(round(H+eh,3),round(W+ew,3)),nep=8 if r else 4,**k)
def gap(no,segs,L,qty,t=2.3,mat='SEHC',ang=None,nm='',**k):
    """thanh gập: segs = các đoạn ngoài theo thứ tự, L = dài thật (dùng cut(span) nếu nằm giữa hai mép). ang = góc trong từng nếp; up = chiều gập từng nếp (+1/-1);
    notch = ('L'|'R',rộng,None) hoặc (tâm,rộng,sâu) trên đoạn đầu; holes = (x,y,đường kính) theo tọa độ khai triển"""
    p=dict(k='gap',no=no,segs=list(segs),L=L,t=t,mat=mat,qty=qty,ang=ang,nm=nm,nep=len(segs)-1,**k);p['cut']=(cap_gap(p)[1],L);return p
def L(no,span,qty,segs=(47.5,50),**k): return gap(no,segs,cut(span),qty,nm=k.pop('nm','補強 L%gx%g'%tuple(segs)),**k)
def C(no,span,qty,segs=(47.5,50,47.5),**k): return gap(no,segs,cut(span),qty,nm=k.pop('nm','補強 C%gx%gx%g'%tuple(segs)),**k)
def tam(no,W,H,qty,t=2.3,mat='SEHC',holes=(),nm='',**k): return dict(k='tam',no=no,W=W,H=H,t=t,mat=mat,qty=qty,holes=list(holes),nm=nm,cut=(H,W),nep=0,**k)
def tudo(no,bien,qty,t=2.3,mat='SEHC',nm='',nep=(),segs=None,**k):
    """hình tự do: bien = đa giác khai triển, nep = [(p1,p2)] đường tâm nếp (hoặc (p1,p2,伸び[,(k0,k1)]); k0,k1 = độ dịch đầu nếp dọc theo nếp khi đầu bị vát, ±1 cho vát 45 độ), holes, slit_net=[(p1,p2[,chỗ chữ])], kt = [(p1,p2,vị trí,0|90[,phía])], chu=[(chữ,x,y)], segs/ang/up cho 曲げ図"""
    x=[q[0] for q in bien];y=[q[1] for q in bien]
    return dict(k='tudo',no=no,bien=list(bien),t=t,mat=mat,qty=qty,nm=nm,nep=list(nep),segs=segs,cut=(round(max(y)-min(y),3),round(max(x)-min(x),3)),**k)
BO=[None]
def bo_dau(s):
    """phần đầu số bản vẽ bị bỏ trong mã chi tiết. bo_dau('AB-123-') thì AB-123-W3 + ① = W3-1. Không gọi thì bỏ tới dấu - đầu tiên: 999-01-2-1 + ① = 01-2-1-1"""
    BO[0]=s
def code(title,p):
    """mã chi tiết = phần sau của số bản vẽ + 符号; khai p['ma'] nếu khách dùng mã khác"""
    a=title.split('(')[0].strip();a=a[len(BO[0]):] if BO[0] and a.startswith(BO[0]) else a.split('-',1)[1];return p.get('ma') or f"{a}-{p['no']}"
def so_nep(p): return p['nep'] if isinstance(p['nep'],int) else len(p['nep'])
