using System.Text.RegularExpressions;
namespace Wata3D;

// Vị trí và hướng của một tấm: Mat = hướng nhìn thấy mặt ngoài của tấm
public static class Pose
{
    public static readonly string[] Mat = { "Trước", "Sau", "Trái", "Phải", "Trên", "Dưới" };
    // (trục, dấu) của: sang phải, lên trên, đi vào trong
    public static ((int ax, int s) r, (int ax, int s) u, (int ax, int s) i) Axes(string m) => m switch
    {
        "Sau" => ((0, -1), (2, 1), (1, -1)), "Trái" => ((1, -1), (2, 1), (0, 1)), "Phải" => ((1, 1), (2, 1), (0, -1)),
        "Trên" => ((0, 1), (1, 1), (2, -1)), "Dưới" => ((0, 1), (1, -1), (2, 1)), _ => ((0, 1), (2, 1), (1, 1))
    };
    public static double[] Size(Part p, Place q) { var a = Axes(q.Mat); var r = new double[3]; bool sw = q.Xoay % 180 != 0; r[a.r.ax] = sw ? p.H : p.W; r[a.u.ax] = sw ? p.W : p.H; r[a.i.ax] = p.D; return r; }
    // điểm trong tấm -> tọa độ so với góc nhỏ nhất của tấm
    public static Func<double, double, double, double[]> Map(Part p, Place q)
    {
        var a = Axes(q.Mat); double W = p.W, H = p.H; int k = ((q.Xoay % 360) + 360) % 360; var sz = Size(p, q);
        return (u, v, w) =>
        {
            if (q.Lat) u = W - u; (double x, double y) = k switch { 90 => (H - v, u), 180 => (W - u, H - v), 270 => (v, W - u), _ => (u, v) };
            var r = new double[3]; void S((int ax, int s) t, double c) => r[t.ax] = t.s > 0 ? c : sz[t.ax] - c; S(a.r, x); S(a.u, y); S(a.i, w); return r;
        };
    }
    public static bool Flip(Place q) { var a = Axes(q.Mat); bool f = false; int s = a.r.s * a.u.s * a.i.s; int[] pr = { a.r.ax, a.u.ax, a.i.ax }; bool even = pr is [0, 1, 2] or [1, 2, 0] or [2, 0, 1]; f = (s > 0) != even; return f != q.Lat; }
}

public class AsmReader
{
    class AV { public string Mat; public View V; public Func<double, double> X, Y; public int ax, ay, az, sx, sy; }   // hình chiếu của bản lắp + phép đổi sang tọa độ thật
    readonly Rules R; readonly Project P;
    public AsmReader(Rules r, Project p) { R = r; P = p; }

