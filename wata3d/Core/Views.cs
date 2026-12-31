using System.Text.RegularExpressions;
namespace Wata3D;

// Một hình chiếu: cụm nét nằm sát nhau. Tọa độ đã nhân tỉ lệ (mm), gốc ở góc dưới trái.
public class View
{
    public double X0, Y0, X1, Y1;             // khung bao, theo mm trên bản vẽ
    public List<Seg> S = new(); public List<Circ> C = new(); public List<Seg> Arc = new(); public List<View> Con = new();   // Con: cụm nét rời nằm lọt bên trong
    public double W => X1 - X0; public double H => Y1 - Y0;
    public const double Tol = .4;
    // Các khoảng có nét nằm tại u = pos (vertical) hoặc v = pos (horizontal), đã gộp
    public List<(double a, double b)> Cover(bool vert, double pos, Func<Seg, bool> f, double tol = Tol)
    {
        var L = S.Where(s => (vert ? s.V : s.H) && f(s) && Math.Abs((vert ? s.X0 : s.Y0) - pos) < tol)
            .Select(s => vert ? (Math.Min(s.Y0, s.Y1), Math.Max(s.Y0, s.Y1)) : (Math.Min(s.X0, s.X1), Math.Max(s.X0, s.X1))).OrderBy(s => s.Item1).ToList();
        var r = new List<(double a, double b)>();
        foreach (var (a, b) in L) if (r.Count > 0 && a <= r[^1].b + .3) r[^1] = (r[^1].a, Math.Max(r[^1].b, b)); else r.Add((a, b));
        return r;
    }
    public static bool Covers(List<(double a, double b)> L, double a, double b, double tol = 1) => L.Any(q => q.a <= a + tol && q.b >= b - tol);
    public List<double> Pos(bool vert, Func<Seg, bool> f)
    {
        var r = new List<double>();
        foreach (var p in S.Where(s => (vert ? s.V : s.H) && f(s)).Select(s => vert ? s.X0 : s.Y0).OrderBy(p => p)) if (r.Count == 0 || p - r[^1] > .2) r.Add(p);
        return r;
    }
}

