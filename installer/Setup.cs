// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
using System;
using System.Windows.Forms;
using System.Security.Cryptography;
using System.Net;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Reflection;
using System.Text;

class Setup {
    static int Run(string exe, string args, string dir) {
        var info = new ProcessStartInfo(exe, args) { WorkingDirectory = dir, UseShellExecute = false };
        using (var child = Process.Start(info)) {
            child.WaitForExit();
            return child.ExitCode;
        }
    }
    static string Python(string dir, out string prefix) {
        string probe = "-I -c \"import sys,venv,tomllib,ensurepip;sys.exit(0 if (3,11)<=sys.version_info[:2]<(3,14) and sys.maxsize>2**32 else 1)\"";
        foreach (string name in new [] {"py.exe","python.exe"}) {
            foreach (string folder in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';')) {
                string path = folder.Trim().Trim('"');
                if (path.Length < 3 || path[1] != ':' || path[2] != '\\' ||
                    path.IndexOf("\\WindowsApps",StringComparison.OrdinalIgnoreCase)>=0) continue;
                string exe = Path.Combine(path,name);
                if (!File.Exists(exe)) continue;
                foreach (string v in name=="py.exe" ? new [] {"-3.11 ","-3.12 ","-3.13 "} : new [] {""}) {
                    try { if (Run(exe,v+probe,dir)==0) { prefix=v; return exe; } }
                    catch (System.ComponentModel.Win32Exception) { continue; }
                }
            }
        }
        prefix="";
        string local=Path.Combine(Data,"python-3.13.17","tools","python.exe");
        return File.Exists(local)&&Run(local,probe,dir)==0?local:null;
    }
    static string Data = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FastComputerControl");
    static string Bootstrap(string temp) {
        string dir=Path.Combine(Data,"python-3.13.17");
        string exe=Path.Combine(dir,"tools","python.exe");
        if (File.Exists(exe)) return exe;
        Console.WriteLine("下载并校验 Python 3.13.17 x64（约 15 MB）…");
        string archive=Path.Combine(temp,"python.zip");
        ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
        using (var client=new WebClient())
            client.DownloadFile("https://api.nuget.org/v3-flatcontainer/python/3.13.17/python.3.13.17.nupkg",archive);
        using(var sha=SHA256.Create())
        using(var file=File.OpenRead(archive))
            if(BitConverter.ToString(sha.ComputeHash(file)).Replace("-","")!="DCE409744B088F94C6E37BA41F8100C384C27E029E843237364C602D30D475E5")
                throw new InvalidDataException("Python 校验失败，已停止安装。");
        Directory.CreateDirectory(Data);
        string stage=dir+"-"+Guid.NewGuid().ToString("N");
        try {
            ZipFile.ExtractToDirectory(archive,stage);
            if(!File.Exists(Path.Combine(stage,"tools","python.exe"))) throw new InvalidDataException();
            Directory.Move(stage,dir);
        } finally { if(Directory.Exists(stage)) Directory.Delete(stage,true); }
        return exe;
    }
    static bool Choose(ref bool codex, ref bool mcp, ref bool claude, bool missing) {
        Application.EnableVisualStyles();
        using(var form=new Form()) {
            form.Text="Fast Computer Control  ·  Windows x64";
            form.StartPosition=FormStartPosition.CenterScreen;
            form.FormBorderStyle=FormBorderStyle.FixedDialog;
            form.MaximizeBox=false;
            form.ClientSize=new System.Drawing.Size(492,290);
            var label=new Label { Left=22, Top=20, Width=450, Height=65, Text=
                (missing?"将自动下载专用 Python（约 15 MB），不改变系统 PATH。":"已检测到可用的 Python。")+
                "\n联网安装依赖，仅用于当前用户。现有配置会先备份。\n请选择需要接入的客户端，关闭窗口可取消。" };
            var a=new CheckBox {Left=22,Top=88,Width=440,Text="Codex  ·  安装技能和 MCP", Checked=codex};
            var b=new CheckBox {Left=22,Top=122,Width=450,Text="豆包工作 / Claude Code / 其他本地 MCP  ·  生成接入参数",Checked=mcp};
            var c=new CheckBox {Left=22,Top=156,Width=450,Text="Claude Desktop  ·  写入本地 MCP 配置（需重启客户端）"};
            var ok=new Button {Left=310,Top=214,Width=155,Height=44,Text="安装并验证",DialogResult=DialogResult.OK};
            var info=new Label {Left=22,Top=222,Width=270,Height=45,Text="GPL-3.0-only  ·  Zeon369258\n本地工具需要客户端授权。"};
            form.Controls.AddRange(new Control[]{label,a,b,c,ok,info});
            form.AcceptButton=ok;
            if(form.ShowDialog()!=DialogResult.OK)return false;
            codex=a.Checked;claude=c.Checked;mcp=b.Checked||claude;
            return codex||mcp;
        }
    }
    [STAThread]
    static int Main(string[] args) {
        bool gui=args.Length==0;
        string mode=gui?"":args[0];
        if(!gui&&(args.Length!=1||Array.IndexOf(new[]{"--plan","--check","--install","--mcp","--claude"},mode)<0))return 2;
        string dir=Path.Combine(Path.GetTempPath(),"FCC-"+Guid.NewGuid().ToString("N"));
        try {
            Console.OutputEncoding=new UTF8Encoding(false);
            ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
            Console.WriteLine("Fast Computer Control "+Assembly.GetExecutingAssembly().GetName().Version.ToString(3)+" | Zeon369258 | GPL-3.0-only");
            Directory.CreateDirectory(dir);
            using (var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("fcc.zip"))
            using (var zip=new ZipArchive(stream,ZipArchiveMode.Read)) zip.ExtractToDirectory(dir);
            string prefix;
            string python=Python(dir,out prefix);
            string home=Environment.GetEnvironmentVariable("CODEX_HOME")??Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),".codex");
            bool codex=gui?Directory.Exists(home):mode!="--mcp"&&mode!="--claude";
            bool claude=mode=="--claude",mcp=!codex||gui&&Directory.Exists(Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"doubao_cli"));
            if(gui&&!Choose(ref codex,ref mcp,ref claude,python==null))return 0;
            if(python==null){
                if(mode=="--plan"||mode=="--check")throw new Exception("Python unavailable. Use the installer to download it.");
                python=Bootstrap(dir);
            }
            string command=prefix+"-I -X utf8 -B ";
            if(codex){
                if(mode=="--plan"||mode=="--check")return Run(python,command+"install.py "+mode,dir);
                Directory.CreateDirectory(home);
                Console.WriteLine("正在配置 Codex 和依赖…");
                if(Run(python,command+"install.py --install",dir)!=0||Run(python,command+"install.py --check",dir)!=0)
                    throw new Exception("Codex 安装未通过，请检查上方信息。");
            }
            if(mcp){
                Console.WriteLine("正在安装独立 MCP 服务…");
                if(Run(python,command+"clients.py"+(claude?" --claude":""),dir)!=0)
                    throw new Exception("MCP 配置未完成，请检查上方信息。");
            }
            if(gui) {
                MessageBox.Show("本地安装验证通过，请重新打开已配置的客户端。"+(mcp?"\n接下来会打开豆包工作和 Claude Code 接入说明。":""),"FCC");
                if(mcp)Process.Start(Path.Combine(Environment.SystemDirectory,"notepad.exe"),"\""+Path.Combine(Data,"FCC.txt")+"\"");
            }
            return 0;
        } catch(Exception e) {
            Console.Error.WriteLine(e.Message);
            if(gui)MessageBox.Show(e.Message+"\n请检查网络、磁盘空间及配置冲突，详见控制台。","FCC");
            return 1;
        } finally {
            try { if(Directory.Exists(dir))Directory.Delete(dir,true); }
            catch(IOException) { Console.Error.WriteLine("Temporary files: "+dir); }
        }
    }
}