    // bản lắp = bản có nhiều số khoanh tròn khác nhau nhất
    public static Drawing Pick(List<Drawing> L)
    {
        int N(Drawing d) => d.Texts.Select(t => Regex.Match(t.S, $"^([{PartReader.Tron}])(-\\d+)?([x×X]\\d+)?$")).Where(m => m.Success).Select(m => m.Groups[1].Value + m.Groups[2].Value).Distinct().Count();
        var b = L.Select(d => (d, n: N(d))).OrderByDescending(q => q.n).FirstOrDefault(); return b.n >= 3 ? b.d : null;
    }
    public double[] Read(Drawing d)
    {
        var (sc, votes) = Splitter.Scale(d, R.MauKichThuoc); if (sc <= 0) sc = 1;
        var vs = Splitter.Split(d, sc, R.MauKichThuoc).Where(v => v.W > 30 && v.H > 30).ToList(); var A = Views(vs);
        if (A.Count == 0) { P.Ask("Bản lắp", $"{d.Name}: không nhận ra bộ hình chiếu đứng/bằng/cạnh thẳng hàng, bạn nhập vị trí từng tấm trong bảng."); return null; }
        var f = A.First(a => a.Mat == "Trước"); var top = A.FirstOrDefault(a => a.Mat is "Trên" or "Dưới"); var sd = A.FirstOrDefault(a => a.Mat is "Trái" or "Phải");
        foreach (var p in P.Tam) Locate(d, sc, p, A); Solve();
        foreach (var t in d.Texts.Select(t => Regex.Match(t.S, @"^L\s*(\d+)\s*[x×]\s*(?:\d+\s*[x×])?\s*[tｔ]?\s*(\d+(?:\.\d+)?)$")).Where(m => m.Success).Select(m => m.Value).Distinct()) P.Ask("Bản lắp", $"Khung thép \"{t}\" chỉ có trên bản lắp, tool chưa tự dựng. Nhập ở bảng Thép hình.");
        return new[] { f.V.W, top?.V.H ?? sd?.V.W ?? 0, f.V.H };
    }
    static List<AV> Views(List<View> vs)
    {
        bool AX(View a, View b) => Math.Abs(a.X0 - b.X0) < 2 && Math.Abs(a.X1 - b.X1) < 2; bool AY(View a, View b) => (Math.Abs(a.Y0 - b.Y0) < 2 || Math.Abs(a.Y1 - b.Y1) < 2) && Math.Min(a.H, b.H) > .8 * Math.Max(a.H, b.H);
        View best = null; int bs = 0;
        foreach (var f in vs) { int up = vs.Count(v => v != f && AX(f, v)), si = vs.Count(v => v != f && AY(f, v)); if (up > 0 && si > 0 && up + si > bs) { bs = up + si; best = f; } }
        var r = new List<AV>(); if (best == null) return r; var F = best;
        void Add(string m, View v, Func<double, double> x, Func<double, double> y) { var a = Pose.Axes(m); r.Add(new AV { Mat = m, V = v, X = x, Y = y, ax = a.r.ax, ay = a.u.ax, az = a.i.ax, sx = a.r.s, sy = a.u.s }); }
        Add("Trước", F, x => x, y => y);
        var ab = vs.Where(v => v != F && AX(F, v) && v.Y0 > F.Y1).MinBy(v => v.Y0); if (ab != null) Add("Trên", ab, x => x, y => y);
        var be = vs.Where(v => v != F && AX(F, v) && v.Y1 < F.Y0).MaxBy(v => v.Y1); if (be != null) Add("Dưới", be, x => x, y => be.H - y);
        var le = vs.Where(v => v != F && AY(F, v) && v.X1 < F.X0).MaxBy(v => v.X1); if (le != null) Add("Trái", le, x => le.W - x, y => y + le.Y0 - F.Y0);
        var ri = vs.Where(v => v != F && AY(F, v) && v.X0 > F.X1).OrderBy(v => v.X0).ToList();
        if (ri.Count > 0) Add("Phải", ri[0], x => x, y => y + ri[0].Y0 - F.Y0); if (ri.Count > 1) Add("Sau", ri[1], x => ri[1].W - x, y => y + ri[1].Y0 - F.Y0);
        return r;
    }
    record struct Box(double X, double Y, double Dev, double Cov);   // góc dưới trái, trong hình chiếu
    void Locate(Drawing d, double sc, Part p, List<AV> A)
    {
        int want = p.SL; var rx = new Regex($"^[{PartReader.Tron}](-\\d+)?([x×X]\\d+)?$");
        foreach (var t in d.Texts.Where(t => rx.IsMatch(t.S) && PartReader.CodeOf(Regex.Replace(t.S, @"[x×X]\d+$", "")) == p.Ma))
        {
            double lx = t.X / sc, ly = t.Y / sc; foreach (var a in A)
            {
                double px = lx - a.V.X0, py = ly - a.V.Y0; if (px < -5 || py < -5 || px > a.V.W + 5 || py > a.V.H + 5) continue;
                // mỗi cặp cỡ có thể thấy ở hình này: mặt chính, xoay 90, hoặc nhìn đầu tấm
                var opt = new List<(double w, double h, string mat, int[] rot)> { (p.W, p.H, a.Mat, new[] { 0, 180 }), (p.H, p.W, a.Mat, new[] { 90, 270 }) };
                foreach (var m in Pose.Mat) if (Pose.Axes(m).i.ax != a.az && Pose.Axes(m).i.s > 0) foreach (var k in new[] { 0, 90 }) { var s = Pose.Size(p, new Place { Mat = m, Xoay = k }); opt.Add((s[a.ax], s[a.ay], m, new[] { k })); }
                foreach (var o in opt)
                {
                    var bx = p.SL > 2 || Regex.IsMatch(t.S, @"[x×X]\d+$") ? a.V.Con.Where(c => Math.Abs(c.W - o.w) < 2 && Math.Abs(c.H - o.h) < 2).Select(c => new Box(c.X0 - a.V.X0 + (c.W - o.w) / 2, c.Y0 - a.V.Y0 + (c.H - o.h) / 2, 0, 4)).ToList() : Find(a.V, o.w, o.h, px, py);
                    if (bx.Count > 0 && bx[0].Cov == 4 && bx.Count < want) Same(a.V, bx, o.w, o.h);
                    foreach (var b in bx) Put(p, a, o.mat, o.rot, b, o.w, o.h, A);
                    if (bx.Count > 0) goto next;
                }
            }
        next:;
        }
    }
    // tìm thêm hình giống hệt cái đã thấy, kể cả khi nét của nó dính vào nét khác
    static void Same(View v, List<Box> L, double w, double h)
    {
        bool In(Seg s, Box b) => Math.Min(s.X0, s.X1) > b.X - 1.5 && Math.Max(s.X0, s.X1) < b.X + w + 1.5 && Math.Min(s.Y0, s.Y1) > b.Y - 1.5 && Math.Max(s.Y0, s.Y1) < b.Y + h + 1.5;
        var b0 = L[0]; var tm = v.S.Where(s => In(s, b0)).ToList(); if (tm.Count < 3) return; var key = tm.FirstOrDefault(s => !s.H && !s.V); if (key.Len < 1) key = tm.MinBy(s => s.Len);
        static bool Eq(Seg s, Seg q, double dx, double dy) => Math.Abs(s.X0 + dx - q.X0) + Math.Abs(s.Y0 + dy - q.Y0) + Math.Abs(s.X1 + dx - q.X1) + Math.Abs(s.Y1 + dy - q.Y1) < 1.5 || Math.Abs(s.X0 + dx - q.X1) + Math.Abs(s.Y0 + dy - q.Y1) + Math.Abs(s.X1 + dx - q.X0) + Math.Abs(s.Y1 + dy - q.Y0) < 1.5;
        foreach (var q in v.S.ToList())
            foreach (var sg in new[] { 1, -1 })
            {
                double dx = (sg > 0 ? q.X0 : q.X1) - key.X0, dy = (sg > 0 ? q.Y0 : q.Y1) - key.Y0; if (!Eq(key, q, dx, dy) || L.Any(b => Math.Abs(b.X - b0.X - dx) < 5 && Math.Abs(b.Y - b0.Y - dy) < 5)) continue;
                if (tm.All(s => s.V ? View.Covers(v.Cover(true, s.X0 + dx, z => true, 1), Math.Min(s.Y0, s.Y1) + dy, Math.Max(s.Y0, s.Y1) + dy, 1.5) : s.H ? View.Covers(v.Cover(false, s.Y0 + dy, z => true, 1), Math.Min(s.X0, s.X1) + dx, Math.Max(s.X0, s.X1) + dx, 1.5) : v.S.Any(z => Eq(s, z, dx, dy)))) L.Add(new(b0.X + dx, b0.Y + dy, 0, 4));
            }
    }
    static List<Box> Find(View v, double w, double h, double px, double py)
    {
        const double tol = 1.8; var xs = v.Pos(true, s => true); var ys = v.Pos(false, s => true); Box? best = null; double bs = 2.4;
        double Cov(bool vert, double pos, double a, double b) => v.Cover(vert, pos, s => true).Sum(c => Math.Max(0, Math.Min(c.b, b) - Math.Max(c.a, a))) / (b - a);
        foreach (var x0 in xs) foreach (var x1 in xs)
            {
                if (Math.Abs(x1 - x0 - w) > tol || px < x0 - 3 || px > x1 + 3) continue;
                foreach (var y0 in ys) foreach (var y1 in ys)
                    {
                        if (Math.Abs(y1 - y0 - h) > tol || py < y0 - 3 || py > y1 + 3) continue;
                        double c = Cov(true, x0, y0, y1) + Cov(true, x1, y0, y1) + Cov(false, y0, x0, x1) + Cov(false, y1, x0, x1), dev = Math.Abs(x1 - x0 - w) + Math.Abs(y1 - y0 - h), q = c - dev * .1;
                        if (q > bs) { bs = q; best = new((x0 + x1 - w) / 2, (y0 + y1 - h) / 2, dev, c); }
                    }
            }
        return best is Box b ? new() { b } : new();
    }
    void Put(Part p, AV a, string mat, int[] rot, Box b, double w, double h, List<AV> A)
    {
        double x0 = Math.Min(a.X(b.X), a.X(b.X + w)), y0 = Math.Min(a.Y(b.Y), a.Y(b.Y + h)), dep = Pose.Size(p, new Place { Mat = mat, Xoay = rot[0] })[a.az];
        var m = new double[3]; m[a.ax] = x0; m[a.ay] = y0; int dirIn = Pose.Axes(a.Mat).i.s; var cand = new List<(double z, double s)>();
        foreach (var o in A.Where(o => o.az != a.az))
        {
            bool vert = o.ax == a.az; int sh = vert ? o.ay : o.ax; double e0 = m[sh], e1 = m[sh] + (sh == a.ax ? w : h);   // chiều sâu nằm ngang hay dọc ở hình này
            double W(double q, bool alongX) => alongX ? o.X(q) : o.Y(q); var pos = o.V.Pos(vert, s => true).Select(q => (q, z: W(q, vert))).ToList();
            double Sc(double q) { double r = 0; foreach (var c in o.V.Cover(vert, q, s => true)) { double u = W(c.a, !vert), v = W(c.b, !vert); if (u > v) (u, v) = (v, u); double ov = Math.Min(v, e1) - Math.Max(u, e0); if (ov < .3 * (e1 - e0)) continue; r = Math.Max(r, ov / (e1 - e0) + (Math.Abs(u - e0) < 2 ? 1 : 0) + (Math.Abs(v - e1) < 2 ? 1 : 0)); } return r; }
            var sco = pos.Select(q => (q.z, s: Sc(q.q))).Where(q => q.s > 0).ToList();
            foreach (var q in sco) foreach (var r in sco) { double g = r.z - q.z - dep; if (Math.Abs(g) < (dep > 200 ? 3.5 : 1.2)) cand.Add(((q.z + r.z - dep) / 2, q.s + r.s - Math.Abs(g) * .2)); }
        }
        // các tấm cùng một bản chi tiết, cùng hướng nhìn thì nằm cùng một mặt: gộp điểm của chúng để chọn chiều sâu
        jobs.Add(new Job(p, a, mat, rot, m, cand, dirIn));
    }
    record Job(Part P, AV A, string Mat, int[] Rot, double[] M, List<(double z, double s)> Cand, int DirIn);
    readonly List<Job> jobs = new();
    void Solve()
    {
        foreach (var g in jobs.GroupBy(j => (j.P.File, j.A.Mat, j.Mat)))
        {
            var L = g.ToList(); double z0 = double.NaN; var all = L.SelectMany(j => j.Cand).ToList();
            if (all.Count > 0)
            {
                double Tot(double z) => L.Sum(j => j.Cand.Where(c => Math.Abs(c.z - z) < 1.5).Sum(c => c.s)); double mx = all.Max(c => Tot(c.z)); var ok = all.Where(c => Tot(c.z) > mx * .6).ToList();
                var o = L[0].DirIn > 0 ? ok.MinBy(c => c.z) : ok.MaxBy(c => c.z); var near = ok.Where(c => Math.Abs(c.z - o.z) < 6).MaxBy(c => Tot(c.z)); z0 = all.Where(c => Math.Abs(c.z - near.z) < 1.5).MaxBy(c => c.s).z;
            }
            if (double.IsNaN(z0)) { z0 = 0; P.Ask(L[0].P.Ma, $"Thấy tấm ở hình {L[0].A.Mat} nhưng không tìm được chiều sâu ở các hình khác. Kiểm lại cột {"XYZ"[L[0].A.az]}."); }
            foreach (var j in L) Final(j.P, j.A, j.Mat, j.Rot, j.M, z0);
        }
        foreach (var p in P.Tam) if (p.ViTri.Count != p.SL) P.Ask(p.Ma, p.ViTri.Count == 0 ? $"Không tìm được vị trí trên bản lắp. Tạm đặt ra ngoài, bạn nhập X, Y, Z trong bảng Vị trí." : $"Bảng ghi {p.SL} cái nhưng tìm được {p.ViTri.Count} vị trí trên bản lắp.");
    }
    void Final(Part p, AV a, string mat, int[] rot, double[] m, double z0)
    {
        m[a.az] = z0; double Q(double q) => Math.Round(q * 4) / 4 + 0.0;
        // chọn chiều xoay theo lỗ trùng với vòng tròn trên bản lắp
        Place best = null; int bh = -1; var holes = p.CT.Where(e => e.Loai == Kind.Tam).SelectMany(e => e.Lo).ToList(); var cs = a.V.C.Select(c => (x: a.X(c.X), y: a.Y(c.Y))).ToList();
        foreach (var k in rot)
        {
            var q = new Place { Mat = mat, Xoay = k, Lat = p.DoiXung, X = Q(m[0]), Y = Q(m[1]), Z = Q(m[2]) }; var mp = Pose.Map(p, q);
            int n = mat != a.Mat ? 0 : holes.Count(o => { var z = mp(o.U, o.V, 0); return cs.Any(c => Math.Abs(c.x - z[a.ax] - m[a.ax]) < 2.5 && Math.Abs(c.y - z[a.ay] - m[a.ay]) < 2.5); }); if (n > bh) { bh = n; best = q; }
        }
        if (mat == a.Mat && holes.Count > 0 && bh < holes.Count) P.Ask(p.Ma, $"Chỉ {bh}/{holes.Count} lỗ trùng với bản lắp. Kiểm lại chiều đặt tấm.");
        if (!p.ViTri.Any(v => Math.Abs(v.X - best.X) + Math.Abs(v.Y - best.Y) + Math.Abs(v.Z - best.Z) < 5)) p.ViTri.Add(best);
    }
}

