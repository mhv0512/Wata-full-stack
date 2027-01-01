# Wata full stack

Bộ công cụ làm bản vẽ tôn: từ DWG của khách ra 3D lắp thử, DWG 3D, 符号図 (fugo) và 展開図 (tenkai).

| Thư mục | Nội dung |
|---|---|
| `skills/watanabe` | Skill chính, dùng khi có bản lắp tổng: thư mục DWG → web 3D lắp thử, fugo PDF, tenkai DWG. `cong_cu/` là các script đi kèm |
| `skills/wata1p` | Dùng khi khách chỉ đưa các tờ lẻ, không có bản tổng: 1 web 3D xem từng con, 1 tenkai DWG, 1 fugo PDF. Bộ công cụ riêng trong `cong_cu/` |
| `skills/xuat3d` | Skill xuất link hoặc file 3D ra DWG/DXF cho AutoCAD |
| `skills/nobi` | Skill tạo bản trải DXF từ ảnh bản vẽ 3 hình chiếu |
| `wata3d` | Mã nguồn tool Windows Wata3D (C#, .NET 10). Xem `wata3d/HUONG_DAN.txt` |

## Chạy

- Skill watanabe: `bash skills/watanabe/cong_cu/chuan_bi.sh` để cài thư viện và LibreDWG (lần đầu tự build khoảng 4 phút), rồi làm theo `skills/watanabe/SKILL.md`.
- Skill wata1p: tương tự, với `skills/wata1p/cong_cu/chuan_bi.sh` và `skills/wata1p/SKILL.md`.
- Quy tắc mới nhất đã chốt nằm trong `cong_cu/HUONG_DAN.md` của từng skill. Chỗ nào khác SKILL.md thì theo file đó.
- Wata3D: trong `wata3d` chạy `dotnet publish App -c Release`.

## Không có trong repo

Bản vẽ khách, tài liệu tham khảo, bài mẫu, bài làm, và các việc mẫu dựng từ bản vẽ khách.

Kết quả do AI và tool tạo ra, chưa kỹ sư duyệt thì không dùng để cắt.
