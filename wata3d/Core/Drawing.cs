using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;
namespace Wata3D;

// Nét vẽ đã đưa về dạng đơn giản: đoạn thẳng, vòng tròn, chữ. Tọa độ còn theo bản vẽ (chưa nhân tỉ lệ).
public record struct Seg(double X0, double Y0, double X1, double Y1, int Color, string Lt)
{
    public readonly double Len => Math.Sqrt((X1 - X0) * (X1 - X0) + (Y1 - Y0) * (Y1 - Y0));
    public readonly bool H => Math.Abs(Y1 - Y0) < 1e-3 * Math.Max(1, Math.Abs(X1 - X0));
    public readonly bool V => Math.Abs(X1 - X0) < 1e-3 * Math.Max(1, Math.Abs(Y1 - Y0));
    public readonly bool Solid => Lt == "" || Lt.StartsWith("CONTIN") || Lt == "BYLAYER" || Lt == "BYBLOCK";
    public readonly bool Center => Lt.Contains("CENTER") || Lt.Contains("DASHDOT");
    public readonly bool Phantom => Lt.Contains("PHANTOM") || Lt.Contains("DIVIDE");
    public readonly bool Arrow => false;
}
public record struct Circ(double X, double Y, double R, int Color);
public record struct Txt(double X, double Y, double H, double Rot, string S);
public record struct DimE(double Measured, double Factor, string Text);

public class Drawing
{
    public string Path, Name;
    public List<Seg> Segs = new(); public List<Circ> Circles = new(); public List<Txt> Texts = new(); public List<DimE> Dims = new();
    public List<Seg> ArcSegs = new();   // cung tròn đã chia nhỏ
    public string Stem => System.IO.Path.GetFileNameWithoutExtension(Path);

    static Drawing() => Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);

    public static Drawing Load(string path)
    {
        var d = new Drawing { Path = path, Name = System.IO.Path.GetFileName(path) };
        if (path.EndsWith(".dxf", StringComparison.OrdinalIgnoreCase)) DxfIn.Read(path, d); else DwgIn.Read(path, d);
        return d;
    }
    internal void AddArc(double cx, double cy, double r, double a0, double a1, int color, string lt, Aff m)
    {
        if (a1 <= a0) a1 += 2 * Math.PI;
        int n = Math.Max(3, (int)Math.Ceiling((a1 - a0) / (Math.PI / 12)));
        for (int i = 0; i < n; i++)
        {
            var p = m.Do(cx + r * Math.Cos(a0 + (a1 - a0) * i / n), cy + r * Math.Sin(a0 + (a1 - a0) * i / n));
            var q = m.Do(cx + r * Math.Cos(a0 + (a1 - a0) * (i + 1) / n), cy + r * Math.Sin(a0 + (a1 - a0) * (i + 1) / n));
            ArcSegs.Add(new Seg(p.x, p.y, q.x, q.y, color, lt));
        }
    }
    internal void AddLine(double x0, double y0, double x1, double y1, int c, string lt, Aff m)
    {
        var p = m.Do(x0, y0); var q = m.Do(x1, y1);
        if (Math.Abs(p.x - q.x) + Math.Abs(p.y - q.y) > 1e-9) Segs.Add(new Seg(p.x, p.y, q.x, q.y, c, lt.ToUpperInvariant()));
    }
    // JWW đôi khi ghi chữ Nhật nhưng khai mã 1252: đọc ra chữ rác thì giải mã lại bằng 932
    static string Fix932(string s)
    {
        if (s.Any(c => c > 0x2E7F) || !s.Any(c => c >= 0x80)) return s;
        try
        {
            var b = new List<byte>(); var e = Encoding.GetEncoding(1252, new EncoderExceptionFallback(), new DecoderReplacementFallback("?"));
            foreach (var c in s) { if (c < 0x100 && c is >= '\u0080' and < '\u00A0' or < '\u0080') b.Add((byte)c); else b.AddRange(e.GetBytes(c.ToString())); }
            var t = Encoding.GetEncoding(932, EncoderFallback.ExceptionFallback, new DecoderExceptionFallback()).GetString(b.ToArray());
            return t;
        }
        catch { return s; }
    }
    internal static string Clean(string s)
    {
        s = Fix932(s ?? "");
        s = Regex.Replace(s ?? "", @"\\U\+([0-9A-Fa-f]{4})", m => ((char)Convert.ToInt32(m.Groups[1].Value, 16)).ToString());
        s = Regex.Replace(s, @"\\[ACcFfHQTWp][^;\\]*;|\\[LlOoKk]|[{}]", "").Replace("\\P", " ").Replace("%%c", "φ").Replace("%%C", "φ").Replace("%%d", "°").Replace("%%p", "±");
        return s.Trim();
    }
}
// Phép đổi tọa độ 2D cho block chèn (INSERT)
public readonly record struct Aff(double A, double B, double C, double D, double E, double F)
{
    public static readonly Aff Id = new(1, 0, 0, 1, 0, 0);
    public (double x, double y) Do(double x, double y) => (A * x + C * y + E, B * x + D * y + F);
    public double Scale => Math.Sqrt(Math.Abs(A * D - B * C));
    public double Angle => Math.Atan2(B, A);
    public Aff Insert(double x, double y, double sx, double sy, double rot, double bx, double by)
    {
        double c = Math.Cos(rot), s = Math.Sin(rot);
        var l = new Aff(c * sx, s * sx, -s * sy, c * sy, x - (c * sx * bx - s * sy * by), y - (s * sx * bx + c * sy * by));
        var o = Do(l.E, l.F);
        return new Aff(A * l.A + C * l.B, B * l.A + D * l.B, A * l.C + C * l.D, B * l.C + D * l.D, o.x, o.y);
    }
}

