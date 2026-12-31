using Clipper2Lib;
namespace Wata3D;

// Khối lăng trụ: đa giác (có lỗ) trong mặt phẳng vuông góc trục, đùn từ A tới B. Trục 0=u: (v,w); 1=v: (u,w); 2=w: (u,v)
public class Prism
{
    public int Ax; public List<double[]> Poly; public List<List<double[]>> Holes = new(); public double A, B;
    public Prism(int ax, double a, double b, params double[] p) { Ax = ax; A = Math.Min(a, b); B = Math.Max(a, b); Poly = p.Chunk(2).Select(q => new[] { q[0], q[1] }).ToList(); }
    public static Prism Box(double u0, double u1, double v0, double v1, double w0, double w1) => new(2, w0, w1, u0, v0, u1, v0, u1, v1, u0, v1);
    public Prism Hole(double x, double y, double d, int n = 40) { Holes.Add(Enumerable.Range(0, n).Select(i => new[] { x + d / 2 * Math.Cos(2 * Math.PI * i / n), y + d / 2 * Math.Sin(2 * Math.PI * i / n) }).ToList()); return this; }
    public static double[] At(int ax, double x, double y, double z) => ax switch { 0 => new[] { z, x, y }, 1 => new[] { x, z, y }, _ => new[] { x, y, z } };
    public bool Boxy { get { double a = 0; for (int i = 0; i < Poly.Count; i++) { var p = Poly[i]; var q = Poly[(i + 1) % Poly.Count]; a += p[0] * q[1] - q[0] * p[1]; } double w = Poly.Max(p => p[0]) - Poly.Min(p => p[0]), h = Poly.Max(p => p[1]) - Poly.Min(p => p[1]); return Math.Abs(a) / 2 > .9 * w * h; } }
    public (double[] lo, double[] hi) Bound() { var c = Poly.SelectMany(p => new[] { At(Ax, p[0], p[1], A), At(Ax, p[0], p[1], B) }).ToList(); return (Enumerable.Range(0, 3).Select(i => c.Min(q => q[i])).ToArray(), Enumerable.Range(0, 3).Select(i => c.Max(q => q[i])).ToArray()); }
}
public class Mesh { public List<double[]> V = new(); public List<int[]> F = new(); public List<int[]> E = new(); public List<(double[] c, double[] n, double r)> Rim = new(); }

