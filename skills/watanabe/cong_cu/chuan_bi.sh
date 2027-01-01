#!/bin/bash
# chuẩn bị máy: thư viện, phông, LibreDWG. Chạy: bash chuan_bi.sh
cd "$(dirname "$0")"
pip install -q ezdxf numpy matplotlib manifold3d trimesh shapely scipy pymupdf 2>&1 | grep -i error
[ -f /usr/share/fonts/opentype/ipafont-gothic/ipag.ttf ] && [ -f /usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf ] || (apt-get update -qq; apt-get install -y -qq fonts-ipafont-gothic fonts-liberation) >/dev/null 2>&1
if [ ! -x libredwg/dwg2dxf ]; then mkdir -p libredwg; for f in libredwg-linux-x64.tar.xz /mnt/project-files/3D/tools/libredwg-linux-x64.tar.xz; do
  [ -f $f ] && echo "5af8de99f78458a84caa59228a55bc81f9cccd6c5e36abea32a6b32bd0498045  $f" | sha256sum -c --quiet && tar xf $f -C libredwg && break; done; fi
if ! ./libredwg/dwg2dxf --version >/dev/null 2>&1; then echo "Tự build LibreDWG, khoảng 4 phút"; T=$(mktemp -d); git clone -q --depth 1 https://github.com/LibreDWG/libredwg $T/l && (cd $T/l && git submodule update -q --init --depth 1 && sed -i 's/o->has_no_flags = 1;/o->has_no_flags = 0;/' src/in_dxf.c && cmake -B b -DENABLE_LTO=Off -DDISABLE_WERROR=ON -DLIBREDWG_DISABLE_JSON=ON -DLIBREDWG_LIBONLY=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS_RELEASE=-O1 . && make -C b -j$(nproc) dxf2dwg dwg2dxf) >$T/log 2>&1; cp $(find $T/l/b -name dxf2dwg -type f) $(find $T/l/b -name dwg2dxf -type f) libredwg/; fi
python3 -c "import ezdxf,manifold3d,trimesh,shapely,matplotlib,scipy" && ./libredwg/dwg2dxf --version && ls /usr/share/fonts/opentype/ipafont-gothic/ipag.ttf && { [ ! -f HUONG_DAN.md ] || cat HUONG_DAN.md; } && echo SẴN SÀNG