static class DxfIn
{
    class Ent { public string T; public List<(int c, string v)> G = new(); public List<Ent> Sub = new();
        public string S(int c, string d = "") { foreach (var g in G) if (g.c == c) return g.v; return d; }
        public double N(int c, double d = 0) { foreach (var g in G) if (g.c == c && double.TryParse(g.v, NumberStyles.Float, CultureInfo.InvariantCulture, out var x)) return x; return d; } }

    public static void Read(string path, Drawing d)
    {
        var raw = File.ReadAllBytes(path);
        if (Encoding.ASCII.GetString(raw, 0, Math.Min(22, raw.Length)).StartsWith("AutoCAD Binary DXF")) throw new Exception("DXF dạng nhị phân, hãy lưu lại DWG hoặc DXF thường");
        var lat = Encoding.Latin1.GetString(raw);
        var ver = Regex.Match(lat, @"\$ACADVER\s+1\s+(AC\d+)").Groups[1].Value;
        var cp = Regex.Match(lat, @"\$DWGCODEPAGE\s+3\s+(\S+)").Groups[1].Value.ToUpperInvariant();
        string all;
        if (string.CompareOrdinal(ver, "AC1021") >= 0) all = Encoding.UTF8.GetString(raw);
        else
        {
            int n = cp.Contains("932") || cp == "DOS932" ? 932 : cp.Contains("1258") ? 1258 : cp == "" ? 932 : cp.Contains("1252") ? 1252 : 932;
            if (n == 1252) { var t = Encoding.GetEncoding(932, EncoderFallback.ReplacementFallback, new DecoderReplacementFallback("\uFFFD")).GetString(raw); n = t.Contains('\uFFFD') ? 1252 : 932; }  // JWW hay ghi nhầm 1252
            all = Encoding.GetEncoding(n).GetString(raw);
        }
        var ln = all.Split('\n'); int p = 0;
        (int, string)? Next() { if (p + 1 >= ln.Length) return null; var a = ln[p].Trim(); var b = ln[p + 1].TrimEnd('\r'); p += 2; return int.TryParse(a, out var k) ? (k, b) : (-1, b); }
        var layers = new Dictionary<string, (int, string)>(StringComparer.OrdinalIgnoreCase); var blocks = new Dictionary<string, (double, double, List<Ent>)>(StringComparer.OrdinalIgnoreCase);
        var ents = new List<Ent>(); List<Ent> cur = null; Ent e = null; string sec = ""; Ent blk = null; bool old = false;
        void Close()
        {
            if (e == null) return;
            if (e.T == "LAYER" && sec == "TABLES") layers[e.S(2)] = ((int)Math.Abs(e.N(62, 7)), e.S(6, "CONTINUOUS").Trim());
            else if (e.T == "BLOCK") { blk = e; cur = new(); }
            else if (e.T == "ENDBLK") { if (blk != null) blocks[blk.S(2)] = (blk.N(10), blk.N(20), cur); blk = null; cur = null; }
            else if (sec == "ENTITIES" || (sec == "BLOCKS" && cur != null))
            {
                var L = sec == "ENTITIES" ? ents : cur;
                if (e.T == "POLYLINE") { old = true; L.Add(e); }
                else if (e.T == "VERTEX" && old && L.Count > 0) L[^1].Sub.Add(e);
                else { if (e.T == "SEQEND") old = false; else L.Add(e); }
            }
            e = null;
        }
        while (Next() is (int c, string v))
        {
            if (c == 0) { Close(); var t = v.Trim(); if (t == "SECTION") { var s = Next(); sec = s?.Item2.Trim() ?? ""; } else if (t == "ENDSEC") sec = ""; else if (t == "EOF") break; else e = new Ent { T = t }; }
            else e?.G.Add((c, v));
        }
        Close();
        void Walk(List<Ent> L, Aff m, int depth, string bl, int bc, string blt)
        {
            foreach (var q in L)
            {
                if (q.N(67) == 1 || q.N(60) == 1) continue;
                var ly = q.S(8).Trim(); if (ly == "0" && bl != null) ly = bl;
                layers.TryGetValue(ly, out var lt); int col = (int)q.N(62, 256); var typ = q.S(6, "BYLAYER").Trim();
                if (col == 256) col = lt.Item1 == 0 ? 7 : lt.Item1; else if (col == 0) col = bc;
                if (typ.Equals("BYLAYER", StringComparison.OrdinalIgnoreCase)) typ = lt.Item2 ?? "CONTINUOUS"; else if (typ.Equals("BYBLOCK", StringComparison.OrdinalIgnoreCase)) typ = blt;
                typ = typ.ToUpperInvariant();
                double fx = q.N(230, 1) < 0 ? -1 : 1;
                switch (q.T)
                {
                    case "LINE": d.AddLine(q.N(10), q.N(20), q.N(11), q.N(21), col, typ, m); break;
                    case "CIRCLE": { var o = m.Do(fx * q.N(10), q.N(20)); d.Circles.Add(new Circ(o.x, o.y, q.N(40) * m.Scale, col)); break; }
                    case "ARC": { double a = q.N(50) * Math.PI / 180, b = q.N(51) * Math.PI / 180; if (fx < 0) (a, b) = (Math.PI - b, Math.PI - a); d.AddArc(fx * q.N(10), q.N(20), q.N(40), a, b, col, typ, m); break; }
                    case "LWPOLYLINE":
                    case "POLYLINE":
                        {
                            var P = new List<(double x, double y, double b)>();
                            if (q.T == "POLYLINE") foreach (var v in q.Sub) P.Add((v.N(10), v.N(20), v.N(42)));
                            else foreach (var g in q.G) { double z = 0; if (g.c is 10 or 20 or 42) double.TryParse(g.v, NumberStyles.Float, CultureInfo.InvariantCulture, out z); if (g.c == 10) P.Add((z, 0, 0)); else if (g.c == 20 && P.Count > 0) P[^1] = (P[^1].x, z, 0); else if (g.c == 42 && P.Count > 0) P[^1] = (P[^1].x, P[^1].y, z); }
                            Poly(d, P, ((int)q.N(70) & 1) == 1, col, typ, m); break;
                        }
                    case "TEXT": case "MTEXT":
                        {
                            var s = q.T == "TEXT" ? q.S(1) : string.Concat(q.G.Where(g => g.c == 3).Select(g => g.v)) + q.S(1);
                            var o = m.Do(q.N(10), q.N(20)); s = Drawing.Clean(s); if (s != "") d.Texts.Add(new Txt(o.x, o.y, q.N(40, 1) * m.Scale, q.N(50) * Math.PI / 180 + m.Angle, s)); break;
                        }
                    case "DIMENSION": d.Dims.Add(new DimE(q.N(42), 1, Drawing.Clean(q.S(1)))); break;
                    case "INSERT":
                        if (depth < 6 && blocks.TryGetValue(q.S(2), out var bk)) Walk(bk.Item3, m.Insert(q.N(10), q.N(20), q.N(41, 1), q.N(42, 1), q.N(50) * Math.PI / 180, bk.Item1, bk.Item2), depth + 1, ly, col, typ); break;
                }
            }
        }
        Walk(ents, Aff.Id, 0, null, 7, "CONTINUOUS");
    }
    internal static void Poly(Drawing d, List<(double x, double y, double b)> P, bool closed, int col, string lt, Aff m)
    {
        for (int i = 0; i + 1 < P.Count + (closed ? 1 : 0); i++)
        {
            var a = P[i]; var c = P[(i + 1) % P.Count];
            if (Math.Abs(a.b) < 1e-6) { d.AddLine(a.x, a.y, c.x, c.y, col, lt, m); continue; }
            double th = 4 * Math.Atan(a.b), dx = c.x - a.x, dy = c.y - a.y, L = Math.Sqrt(dx * dx + dy * dy); if (L < 1e-9) continue;
            double r = L / 2 / Math.Sin(Math.Abs(th) / 2), h = r * Math.Cos(Math.Abs(th) / 2) * Math.Sign(a.b);
            double cx = (a.x + c.x) / 2 - dy / L * h, cy = (a.y + c.y) / 2 + dx / L * h, a0 = Math.Atan2(a.y - cy, a.x - cx), a1 = Math.Atan2(c.y - cy, c.x - cx);
            if (a.b > 0) d.AddArc(cx, cy, r, a0, a1, col, lt, m); else d.AddArc(cx, cy, r, a1, a0, col, lt, m);
        }
    }
}

