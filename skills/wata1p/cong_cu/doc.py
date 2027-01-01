"""doc.py: đọc bản khách (DWG hoặc DXF, không sửa file gốc).
  python3 doc.py nhap <thư mục DWG> <thư mục việc>        -> việc/khach/<khóa>.dxf, việc/to_ban_ve.json, việc/anh/<khóa>.png (rộng 1980 điểm ảnh)
  python3 doc.py anh <việc> <khóa> <ra.png> [x0 y0 x1 y1]  -> phóng một vùng, tọa độ là điểm ảnh của ảnh 1980
  python3 doc.py so <việc> <khóa> [x0 y0 x1 y1]            -> chữ và lỗ tròn trong vùng, kèm điểm ảnh và tọa độ bản vẽ
  python3 doc.py net <việc> <khóa> x0 y0 x1 y1             -> từng nét (điểm ảnh, dài, màu, kiểu nét) trong vùng
Các file khác gọi load(khóa) và khung(nét). Mọi nét đã rã về LINE, CIRCLE, ARC, TEXT."""
import ezdxf,sys,glob,math,os,json,re,subprocess,collections as C
from pathlib import Path
from ezdxf.entities import factory
FP='/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
TOOL=os.environ.get('LIBREDWG',str(Path(__file__).resolve().parent/'libredwg'))
VIEC=None                      # thư mục việc, đặt bằng doc.dat(...)
def dat(p):
    global VIEC;VIEC=Path(p).resolve();return VIEC
def sua(s):                    # chữ UTF-8 bị đọc nhầm thành cp932
    try: b=s.encode('cp932','surrogateescape')
    except UnicodeEncodeError: return s
    if all(c<128 for c in b): return s
    try: return b.decode('utf-8')
    except UnicodeDecodeError: return re.sub('[\udc80-\udcff]','?',s)
def _mo(f):
    s=Path(f).read_bytes()
    enc=None if b'AC1021' in s[:400] or b'AC1024' in s[:400] or b'AC1027' in s[:400] or b'AC1032' in s[:400] else 'cp932'
    try: return ezdxf.readfile(f,encoding=enc) if enc else ezdxf.readfile(f)
    except ezdxf.DXFError:
        from ezdxf import recover;return recover.readfile(f)[0]
