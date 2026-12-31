using System.Text.RegularExpressions;
namespace Wata3D;

// Đọc một bản chi tiết: hình chính + mặt cắt quanh nó -> các tấm, thanh, lỗ
public class PartReader
{
    readonly Rules R; readonly Project P;
    public PartReader(Rules r, Project p) { R = r; P = p; }
    public const string Tron = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳";
    static readonly Regex Code = new($@"([{Tron}])\s*(?:[-－‐](\d+))?");
    static readonly Regex Mat = new(@"^((?:SEHC|SEH|SPHC|SPCC|SECC|SGCC|SGHC|ZAM|SUS\w*|SS\d*|A\d{4}|AL)[^\s]*)\s*[tｔ]\s*=?\s*(\d+(?:\.\d+)?)", RegexOptions.IgnoreCase);
    public static string CodeOf(string s) { var m = Code.Matches(s); if (m.Count == 0) return null; var k = m[^1]; return (Tron.IndexOf(k.Groups[1].Value) + 1) + (k.Groups[2].Success ? "-" + k.Groups[2].Value : ""); }
    public static double Rnd(double x) { double h = Math.Round(x * 2) / 2; return Math.Abs(h - x) < .2 ? h : Math.Round(x, 1); }

    public record Row(string Name, string Code, int Qty, string Mat, double T, bool Mirror);
    public static List<Row> Bom(Drawing d)
    {
        var r = new List<Row>();
        foreach (var t in d.Texts.OrderByDescending(t => t.Y))
        {
            var m = Mat.Match(t.S); if (!m.Success) continue;
            var row = d.Texts.Where(q => q != t && Math.Abs(q.Y - t.Y) < t.H * .8).OrderBy(q => q.X).ToList();
            var qty = row.Where(q => q.X < t.X && Regex.IsMatch(q.S, @"^\d{1,3}$")).ToList(); if (qty.Count == 0) continue;
            var name = row.Where(q => q.X < qty[^1].X && !Regex.IsMatch(q.S, @"^\d+$")).Select(q => q.S).ToList(); if (name.Count == 0) continue;
            var full = string.Join(" ", name);
            r.Add(new(full, CodeOf(full), int.Parse(qty[^1].S), m.Groups[1].Value, double.Parse(m.Groups[2].Value, System.Globalization.CultureInfo.InvariantCulture), row.Any(q => q.X > t.X && q.S.Contains("勝手違"))));
        }
        return r;
    }

    // Mặt cắt / hình cạnh đổi về trục (p dọc theo tấm, w từ mặt ngoài vào trong)
    class Side { public View Src, V; public bool Above, Horz, Sect, Edge; public double Off; }

