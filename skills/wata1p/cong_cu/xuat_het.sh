#!/bin/bash
# xuat_het.sh <việc> <thư mục ra> [YYYYMMDD]: chạy cả 3 phần (web 3D, fugo, tenkai; không có DWG 3D) từ mo_hinh.py, chitiet.py, trang.json. Không ghi đè bản cũ: tự thêm _v2, _v3. Mã thoát khác 0 = có bước hỏng, không giao.
export CC="$(cd "$(dirname "$0")" && pwd)"; V="$(cd "$1" && pwd)"; mkdir -p "$2"; R="$(cd "$2" && pwd)"; D=${3:-$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d)}
cd "$V"; read -r MA TEN < <(PYTHONPATH="$CC:$V" python3 -c "import chitiet as c;print(c.MA.replace(' ','_'),c.TEN.replace(' ','_').replace('/','_'))"); [ -n "$MA" ] || exit 1
export PYTHONPATH="$CC:$V"; S=""; n=1; while ls "$R"/*_$D$S.* >/dev/null 2>&1; do n=$((n+1)); S=_v$n; done
W="$V/tam"; rm -rf "$W"; mkdir -p "$W"; L="$W/nhat_ky.txt"; f() { "$@" 2>&1 | grep -v "non-unique entity" | tee -a "$L"; [ ${PIPESTATUS[0]} = 0 ] || { echo "HỎNG: $*" | tee -a "$L"; touch "$W/hong"; return 1; }; }
echo "== 1 web 3D, 2 fugo, 3 tenkai"; f python3 mo_hinh.py
( f python3 "$CC/dong_web.py" . ) &
( f python3 "$CC/fugo.py" . "$W/${TEN}_符号図_$D$S.pdf" ) &
T="$W/${TEN}_展開図_$D$S"; f python3 "$CC/tenkai.py" . "$T.dxf"; f python3 "$CC/ra_dwg.py" "$T.dxf" "$T.dwg" "$W/back.dxf"; f python3 "$CC/kiem.py" . "$W/back.dxf" "$T.dxf.hang.json"; mv "$T.dxf.hang.json" "$W/hang.json"; wait
[ ! -e "$W/hong" ] || { echo "CÓ BƯỚC HỎNG, xem $L. Chưa chép ra $R"; exit 1; }
cp "${MA}"_3D_tung_con.html "$R/"; cp "$W"/*_$D$S.* "$R/"; mkdir -p "$R/nguon"; cp bo.py mo_hinh.py chitiet.py trang.json to_ban_ve.json "$R/nguon/"; echo "XONG:"; ls "$R"
