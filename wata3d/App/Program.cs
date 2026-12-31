using System.ComponentModel;
using System.Diagnostics;
namespace Wata3D;

static class Program
{
    [STAThread]
    static int Main(string[] a)
    {
        // Wata3D.exe --chay "thư mục": chạy thẳng không mở cửa sổ, dùng cho file .bat
        if (a.Length >= 2 && a[0] == "--chay")
        {
            try { var R = Rules.Load(RuleFile); var P = Pipeline.Read(a[1], R, _ => { }); Out.Write(P, R, a[1], _ => { }); return 0; }
            catch (Exception e) { File.WriteAllText(Path.Combine(Path.GetTempPath(), "Wata3D_loi.txt"), e.ToString()); return 1; }
        }
        ApplicationConfiguration.Initialize(); Application.Run(new Main(a.FirstOrDefault())); return 0;
    }
    public static string RuleFile => Path.Combine(AppContext.BaseDirectory, "quytac.json");
}
class Out
{
    public string Html, Dwg, Dir; public Model M;
    public static Out Write(Project P, Rules R, string folder, Action<string> log)
    {
        var dir = Path.Combine(folder, "3D_tool"); Directory.CreateDirectory(dir); var nm = string.Concat(P.Ten.Select(c => Path.GetInvalidFileNameChars().Contains(c) ? '_' : c)); var b = $"{nm}_3D_{DateTime.Now:yyyyMMdd}"; var f = Path.Combine(dir, b);
        for (int i = 2; File.Exists(f + ".html") || File.Exists(f + ".dwg"); i++) f = Path.Combine(dir, $"{b}_v{i}");   // không ghi đè bản cũ
        log("Dựng khối 3D..."); var m = Model.Build(P, R); if (m.Parts.Count == 0) throw new Exception("Không có chi tiết nào để dựng.");
        m.Html(f + ".html"); log("Đã ghi " + f + ".html"); m.Dwg(f + ".dwg"); var e = m.Verify(f + ".dwg"); if (e != "") throw new Exception(e); log("Đã ghi " + f + ".dwg (đọc ngược khớp)"); m.Dxf(f + ".dxf"); P.Save(f + ".w3d.json"); log("Đã ghi .dxf và .w3d.json (lưu các số trong bảng)");
        return new Out { Html = f + ".html", Dwg = f + ".dwg", Dir = dir, M = m };
    }
}
class Main : Form
{
    readonly TextBox path = new() { Dock = DockStyle.Fill, PlaceholderText = "Thư mục chứa bản vẽ khách (DWG hoặc DXF)" }, log = new() { Dock = DockStyle.Fill, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Both, WordWrap = false };
    readonly Button pick = B("Chọn thư mục..."), read = B("1. Đọc bản vẽ"), make = B("2. Tạo 3D và DWG"), oh = B("Mở 3D"), od = B("Mở DWG"), of = B("Mở thư mục kết quả"), load = B("Mở lại số đã lưu...");
    readonly TabControl tabs = new() { Dock = DockStyle.Fill }; readonly ToolStripStatusLabel st = new("Chọn thư mục rồi bấm 1. Đọc bản vẽ.");
    readonly DataGridView gT = G(false), gC = G(true), gV = G(true), gH = G(true), gQ = G(false); Project P; Rules R; Out last; string folder;
    static Button B(string t) => new() { Text = t, AutoSize = true, Padding = new Padding(6, 3, 6, 3), Margin = new Padding(3) };
    static DataGridView G(bool add) => new() { Dock = DockStyle.Fill, AutoGenerateColumns = false, AllowUserToAddRows = add, AllowUserToDeleteRows = add, AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.DisplayedCells, BackgroundColor = SystemColors.Window, RowHeadersWidth = 30, EditMode = DataGridViewEditMode.EditOnKeystrokeOrF2 };
    public Main(string arg)
    {
        Text = "Wata3D - dựng 3D từ bản vẽ khách"; Font = new Font("Segoe UI", 9.5f); ClientSize = new Size(1180, 720); MinimumSize = new Size(820, 480); StartPosition = FormStartPosition.CenterScreen; AllowDrop = true; R = Rules.Load(Program.RuleFile);
        var top = new TableLayoutPanel { Dock = DockStyle.Top, AutoSize = true, ColumnCount = 2, Padding = new Padding(6) }; top.ColumnStyles.Add(new(SizeType.Percent, 100)); top.ColumnStyles.Add(new(SizeType.AutoSize)); path.Margin = new Padding(3, 7, 3, 3); top.Controls.Add(path, 0, 0); top.Controls.Add(pick, 1, 0);
        var bar = new FlowLayoutPanel { Dock = DockStyle.Fill, AutoSize = true }; bar.Controls.AddRange(new Control[] { read, make, oh, od, of, load }); top.Controls.Add(bar, 0, 1); top.SetColumnSpan(bar, 2);
        void Tab(string t, Control c, string hint) { var p = new TabPage(t) { Padding = new Padding(4) }; p.Controls.Add(c); p.Controls.Add(new Label { Text = hint, Dock = DockStyle.Top, AutoSize = true, Padding = new Padding(0, 2, 0, 6), ForeColor = SystemColors.GrayText }); tabs.TabPages.Add(p); }
        Tab("Chỗ cần kiểm 要確認", gQ, "Những chỗ tool không chắc hoặc chưa dựng. Kiểm lại trước khi dùng.");
        Tab("Tấm", gT, "Bỏ dấu ở cột Dùng nếu không muốn dựng tấm đó.");
        Tab("Chi tiết", gC, "Đơn vị mm, tính từ góc dưới trái của tấm, nhìn từ mặt ngoài. Mép: số 0 là gập không có mép trong, -1 là cạnh không gập. Thêm khối hộp bằng dòng trống cuối bảng.");
        Tab("Vị trí", gV, "X, Y, Z là góc nhỏ nhất của tấm trong bản lắp. Thêm dòng để đặt thêm một tấm.");
        Tab("Thép hình", gH, "Nhập khung thép L theo tọa độ thật của bản lắp. Góc chữ L: 00, 10, 01, 11 là vị trí gặp nhau của hai cánh.");
        Tab("Nhật ký", log, "");
        var ss = new StatusStrip { Font = Font }; ss.Items.Add(st); Controls.Add(tabs); Controls.Add(top); Controls.Add(ss);
        string[] mv = Pose.Mat, uv = { "u", "v" }, xyz = { "x", "y", "z" }, goc = { "00", "10", "01", "11" };
        Cols<TamRow>(gT); Cols<CtRow>(gC, ("Loai", Enum.GetValues<Kind>().Cast<object>().ToArray()), ("Truc", uv)); Cols<VtRow>(gV, ("Mat", mv), ("Xoay", new object[] { 0, 90, 180, 270 })); Cols<ThepRow>(gH, ("Loai", new object[] { Kind.ThepL, Kind.Hop }), ("Truc", xyz), ("Canh", goc)); Cols<HoiRow>(gQ);
        gQ.Columns[1].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill; gQ.Columns[1].DefaultCellStyle.WrapMode = DataGridViewTriState.True; gQ.AutoSizeRowsMode = DataGridViewAutoSizeRowsMode.DisplayedCells;
        foreach (var g in new[] { gT, gC, gV, gH }) g.DataError += (s, e) => { st.Text = "Giá trị vừa nhập không hợp lệ, hãy nhập lại (số lẻ dùng dấu chấm)."; e.ThrowException = false; };
        pick.Click += (_, _) => { using var d = new FolderBrowserDialog { Description = "Chọn thư mục chứa bản vẽ khách", UseDescriptionForTitle = true }; if (d.ShowDialog(this) == DialogResult.OK) { path.Text = d.SelectedPath; Read(); } };
        read.Click += (_, _) => Read(); make.Click += (_, _) => Make(); oh.Click += (_, _) => Open(last?.Html); od.Click += (_, _) => Open(last?.Dwg); of.Click += (_, _) => Open(last?.Dir); load.Click += (_, _) => LoadJson();
        DragEnter += (_, e) => { if (e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy; }; DragDrop += (_, e) => { var f = ((string[])e.Data.GetData(DataFormats.FileDrop))[0]; path.Text = Directory.Exists(f) ? f : Path.GetDirectoryName(f); Read(); };
        Enable(); if (arg != null && Directory.Exists(arg)) { path.Text = arg; Shown += (_, _) => Read(); }
    }
    static void Cols<T>(DataGridView g, params (string p, object[] v)[] combo)
    {
        foreach (PropertyDescriptor p in TypeDescriptor.GetProperties(typeof(T)).Cast<PropertyDescriptor>().Where(p => p.IsBrowsable).OrderBy(p => typeof(T).GetProperty(p.Name).MetadataToken))
        {
            var c = combo.FirstOrDefault(q => q.p == p.Name); DataGridViewColumn k = c.v != null ? new DataGridViewComboBoxColumn { DataSource = c.v, ValueType = p.PropertyType, FlatStyle = FlatStyle.Flat } : p.PropertyType == typeof(bool) ? new DataGridViewCheckBoxColumn() : new DataGridViewTextBoxColumn();
            k.DataPropertyName = k.Name = p.Name; k.HeaderText = p.DisplayName; k.ReadOnly = p.IsReadOnly || typeof(T) == typeof(HoiRow); if (p.PropertyType == typeof(double)) k.DefaultCellStyle = new() { Alignment = DataGridViewContentAlignment.MiddleRight, Format = "0.##" }; g.Columns.Add(k);
        }
    }
    void Enable() { make.Enabled = P != null; oh.Enabled = od.Enabled = of.Enabled = last != null; }
    void Log(string s) { if (InvokeRequired) { BeginInvoke(() => Log(s)); return; } log.AppendText(s + Environment.NewLine); st.Text = s; }
    async Task Busy(Action a, Action done)
    {
        foreach (var b in new[] { pick, read, make, oh, od, of, load }) b.Enabled = false; UseWaitCursor = true; string err = null;
        try { await Task.Run(a); } catch (Exception e) { err = e.Message; Log("LỖI: " + e); }
        UseWaitCursor = false; pick.Enabled = read.Enabled = load.Enabled = true; if (err == null) done(); Enable(); if (err != null) MessageBox.Show(this, err, "Wata3D", MessageBoxButtons.OK, MessageBoxIcon.Warning);
    }
    async void Read()
    {
        var f = path.Text.Trim().Trim('"'); if (!Directory.Exists(f)) { MessageBox.Show(this, "Không tìm thấy thư mục này.", "Wata3D"); return; }
        log.Clear(); Project q = null; R = Rules.Load(Program.RuleFile); await Busy(() => q = Pipeline.Read(f, R, Log), () => { folder = f; last = null; Show(q); });
    }
    void Show(Project q)
    {
        P = q; gT.DataSource = new BindingList<TamRow>(P.Tam.Select(p => new TamRow { P = p }).ToList());
        gC.DataSource = new BindingList<CtRow>(P.Tam.SelectMany(p => p.CT.Select(e => new CtRow { E = e, Tam = p.Ma })).ToList()) { AllowNew = true }; gV.DataSource = new BindingList<VtRow>(P.Tam.SelectMany(p => p.ViTri.Select(v => new VtRow { Q = v, Tam = p.Ma })).ToList()) { AllowNew = true };
        gH.DataSource = new BindingList<ThepRow>(P.ThepHinh.Select(e => new ThepRow { E = e }).ToList()) { AllowNew = true }; gQ.DataSource = P.Hoi.Select(h => new HoiRow { Ma = h.Ma, Noi = h.Noi }).ToList();
        st.Text = $"{P.Tam.Count} tấm, {P.Tam.Sum(p => p.ViTri.Count(v => v.Tim))} vị trí, {P.Hoi.Count} chỗ cần kiểm. Kiểm các bảng rồi bấm 2. Tạo 3D và DWG.";
    }
    async void Make()
    {
        foreach (var g in new[] { gT, gC, gV, gH }) g.EndEdit(); ValidateChildren();
        var ct = ((BindingList<CtRow>)gC.DataSource).ToList(); var vt = ((BindingList<VtRow>)gV.DataSource).ToList(); var codes = P.Tam.Select(p => p.Ma).ToHashSet();
        var bad = ct.Select(c => c.Tam).Concat(vt.Select(v => v.Tam)).Where(c => !codes.Contains(c ?? "")).Distinct().ToList(); if (bad.Count > 0) { MessageBox.Show(this, "Cột Tấm có mã không tồn tại: " + string.Join(", ", bad.Select(b => $"\"{b}\"")), "Wata3D"); return; }
        foreach (var p in P.Tam) { p.CT = ct.Where(c => c.Tam == p.Ma).Select(c => c.E).ToList(); p.ViTri = vt.Where(v => v.Tam == p.Ma).Select(v => v.Q).ToList(); }
        P.ThepHinh = ((BindingList<ThepRow>)gH.DataSource).Select(r => r.E).ToList();
        await Busy(() => last = Out.Write(P, R, folder, Log), () => { gQ.DataSource = last.M.ClashText().Select(c => new HoiRow { Ma = c.t, Noi = c.s }).Concat(P.Hoi.Select(h => new HoiRow { Ma = h.Ma, Noi = h.Noi })).ToList(); st.Text = $"Xong: {last.M.Parts.Count(p => p.Kind != "wn")} chi tiết. {last.Html}"; Open(last.Html); });
    }
    void LoadJson()
    {
        using var d = new OpenFileDialog { Filter = "Số đã lưu (*.w3d.json)|*.w3d.json" }; if (d.ShowDialog(this) != DialogResult.OK) return;
        try { var q = Project.Load(d.FileName); var dir = Path.GetDirectoryName(d.FileName); folder = Path.GetFileName(dir) == "3D_tool" ? Path.GetDirectoryName(dir) : dir; path.Text = folder; last = null; Show(q); Enable(); } catch (Exception e) { MessageBox.Show(this, "Không mở được: " + e.Message, "Wata3D"); }
    }
    void Open(string f) { if (f == null) return; try { Process.Start(new ProcessStartInfo(f) { UseShellExecute = true }); } catch (Exception e) { MessageBox.Show(this, "Không mở được " + f + "\n" + e.Message, "Wata3D"); } }
}
