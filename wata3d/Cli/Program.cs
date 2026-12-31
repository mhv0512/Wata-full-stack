// Bản dòng lệnh để thử: Wata3D.Cli <thư mục | file .w3d.json> [thư mục kết quả]
using Wata3D;
var R = new Rules(); var P = args[0].EndsWith(".json") ? Project.Load(args[0]) : Pipeline.Read(args[0], R, Console.WriteLine);
foreach (var h in P.Hoi) Console.WriteLine($"? {h.Ma}: {h.Noi}");
if (args.Length < 2) return;
var m = Model.Build(P, R); Directory.CreateDirectory(args[1]); var f = Path.Combine(args[1], "ket_qua"); m.Html(f + ".html"); m.Dwg(f + ".dwg"); m.Dxf(f + ".dxf"); P.Save(f + ".w3d.json");
Console.WriteLine($"{m.Parts.Count} chi tiết, bao {string.Join(" ", m.Lo)} .. {string.Join(" ", m.Hi)} [{m.Verify(f + ".dwg")}]"); foreach (var c in m.ClashText()) Console.WriteLine($"! {c.t}: {c.s}");