    public List<Part> Read(Drawing d)
    {
        var res = new List<Part>(); var rows = Bom(d); var stemCode = CodeOf(d.Stem);
        var (sc, votes) = Splitter.Scale(d, R.MauKichThuoc);
        if (sc <= 0 || votes < 3) { P.Ask(stemCode ?? d.Stem, $"{d.Name}: không tìm được tỉ lệ bản vẽ từ kích thước ({votes} kích thước khớp). Đang coi là 1:1."); if (sc <= 0) sc = 1; }
        var nums = d.Texts.Select(t => Splitter.Number(t.S)).Where(n => n != null).Select(n => n.Value).Concat(d.Dims.Select(q => q.Measured / sc)).Distinct().ToList();
        double Snap(double x, double tol) { var c = nums.Where(n => Math.Abs(n - x) <= tol).OrderBy(n => Math.Abs(n - x)).ToList(); return c.Count > 0 ? c[0] : Rnd(x); }
        bool Known(double x) => nums.Any(n => Math.Abs(n - x) < .6);
        var views = Splitter.Split(d, sc, R.MauKichThuoc); var mains = new List<(View m, List<View> h, List<View> v)>(); var used = new HashSet<View>();
        foreach (var m in views.OrderByDescending(v => v.W * v.H))
        {
            if (used.Contains(m) || Math.Min(m.W, m.H) < 5) continue;
            var h = views.Where(v => v != m && !used.Contains(v) && Math.Abs(v.X0 - m.X0) < 1.5 && Math.Abs(v.X1 - m.X1) < 1.5 && v.H < Math.Max(m.H, 1.01 * v.W) && (v.Y0 > m.Y1 || v.Y1 < m.Y0)).ToList();
            var w = views.Where(v => v != m && !used.Contains(v) && v.Y0 > m.Y0 - 1.5 && v.Y1 < m.Y1 + 1.5 && (Math.Abs(v.Y0 - m.Y0) < 1.5 || Math.Abs(v.Y1 - m.Y1) < 1.5) && v.W < m.W && (v.X0 > m.X1 || v.X1 < m.X0)).ToList();
            // hình cạnh chỉ thuộc một phần tấm (tấm chữ L ghép)
            if (h.Count == 0 || w.Count == 0) continue;
            if (!Known(m.W) || !Known(m.H)) { P.Ask(stemCode ?? d.Stem, $"{d.Name}: hình {m.W:0}×{m.H:0} có tỉ lệ khác hoặc không có kích thước khớp, tool chưa dựng (chi tiết phụ)."); used.Add(m); used.UnionWith(h); used.UnionWith(w); continue; }
            h.AddRange(views.Where(v => v != m && !used.Contains(v) && !h.Contains(v) && v.X0 > m.X0 - 1.5 && v.X1 < m.X1 + 1.5 && (Math.Abs(v.X0 - m.X0) < 1.5 || Math.Abs(v.X1 - m.X1) < 1.5) && (v.Y0 > m.Y1 && v.Y0 - m.Y1 < m.H || v.Y1 < m.Y0 && m.Y0 - v.Y1 < m.H)));
            mains.Add((m, h, w)); used.Add(m); used.UnionWith(h); used.UnionWith(w);
        }
        if (mains.Count == 0) { P.Ask(stemCode ?? d.Stem, $"{d.Name}: không tìm thấy bộ hình chiếu (hình chính + mặt cắt thẳng hàng). Tool chưa dựng được file này."); return res; }
        mains = mains.OrderByDescending(q => Math.Round(q.m.Y1 / 50)).ThenBy(q => q.m.X0).ToList();
        if (rows.Count == 0) { P.Ask(stemCode ?? d.Stem, $"{d.Name}: không đọc được bảng vật liệu (品名 / 個数 / 材質). Tạm lấy t2.3, 1 cái."); rows = mains.Select((_, i) => new Row(d.Stem, null, 1, "?", 2.3, false)).ToList(); }
        for (int i = 0; i < rows.Count; i++)
        {
            var rw = rows[i]; if (mains.Count > 1 && i >= mains.Count) { P.Ask(rw.Code, $"{d.Name}: bảng có {rows.Count} dòng nhưng chỉ thấy {mains.Count} hình chính."); break; }
            var mn = mains[mains.Count == 1 ? 0 : i]; var code = rw.Code ?? stemCode ?? d.Stem; if (res.Any(q => q.Ma == code) || P.Tam.Any(q => q.Ma == code)) code += "_" + (i + 1);
            var p = new Part { Ma = code, Ten = rw.Name, SL = rw.Qty, VatLieu = rw.Mat + " t" + rw.T.ToString("0.##", System.Globalization.CultureInfo.InvariantCulture), T = rw.T, DoiXung = rw.Mirror, File = d.Name, W = Snap(mn.m.W, .6), H = Snap(mn.m.H, .6) };
            Build(d, sc, p, mn.m, mn.h, mn.v, Snap); res.Add(p);
        }
        if (mains.Count > rows.Count) P.Ask(stemCode ?? d.Stem, $"{d.Name}: có {mains.Count} hình chính nhưng bảng chỉ có {rows.Count} dòng.");
        foreach (var t in d.Texts.Select(t => t.S).Where(s => s.Contains("切り欠き") || s.Contains("部品詳細") || s.Contains("リブ")).Distinct()) P.Ask(res[0].Ma, $"Khách ghi \"{t}\": tool chưa dựng, bạn thêm tay nếu cần.");
        if (d.Texts.Any(t => t.S.Contains("パンチング")) && !res.Any(q => q.CT.Any(e => e.Dot))) P.Ask(res[0].Ma, "Có ghi パンチング板 nhưng không thấy hình và kích thước trong bản này, tool không dựng.");
        return res;
    }

