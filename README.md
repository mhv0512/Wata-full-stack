# Wata full stack

Bộ công cụ làm bản vẽ tôn: từ DWG của khách ra 3D lắp thử, DWG 3D, 符号図 (fugo) và 展開図 (tenkai).

| Thư mục | Nội dung |
|---|---|
| `skills/watanabe` | Skill chính: thư mục DWG → web 3D, DWG 3D, fugo PDF, tenkai DWG. `cong_cu/` là các script đi kèm |
| `skills/xuat3d` | Skill xuất link hoặc file 3D ra DWG/DXF cho AutoCAD |
| `skills/nobi` | Skill tạo bản trải DXF từ ảnh bản vẽ 3 hình chiếu |
| `wata3d` | Mã nguồn tool Windows Wata3D (C#, .NET 10). Xem `wata3d/HUONG_DAN.txt` |

## Chạy

- Skill watanabe: `bash skills/watanabe/cong_cu/chuan_bi.sh` để cài thư viện và LibreDWG (lần đầu tự build khoảng 4 phút), rồi làm theo `skills/watanabe/SKILL.md`.
- Wata3D: trong `wata3d` chạy `dotnet publish App -c Release`.

## Không có trong repo

Bản vẽ khách, tài liệu tham khảo, bài mẫu, bài làm, và các việc mẫu dựng từ bản vẽ khách.

Kết quả do AI và tool tạo ra, chưa kỹ sư duyệt thì không dùng để cắt.
