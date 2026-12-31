#!/bin/bash
# xuat_het.sh <việc> <thư mục ra> [YYYYMMDD]: chạy cả 4 bước từ mo_hinh.py, chitiet.py, trang.json. Không ghi đè bản cũ: tự thêm _v2, _v3. Mã thoát khác 0 = có bước hỏng, không giao.
export CC="$(cd "$(dirname "$0")" && pwd)"; V="$(cd "$1" && pwd)"; mkdir -p "$2"; R="$(cd "$2" && pwd)"; D=${3:-$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d)}
cd "$V"; read -r MA TEN < <(PYTHONPATH="$CC:$V" python3 -c "import chitiet as c;print(c.MA.replace(' ','_'),c.TEN.replace(' ','_').replace('/','_'))"); [ -n "$MA" ] || exit 1
S=""; n=1; while ls "$R"/*_$D$S.* >/dev/null 2>&1; do n=$((n+1)); S=_v$n; done
W="$V/tam"; rm -rf "$W"; mkdir -p "$W"; L="$W/nhat_ky.txt"; h=0; f() { "$@" 2>&1 | grep -v "non-unique entity" | tee -a "$L"; [ ${PIPESTATUS[0]} = 0 ] || { echo "HỎNG: $*" | tee -a "$L"; h=1; }; }
echo "== 1 web 3D"; f python3 mo_hinh.py; f python3 "$CC/dong_web.py" .
echo "== 2 DWG 3D"; f python3 -I "$CC/xuat3d.py" web/data/model.json "$W/${MA}_3D_$D$S" --tools "$CC/libredwg" --note "X=ngang Y=sau Z=cao mm"
echo "== 3 fugo"; f python3 "$CC/fugo.py" . "$W/${TEN}_符号図_$D$S.pdf"
echo "== 4 tenkai"; T="$W/${TEN}_展開図_$D$S"; f python3 "$CC/tenkai.py" . "$T.dxf"; f python3 "$CC/ra_dwg.py" "$T.dxf" "$T.dwg" "$W/back.dxf"; f python3 "$CC/kiem.py" . "$W/back.dxf" "$T.dxf.hang.json"; mv "$T.dxf.hang.json" "$W/hang.json"
[ $h = 0 ] || { echo "CÓ BƯỚC HỎNG, xem $L. Chưa chép ra $R"; exit 1; }
cp "${MA}_lap_thu_3D.html" "$R/"; cp "$W"/*_$D$S.* "$R/"; mkdir -p "$R/nguon"; cp mo_hinh.py chitiet.py trang.json to_ban_ve.json "$R/nguon/"; echo "XONG:"; ls "$R"