public static class Pipeline
{
    public static Project Read(string folder, Rules R, Action<string> log)
    {
        // chỉ đọc file ngay trong thư mục; cùng tên có cả DWG và DXF thì lấy DWG
        var files = Directory.GetFiles(folder).Where(f => f.EndsWith(".dwg", StringComparison.OrdinalIgnoreCase) || f.EndsWith(".dxf", StringComparison.OrdinalIgnoreCase)).OrderBy(f => f, StringComparer.Ordinal)
            .GroupBy(f => Path.GetFileNameWithoutExtension(f)).Select(g => g.OrderBy(f => f.EndsWith(".dwg", StringComparison.OrdinalIgnoreCase) ? 0 : 1).First()).ToList();
        if (files.Count == 0) throw new Exception("Thư mục này không có file DWG hoặc DXF nào.");
        var P = new Project { Ten = Path.GetFileName(folder.TrimEnd('/', '\\')) }; var ds = new List<Drawing>();
        foreach (var f in files) try { log($"Đọc {Path.GetFileName(f)}"); ds.Add(Drawing.Load(f)); } catch (Exception e) { P.Ask(Path.GetFileName(f), "Không đọc được file: " + e.Message); log("  LỖI: " + e.Message); }
        var asm = AsmReader.Pick(ds); if (asm != null) { P.BanLap = asm.Name; P.Ten = asm.Stem; log("Bản lắp: " + asm.Name); } else P.Ask("Bản lắp", "Không thấy bản lắp có số khoanh tròn ①②③. Các tấm được xếp cạnh nhau, bạn nhập vị trí trong bảng.");
        foreach (var d in ds.Where(d => d != asm))
            try { var L = new PartReader(R, P).Read(d); P.Tam.AddRange(L); log($"{d.Name}: {string.Join(", ", L.Select(p => $"{p.Ma} ({p.CT.Count} chi tiết)"))}"); }
            catch (Exception e) { P.Ask(d.Stem, "Lỗi khi nhận dạng: " + e.Message); log("  LỖI: " + e.Message); }
        double[] sz = null; if (asm != null) try { sz = new AsmReader(R, P).Read(asm); } catch (Exception e) { P.Ask("Bản lắp", "Lỗi khi ghép: " + e.Message); }
        double x = (sz?[0] ?? 0) + 500;
        foreach (var p in P.Tam) if (p.ViTri.Count == 0) { p.ViTri.Add(new Place { X = x, Tim = false }); x += p.W + 200; }
        P.Hoi = P.Hoi.GroupBy(h => h.Noi).Select(g => new Warn { Ma = string.Join(", ", g.Select(h => h.Ma).Distinct()), Noi = g.Key }).ToList();   // cùng một ghi chú thì gộp
        log($"Xong: {P.Tam.Count} tấm, {P.Tam.Sum(p => p.ViTri.Count(v => v.Tim))} vị trí tìm được, {P.Hoi.Count} chỗ 要確認."); return P;
    }
}
