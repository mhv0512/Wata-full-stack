"""cua.py: TẤM CỬA (扉), góc thò thụt theo bài mẫu của người dùng. Khai cửa MỘT lần trong <việc>/cua_<số>.py, dùng cho cả mo_hinh.py và chitiet.py.
Tọa độ của cửa: x ngang, z cao, gốc ở góc dưới trái nhìn MẶT NGOÀI; y sâu vào trong, 0 = mặt ngoài.
  cua_21.py:    from cua import *
                c=cua('999-01-5','<khóa tờ>','扉',W,H,khach=[('front',X,Y),('back',X,Y)])     # X,Y = gốc cửa trên từng hình chiếu của tờ khách, để tự đặt vòng
                tam_db(c,W,H,dict(L=Canh(...),R=Canh(...),B=Canh(...),T=Canh(...)),wn=...,khoet=...,cua=True);c.so(1)
                hop_tay_nam(c,x_ngoai,x_lung,x_canh,z0,z1,lo=(x,cách mặt ngoài,dày,φ));  c.thanh(...).so(5)
  mo_hinh.py:   from cua_21 import c;  dat_3d(c,'<cụm>',gốc,U,V,W)          U = hướng x của cửa, V = hướng z, W = hướng y (vào trong), trong tọa độ cả bộ
  chitiet.py:   from cua_21 import c;  F=[...,khung(c)];  M['<khóa tờ>']=vong(c)
Số liệu và cách khai hai kiểu mép cửa (mép phẳng có lá gập ra 26.4+13, mép bậc 31.5/49): xem HUONG_DAN.md, mục Tấm cửa."""
import numpy as np, khoi as K, chitiet_lib as C, doc
from le import kt_dt,Bo,Canh,tam_db,hop_tay_nam,tam_phang,dat_vong,frame,N,WN
Y=(0,1,0)
def cua(so,to,ten,W,H,t=3.2,mat='SEHC',khach=(),**k):
    """so = số bản vẽ; to = khóa tờ khách"""
    b=Bo(so,ten);c=b.con('',to,ten,W,H,t=t,mat=mat,khach=list(khach),**k);c.tieu=so;return c
def dat_3d(c,cum,goc=(0,0,0),U=(1,0,0),V=(0,0,1),W=(0,1,0),hau=''):
    """thêm mọi tấm của cửa vào mô hình 3D. hau = ' (trái)' hoặc ' — cửa 1' khi có nhiều cửa giống nhau"""
    D=c.danh_so();u,v,w=(np.array(q,float) for q in(U,V,W));A=np.column_stack([u,w,v,np.array(goc,float)]);assert abs(abs(np.linalg.det(A[:,:3]))-1)<1e-6,'U,V,W phải vuông góc, dài 1'
    if np.linalg.det(A[:,:3])<0: raise AssertionError('hệ trục ngược tay: cửa bị soi gương. Cửa đối xứng thì khai riêng')
    hg=lambda q:tuple(A[:,:3]@np.array(q,float));seen={}
    for q in c.P:
        p=q['p'];i=seen[q['no']]=seen.get(q['no'],0)+1;n=sum(z['no']==q['no'] for z in c.P);f=p['cut']
        K.add(C.code(c.tieu,dict(no=q['no'])),q['ten']+(hau or (f' — {i}/{n}' if n>1 else '')),cum,q['m'].transform(A),f"{p['mat']} t{p['t']:g}",q['size'],f'{f[1]:g} × {f[0]:g}',C.so_nep(p),hg(q['ex']),q['kind'],src=c.to)
        for M,o,d in q['wn']:
            d=np.array(d,float);e=np.array((0,0,1.)) if abs(d[2])<.5 else np.array((1.,0,0))
            K.add(f'WN M{M}',f'Đai ốc hàn M{M}',cum,frame(K.nut(M,0,0,0),o,np.cross(e,d),e,d).transform(A),'mô phỏng',f'M{M}',ex=hg(q['ex']),kind='wn',src=c.to)
def khung(c,so_bo=1):
    """một khung tenkai cho F. So luôn diện tích bản trải với khối 3D: có CẢNH BÁO thì phải sửa"""
    for l in c.danh_so().values(): kt_dt(C.code(c.tieu,dict(no=l[0]['no'])),l[0]['p'],l[0]['m'])
    return (c.tieu,c.to,c.ten,[dict(l[0]['p'],no=l[0]['no'],qty=len(l)*so_bo) for l in c.danh_so().values()])
def vong(c):
    """tự đặt vòng 符号 cho tờ cửa (chạy trong thư mục việc). Xem lại trang fugo rồi sửa tay nếu cần"""
    c.danh_so()
    if doc.VIEC is None: doc.dat('.')
    return dat_vong(c,c.bo)