public static class Solid
{
    public static List<Prism> Elem(Elem e, Rules R)
    {
        var L = new List<Prism>(); double t = e.T, D = e.W1, W = e.U1 - e.U0, H = e.V1 - e.V0;
        switch (e.Loai)
        {
            case Kind.Hop: L.Add(Prism.Box(e.U0, e.U1, e.V0, e.V1, e.W0, e.W1)); break;
            case Kind.Profin when e.Prf == null: throw new Exception($"Chi tiết {e.Ma}: loại Profin chỉ dùng cho chi tiết do tool đọc ra, hãy chọn Hop."); case Kind.Profin: { bool u = e.Truc == "u"; var p = new Prism(u ? 0 : 1, u ? e.U0 : e.V0, u ? e.U1 : e.V1); p.Poly = e.Prf.Select(q => new[] { q[0], q[1] }).ToList(); L.Add(p); break; }
            case Kind.ThanhL: case Kind.ThanhC:
                {
                    bool u = e.Truc == "u"; double k = R.TruDauThanh, a = (u ? e.U0 : e.V0) + k, b = (u ? e.U1 : e.V1) - k, x0 = u ? e.V0 : e.U0, x1 = u ? e.V1 : e.U1, lo = e.W0; int ax = u ? 0 : 1;
                    if (e.Loai == Kind.ThanhC) L.Add(new Prism(ax, a, b, x0, lo, x0 + t, lo, x0 + t, D - t, x1 - t, D - t, x1 - t, lo, x1, lo, x1, D, x0, D));
                    else if (e.Canh == "1") L.Add(new Prism(ax, a, b, x1, lo, x1, D, x0, D, x0, D - t, x1 - t, D - t, x1 - t, lo));
                    else L.Add(new Prism(ax, a, b, x0, lo, x0 + t, lo, x0 + t, D - t, x1, D - t, x1, D, x0, D)); break;
                }
            case Kind.ThepU:
                {
                    bool u = e.Truc == "u"; double k = R.TruDauThanh, a = (u ? e.U0 : e.V0) + k, b = (u ? e.U1 : e.V1) - k, x0 = u ? e.V0 : e.U0, x1 = u ? e.V1 : e.U1, B = x1 - x0, t2 = B <= 75 ? 7 : B <= 100 ? 7.5 : B <= 125 ? 8 : B <= 150 ? 10 : t * 1.5; int ax = u ? 0 : 1;
                    var web = u ? Prism.Box(a, b, x0 + t2, x1 - t2, e.W0, e.W0 + t) : Prism.Box(x0 + t2, x1 - t2, a, b, e.W0, e.W0 + t); foreach (var h in e.Lo) web.Hole(h.U, h.V, h.D); L.Add(web);
                    L.Add(new Prism(ax, a, b, x0, e.W0, x0 + t2, e.W0, x0 + t2, D, x0, D)); L.Add(new Prism(ax, a, b, x1 - t2, e.W0, x1, e.W0, x1, D, x1 - t2, D)); break;
                }
            case Kind.ThepL:   // nhập tay, tọa độ thật: Canh = góc nơi hai cánh gặp nhau, ví dụ "00","10"
                {
                    int ax = e.Truc switch { "u" or "x" => 0, "v" or "y" => 1, _ => 2 }; double[] lo = { e.U0, e.V0, e.W0 }, hi = { e.U1, e.V1, e.W1 }; int p = ax == 0 ? 1 : 0, q = ax == 2 ? 1 : 2; bool cx = e.Canh.StartsWith('1'), cy = e.Canh.EndsWith('1');
                    double X(double z) => cx ? hi[p] - z : lo[p] + z; double Y(double z) => cy ? hi[q] - z : lo[q] + z; double B = hi[p] - lo[p], C = hi[q] - lo[q];
                    L.Add(new Prism(ax, lo[ax], hi[ax], X(0), Y(0), X(B), Y(0), X(B), Y(t), X(t), Y(t), X(t), Y(C), X(0), Y(C))); break;
                }
            case Kind.Tam:
                {
                    var bp = Prism.Box(e.U0, e.U1, e.V0, e.V1, 0, t); foreach (var h in e.Lo) bp.Hole(h.U, h.V, h.D); L.Add(bp); if (D <= t + .01) break;
                    var (th, tt) = R.Goc(t); double c = R.Khe(t) / Math.Sqrt(2); bool f(int i) => e.Mep[i] >= 0; bool lip(int i) => e.Mep[i] > t;
                    double wt = 0;
                    // cạnh dưới/trên "thò", cạnh trái/phải "thụt"
                    foreach (var i in new[] { 2, 3, 0, 1 })
                    {
                        if (!f(i)) continue; bool hz = i >= 2; int n0 = hz ? 0 : 2, n1 = hz ? 1 : 3; double g = hz ? th : tt, Lg = hz ? W : H, a = f(n0) ? g : 0, b = f(n1) ? Lg - g : Lg; wt = lip(i) ? D - t : D;
                        double P(double s) => (hz ? e.U0 : e.V0) + s; double Q(double s) => i % 2 == 0 ? (hz ? e.V0 : e.U0) + s : (hz ? e.V1 : e.U1) - s;
                        Prism fl = hz ? new(1, Q(0), Q(t), P(a), t, P(b), t, P(b), wt, P(a), wt) : new(0, Q(0), Q(t), P(a), t, P(b), t, P(b), wt, P(a), wt);
                        foreach (var h in e.LoCanh) if ((int)h[0] == i) fl.Hole(h[1], h[2], h[3]); L.Add(fl); if (!lip(i)) continue;
                        double r = e.Mep[i]; var pt = new List<(double s, double q)> { (a, 0), (b, 0) };
                        void End(bool far) { int nb = far ? n1 : n0; double z = far ? b : a; if (f(nb) && lip(nb)) { double s0 = far ? Lg - z : z, d = Math.Max(0, s0 - c); pt.AddRange(far ? new[] { (z, d), (Lg - r - c, r) } : new[] { (r + c, r), (z, d) }); } else pt.AddRange(far ? new[] { (z, r) } : new[] { (z, r) }); }
                        End(true); End(false); L.Add(new Prism(2, D - t, D, pt.SelectMany(z => hz ? new[] { P(z.s), Q(z.q) } : new[] { Q(z.q), P(z.s) }).ToArray()));
                    }
                    break;
                }
        }
        return L;
    }
    static readonly Dictionary<int, (double af, double h)> Nut = new() { [4] = (7, 3.2), [5] = (8, 4), [6] = (10, 5), [8] = (13, 6.5), [10] = (17, 8), [12] = (19, 10), [16] = (24, 13), [20] = (30, 16), [24] = (36, 18) };
    public static Prism WeldNut(int M, int ax, double x, double y, double w0, int dir) { var (af, h) = Nut.TryGetValue(M, out var q) ? q : (M * 1.6, M * .8); double r = af / Math.Sqrt(3); return new Prism(ax, w0, w0 + dir * h, Enumerable.Range(0, 6).SelectMany(i => new[] { x + r * Math.Cos(Math.PI / 3 * i), y + r * Math.Sin(Math.PI / 3 * i) }).ToArray()).Hole(x, y, M, 24); }

