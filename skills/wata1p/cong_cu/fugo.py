"""fugo.py <việc> <ra.pdf>: 符号図, mỗi tờ khách một trang A3 ngang, khoanh 符号 đỏ theo M trong chitiet.py. Ghi chú tiếng Việt; VN=0 nếu cần tiếng Nhật."""
import sys,math,os
import doc
sys.path.insert(0,str(doc.dat(sys.argv[1])))
VN=os.environ.get('VN','1')=='1'
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
matplotlib.rcParams['pdf.fonttype']=42
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.collections import LineCollection
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle
import json,chitiet as CT
from chitiet import M,NOTE,MA,TEN
SL=getattr(CT,'NOTE_VN',{});NAT=getattr(CT,'NOTE_AT',{});R=getattr(CT,'R',11)
FP='/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf';FV='/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
with PdfPages(sys.argv[2]) as pp:
    pp.infodict().update(Title=f'{TEN} {MA} 符号図')
    so=set();to=json.loads((doc.VIEC/'to_ban_ve.json').read_text())
    for to_ in to:
        i=next((k for k in M if to_==k or to_.startswith(k+' ')),to_);so.add(i)
        d,es=doc.load(to_);S={'-':[],'--':[],'-.':[]};thin={k:[] for k in S};xs=[];ys=[];tx=[]
        for e in es:
            if e.dxftype()=='TEXT': tx.append(e);continue
            q=doc.net(d,doc.kieu(d,e));k='-' if not q else '-.' if len(q)>2 else '--';c=doc.mau(d,e);p=doc.diem(e)
            (thin if c==4 else S)[k].append(p);xs+=[q[0] for q in p];ys+=[q[1] for q in p]
        X0,Y0,X1,Y1=doc.khung(es);w=min(388/25.4,274/25.4*(X1-X0)/(Y1-Y0));h=w*(Y1-Y0)/(X1-X0)
        fig=plt.figure(figsize=(420/25.4,297/25.4));ax=fig.add_axes([(420-w*25.4)/2/420,(300-h*25.4)/2/297,w*25.4/420,h*25.4/297]);ax.axis('off')
        ax.set_xlim(X0,X1);ax.set_ylim(Y0,Y1)
        for D,lw in((S,.55),(thin,.3)):
            for k,l in D.items(): ax.add_collection(LineCollection(l,colors='k',linewidths=lw,linestyles={'-':'-','--':(0,(5,2.5)),'-.':(0,(12,2.5,2,2.5))}[k],clip_on=False))
        k=w*72/(X1-X0)
        for e in tx:
            s=doc.chu(e).replace('$','\\$')
            ax.text(e.dxf.insert.x,e.dxf.insert.y,s,fontproperties=FontProperties(fname=FP,size=max(3,e.dxf.height*k*1.12)),rotation=e.dxf.rotation,rotation_mode='anchor',va='baseline',clip_on=False)
        u=(X1-X0)/1980;P=lambda a:(X0+a[0]*u,Y1-a[1]*u);r=R*u;fs=r*k*1.45;red='#e00000'
        for no,c,t,ex in M.get(i,[]):
            C=P(c);ax.add_patch(Circle(C,r,fill=True,fc='white',ec=red,lw=1.1,zorder=5));ax.text(*C,str(no),color=red,fontproperties=FontProperties(fname=FP,size=fs),ha='center',va='center_baseline',zorder=6)
            if ex: ax.text(C[0]+r*1.4,C[1],ex.replace('x','×'),color=red,fontproperties=FontProperties(fname=FP,size=fs),va='center_baseline',zorder=6)
            if t: T=P(t);L=math.dist(C,T);ax.plot([C[0]+(T[0]-C[0])/L*r,T[0]],[C[1]+(T[1]-C[1])/L*r,T[1]],color=red,lw=1.1,zorder=5)
        nx,ny=NAT.get(i,(20,1980*(Y1-Y0)/(X1-X0)+22))
        if VN and i in SL: ax.text(*P((nx,ny-28)),SL[i],color=red,fontproperties=FontProperties(fname=FV,size=10),zorder=6)
        for j,s in enumerate(NOTE.get(i,[])): ax.text(*P((nx,ny+30*j)),s.split('　')[0] if VN else s,color=red,fontproperties=FontProperties(fname=FP,size=11),zorder=6)
        fig.text(.96,.012,'AI làm, cần kiểm bản vẽ (chữ đỏ là ký hiệu chi tiết)' if VN else 'AI作成・要検図（符号は赤字）',color=red,fontproperties=FontProperties(fname=FV if VN else FP,size=7),ha='right')
        pp.savefig(fig);plt.close(fig)
    if set(M)-so: sys.exit(f'符号 khai cho tờ không có: {set(M)-so}')
    print(len(to),'trang,',sum(len(v) for v in M.values()),'vòng 符号')