    static Side Make(View m, View v, bool horz)   // horz: hình ở trên/dưới (p = u); ngược lại ở trái/phải (p = v)
    {
        bool after = horz ? v.Y0 > m.Y1 : v.X0 > m.X1; double dep = horz ? v.H : v.W; double off = horz ? v.X0 - m.X0 : v.Y0 - m.Y0;
        double Wv(double q) => after ? q : dep - q;
        Seg C(Seg s) => horz ? new(s.X0 + off, Wv(s.Y0), s.X1 + off, Wv(s.Y1), s.Color, s.Lt) : new(s.Y0 + off, Wv(s.X0), s.Y1 + off, Wv(s.X1), s.Color, s.Lt);
        var n = new View { X0 = off, X1 = off + (horz ? v.W : v.H), Y0 = 0, Y1 = dep, S = v.S.Select(C).ToList(), Arc = v.Arc.Select(C).ToList(), C = v.C.Select(c => horz ? new Circ(c.X + off, Wv(c.Y), c.R, c.Color) : new Circ(c.Y + off, Wv(c.X), c.R, c.Color)).ToList() };
        var s = new Side { Src = v, V = n, Above = after, Horz = horz, Off = off };
        bool face = View.Covers(n.Cover(false, 0, q => q.Solid), n.X0, n.X1), top = View.Covers(n.Cover(false, dep, q => q.Solid), n.X0, n.X1);
        s.Sect = face && !top; s.Edge = face && top; return s;
    }