_c={}
def load(k):
    """(doc, [nét]) của tờ k"""
    if k in _c: return _c[k]
    A=json.loads((VIEC/'to_ban_ve.json').read_text())
    if k not in A:                                      # cho phép gọi bằng số bản vẽ, bỏ tên phía sau
        q=[a for a in A if a.startswith(k+' ')];assert len(q)==1,(k,'không rõ là tờ nào',q or list(A));_c[k]=load(q[0]);return _c[k]
    J=A[k];d=_mo(VIEC/'khach'/J['file']);out=[];bo=C.Counter()
    def line(a,b,e):
        x=factory.new('LINE',dxfattribs=dict(start=a,end=b,layer=e.dxf.layer,color=e.dxf.color,linetype=e.dxf.get('linetype','BYLAYER'),ltscale=e.dxf.get('ltscale',1)));out.append(x)
    def add(es,cha=None,sau=0):
        for e in es:
            t=e.dxftype()
            if e.dxf.get('invisible',0): continue
            if cha is not None:                         # BYBLOCK và lớp 0 theo khối cha
                if e.dxf.color==0:e.dxf.color=cha.dxf.color
                if e.dxf.layer=='0':e.dxf.layer=cha.dxf.layer
            if t in('LINE','CIRCLE','ARC'): out.append(e)
            elif t in('TEXT','ATTRIB'):
                if e.dxf.text.strip(): e.dxf.text=sua(e.dxf.text);out.append(e)
            elif t=='MTEXT':
                h=e.dxf.char_height;r=e.dxf.get('rotation',0);L=[sua(q) for q in e.plain_text(split=True)];ap=e.dxf.get('attachment_point',1)
                w=lambda q:h*sum(.55 if ord(c)<256 else 1.05 for c in q);hh=h*(1+1.6*(len(L)-1))
                y0={0:0,1:hh/2,2:hh}[(ap-1)//3]-h
                for i,q in enumerate(L):
                    x=-{0:0,1:w(q)/2,2:w(q)}[(ap-1)%3];y=y0-i*1.6*h;c,s=math.cos(math.radians(r)),math.sin(math.radians(r))
                    if q.strip(): out.append(factory.new('TEXT',dxfattribs=dict(text=q,height=h,rotation=r,layer=e.dxf.layer,color=e.dxf.color,insert=(e.dxf.insert.x+x*c-y*s,e.dxf.insert.y+x*s+y*c))))
            elif t in('INSERT','DIMENSION','LWPOLYLINE','POLYLINE','LEADER','MLINE','ARC_DIMENSION') and sau<8:
                try:
                    if t=='INSERT': add(list(e.attribs),e,sau+1)
                    add(list(e.virtual_entities()),e,sau+1)
                except Exception: bo[t]+=1
            elif t in('ELLIPSE','SPLINE'):
                p=list(e.flattening(.2));[line(a,b,e) for a,b in zip(p,p[1:])]
            elif t in('SOLID','TRACE'):
                p=e.wcs_vertices();[line(a,b,e) for a,b in zip(p,p[1:]+p[:1])]
            else: bo[t]+=1
    add(d.modelspace())
    if J.get('cat'):                                    # một file có nhiều tờ: chỉ lấy vùng này (tọa độ bản vẽ)
        x0,y0,x1,y1=J['cat'];ok=lambda p:x0<=p.x<=x1 and y0<=p.y<=y1
        out=[e for e in out if ok(e.dxf.start if e.dxftype()=='LINE' else e.dxf.center if e.dxftype()!='TEXT' else e.dxf.insert)]
    d.bo=dict(bo);_c[k]=(d,out);return _c[k]
def mau(d,e):
    c=e.dxf.color
    if c in(0,256): c=abs(d.layers.get(e.dxf.layer).dxf.color) if e.dxf.layer in d.layers else 7
    return c
def kieu(d,e):
    lt=e.dxf.get('linetype','BYLAYER')
    if lt.upper()=='BYLAYER' and e.dxf.layer in d.layers: lt=d.layers.get(e.dxf.layer).dxf.linetype
    return 'Continuous' if lt.upper() in('BYLAYER','CONTINUOUS','BYBLOCK') or lt not in d.linetypes else lt
def net(d,lt):                 # chiều dài các đoạn nét đứt
    return [] if lt=='Continuous' else [abs(t.value) for t in d.linetypes.get(lt).pattern_tags.tags if t.code==49]
def diem(e,n=48):
    if e.dxftype()=='LINE': return [(e.dxf.start.x,e.dxf.start.y),(e.dxf.end.x,e.dxf.end.y)]
    a0,a1=(e.dxf.start_angle,e.dxf.end_angle) if e.dxftype()=='ARC' else(0,360)
    if a1<=a0:a1+=360
    c,r=e.dxf.center,e.dxf.radius;return [(c.x+r*math.cos(math.radians(a0+(a1-a0)*k/n)),c.y+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
def khung(es):                 # khung bao theo LINE: gốc của tọa độ điểm ảnh ở mọi file
    p=[q for e in es if e.dxftype()=='LINE' for q in diem(e)];x,y=zip(*p);return min(x),min(y),max(x),max(y)
def chu(e): return e.dxf.text.replace('%%c','φ').replace('%%C','φ').replace('%%d','°').replace('%%D','°').replace('%%p','±').replace('%%P','±').replace('%%u','').replace('%%U','')
def ve(k,out,b=None,W=1980):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection;from matplotlib.font_manager import FontProperties
    d,es=load(k);X0,Y0,X1,Y1=khung(es);u=(X1-X0)/1980
    x0,y0,x1,y1=(X0+b[0]*u,Y1-b[3]*u,X0+b[2]*u,Y1-b[1]*u) if b else (X0,Y0,X1,Y1)
    pal={1:'red',2:'#b8a000',3:'green',4:'#0099aa',5:'blue',6:'magenta',7:'black',8:'gray'};S=C.defaultdict(list)
    for e in es:
        if e.dxftype()!='TEXT': S[pal.get(mau(d,e),'#885500'),'-' if kieu(d,e)=='Continuous' else '--'].append(diem(e))
    fig=plt.figure(figsize=(W/90,W/90*(y1-y0)/(x1-x0)));ax=fig.add_axes([0,0,1,1]);ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.axis('off')
    for (c,ls),l in S.items(): ax.add_collection(LineCollection(l,colors=c,linewidths=.8,linestyles=ls))
    z=W/90*72/(x1-x0)
    for e in es:
        if e.dxftype()=='TEXT' and x0<=e.dxf.insert.x<=x1 and y0<=e.dxf.insert.y<=y1:
            ax.text(e.dxf.insert.x,e.dxf.insert.y,chu(e).replace('$','\\$'),fontproperties=FontProperties(fname=FP,size=max(4,e.dxf.height*z*1.15)),rotation=e.dxf.rotation,rotation_mode='anchor',va='baseline',clip_on=True)
    fig.savefig(out,dpi=90);plt.close(fig)
def nhap(src,viec):
    dat(viec);(VIEC/'khach').mkdir(parents=True,exist_ok=True);(VIEC/'anh').mkdir(exist_ok=True);J={};loi=[]
    fs=[Path(q)/f for q,_,l in os.walk(src) for f in l if f.lower().endswith(('.dwg','.dxf'))]
    ten={f.stem for f in fs if f.suffix.lower()=='.dwg'}
    for f in sorted(fs):
        if f.suffix.lower()=='.dxf' and f.stem in ten: continue          # cùng tên thì lấy DWG
        k=f.stem
        if k in J: loi.append(f'{f}: trùng tên, bỏ qua');continue
        o=VIEC/'khach'/(k+'.dxf')
        if f.suffix.lower()=='.dwg':
            r=subprocess.run([TOOL+'/dwg2dxf','-y','-o',str(o),str(f.resolve())],capture_output=True)
            if not o.exists() or o.stat().st_size<2000: loi.append(f'{f.name}: không đọc được');continue
        else: o.write_bytes(f.read_bytes())
        J[k]=dict(file=o.name,goc=str(f));(VIEC/'to_ban_ve.json').write_text(json.dumps(J,ensure_ascii=False,indent=1));_c.pop(k,None)
        try:
            d,es=load(k);b=khung(es);J[k]['khung']=[round(v,1) for v in b];ve(k,VIEC/'anh'/(k+'.png'))
            tx=[chu(e) for e in es if e.dxftype()=='TEXT'];print(f'{k}: {len(es)} nét, {len(tx)} chữ, giãn {b[2]-b[0]:.0f}x{b[3]-b[1]:.0f}'+(f', bỏ qua {d.bo}' if d.bo else ''))
        except Exception as e: loi.append(f'{k}: {type(e).__name__} {e}');J.pop(k)
    (VIEC/'to_ban_ve.json').write_text(json.dumps(J,ensure_ascii=False,indent=1));print(len(J),'tờ đọc được,',len(loi),'lỗi');[print('LỖI',x) for x in loi];return not loi
if __name__=='__main__':
    a=sys.argv
    if a[1]=='nhap': sys.exit(not nhap(a[2],a[3]))
    dat(a[2]);k=a[3];d,es=load(k);X0,Y0,X1,Y1=khung(es);u=(X1-X0)/1980;px=lambda p:(round((p[0]-X0)/u),round((Y1-p[1])/u))
    if a[1]=='anh': ve(k,a[4],[float(v) for v in a[5:9]] or None)
    else:
        b=[float(v) for v in a[4:8]] or [-1e9,-1e9,1e9,1e9];tr=lambda p:b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3]
        for e in es:
            t=e.dxftype()
            if t=='TEXT':
                p=e.dxf.insert
                if a[1]=='so' and tr(px(p)): print('chữ',px(p),chu(e),f'xoay{e.dxf.rotation:g}' if e.dxf.rotation else '')
            elif t=='CIRCLE':
                p=e.dxf.center
                if tr(px(p)): print('tròn',px(p),f'({p.x:.2f},{p.y:.2f}) φ{2*e.dxf.radius:.2f} màu {mau(d,e)}')
            elif a[1]=='net':
                q=diem(e,1);
                if all(tr(px(p)) for p in q): print('nét' if t=='LINE' else 'cung',px(q[0]),px(q[-1]),f'({q[0][0]:.2f},{q[0][1]:.2f})-({q[-1][0]:.2f},{q[-1][1]:.2f}) dài {math.dist(q[0],q[-1]):.2f}'+(f' R{e.dxf.radius:.2f}' if t=='ARC' else ''),f'màu {mau(d,e)}',kieu(d,e))
