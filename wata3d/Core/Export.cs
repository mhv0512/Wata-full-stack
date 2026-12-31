using System.Globalization;
using System.Text;
using System.Text.Json;
using ACadSharp; using ACadSharp.Entities; using ACadSharp.Tables; using CSMath;
namespace Wata3D;

public class Inst { public string Id, G, Name, Mat, Size, Kind, Src, Blank = "—"; public int Bends, Mesh; public double[] Off, Ex; public List<(double[] lo, double[] hi)> Boxes = new(); }
public class Model
{
    public List<Mesh> Meshes = new(); public List<Inst> Parts = new(); public List<(string a, string b, double v, double[] p)> Clash = new(); public double[] Lo, Hi; public Project P;
    static string N(double x) => x.ToString("0.##", CultureInfo.InvariantCulture);
    public static Model Build(Project P, Rules R)
    {
        var M = new Model { P = P }; var cache = new Dictionary<string, int>();
        void Add(string key, List<Prism> ps, Func<double, double, double, double[]> map, bool flip, Inst it)
        {
            if (!cache.TryGetValue(key, out var k)) { cache[key] = k = M.Meshes.Count; M.Meshes.Add(Solid.Build(ps, map, flip)); }
            it.Mesh = k; foreach (var p in ps) if (p.Boxy) { var (l, h) = p.Bound(); var a = map(l[0], l[1], l[2]); var b = map(h[0], h[1], h[2]); it.Boxes.Add((a.Zip(b, Math.Min).Zip(it.Off, (x, y) => x + y).ToArray(), a.Zip(b, Math.Max).Zip(it.Off, (x, y) => x + y).ToArray())); }
            M.Parts.Add(it);
        }
        foreach (var p in P.Tam.Where(p => p.Dung)) foreach (var q in p.ViTri)
            {
                var map = Pose.Map(p, q); bool fl = Pose.Flip(q); var ax = Pose.Axes(q.Mat).i; var off = new[] { q.X, q.Y, q.Z }; bool tray = p.CT.Any(e => e.Loai == Kind.Tam); var ex = new double[3]; if (tray) ex[ax.ax] = -ax.s; int i = 0;
                foreach (var e in p.CT.Where(e => e.Dung))
                {
                    i++; var key = $"{p.Ma}|{i}|{q.Mat}|{q.Xoay}|{q.Lat}"; double S(double x) => R.TruDauThanh * 2 is var z ? x - z : x;
                    string nm = e.Loai switch { Kind.Tam => p.Ten, Kind.ThanhL => "Tăng cứng L", Kind.ThanhC => "Tăng cứng C", Kind.ThepU => "Thép " + e.Ghi, Kind.Hop => e.Dot ? "パンチング板" : "Tấm", _ => "Chi tiết gập" }, sz, bl = "—"; int bd = 0; double nb = Nobi(e.T);
                    switch (e.Loai)
                    {
                        case Kind.Tam: { double a = 0, b = 0; for (int k = 0; k < 4; k++) if (e.Mep[k] >= 0) { bd++; double add = e.W1 - nb; if (e.Mep[k] > e.T) { bd++; add += e.Mep[k] - nb; } if (k < 2) a += add; else b += add; } sz = $"{N(e.Lu)} × {N(e.Lv)} × {N(e.W1)}"; if (nb > 0) bl = $"{N(e.Lu + a)} × {N(e.Lv + b)}"; break; }
                        case Kind.ThanhL: case Kind.ThanhC: { double L = S(e.Truc == "u" ? e.Lu : e.Lv), w = e.Truc == "u" ? e.Lv : e.Lu, h = e.W1 - e.W0; bd = e.Loai == Kind.ThanhC ? 2 : 1; sz = $"L={N(L)}"; nm += $" {N(h)}×{N(w)}" + (bd == 2 ? $"×{N(h)}" : ""); if (nb > 0) bl = $"{N(w + bd * h - bd * nb)} × {N(L)}"; break; }
                        case Kind.ThepU: sz = $"L={N(S(e.Truc == "u" ? e.Lu : e.Lv))}"; break;
                        case Kind.Profin: sz = $"L={N(e.Truc == "u" ? e.Lu : e.Lv)}"; bl = "chờ tenkai"; break;
                        default: sz = $"{N(e.Lu)} × {N(e.Lv)} × {N(e.W1 - e.W0)}"; break;
                    }
                    var it = new Inst { Id = e.Ma, G = p.Ma, Name = nm, Mat = e.Loai == Kind.ThepU ? "SS400 (要確認)" : e.Dot ? "t" + N(e.T) + " (vật liệu 要確認)" : p.VatLieu, Size = sz, Blank = bl, Bends = bd, Kind = e.Loai == Kind.ThepU ? "steel" : e.Dot ? "perf" : "sheet", Src = p.File, Off = off, Ex = ex.Select(x => x * (e.Loai == Kind.Tam ? 1 : .55)).ToArray() };
                    Add(key, Solid.Elem(e, R), map, fl, it);
                    // đai ốc hàn mặt trong
                    if (e.Loai != Kind.Tam) continue; int n = 0;
                    var L2 = e.Lo.Where(h => h.M > 0).Select(h => { var u = p.CT.FirstOrDefault(z => z.Dung && z.Loai == Kind.ThepU && z.Lo.Contains(h)) ?? p.CT.FirstOrDefault(z => z.Dung && z.Loai == Kind.ThepU && z.Lo.Any(y => y.U == h.U && y.V == h.V)); return (h.M, Solid.WeldNut(h.M, 2, h.U, h.V, u == null ? e.T : u.W0 + u.T, 1)); })
                        .Concat(e.LoCanh.Where(h => h[4] > 0).Select(h => { int k = (int)h[0]; double b = k switch { 0 => e.U0 + e.T, 1 => e.U1 - e.T, 2 => e.V0 + e.T, _ => e.V1 - e.T }; return ((int)h[4], Solid.WeldNut((int)h[4], k < 2 ? 0 : 1, h[1], h[2], b, k % 2 == 0 ? 1 : -1)); }));
                    foreach (var (m, pr) in L2) Add(key + "|wn" + n++, new() { pr }, map, fl, new Inst { Id = "WN M" + m, G = p.Ma, Name = $"Đai ốc hàn M{m}", Mat = "mô phỏng", Size = "M" + m, Kind = "wn", Src = p.File, Off = off, Ex = ex.Select(x => x * .55).ToArray() });
                }
            }
        int j = 0; foreach (var e in P.ThepHinh.Where(e => e.Dung)) { double[] L = { e.U1 - e.U0, e.V1 - e.V0, e.W1 - e.W0 }; Add($"T{j++}", Solid.Elem(e, R), (u, v, w) => new[] { u, v, w }, false, new Inst { Id = e.Ma, G = "Thép", Name = e.Ghi, Mat = "SS400 (要確認)", Size = $"{N(L[0])} × {N(L[1])} × {N(L[2])}", Kind = "steel", Src = "nhập tay", Off = new double[3], Ex = new double[3] }); }
        M.Lo = new[] { 1e9, 1e9, 1e9 }; M.Hi = new[] { -1e9, -1e9, -1e9 };
        foreach (var p in M.Parts) foreach (var v in M.Meshes[p.Mesh].V) for (int k = 0; k < 3; k++) { M.Lo[k] = Math.Min(M.Lo[k], v[k] + p.Off[k]); M.Hi[k] = Math.Max(M.Hi[k], v[k] + p.Off[k]); }
        M.FindClash(); return M;
    }
    static double Nobi(double t) => t switch { 1.6 => 3, 2.3 => 4, 3.2 => 5.4, 4.5 => 7, 6 => 9, _ => 0 };   // 伸び Watanabe, nếp 90 độ
    void FindClash()
    {
        var A = Parts.Where(p => p.Kind != "wn").ToList(); var bb = A.Select(p => (lo: Enumerable.Range(0, 3).Select(k => p.Boxes.Count == 0 ? 1e9 : p.Boxes.Min(b => b.lo[k])).ToArray(), hi: Enumerable.Range(0, 3).Select(k => p.Boxes.Count == 0 ? -1e9 : p.Boxes.Max(b => b.hi[k])).ToArray())).ToList();
        for (int i = 0; i < A.Count; i++) for (int j = i + 1; j < A.Count; j++)
            {
                if (Enumerable.Range(0, 3).Any(k => bb[i].lo[k] >= bb[j].hi[k] - .3 || bb[j].lo[k] >= bb[i].hi[k] - .3)) continue; double best = 0; double[] at = null;
                foreach (var a in A[i].Boxes) foreach (var b in A[j].Boxes) { var d = Enumerable.Range(0, 3).Select(k => Math.Min(a.hi[k], b.hi[k]) - Math.Max(a.lo[k], b.lo[k])).ToArray(); double m = d.Min(); if (m > .3 && m > best) { best = m; at = Enumerable.Range(0, 3).Select(k => (Math.Min(a.hi[k], b.hi[k]) + Math.Max(a.lo[k], b.lo[k])) / 2).ToArray(); } }
                if (best > 0) Clash.Add((A[i].Id, A[j].Id, best, at));
            }
    }
    public void Html(string file)
    {
        string Asset(string n) { using var s = typeof(Model).Assembly.GetManifestResourceStream(n); using var r = new StreamReader(s, Encoding.UTF8); return r.ReadToEnd().Replace("</script", "<\\/script"); }
        var gs = Parts.Select(p => p.G).Distinct().ToList(); double R3(double x) => Math.Round(x, 3) + 0.0;
        var o = new
        {
            ten = P.Ten, size = Hi.Zip(Lo, (a, b) => Math.Round(a - b, 1)).ToArray(), lo = Lo, hi = Hi,
            groups = gs.Select(g => new[] { g, P.Tam.FirstOrDefault(p => p.Ma == g)?.Ten ?? (g == "Thép" ? "Thép hình" : g) }),
            meshes = Meshes.Select(m => new object[] { m.V.SelectMany(v => v.Select(R3)), m.F.SelectMany(f => f), m.E.SelectMany(e => e) }),
            parts = Parts.Select(p => new { id = p.Id, g = p.G, name = p.Name, mat = p.Mat, size = p.Size, blank = p.Blank, bends = p.Bends, kind = p.Kind, src = p.Src, off = p.Off.Select(R3), ex = p.Ex, mesh = p.Mesh }),
            q = ClashText().Select(c => new { t = c.t, s = c.s, p = c.p, g = "" }).Concat(P.Hoi.Select(h => new { t = gs.Contains(h.Ma.Split(", ")[0]) ? "Tấm " + h.Ma : h.Ma, s = h.Noi, p = h.P, g = gs.Contains(h.Ma) ? h.Ma : "" }))
        };
        var js = JsonSerializer.Serialize(o, new JsonSerializerOptions { Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }).Replace("</", "<\\/");
        using var ts = typeof(Model).Assembly.GetManifestResourceStream("mau.html"); using var tr = new StreamReader(ts, Encoding.UTF8);
        var h = tr.ReadToEnd().Split("<!--LIBS-->"); var h2 = h[1].Split("<!--DATA-->");
        File.WriteAllText(file, h[0].Replace("%TEN%", System.Net.WebUtility.HtmlEncode(P.Ten)) + "<script>" + Asset("three.min.js") + "</script><script>" + Asset("OrbitControls.js") + "</script>" + h2[0] + "<script>window.MODEL=" + js + "</script>" + h2[1], new UTF8Encoding(false));
    }
    public IEnumerable<(string t, string s, double[] p)> ClashText() => Clash.GroupBy(c => (c.a, c.b)).OrderByDescending(g => g.Max(c => c.v)).Select(g => { var m = g.MaxBy(c => c.v); return ($"Va chạm {g.Key.a} và {g.Key.b}", $"Chồng nhau khoảng {N(m.v)} mm" + (g.Count() > 1 ? $", {g.Count()} chỗ." : "."), m.p); });