public static class Splitter
{
    static readonly Regex Num = new(@"^\(?[RrLφ]?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\)?$");
    static readonly Regex Pitch = new(@"=(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)$");
    public static double? Number(string s)
    {
        s = s.Trim(); var m = Num.Match(s); if (!m.Success) m = Pitch.Match(s);
        return m.Success && double.TryParse(m.Groups[1].Value.Replace(",", ""), System.Globalization.CultureInfo.InvariantCulture, out var v) && v > 0 ? v : null;
    }
    // Tỉ lệ bản vẽ: số ghi so với độ dài vẽ, lấy giá trị nhiều kích thước cùng đồng ý nhất
    public static (double sc, int votes) Scale(Drawing d, int dimColor)
    {
        var votes = new List<(double r, double len)>();
        foreach (var q in d.Dims) if (q.Measured > 5 && (q.Text is "" or "<>" ? q.Measured : Number(q.Text)) is double n) votes.Add((q.Measured / n, q.Measured));
        var hv = d.Segs.Where(s => s.H || s.V).ToList();
        if (hv.Any(s => s.Color == dimColor)) hv = hv.Where(s => s.Color == dimColor).ToList();
        foreach (var t in d.Texts)
        {
            if (Number(t.S) is not double n || n < 5) continue;
            bool vert = Math.Abs(Math.Sin(t.Rot)) > .7; if (!vert && Math.Abs(Math.Sin(t.Rot)) > .1) continue;
            foreach (var s in hv)
            {
                if (vert ? !s.V : !s.H) continue;
                double off = vert ? Math.Abs(s.X0 - t.X) : Math.Abs(s.Y0 - t.Y); if (off > 1.6 * t.H) continue;
                double a = vert ? Math.Min(s.Y0, s.Y1) : Math.Min(s.X0, s.X1), b = vert ? Math.Max(s.Y0, s.Y1) : Math.Max(s.X0, s.X1), p = vert ? t.Y : t.X;
                if (p < a - t.H * 4 || p > b) continue; votes.Add((s.Len / n, s.Len));
            }
        }
        if (votes.Count == 0) return (d.Dims.Count > 0 ? 1 : 0, 0);
        // kích thước dài nặng phiếu hơn, để hình chi tiết phóng to không lấn hình chính
        var best = votes.Select(v => (v.r, n: votes.Where(w => Math.Abs(w.r / v.r - 1) < .004).ToList())).MaxBy(v => v.n.Sum(w => Math.Sqrt(w.len / w.r)));
        return (best.n.MaxBy(v => v.len).r, best.n.Count);
    }
    public static List<View> Split(Drawing d, double sc, int dimColor)
    {
        Seg M(Seg s) => new(s.X0 / sc, s.Y0 / sc, s.X1 / sc, s.Y1 / sc, s.Color, s.Lt);
        var segs = d.Segs.Where(s => !s.Center && !(s.Color == dimColor && s.Solid)).Select(M).ToList(); int nLine = segs.Count;
        segs.AddRange(d.ArcSegs.Where(s => s.Color != dimColor).Select(M));
        int n = segs.Count; var par = Enumerable.Range(0, n).ToArray(); int F(int i) { while (par[i] != i) i = par[i] = par[par[i]]; return i; }
        const double g = 3;
        var bx = segs.Select(s => (a: Math.Min(s.X0, s.X1) - g, b: Math.Min(s.Y0, s.Y1) - g, c: Math.Max(s.X0, s.X1) + g, d: Math.Max(s.Y0, s.Y1) + g)).ToArray();
        var ord = Enumerable.Range(0, n).OrderBy(i => bx[i].a).ToArray();
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n && bx[ord[y]].a <= bx[ord[x]].c; y++) { var p = bx[ord[x]]; var q = bx[ord[y]]; if (p.b <= q.d && q.b <= p.d && Near(segs[ord[x]], segs[ord[y]], 2 * g)) par[F(ord[x])] = F(ord[y]); }
        var vs = new List<View>();
        foreach (var gr in Enumerable.Range(0, n).GroupBy(F))
        {
            var v = new View { X0 = gr.Min(i => bx[i].a) + g, Y0 = gr.Min(i => bx[i].b) + g, X1 = gr.Max(i => bx[i].c) - g, Y1 = gr.Max(i => bx[i].d) - g };
            foreach (var i in gr) { var s = segs[i]; var q = new Seg(s.X0 - v.X0, s.Y0 - v.Y0, s.X1 - v.X0, s.Y1 - v.Y0, s.Color, s.Lt); if (i < nLine) v.S.Add(q); else v.Arc.Add(q); }
            vs.Add(v);
        }
        // bỏ khung tên: cụm bao trọn phần lớn các cụm khác
        vs = vs.Where(v => v.W > 1 || v.H > 1).ToList();
        if (vs.Count > 1) { var big = vs.MaxBy(v => v.W * v.H); if (vs.Count(v => v != big && v.X0 > big.X0 && v.X1 < big.X1 && v.Y0 > big.Y0 && v.Y1 < big.Y1) >= Math.Max(2, (vs.Count - 1) * .5)) vs.Remove(big); }
        foreach (var v in vs.OrderBy(v => v.W * v.H).ToList())
        {
            var o = vs.Where(q => q != v && q.W * q.H > v.W * v.H && v.X0 > q.X0 - 1 && v.X1 < q.X1 + 1 && v.Y0 > q.Y0 - 1 && v.Y1 < q.Y1 + 1).MinBy(q => q.W * q.H);
            if (o == null) continue; double dx = v.X0 - o.X0, dy = v.Y0 - o.Y0; Seg Mv(Seg s) => new(s.X0 + dx, s.Y0 + dy, s.X1 + dx, s.Y1 + dy, s.Color, s.Lt);
            o.S.AddRange(v.S.Select(Mv)); o.Arc.AddRange(v.Arc.Select(Mv)); o.Con.Add(v); o.Con.AddRange(v.Con); vs.Remove(v);
        }
        foreach (var c in d.Circles) if (c.Color != dimColor) { double x = c.X / sc, y = c.Y / sc; var v = vs.Where(v => x > v.X0 - 2 && x < v.X1 + 2 && y > v.Y0 - 2 && y < v.Y1 + 2).MinBy(v => v.W * v.H); v?.C.Add(new Circ(x - v.X0, y - v.Y0, c.R / sc, c.Color)); }
        return vs;
    }
    static bool Near(Seg a, Seg b, double tol)
    {
        if ((a.H || a.V) && (b.H || b.V)) return true;       // khung bao của nét ngang/dọc chính là nét đó
        double D(double px, double py, Seg s) { double dx = s.X1 - s.X0, dy = s.Y1 - s.Y0, L = dx * dx + dy * dy, t = L < 1e-12 ? 0 : Math.Clamp(((px - s.X0) * dx + (py - s.Y0) * dy) / L, 0, 1); return Math.Sqrt(Math.Pow(px - s.X0 - t * dx, 2) + Math.Pow(py - s.Y0 - t * dy, 2)); }
        double C(double ax, double ay, double bx, double by, double cx, double cy) => (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        bool cross = C(a.X0, a.Y0, a.X1, a.Y1, b.X0, b.Y0) * C(a.X0, a.Y0, a.X1, a.Y1, b.X1, b.Y1) <= 0 && C(b.X0, b.Y0, b.X1, b.Y1, a.X0, a.Y0) * C(b.X0, b.Y0, b.X1, b.Y1, a.X1, a.Y1) <= 0;
        return cross || D(a.X0, a.Y0, b) < tol || D(a.X1, a.Y1, b) < tol || D(b.X0, b.Y0, a) < tol || D(b.X1, b.Y1, a) < tol;
    }
}
