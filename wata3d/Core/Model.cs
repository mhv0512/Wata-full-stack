using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
namespace Wata3D;

// Quy tắc xưởng, sửa được trong file quytac.json cạnh file exe
public class Rules
{
    public int MauKichThuoc { get; set; } = 4;
    public Dictionary<string, double[]> ThoThut { get; set; } = new() { ["1.6"] = new[] { .5, 1.8 }, ["2.3"] = new[] { 1, 2.5 }, ["2.5"] = new[] { 1, 2.8 }, ["3.2"] = new[] { 1.5, 3.5 }, ["4.5"] = new[] { 2.0, 5 } };
    public Dictionary<string, double> Sukima { get; set; } = new() { ["2.3"] = .2, ["3.2"] = .3 };
    public Dictionary<string, double> LoDaiOcHan { get; set; } = new() { ["4"] = 7, ["5"] = 7, ["6"] = 9, ["8"] = 11, ["10"] = 13, ["12"] = 15, ["16"] = 19, ["20"] = 24, ["24"] = 28 };
    public double TruDauThanh { get; set; } = .5;   // thanh tăng cứng: mỗi đầu trừ 0.5
    public static readonly JsonSerializerOptions J = new() { WriteIndented = true, Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping, Converters = { new JsonStringEnumConverter() } };
    static string K(double t) => t.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture);
    public (double tho, double thut) Goc(double t) => ThoThut.TryGetValue(K(t), out var v) ? (v[0], v[1]) : (t / 2, t + .2);
    public double Khe(double t) => Sukima.TryGetValue(K(t), out var v) ? v : .2;
    public double? LoWN(int m) => LoDaiOcHan.TryGetValue(m.ToString(), out var v) ? v : null;
    public bool CoKhe(double t) => Sukima.ContainsKey(K(t));
    public static Rules Load(string file)
    {
        if (File.Exists(file)) return JsonSerializer.Deserialize<Rules>(File.ReadAllText(file), J) ?? new();
        var r = new Rules(); try { File.WriteAllText(file, JsonSerializer.Serialize(r, J)); } catch { } return r;
    }
}

public enum Kind { Tam, ThanhL, ThanhC, ThepU, ThepL, Profin, Hop }   // Hop = khối hộp nhập tay

public class Hole { public double U { get; set; } public double V { get; set; } public double D { get; set; } public int M { get; set; } }   // M>0: có đai ốc hàn

// Một chi tiết trong hệ tọa độ của tấm: u sang phải, v lên trên, w từ mặt ngoài vào trong
public class Elem
{
    public bool Dung { get; set; } = true;
    public string Ma { get; set; } = "";
    public Kind Loai { get; set; }
    public double U0 { get; set; } public double U1 { get; set; }
    public double V0 { get; set; } public double V1 { get; set; }
    public double W0 { get; set; } public double W1 { get; set; }
    public double T { get; set; }
    public string Truc { get; set; } = "u";              // thanh chạy theo trục nào
    public string Canh { get; set; } = "";               // ThanhL/ThepL: cánh đứng ở phía "0" hay "1"
    public double[] Mep { get; set; } = new double[4];   // Tam: mép gập trong (trái, phải, dưới, trên); -1 = cạnh đó không gập
    public List<Hole> Lo { get; set; } = new();          // lỗ trên mặt chính
    public List<double[]> LoCanh { get; set; } = new();  // lỗ trên cạnh gập: {cạnh 0..3, vị trí, w, D, M}
    public List<double[]> Prf { get; set; }              // Profin: {x,y} trong mặt phẳng vuông góc trục (u: v,w ; v: u,w)
    public bool Dot { get; set; }                        // tôn đột lỗ (chỉ tô màu khác)
    public string Ghi { get; set; } = "";
    [JsonIgnore] public double Lu => U1 - U0; [JsonIgnore] public double Lv => V1 - V0;
}
public class Place { public string Mat { get; set; } = "Trước"; public double X { get; set; } public double Y { get; set; } public double Z { get; set; } public int Xoay { get; set; } public bool Lat { get; set; } public bool Tim { get; set; } = true; }

public class Part
{
    public bool Dung { get; set; } = true;
    public string Ma { get; set; } = ""; public string Ten { get; set; } = ""; public string VatLieu { get; set; } = "";
    public double T { get; set; } public int SL { get; set; } = 1; public bool DoiXung { get; set; }
    public string File { get; set; } = "";
    public double W { get; set; } public double H { get; set; } public double D { get; set; }
    public List<Elem> CT { get; set; } = new(); public List<Place> ViTri { get; set; } = new();
}
public class Warn { public string Ma { get; set; } public string Noi { get; set; } public double[] P { get; set; } }
public class Project
{
    public string Ten { get; set; } = ""; public string BanLap { get; set; } = ""; public List<Part> Tam { get; set; } = new(); public List<Elem> ThepHinh { get; set; } = new();
    public List<Warn> Hoi { get; set; } = new();
    public void Ask(string ma, string noi) { if (!Hoi.Any(h => h.Ma == ma && h.Noi == noi)) Hoi.Add(new Warn { Ma = ma, Noi = noi }); }
    public void Save(string f) => System.IO.File.WriteAllText(f, JsonSerializer.Serialize(this, Rules.J));
    public static Project Load(string f) => JsonSerializer.Deserialize<Project>(System.IO.File.ReadAllText(f), Rules.J);
}
