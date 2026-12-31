---
name: nobi
description: Tạo bản trải (flat pattern) DXF cho chi tiết tôn/kim loại tấm gấp từ ảnh bản vẽ 3 hình chiếu. Dùng ngay khi người dùng gửi hình bản vẽ kèm từ "NOBI" (hoặc "nobi", "Nobi"), hoặc nhờ "trải", "khai triển", "bản trải", "flat pattern", "độ giãn nở" cho chi tiết gấp, dù không nói rõ DXF. Xuất file .dxf có đường gấp đôi cách nhau theo độ giãn nở, lỗ đúng vị trí, kích thước màu cyan, viền xanh lá.
---

# NOBI – Ảnh bản vẽ → DXF bản trải

Người dùng chỉ cần gửi **ảnh bản vẽ + chữ "NOBI"**. Hãy làm luôn, không hỏi lại những gì đã có mặc định. Trả lời bằng **tiếng Việt**.

## Quy trình

1. **Đọc bản vẽ theo góc nhìn thứ 3** (hình bên phải đặt bên phải hình chính, hình trên đặt phía trên):
   - Hình đứng (front): mặt thấy trực diện.
   - Hình trên (top): trong góc thứ 3, **phía dưới hình trên = phía trước** (hướng về người nhìn). Chân gập hướng xuống ở hình trên nghĩa là chân gập về phía trước.
   - Hình bên phải (right): **bên trái hình = phía trước, bên phải = phía sau**. Vị trí lỗ đo từ mép trái hình bên chính là đo từ đầu tự do của chân (nếu chân gập về phía trước).
   - Xác định: số lần gấp, các đoạn **kích thước ngoài** (outer) theo thứ tự dọc theo tấm, bề rộng tấm, lỗ (đường kính, số lượng, vị trí). Ghi chú kiểu "2X2-φ12" = 2 lỗ mỗi chân × 2 chân = 4 lỗ φ12.
   - Chú ý: nét chữ trong bản scan hay nhầm (φ12 đọc thành "/2", "ø12"). Kiểm tra tổng kích thước: ví dụ 20 + 60 + 20 = 100.
2. **Độ giãn nở**: mặc định **7** nếu người dùng không nói khác. Nếu họ nêu số khác, dùng số đó.
3. **Quy ước tính** (đã được người dùng chấp nhận):
   - Kích thước trong bản vẽ là kích thước **ngoài**. Tổng chiều dài trải = tổng các đoạn ngoài − (số chỗ gấp × độ giãn nở).
   - Mỗi chỗ gấp là **vùng rộng bằng độ giãn nở**, vẽ bằng **2 đường dash-dot cách nhau đúng bằng độ giãn nở**, chạy hết bề rộng tấm.
   - Đoạn thẳng đầu/cuối = kích thước ngoài − độ giãn nở. Đoạn giữa = kích thước ngoài − 2 × độ giãn nở.
   - Ví dụ chi tiết chữ U 45 / 237 / 45, rộng 100, giãn nở 7: dài 313, vùng gấp tại x = 38–45 và 268–275.
4. **Lập file spec JSON** rồi chạy script (xem mục Script). Không tự viết lại code DXF.
5. **Trình bày** file bằng `present_files`. Tóm tắt ngắn: cách đọc 3 hình, kích thước trải, vị trí đường gấp, toạ độ lỗ, và **các giả định** để người dùng kiểm tra (nhất là cách hiểu độ giãn nở và chiều dày tôn nếu không có trên bản vẽ).

## Script

`scripts/gen_flat.py spec.json output.dxf`

Spec mẫu (chi tiết U, xem `references/example_u.json`):

```json
{
  "segments": [45, 237, 45],
  "width": 100,
  "bend": 7,
  "holes": [
    {"seg": 0, "from_start": 20, "y": 20, "d": 12},
    {"seg": 0, "from_start": 20, "y": 80, "d": 12},
    {"seg": 2, "from_end": 20, "y": 20, "d": 12},
    {"seg": 2, "from_end": 20, "y": 80, "d": 12}
  ]
}
```

- `segments`: các đoạn kích thước ngoài theo thứ tự dọc tấm; số chỗ gấp = số đoạn − 1.
- Lỗ: dùng `seg` + `from_start` (tính từ đầu đoạn thẳng, với đoạn đầu là từ mép tự do) hoặc `from_end` (tính từ cuối đoạn thẳng, với đoạn cuối là từ mép tự do), hoặc toạ độ tuyệt đối `x`. `y` tính từ mép dưới, `d` là đường kính.
- Tuỳ chọn: `"bend_angle_note"` không cần thiết; mặc định mọi chỗ gấp 90°.

Script tạo: layer `OUTLINE` (xanh lá), `BEND` (trắng, dash-dot), `HOLES` (xanh lá), `CENTER` (đỏ, dấu tâm lỗ), `DIM` (cyan, kích thước độ giãn nở, tổng dài, bề rộng, vị trí lỗ). Định dạng DXF R12, mở được trên AutoCAD và hầu hết phần mềm CAD. Kích thước là các đoạn thẳng và chữ, chưa phải DIMENSION chuẩn; nói rõ điều này nếu người dùng cần.

## Lưu ý

- Nếu bản vẽ không có chỗ gấp (tấm phẳng) thì chỉ vẽ viền và lỗ.
- Nếu gấp khác 90° hoặc gấp nhiều lớp phức tạp, nêu giả định rõ và hỏi người dùng công thức giãn nở của xưởng.
- Nếu bản vẽ mờ, không chắc một kích thước, ghi rõ chỗ không chắc trong phần tóm tắt thay vì đoán âm thầm.
- Đặt tên file có kích thước, ví dụ `trai_<mô tả>_<dài>x<rộng>_gian_no<số>.dxf`, lưu ở `/mnt/user-data/outputs/`.
