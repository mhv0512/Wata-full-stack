"""ra_dwg.py <vào.dxf> <ra.dwg> [đọc_ngược.dxf]: DXF R2000 của tenkai.py -> DWG AutoCAD 2000, đọc ngược lại và so từng nét. Khác 0 = KHÔNG KHỚP."""
import ezdxf,sys,subprocess,re,os,tempfile,shutil
from collections import Counter
import doc
src,out=map(os.path.abspath,sys.argv[1:3]);bk=os.path.abspath(sys.argv[3]) if len(sys.argv)>3 else None
tmp=tempfile.mkdtemp();B=tmp+'/b.dxf';K=tmp+'/back.dxf'
d=ezdxf.readfile(src);esc=lambda s:''.join(c if ord(c)<128 else '\\U+%04X'%ord(c) for c in s)
for e in d.modelspace():
    if e.dxftype()=='TEXT': e.dxf.text=esc(e.dxf.text)
    elif e.dxftype()=='MTEXT': e.text=esc(e.text)
d.saveas(B)
# LibreDWG bỏ mất nhóm 50 (góc) nếu nó đứng trước dấu AcDbRotatedDimension: đảo thứ tự trong bản trung gian
q=open(B,encoding='cp932',newline='').read();nl='\r\n' if '\r\n' in q else '\n'
q,n=re.subn(r'( *50\r?\n[^\r\n]+\r?\n)( *100\r?\nAcDbRotatedDimension\r?\n)',r'\2\1',q)
open(B,'w',encoding='cp932',newline='').write(q)
for c in([doc.TOOL+'/dxf2dwg','--as','r2000','-y','-o',out,B],[doc.TOOL+'/dwg2dxf','-y','-o',K,out]):
    subprocess.run(c,capture_output=True)
un=lambda s:re.sub(r'\\U\+([0-9A-F]{4})',lambda m:chr(int(m[1],16)),s)
def key(d):
    o=[]
    for e in d.modelspace():
        t=e.dxftype();g=(t,e.dxf.layer,e.dxf.color,(e.dxf.get('linetype') or 'ByLayer').upper(),round(e.dxf.get('ltscale',1),3));r=lambda p:(round(p.x,2)+0,round(p.y,2)+0)
        if t=='LINE':g+=(r(e.dxf.start),r(e.dxf.end))
        elif t=='CIRCLE':g+=(r(e.dxf.center),round(e.dxf.radius,3))
        elif t=='ARC':g+=(r(e.dxf.center),round(e.dxf.radius,3),round(e.dxf.start_angle,2),round(e.dxf.end_angle,2))
        elif t=='TEXT':g+=(un(e.dxf.text),r(e.dxf.insert),round(e.dxf.height,2),e.dxf.style,round(e.dxf.rotation,1))
        elif t=='MTEXT':g+=(un(e.text),r(e.dxf.insert),round(e.dxf.char_height,2))
        elif t=='DIMENSION':
            b=d.blocks[e.dxf.geometry];g+=(e.dimtype,round(e.dxf.actual_measurement,3),r(e.dxf.defpoint),e.dxf.dimstyle,round(e.dxf.get('angle',0)),len(b),tuple(q.text for q in b if q.dxftype()=='MTEXT'))
        o.append(g)
    return Counter(o)
A,B=key(ezdxf.readfile(src)),key(ezdxf.readfile(K))
l=sum((A-B).values())+sum((B-A).values());print(os.path.basename(out),sum(A.values()),'nét,','KHỚP' if not l else f'KHÔNG KHỚP {l} nét, không giao');[print('  ',q) for q in list(A-B)[:4]+list(B-A)[:4]]
if bk: shutil.copy(K,bk)
shutil.rmtree(tmp);sys.exit(bool(l))
