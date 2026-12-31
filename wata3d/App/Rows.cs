using System.ComponentModel;
using System.Globalization;
namespace Wata3D;

// Các dòng hiện trong bảng. Đọc từ Project ra và ghi ngược lại trước khi dựng.
class TamRow
{
    [Browsable(false)] public Part P = new();
    [DisplayName("Dùng")] public bool Dung { get => P.Dung; set => P.Dung = value; }
    [DisplayName("Mã tấm"), ReadOnly(true)] public string Ma => P.Ma;
    [DisplayName("Tên")] public string Ten { get => P.Ten; set => P.Ten = value ?? ""; }
    [DisplayName("Vật liệu")] public string VatLieu { get => P.VatLieu; set => P.VatLieu = value ?? ""; }
    [DisplayName("Số lượng")] public int SL { get => P.SL; set => P.SL = value; }
    [DisplayName("Ngang")] public double W { get => P.W; set => P.W = value; }
    [DisplayName("Cao")] public double H { get => P.H; set => P.H = value; }
    [DisplayName("Dày hộp")] public double D { get => P.D; set => P.D = value; }
    [DisplayName("File"), ReadOnly(true)] public string File => P.File;
}
class CtRow
{
    static readonly CultureInfo I = CultureInfo.InvariantCulture;
    [Browsable(false)] public Elem E = new() { Loai = Kind.Hop, T = 2.3 };
    static double[] Nums(string s) => (s ?? "").Split(new[] { '/', ',', ' ' }, StringSplitOptions.RemoveEmptyEntries).Select(x => double.Parse(x, I)).ToArray();
    [DisplayName("Dùng")] public bool Dung { get => E.Dung; set => E.Dung = value; }
    [DisplayName("Tấm")] public string Tam { get; set; } = "";
    [DisplayName("Mã")] public string Ma { get => E.Ma; set => E.Ma = value ?? ""; }
    [DisplayName("Loại")] public Kind Loai { get => E.Loai; set => E.Loai = value; }
    [DisplayName("Chạy theo")] public string Truc { get => E.Truc; set => E.Truc = value; }
    [DisplayName("Trái")] public double U0 { get => E.U0; set => E.U0 = value; }
    [DisplayName("Phải")] public double U1 { get => E.U1; set => E.U1 = value; }
    [DisplayName("Dưới")] public double V0 { get => E.V0; set => E.V0 = value; }
    [DisplayName("Trên")] public double V1 { get => E.V1; set => E.V1 = value; }
    [DisplayName("Từ mặt ngoài")] public double W0 { get => E.W0; set => E.W0 = value; }
    [DisplayName("Đến")] public double W1 { get => E.W1; set => E.W1 = value; }
    [DisplayName("t")] public double T { get => E.T; set => E.T = value; }
    [DisplayName("Cánh")] public string Canh { get => E.Canh; set => E.Canh = value ?? ""; }
    [DisplayName("Mép trái/phải/dưới/trên")] public string Mep { get => E.Loai == Kind.Tam ? string.Join("/", E.Mep.Select(x => x.ToString(I))) : ""; set { var a = Nums(value); if (a.Length == 4) E.Mep = a; } }
    [DisplayName("Lỗ (ngang, cao, φ, M hàn; ...)")] public string Lo
    {
        get => string.Join("; ", E.Lo.Select(h => string.Create(I, $"{h.U}, {h.V}, {h.D}, {h.M}")));
        set => E.Lo = (value ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).Select(Nums).Where(a => a.Length >= 3).Select(a => new Hole { U = a[0], V = a[1], D = a[2], M = a.Length > 3 ? (int)a[3] : 0 }).ToList();
    }
    [DisplayName("Ghi chú")] public string Ghi { get => E.Ghi; set => E.Ghi = value ?? ""; }
}
class VtRow
{
    [Browsable(false)] public Place Q = new() { Tim = true };
    [DisplayName("Tấm")] public string Tam { get; set; } = "";
    [DisplayName("Mặt ngoài quay về")] public string Mat { get => Q.Mat; set => Q.Mat = value; }
    [DisplayName("X (ngang)")] public double X { get => Q.X; set => Q.X = value; }
    [DisplayName("Y (sâu)")] public double Y { get => Q.Y; set => Q.Y = value; }
    [DisplayName("Z (cao)")] public double Z { get => Q.Z; set => Q.Z = value; }
    [DisplayName("Xoay")] public int Xoay { get => Q.Xoay; set => Q.Xoay = value; }
    [DisplayName("Đối xứng")] public bool Lat { get => Q.Lat; set => Q.Lat = value; }
    [DisplayName("Tool tự tìm"), ReadOnly(true)] public bool Tim => Q.Tim;
}
class ThepRow
{
    [Browsable(false)] public Elem E = new() { Loai = Kind.ThepL, T = 6, Truc = "x", Canh = "00", Ma = "L-1", Ghi = "L50×50×6" };
    [DisplayName("Dùng")] public bool Dung { get => E.Dung; set => E.Dung = value; }
    [DisplayName("Mã")] public string Ma { get => E.Ma; set => E.Ma = value ?? ""; }
    [DisplayName("Tên")] public string Ghi { get => E.Ghi; set => E.Ghi = value ?? ""; }
    [DisplayName("Loại")] public Kind Loai { get => E.Loai; set => E.Loai = value; }
    [DisplayName("Chạy theo")] public string Truc { get => E.Truc; set => E.Truc = value; }
    [DisplayName("X từ")] public double X0 { get => E.U0; set => E.U0 = value; }
    [DisplayName("X đến")] public double X1 { get => E.U1; set => E.U1 = value; }
    [DisplayName("Y từ")] public double Y0 { get => E.V0; set => E.V0 = value; }
    [DisplayName("Y đến")] public double Y1 { get => E.V1; set => E.V1 = value; }
    [DisplayName("Z từ")] public double Z0 { get => E.W0; set => E.W0 = value; }
    [DisplayName("Z đến")] public double Z1 { get => E.W1; set => E.W1 = value; }
    [DisplayName("t")] public double T { get => E.T; set => E.T = value; }
    [DisplayName("Góc chữ L")] public string Canh { get => E.Canh; set => E.Canh = value; }
}
class HoiRow { [DisplayName("Ở đâu")] public string Ma { get; set; } [DisplayName("Cần kiểm")] public string Noi { get; set; } }