    void Build(Drawing d, double sc, Part p, View m, List<View> hv, List<View> vv, Func<double, double, double> Snap)
    {
        var hs = hv.Select(v => Make(m, v, true)).ToList(); var vs = vv.Select(v => Make(m, v, false)).ToList();
        var full = hs.FirstOrDefault(s => s.Sect && s.V.W > m.W - 2);
        if (full == null) { Loops(p, m, hs, vs, Snap, d); return; }
        var walls = new List<double> { 0 }; foreach (var x in full.V.Pos(true, s => s.Solid)) if (full.V.Cover(true, x, s => s.Solid).Any(c => c.a < .4 && c.b > 10) && x - walls[^1] > 8) walls.Add(x);
        if (Math.Abs(walls[^1] - m.W) > 1) walls.Add(m.W);
        int nt = 0, num = 0; double t = p.T; var bars = new List<Elem>(); var call = new Dictionary<Circ, string>();
        for (int i = 0; i + 1 < walls.Count; i++)
        {
            double a = walls[i], b = walls[i + 1];
            var ys = m.Pos(false, s => s.Solid).Where(y => View.Covers(m.Cover(false, y, s => s.Solid), a, b, 1.5)).ToList();
            if (ys.Count < 2) { P.Ask(p.Ma, $"Không thấy đủ cạnh trên/dưới của ô {a:0}–{b:0}."); continue; }
            double v0 = ys[0], v1 = ys[^1];
            var side = vs.Where(s => s.Sect && s.V.X0 < v0 + 1.5 && s.V.X1 > v1 - 1.5).OrderBy(s => Math.Abs(s.V.W - (v1 - v0))).FirstOrDefault();
            if (side == null) P.Ask(p.Ma, $"Ô {a:0}–{b:0}: không có mặt cắt bên trái/phải, mép trên và dưới tạm lấy theo mép trái/phải.");
            var cut = new List<double> { v0 }; if (side != null) foreach (var y in side.V.Pos(true, s => s.Solid)) if (y > v0 + 8 && y < v1 - 8 && side.V.Cover(true, y, s => s.Solid).Any(c => c.a < .4 && c.b > 10) && y - cut[^1] > 8) cut.Add(y); cut.Add(v1);
            for (int j = 0; j + 1 < cut.Count; j++)
            {
                double c0 = cut[j], c1 = cut[j + 1]; var e = new Elem { Loai = Kind.Tam, Ma = $"{p.Ma}-{++nt}", U0 = Rnd(a), V0 = Rnd(c0), T = t }; num = Math.Max(num, nt);
                e.U1 = Rnd(e.U0 + Snap(b - a, .6)); e.V1 = Rnd(e.V0 + Snap(c1 - c0, .6));
                var (dl, ml) = Lip(full.V, a, 1, t); var (dr, mr) = Lip(full.V, b, -1, t); double dt = dl, db = dl, mt = ml, mb = ml;
                if (side != null) { (db, mb) = Lip(side.V, c0, 1, t); (dt, mt) = Lip(side.V, c1, -1, t); }
                var ds = new[] { dl, dr, db, dt }; double D = ds.Max(); e.W1 = D > 0 ? Snap(D, 1) : t; p.D = Math.Max(p.D, e.W1);
                var ms = new[] { ml, mr, mb, mt }; e.Mep = ms.Select((x, k) => ds[k] <= 0 ? -1 : x <= 0 ? 0 : Snap(x, .8)).ToArray();
                if (ds.Any(x => x > 0 && Math.Abs(x - D) > 1)) { P.Ask(p.Ma, $"{e.Ma}: các cạnh gập có chiều cao khác nhau ({string.Join(" / ", ds.Select(x => x.ToString("0.#")))}), tool lấy chung {e.W1:0.#}."); }
                foreach (var c in m.C.Where(c => c.X > a && c.X < b && c.Y > c0 && c.Y < c1))
                    if (!e.Lo.Any(h => Math.Abs(h.U - c.X) < 1 && Math.Abs(h.V - c.Y) < 1)) { var (D1, M1) = HoleSize(p, d, sc, m, c, m.X0 + c.X, m.Y0 + c.Y, call); e.Lo.Add(new Hole { U = Rnd(c.X), V = Rnd(c.Y), D = D1, M = M1 }); }
                // lỗ trên cạnh gập, đọc ở hình cạnh
                foreach (var s in hs.Where(s => s.Edge).Concat(vs.Where(s => s.Edge)))
                    foreach (var c in s.V.C)
                    {
                        if (s.Horz ? !(c.X > a && c.X < b) : !(c.X > c0 && c.X < c1)) continue; if (s.Horz && (s.Above ? j + 2 != cut.Count : j != 0) || !s.Horz && (s.Above ? i + 2 != walls.Count : i != 0)) continue;
                        double ax = s.Src.X0 + (s.Horz ? c.X - s.Off : (s.Above ? c.Y : s.Src.W - c.Y)), ay = s.Src.Y0 + (s.Horz ? (s.Above ? c.Y : s.Src.H - c.Y) : c.X - s.Off);
                        var (D1, M1) = HoleSize(p, d, sc, s.Src, c, ax, ay, call); int k = s.Horz ? (s.Above ? 3 : 2) : (s.Above ? 1 : 0);
                        if (!e.LoCanh.Any(h => h[0] == k && Math.Abs(h[1] - c.X) < 1 && Math.Abs(h[2] - c.Y) < 1)) e.LoCanh.Add(new[] { k, Rnd(c.X), Rnd(c.Y), D1, M1 });
                    }
                p.CT.Add(e);
                Bars(p, d, full.V, m, true, a, b, c0, c1, e, bars, Snap); if (side != null) Bars(p, d, side.V, m, false, c0, c1, a, b, e, bars, Snap);
            }
        }
        // gộp thanh giống nhau về một mã
        var ids = new Dictionary<string, string>();
        foreach (var b in bars.GroupBy(b => (b.Loai, b.Truc, b.U0, b.V0, b.U1, b.V1)).Select(g => g.First()))
        {
            var k = $"{b.Loai} {(b.Truc == "u" ? b.Lu : b.Lv):0.#} {(b.Truc == "u" ? b.Lv : b.Lu):0.#}"; if (!ids.TryGetValue(k, out var id)) ids[k] = id = $"{p.Ma}-{++num}"; b.Ma = id; p.CT.Add(b);
        }
        var all = m.C.Count(c => c.R > 1); int got = p.CT.Sum(e => e.Lo.Count);
        if (!R.CoKhe(t)) P.Ask(p.Ma, $"Chưa có số sukima cho t{t:0.##}, tạm lấy {R.Khe(t):0.##}. Thêm vào quytac.json nếu có.");
    }
    // cạnh gập tại p = x, hướng vào trong dir: trả về chiều cao cạnh, chiều dài mép gập trong
    static (double dep, double lip) Lip(View v, double x, int dir, double t)
    {
        var c = v.Cover(true, x, s => s.Solid).Where(q => q.a < .5).ToList(); if (c.Count == 0 || c[0].b < 3 * t) return (0, 0);
        double D = c[0].b; var top = v.Cover(false, D, s => s.Solid).FirstOrDefault(q => q.a <= x + .5 && q.b >= x - .5 && (dir > 0 ? q.b > x + t + .5 : q.a < x - t - .5));
        if (top == default) return (D, 0);
        double end = dir > 0 ? top.b - x : x - top.a;   // vạch ngắn dài đúng bằng t là đầu mép gập
        foreach (var q in v.S.Where(s => s.V && s.Solid && Math.Abs(s.Len - t) < .4 && Math.Abs(Math.Max(s.Y0, s.Y1) - D) < .5)) { double l = (q.X0 - x) * dir; if (l > t + .5 && l < end) end = l; }
        return (D, end);
    }
    void Bars(Part p, Drawing d, View s, View m, bool above, double a, double b, double q0, double q1, Elem tray, List<Elem> outp, Func<double, double, double> Snap)
    {
        double t = tray.T, D = tray.W1; var xs = s.Pos(true, g => g.Solid).Where(x => x > a + t + 1 && x < b - t - 1 && s.Cover(true, x, g => g.Solid).Any(c => c.a > .5 && c.a < t + 2 && c.b > .6 * D)).ToList();
        // thép U: hai cạnh đứng cách nhau đúng số ghi "C75x40..."
        foreach (var tx in d.Texts.Select(z => Regex.Match(z.S, @"[CCＣ\[](\d{2,3})\s*[x×X]\s*(\d{2,3})\s*[x×X]\s*[tｔ]?\s*(\d+(?:\.\d+)?)")).Where(z => z.Success).DistinctBy(z => z.Value))
        {
            double B = double.Parse(tx.Groups[1].Value), H = double.Parse(tx.Groups[2].Value), tw = double.Parse(tx.Groups[3].Value, System.Globalization.CultureInfo.InvariantCulture);
            var ch = s.Pos(true, g => g.Solid).Where(x => x > a + t && x < b - t && s.Cover(true, x, g => g.Solid).Any(c => c.a < t + 2 && Math.Abs(c.b - c.a - H) < 1)).ToList();
            foreach (var x in ch) if (ch.Any(y => Math.Abs(y - x - B) < .8))
                    foreach (var (r0, r1) in Ext(m, above, x, x + B, q0, q1))
                    {
                        var e = new Elem { Loai = Kind.ThepU, T = tw, Truc = above ? "v" : "u", W0 = t, W1 = t + H, Ghi = $"C{B}×{H}×{tw}" }; Set(e, above, Rnd(x), Rnd(x) + B, Rnd(r0), Rnd(r1));
                        foreach (var h in tray.Lo) if (h.U > e.U0 && h.U < e.U1 && h.V > e.V0 && h.V < e.V1) e.Lo.Add(h); outp.Add(e);
                    }
            xs.RemoveAll(x => ch.Contains(x));
        }
        var web = new List<(double lo, double hi)>(); for (int i = 0; i + 1 < xs.Count; i++) if (Math.Abs(xs[i + 1] - xs[i] - t) < .5) { web.Add((xs[i], xs[i + 1])); i++; }
        double Top(double x) => s.Cover(true, x, g => g.Solid).Where(c => c.a < t + 2).Select(c => c.b).DefaultIfEmpty(0).Max();
        for (int i = 0; i < web.Count; i++)
        {
            var (l, h) = web[i]; double top = Math.Max(Top(l), Top(h)); var ch = s.Cover(false, top, g => g.Solid, .5).FirstOrDefault(c => c.a <= l + .5 && c.b >= h - .5); if (ch == default) continue;
            double x0, x1; string can = "";
            if (i + 1 < web.Count && ch.b >= web[i + 1].hi - .5) { x0 = l; x1 = web[i + 1].hi; can = "2"; i++; }
            else
            {
                bool hiWeb = h > ch.b - 1; var tick = s.S.Where(g => g.V && g.Solid && Math.Abs(g.Len - t) < .4 && Math.Abs(Math.Max(g.Y0, g.Y1) - top) < .6).Select(g => g.X0).ToList();
                if (hiWeb) { x1 = h; x0 = tick.Where(z => z > ch.a - .5 && z < l).DefaultIfEmpty(ch.a).Max(); can = "1"; } else { x0 = l; x1 = tick.Where(z => z < ch.b + .5 && z > h).DefaultIfEmpty(ch.b).Min(); can = "0"; }
            }
            double bh = Snap(top - s.Cover(true, can == "1" ? h : l, g => g.Solid).Where(c => c.a < t + 2).Select(c => c.a).DefaultIfEmpty(t).Min(), 1.2); double wid = Snap(x1 - x0, .6);
            var ext = can == "2" ? Ext(m, above, x0, x1, q0, q1) : Ext(m, above, can == "1" ? x1 : x0, double.NaN, q0, q1);
            if (ext.Count == 0)   // bản khách vẽ lệch nhau vài mm giữa mặt cắt và hình chính: tìm cặp nét gần nhất, vẫn lấy số ở mặt cắt
                for (double q = .5; q <= 5 && ext.Count == 0; q += .5) foreach (var sg in new[] { q, -q }) { ext = can == "2" ? Ext(m, above, x0 + sg, x1 + sg, q0, q1) : Ext(m, above, (can == "1" ? x1 : x0) + sg, double.NaN, q0, q1); if (ext.Count > 0) { P.Ask(p.Ma, $"Thanh tăng cứng tại {x0:0.#}: hình chính vẽ lệch mặt cắt khoảng {q:0.#} mm. Tool lấy số ở mặt cắt."); break; } }
            if (ext.Count == 0) { P.Ask(p.Ma, $"Mặt cắt có thanh tăng cứng tại {x0:0.#} nhưng không tìm được nét đứt tương ứng ở hình chính."); continue; }
            // mặt trên thanh nằm ngang mép gập trong, nên thanh không thể dài quá đầu mép
            double e0 = Math.Abs(q0 - (above ? tray.V0 : tray.U0)) < 1 ? Math.Max(0, tray.Mep[above ? 2 : 0]) : 0, e1 = Math.Max(0, tray.Mep[above ? 3 : 1]);
            foreach (var (z0, z1) in ext)
            {
                double r0 = Math.Max(z0, q0 + e0), r1 = Math.Min(z1, q1 - e1);
                var e = new Elem { Loai = can == "2" ? Kind.ThanhC : Kind.ThanhL, T = t, Truc = above ? "v" : "u", W0 = Math.Max(t, D - bh), W1 = D, Canh = can == "2" ? "" : can };
                double n0 = can == "1" ? Rnd(x1) - wid : Rnd(x0); Set(e, above, n0, n0 + wid, Rnd(r0), Rnd(r1)); outp.Add(e);
            }
        }
    }
    static void Set(Elem e, bool above, double x0, double x1, double r0, double r1) { if (above) (e.U0, e.U1, e.V0, e.V1) = (x0, x1, r0, r1); else (e.V0, e.V1, e.U0, e.U1) = (x0, x1, r0, r1); }
    static List<(double, double)> Ext(View m, bool vert, double x, double y, double q0, double q1)
    {
        var A = m.Cover(vert, x, s => !s.Solid, .5).Where(c => c.b - c.a > 15 && c.a > q0 + 1 && c.b < q1 - 1).ToList();
        if (!double.IsNaN(y)) { var B = m.Cover(vert, y, s => !s.Solid, .5); A = A.Where(c => B.Any(z => Math.Abs(z.a - c.a) < 1.5 && Math.Abs(z.b - c.b) < 1.5)).ToList(); }
        return A;
    }
    (double, int) HoleSize(Part p, Drawing d, double sc, View v, Circ c, double ax, double ay, Dictionary<Circ, string> call)
    {
        string txt = null; double best = 1e9;
        foreach (var t in Leaders(d, sc, v)) { double q = Math.Abs(t.R - c.R) < .3 ? Math.Sqrt(Math.Pow(t.X - ax, 2) + Math.Pow(t.Y - ay, 2)) : 1e8; if (q < best) { best = q; txt = t.S; } }
        if (txt != null && best < 1e7)
        {
            var m = Regex.Match(txt, @"M(\d+)"); if (m.Success) { int M = int.Parse(m.Groups[1].Value); bool wn = txt.Contains("WN") || txt.Contains("WM"); if (R.LoWN(M) is double D) return (wn ? D : M + 1, wn ? M : 0); }
            m = Regex.Match(txt, @"[φΦø](\d+(?:\.\d+)?)"); if (m.Success) return (double.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture), 0);
        }
        P.Ask(p.Ma, $"Lỗ vẽ φ{c.R * 2:0.#} không có ghi chú đọc được, tool lấy đúng đường kính vẽ."); return (Math.Round(c.R * 2, 1), 0);
    }
    record struct Ld(double X, double Y, double R, string S);
    readonly Dictionary<View, List<Ld>> cache = new();
    List<Ld> Leaders(Drawing d, double sc, View v)
    {
        if (cache.TryGetValue(v, out var L)) return L; L = new();
        var tx = d.Texts.Where(t => Regex.IsMatch(t.S, @"M\d+|[φΦø]\d+") && !Regex.IsMatch(t.S, @"\d+[Ll]$|P5")).ToList();
        foreach (var s in d.Segs.Where(s => s.Color == R.MauKichThuoc && !s.H && !s.V && s.Len / sc > 20))
            foreach (var c in v.C)
            {
                double cx = (v.X0 + c.X) * sc, cy = (v.Y0 + c.Y) * sc; double d0 = Math.Sqrt(Math.Pow(s.X0 - cx, 2) + Math.Pow(s.Y0 - cy, 2)), d1 = Math.Sqrt(Math.Pow(s.X1 - cx, 2) + Math.Pow(s.Y1 - cy, 2));
                if (Math.Min(d0, d1) > (c.R + 6) * sc) continue; var (ex, ey) = d0 < d1 ? (s.X1, s.Y1) : (s.X0, s.Y0);
                double Q(Txt t) { double w = t.S.Length * t.H * .9; double dx = ex < t.X ? t.X - ex : ex > t.X + w ? ex - t.X - w : 0; return dx + Math.Abs(ey - t.Y - t.H * .5); }
                var b = tx.MinBy(Q); if (b.S != null && Q(b) < 8 * b.H) L.Add(new(v.X0 + c.X, v.Y0 + c.Y, c.R, b.S));
            }
        return cache[v] = L;
    }

    // Chi tiết ghép từ các profin mỏng kín (ví dụ スプリッタ): mỗi vòng kín ở mặt cắt được đùn dọc theo hình chính
    void Loops(Part p, View m, List<Side> hs, List<Side> vs, Func<double, double, double> Snap, Drawing d)
    {
        int n = 0; double W0 = 0, W1 = 0; bool dot = false; var seen = new List<string>();
        foreach (var grp in new[] { vs, hs })
        {
            Side bestS = null; List<List<(double x, double y)>> bestL = null;
            foreach (var s in grp) { var L = Closed(s.V, p.T); if (L.Count > (bestL?.Count ?? 0)) { bestL = L; bestS = s; } }
            if (bestL == null) continue; bool horz = bestS.Horz; var sv = bestS.V;
            double w0 = bestL.SelectMany(l => l).Min(q => q.y), w1 = bestL.SelectMany(l => l).Max(q => q.y); W0 = w0; W1 = Math.Max(W1, Rnd(w1 - w0)); var ids = new Dictionary<string, string>();
            List<(double a, double b)> Len(List<(double x, double y)> l) => new[] { l.Min(q => q.x), l.Max(q => q.x) }.SelectMany(x => m.Cover(horz, x, s => true, .6).Where(z => z.b - z.a > 10).OrderByDescending(z => z.b - z.a).Take(1)).ToList();
            foreach (var l in bestL)
            {
                double a = l.Min(q => q.x), b = l.Max(q => q.x); var c = bestL.Where(o => o.Count == l.Count && Math.Abs(o.Max(q => q.x) - o.Min(q => q.x) - b + a) < .5).SelectMany(Len).OrderBy(z => z.b - z.a).ToList();   // hai đầu giống nhau thì cùng chiều dài
                if (c.Count == 0) { P.Ask(p.Ma, $"Profin tại {a:0.#} không tìm được chiều dài ở hình chính."); continue; }
                var key = $"{b - a:0} {c[0].b - c[0].a:0} {l.Count}"; if (!ids.TryGetValue(key, out var id)) ids[key] = id = $"{p.Ma}-{++n}";
                var e = new Elem { Ma = id, Loai = Kind.Profin, T = p.T, Truc = horz ? "v" : "u", W0 = 0, W1 = Rnd(l.Max(q => q.y) - w0), Prf = l.Select(q => new[] { Math.Round(q.x, 1), Math.Round(q.y - w0, 1) }).ToList(), Ghi = "profin gập" }; Set(e, horz, Math.Round(a, 1), Math.Round(b, 1), Rnd(c[0].a), Rnd(c[0].b)); p.CT.Add(e);
            }
            // tôn đột lỗ vẽ bằng nét PHANTOM, hai nét cách nhau đúng độ dày
            if (dot) continue; var mt = d.Texts.Select(t => Regex.Match(t.S, @"P\d+(?:\.\d+)?\s*[x×]\s*[tｔ](\d+(?:\.\d+)?)")).FirstOrDefault(z => z.Success); if (mt == null) continue;
            double tp = double.Parse(mt.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture); var ps = sv.Pos(false, s => s.Phantom);
            for (int i = 0; i + 1 < ps.Count; i++)
            {
                if (Math.Abs(ps[i + 1] - ps[i] - tp) > .35) continue; var c = sv.Cover(false, ps[i], s => s.Phantom).MaxBy(z => z.b - z.a); var x = m.Cover(horz, c.a, s => s.Phantom, .6).Where(z => z.b - z.a > 10).OrderByDescending(z => z.b - z.a).ToList(); if (x.Count == 0) continue;
                if (!dot) n++; dot = true; double q0 = Math.Round(ps[i] - w0, 1), g = Math.Abs(q0 + tp) < .4 ? -tp : Math.Abs(q0 - (w1 - w0)) < .4 ? Rnd(w1 - w0) : q0;
                var e = new Elem { Ma = $"{p.Ma}-{n}", Loai = Kind.Hop, T = tp, W0 = g, W1 = g + tp, Dot = true, Ghi = "パンチング板, vật liệu 要確認" }; double r2(double z) => Math.Round(z * 2) / 2;
                // ghi chú "(パンチング板)" cạnh một con số: tin con số, không tin nét vẽ
                var near = d.Texts.Where(z => Regex.IsMatch(z.S, @"^[(（]\s*パンチング")).SelectMany(z => d.Texts.Where(y => Splitter.Number(y.S) != null && Math.Abs(y.X - z.X) + Math.Abs(y.Y - z.Y) < 8 * z.H)).Select(z => Splitter.Number(z.S).Value).ToList();
                (double, double) Fix(double a, double b, double mid) { double L = b - a, k = near.Where(z => Math.Abs(z - L) < 6 && z > 50).OrderBy(z => Math.Abs(z - L)).DefaultIfEmpty(L).First(); if (Math.Abs(k - L) > .6) P.Ask(p.Ma, $"Tấm パンチング vẽ {L:0.#} nhưng ghi {k:0.#}. Tool lấy số ghi."); double c0 = (a + b) / 2; if (Math.Abs(c0 - mid) < 4) c0 = mid; return (c0 - k / 2, c0 + k / 2); }
                (c.a, c.b) = Fix(c.a, c.b, (horz ? p.W : p.H) / 2); var x0 = Fix(x[0].a, x[0].b, (horz ? p.H : p.W) / 2); x[0] = x0; Set(e, horz, r2(c.a), r2(c.b), r2(x[0].a), r2(x[0].b)); p.CT.Add(e); i++;
            }
        }
        p.D = W1; if (p.CT.Count == 0) P.Ask(p.Ma, "Không nhận ra kiểu tấm hay profin nào trong hình chiếu, tool chưa dựng được.");
        else if (dot) P.Ask(p.Ma, "Tấm パンチング không ghi vật liệu.");
    }
    static List<List<(double x, double y)>> Closed(View v, double t)
    {
        var pts = new List<(double x, double y)>(); int Id(double x, double y) { for (int i = 0; i < pts.Count; i++) if (Math.Abs(pts[i].x - x) < .2 && Math.Abs(pts[i].y - y) < .2) return i; pts.Add((x, y)); return pts.Count - 1; }
        var adj = new Dictionary<int, HashSet<int>>(); void Add(int a, int b) { if (a == b) return; if (!adj.TryGetValue(a, out var h)) adj[a] = h = new(); h.Add(b); if (!adj.TryGetValue(b, out h)) adj[b] = h = new(); h.Add(a); }
        foreach (var s in v.S.Where(s => s.Solid && s.Len > .5)) Add(Id(s.X0, s.Y0), Id(s.X1, s.Y1));
        // bỏ nét cụt
        bool ch = true; while (ch) { ch = false; foreach (var k in adj.Keys.Where(k => adj[k].Count == 1).ToList()) { if (adj[k].Count == 0) continue; var o = adj[k].First(); adj[o].Remove(k); adj[k].Clear(); ch = true; } }
        var res = new List<List<(double, double)>>(); var done = new HashSet<int>();
        foreach (var k in adj.Keys.ToList())
        {
            if (done.Contains(k) || adj[k].Count != 2) continue; var L = new List<int> { k }; int prev = -1, cur = k; bool ok = true;
            while (true) { var nx = adj[cur].Where(z => z != prev).ToList(); if (adj[cur].Count != 2) { ok = false; break; } int z = nx[0]; if (z == k) break; prev = cur; cur = z; L.Add(cur); if (L.Count > 500) { ok = false; break; } }
            done.UnionWith(L); if (!ok || L.Count < 4) continue;
            var q = L.Select(i => pts[i]).ToList(); double ar = 0, per = 0; for (int i = 0; i < q.Count; i++) { var (x0, y0) = q[i]; var (x1, y1) = q[(i + 1) % q.Count]; ar += x0 * y1 - x1 * y0; per += Math.Sqrt((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0)); }
            if (Math.Abs(Math.Abs(ar) / per - t) < .3 * t) res.Add(q);   // diện tích / nửa chu vi ~ độ dày: đúng là tôn mỏng
        }
        return res;
    }
}