static class DwgIn
{
    public static void Read(string path, Drawing d)
    {
        // đọc qua bộ nhớ: không bao giờ mở file khách ở chế độ ghi
        using var ms = new MemoryStream(File.ReadAllBytes(path));
        using var rd = new ACadSharp.IO.DwgReader(ms); var doc = rd.Read();
        Walk(d, doc.ModelSpace.Entities, Aff.Id, 0, null, 7, "CONTINUOUS");
    }
    static void Walk(Drawing d, IEnumerable<ACadSharp.Entities.Entity> L, Aff m, int depth, ACadSharp.Tables.Layer bl, int bc, string blt)
    {
        foreach (var e in L)
        {
            if (e.IsInvisible) continue;
            var ly = e.Layer; if (ly?.Name == "0" && bl != null) ly = bl;
            int col = e.Color.IsByLayer ? Math.Abs((int)(ly?.Color.Index ?? 7)) : e.Color.IsByBlock ? bc : e.Color.Index;
            var lt = e.LineType?.Name ?? "ByLayer"; if (lt.Equals("ByLayer", StringComparison.OrdinalIgnoreCase)) lt = ly?.LineType?.Name ?? "CONTINUOUS"; else if (lt.Equals("ByBlock", StringComparison.OrdinalIgnoreCase)) lt = blt;
            lt = lt.ToUpperInvariant();
            switch (e)
            {
                case ACadSharp.Entities.Line l: d.AddLine(l.StartPoint.X, l.StartPoint.Y, l.EndPoint.X, l.EndPoint.Y, col, lt, m); break;
                case ACadSharp.Entities.Arc a: { double s = a.StartAngle, t = a.EndAngle, f = a.Normal.Z < 0 ? -1 : 1; if (f < 0) (s, t) = (Math.PI - t, Math.PI - s); d.AddArc(f * a.Center.X, a.Center.Y, a.Radius, s, t, col, lt, m); break; }
                case ACadSharp.Entities.Circle c: { var o = m.Do((c.Normal.Z < 0 ? -1 : 1) * c.Center.X, c.Center.Y); d.Circles.Add(new Circ(o.x, o.y, c.Radius * m.Scale, col)); break; }
                case ACadSharp.Entities.LwPolyline p: DxfIn.Poly(d, p.Vertices.Select(v => (v.Location.X, v.Location.Y, v.Bulge)).ToList(), p.IsClosed, col, lt, m); break;
                case ACadSharp.Entities.Polyline2D p: DxfIn.Poly(d, p.Vertices.Select(v => (v.Location.X, v.Location.Y, v.Bulge)).ToList(), p.IsClosed, col, lt, m); break;
                case ACadSharp.Entities.TextEntity t: { var o = m.Do(t.InsertPoint.X, t.InsertPoint.Y); var s = Drawing.Clean(t.Value); if (s != "") d.Texts.Add(new Txt(o.x, o.y, t.Height * m.Scale, t.Rotation + m.Angle, s)); break; }
                case ACadSharp.Entities.MText t: { var o = m.Do(t.InsertPoint.X, t.InsertPoint.Y); var s = Drawing.Clean(t.Value); if (s != "") d.Texts.Add(new Txt(o.x, o.y, t.Height * m.Scale, t.Rotation + m.Angle, s)); break; }
                case ACadSharp.Entities.Dimension q: d.Dims.Add(new DimE(q.Measurement, 1, Drawing.Clean(q.Text))); break;
                case ACadSharp.Entities.Insert i when depth < 6 && i.Block != null:
                    var bp = i.Block.BlockEntity?.BasePoint ?? default;
                    Walk(d, i.Block.Entities, m.Insert(i.InsertPoint.X, i.InsertPoint.Y, i.XScale, i.YScale, i.Rotation, bp.X, bp.Y), depth + 1, ly, col, lt); break;
            }
        }
    }
}