    static string Ascii(string s) { s = s.Replace('đ', 'd').Replace('Đ', 'D').Normalize(NormalizationForm.FormKD); var b = new StringBuilder(); foreach (var c in s) b.Append(c < 128 && (char.IsLetterOrDigit(c) || c is '-' or '_') ? c : c >= 0x300 && c < 0x370 ? "" : "_"); return b.ToString().Trim('_') is { Length: > 0 } r ? r : "X"; }
    // DWG 3D: mỗi hình là một block 3DFACE, mỗi chi tiết là một INSERT trên layer theo mã
    public CadDocument Cad()
    {
        var d = new CadDocument(ACadVersion.AC1015); d.Header.InsUnits = ACadSharp.Types.Units.UnitsType.Millimeters;
        short[] pal = { 150, 190, 130, 40, 50, 20, 8, 200, 90, 30 }; var gs = Parts.Select(p => p.G).Distinct().ToList(); var lays = new Dictionary<string, Layer>(); var blk = new Dictionary<int, BlockRecord>();
        Layer Lay(string n, short c) { if (!lays.TryGetValue(n, out var l)) { lays[n] = l = new Layer(n) { Color = new Color(c) }; d.Layers.Add(l); } return l; }
        foreach (var p in Parts)
        {
            var ly = Lay(Ascii(p.Id), p.Kind == "wn" ? (short)250 : pal[gs.IndexOf(p.G) % pal.Length]);
            if (!blk.TryGetValue(p.Mesh, out var b))
            {
                b = new BlockRecord($"P{p.Mesh + 1:000}_{Ascii(p.Id)}"); d.BlockRecords.Add(b); blk[p.Mesh] = b; var m = Meshes[p.Mesh]; var vis = m.E.Select(e => (Math.Min(e[0], e[1]), Math.Max(e[0], e[1]))).ToHashSet(); XYZ X(int i) => new(m.V[i][0], m.V[i][1], m.V[i][2]);
                foreach (var f in m.F)
                {
                    var fl = InvisibleEdgeFlags.Third; var bits = new[] { InvisibleEdgeFlags.First, InvisibleEdgeFlags.Second, InvisibleEdgeFlags.Fourth }; for (int k = 0; k < 3; k++) if (!vis.Contains((Math.Min(f[k], f[(k + 1) % 3]), Math.Max(f[k], f[(k + 1) % 3])))) fl |= bits[k];
                    b.Entities.Add(new Face3D { FirstCorner = X(f[0]), SecondCorner = X(f[1]), ThirdCorner = X(f[2]), FourthCorner = X(f[2]), Flags = fl });
                }
            }
            d.Entities.Add(new Insert(b) { InsertPoint = new XYZ(p.Off[0], p.Off[1], p.Off[2]), Layer = ly });
            if (p.Kind != "wn") foreach (var (c, n, r) in Meshes[p.Mesh].Rim) { double nx = n[0], ny = n[1], nz = n[2], x = c[0] + p.Off[0], y = c[1] + p.Off[1], z = c[2] + p.Off[2]; d.Entities.Add(new Circle { Radius = r, Normal = new XYZ(nx, ny, nz), Center = Ocs(x, y, z, nx, ny, nz), Layer = Lay("LO-TRON", 1) }); }
        }
        double h = Enumerable.Range(0, 3).Max(k => Hi[k] - Lo[k]) / 60; int i = 0;
        foreach (var s in new[] { Ascii(P.Ten).Replace('_', ' '), "TOOL TU DUNG - CHUA KY SU DUYET - KHONG DUNG DE CAT", "X=ngang  Y=sau  Z=cao  (mm)" }) d.Entities.Add(new TextEntity { Value = s, Height = h, InsertPoint = new XYZ(Lo[0], Lo[1] - h * (6 + 1.8 * i++), Lo[2]), Layer = Lay("CHUTHICH", 1) });
        foreach (var vp in d.VPorts) { double diag = Math.Sqrt(Enumerable.Range(0, 3).Sum(k => Math.Pow(Hi[k] - Lo[k], 2))); vp.Target = new XYZ((Lo[0] + Hi[0]) / 2, (Lo[1] + Hi[1]) / 2, (Lo[2] + Hi[2]) / 2); vp.Direction = new XYZ(-1500, -2500, 1300); vp.ViewHeight = diag * 1.15; vp.Center = new XY(0, 0); vp.ShowGrid = false; }
        return d;
    }
    // tâm tròn trong DWG ghi theo hệ trục riêng của mặt phẳng (OCS)
    static XYZ Ocs(double x, double y, double z, double nx, double ny, double nz)
    {
        double[] n = { nx, ny, nz }, a = Math.Abs(nx) < 1 / 64.0 && Math.Abs(ny) < 1 / 64.0 ? new[] { nz, 0, -nx } : new[] { -ny, nx, 0 }; double l = Math.Sqrt(a.Sum(q => q * q)); a = a.Select(q => q / l).ToArray(); double[] b = { n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0] };
        return new XYZ(x * a[0] + y * a[1] + z * a[2], x * b[0] + y * b[1] + z * b[2], x * nx + y * ny + z * nz);
    }
    public void Dwg(string f) { using var s = new MemoryStream(); using (var w = new ACadSharp.IO.DwgWriter(s, Cad())) w.Write(); File.WriteAllBytes(f, s.ToArray()); }
    public void Dxf(string f) { using var s = new MemoryStream(); using (var w = new ACadSharp.IO.DxfWriter(s, Cad(), false)) w.Write(); File.WriteAllBytes(f, s.ToArray()); }
    // đọc ngược file DWG vừa ghi để chắc là đủ chi tiết
    public string Verify(string f)
    {
        using var r = new ACadSharp.IO.DwgReader(f); var d = r.Read(); int ins = d.Entities.OfType<Insert>().Count(), fa = d.BlockRecords.Where(b => b.Name.StartsWith('P') && b.Name.Contains('_')).Sum(b => b.Entities.OfType<Face3D>().Count()), want = Meshes.Sum(m => m.F.Count);
        return ins == Parts.Count && fa == want ? "" : $"DWG đọc ngược không khớp: {ins}/{Parts.Count} chi tiết, {fa}/{want} mặt";
    }
}