    // Hợp các lăng trụ kề nhau thành một vỏ kín: mặt chung giữa hai lăng trụ bị khử, nên không còn vạch thừa
    public static Mesh Build(List<Prism> ps, Func<double, double, double, double[]> map, bool flip)
    {
        const double S = 1e4; var plane = new Dictionary<(long, long, long, long), (double[] n, double d, Paths64 plus, Paths64 minus)>(); var M = new Mesh();
        void Face(List<double[]>[] rings, double[] n)
        {
            var o = rings[0][0]; bool pos = n[0] > 1e-9 || Math.Abs(n[0]) <= 1e-9 && (n[1] > 1e-9 || Math.Abs(n[1]) <= 1e-9 && n[2] > 0); var c = pos ? n : n.Select(z => -z).ToArray(); double d = c[0] * o[0] + c[1] * o[1] + c[2] * o[2];
            var k = ((long)Math.Round(c[0] * 1e5), (long)Math.Round(c[1] * 1e5), (long)Math.Round(c[2] * 1e5), (long)Math.Round(d * 500)); if (!plane.TryGetValue(k, out var g)) plane[k] = g = (c, d, new(), new());
            var (e1, e2) = Basis(g.n); var rs = new Paths64(); foreach (var r in rings) rs.Add(new Path64(r.Select(p => new Point64(Math.Round((p[0] * e1[0] + p[1] * e1[1] + p[2] * e1[2]) * S), Math.Round((p[0] * e2[0] + p[1] * e2[1] + p[2] * e2[2]) * S)))));
            (pos ? g.plus : g.minus).AddRange(Clipper.Union(rs, FillRule.EvenOdd));
        }
        foreach (var p in ps)
        {
            double ar = 0; for (int i = 0; i < p.Poly.Count; i++) { var a = p.Poly[i]; var b = p.Poly[(i + 1) % p.Poly.Count]; ar += a[0] * b[1] - b[0] * a[1]; }
            foreach (var (z, sg) in new[] { (p.A, -1), (p.B, 1) }) Face(new[] { p.Poly }.Concat(p.Holes).Select(r => r.Select(q => Prism.At(p.Ax, q[0], q[1], z)).ToList()).ToArray(), Prism.At(p.Ax, 0, 0, sg));
            void Sides(List<double[]> r, double sg)
            {
                for (int i = 0; i < r.Count; i++)
                {
                    var a = r[i]; var b = r[(i + 1) % r.Count]; double dx = b[0] - a[0], dy = b[1] - a[1], l = Math.Sqrt(dx * dx + dy * dy); if (l < 1e-6) continue;
                    Face(new[] { new List<double[]> { Prism.At(p.Ax, a[0], a[1], p.A), Prism.At(p.Ax, b[0], b[1], p.A), Prism.At(p.Ax, b[0], b[1], p.B), Prism.At(p.Ax, a[0], a[1], p.B) } }, Prism.At(p.Ax, dy / l * sg, -dx / l * sg, 0));
                }
            }
            Sides(p.Poly, Math.Sign(ar)); foreach (var h in p.Holes) { Sides(h, -1); if (h.Count >= 24) { double cx = h.Average(q => q[0]), cy = h.Average(q => q[1]), r = Math.Sqrt(Math.Pow(h[0][0] - cx, 2) + Math.Pow(h[0][1] - cy, 2)); var n0 = map(0, 0, 0); var nz = Prism.At(p.Ax, 0, 0, 1); var n1 = map(nz[0], nz[1], nz[2]); foreach (var z in new[] { p.A, p.B }) { var q = Prism.At(p.Ax, cx, cy, z); M.Rim.Add((map(q[0], q[1], q[2]), new[] { n1[0] - n0[0], n1[1] - n0[1], n1[2] - n0[2] }, r)); } } }
        }
        var id = new Dictionary<(long, long, long), int>(); int V(double[] q) { var w = map(q[0], q[1], q[2]); var k = ((long)Math.Round(w[0] * 1000), (long)Math.Round(w[1] * 1000), (long)Math.Round(w[2] * 1000)); if (!id.TryGetValue(k, out var i)) { id[k] = i = M.V.Count; M.V.Add(w); } return i; }
        var nor = new List<double[]>(); var ed = new Dictionary<(int, int), List<int>>();
        foreach (var g in plane.Values)
        {
            var (e1, e2) = Basis(g.n); double[] P3(Point64 p) => new[] { g.n[0] * g.d + (e1[0] * p.X + e2[0] * p.Y) / S, g.n[1] * g.d + (e1[1] * p.X + e2[1] * p.Y) / S, g.n[2] * g.d + (e1[2] * p.X + e2[2] * p.Y) / S };
            foreach (var (A, B, sg) in new[] { (g.plus, g.minus, 1), (g.minus, g.plus, -1) })
            {
                if (A.Count == 0) continue; var u = B.Count == 0 ? Clipper.Union(A, FillRule.NonZero) : Clipper.Difference(A, B, FillRule.NonZero); u = new Paths64(u.Where(z => Math.Abs(Clipper.Area(z)) > .02 * S * S)); if (u.Count == 0) continue;
                if (Clipper.Triangulate(u, out var tri) != TriangulateResult.success) throw new Exception("Không chia được mặt thành tam giác");
                foreach (var t in tri)
                {
                    var i = t.Select(z => V(P3(z))).ToArray(); if (i[0] == i[1] || i[1] == i[2] || i[0] == i[2]) continue; bool ccw = Clipper.Area(t) > 0; if (ccw != (sg > 0) != flip) (i[1], i[2]) = (i[2], i[1]);
                    int fi = M.F.Count; M.F.Add(i); nor.Add(new[] { g.n[0] * sg, g.n[1] * sg, g.n[2] * sg }); for (int k = 0; k < 3; k++) { var e = (Math.Min(i[k], i[(k + 1) % 3]), Math.Max(i[k], i[(k + 1) % 3])); if (!ed.TryGetValue(e, out var l)) ed[e] = l = new(); l.Add(fi); }
                }
            }
        }
        foreach (var (e, l) in ed) if (l.Count != 2 || nor[l[0]].Zip(nor[l[1]], (a, b) => a * b).Sum() < Math.Cos(Math.PI / 12)) M.E.Add(new[] { e.Item1, e.Item2 });
        return M;
    }
    static (double[], double[]) Basis(double[] n)
    {
        var a = Math.Abs(n[2]) < .9 ? new double[] { 0, 0, 1 } : new double[] { 1, 0, 0 }; double[] X(double[] p, double[] q) => new[] { p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0] };
        var u = X(a, n); double l = Math.Sqrt(u.Sum(z => z * z)); u = u.Select(z => z / l).ToArray(); return (u, X(n, u));
    }
}
