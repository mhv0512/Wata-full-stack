# HƯỚNG DẪN CẬP NHẬT của skill watanabe (sửa lần cuối 2027-01-02)
Quy tắc mới nhất người dùng đã chốt. Chỗ nào SKILL.md khác file này thì làm theo file này.

## Đầu ra: 3 thứ
Web 3D lắp thử, fugo PDF, tenkai DWG + DXF. KHÔNG tạo DWG 3D nữa (người dùng bỏ 2027-01-01); xuat_het.sh chạy 3 phần.

## Tấm cửa (扉): theo bài mẫu của người dùng
- Công cụ: `cua.py`. Khai mỗi cửa MỘT lần trong `<việc>/cua_<số>.py`; mo_hinh.py gọi `dat_3d(c, cụm, gốc, U, V, W)`, chitiet.py gọi `khung(c)` và `vong(c)`.
- Số liệu lấy từ tờ khách. Dùng `tam_db(..., cua=True)`. Các số dưới đo từ hàng SEHC t3.2; độ dày khác thì ghi 要確認.
- Góc: mép trên và dưới chừa 1.5, mép đứng chừa 3.5. Lá 42.5 vát 45 độ, đường vát kéo thẳng tới hết đầu mép. Góc cửa không xẻ スリット.
- Mép phẳng bên khóa (49, lá gập ra 26.4 rồi 13): mép đứng để hết chiều cao `(0,0)`, mép trên và dưới dừng 3.5 ở phía đó `(1.5,3.5)`. Nếp 13 dùng `en=5, ghi_en='伸び5 V16'`.
- Mép bậc (31.5 lên 49): mép trên và dưới thấp hơn mép 31.5 và lá 30.4 mỗi chỗ 1.5, góc ngoài C1, lá 42.5 bắt đầu sau thanh L 0.3.
- `hop_tay_nam`: hộp tay nắm gồm 2L (trên), 2R (dưới) là hai tấm đối xứng nhau, và thanh đứng 3.
- Đánh số bằng `.so()`: 1 tấm cửa, 2L, 2R, 3, 4 補強 giữa, 5 thanh L dọc, 6 miếng bắt khóa, D là Ｄ部品.
- Thanh L dọc suốt cửa: dài bằng lòng cửa trừ 1, chỗ khoét rộng hơn hộp 0.5 mỗi bên, nét vàng dài bằng 伸び như mọi chỗ khác.
- Nét vàng (スリット) ở con cửa LUÔN dài bằng 伸び (t3.2 là 5.4), chạy từ DOT tới DOT. Bài mẫu cửa vẽ 3.2 hoặc 3.5 thì KHÔNG theo chỗ đó (người dùng chốt 2027-01-02).

## Tấm ghép quanh ô trống, lá gập ra ngoài
Theo bài mẫu của người dùng và bảng thò thụt viết tay của người dùng. Người dùng chốt 2027-01-02.
- Tấm nằm GIỮA hai tấm khác: kích thước trừ 1, tức hụt 0.5 mỗi bên. Ví dụ 600 còn 599. Tấm chỉ giáp một phía thì trừ 0.5 ở phía đó: 1099 còn 1098.5. Tấm ngoài cùng giữ nguyên ở phía không giáp ai.
- Góc ngoài của cả cụm và góc ở ô trống: một mép thò, một mép thụt. t2.3 1/2.5; t3.2 1.5/3.5.
- Góc ở chỗ hai tấm giáp nhau trên đường biên ngoài: thụt cả hai mép. t2.3 2.5/2.5; t3.2 3.5/3.5.
- KHÔNG để bậc thò thụt nhỏ giữa lá và mép: lá và mép bằng đầu nhau, đường vát 45 độ kéo thẳng một nét tới hết đầu mép. Dùng `tam_db(..., cua=True)`; không xẻ スリット ở góc lá 20.
- Lá gập ra ngoài quanh ô trống: ngắn hơn ô, chừa 0.5 mỗi đầu (ô 600 thì lá 599; lá bên 550 còn 549). Ở tấm có lá ra suốt cạnh thì lá dài đúng bằng mép. Hai đầu lá có nét vàng ngang vùng gấp (máy tự vẽ).
- Ở ô trống, mép mang lá gập ra là mép thò 1.5, mép kia thụt 3.5 (t3.2).
- Cách khai: `Canh(65,(1.5,3.5),(20,1,-99,9999,True,False))`: vát ở đầu góc ngoài, không vát ở đầu giáp ô trống; lá ra ngoài `(28.2,-1,từ,tới,False,False)`. Kiểu hộp 4 mép thường vẫn dùng `panel` với `joint`.

## Đường kính lỗ
Lấy theo CHỮ ghi của khách, không theo vòng tròn khách vẽ. Ví dụ khách ghi φ13 mà vẽ vòng φ15 thì khoan φ13 (người dùng chốt 2027-01-02: "φ13 là chuẩn"). Không cần ghi 要確認 cho chỗ lệch kiểu này. Lỗ đai ốc hàn (WN) vẫn theo bảng.

## Hộp 4 mép thường
Giữ như bộ công cụ đang làm: mép trên/dưới thò (t3.2 chừa 1.5), mép trái/phải thụt (chừa 3.5). Có bài mẫu làm ngược lại nhưng người dùng chốt giữ như hiện tại (2027-01-02), không đổi theo mẫu.

## Chữ ghi mã trong tenkai
Chỉ có 2 dòng: mã, và vật liệu + t + 伸び. KHÔNG ghi số lượng ("2/台") trong tenkai (người dùng bỏ 2027-01-02). Số lượng vẫn khai trong dữ liệu để máy đối chiếu, và vẫn ở vòng 符号 (×2) của fugo.
Chữ 伸び hiện "??" trên máy người dùng là do phông: họ bảo để nguyên, không đổi chữ, không đổi phông.
