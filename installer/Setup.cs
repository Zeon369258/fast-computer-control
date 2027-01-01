// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
using System;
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
                    if (Run(exe,v+probe,dir)==0) { prefix=v; return exe; }
                }
            }
        }
        throw new Exception("需要 Python 3.11–3.13 x64 (venv/pip)。请先安装 Python 并加入 PATH。");
    }
    static int Main(string[] args) {
        bool interactive=args.Length==0;
        string dir=Path.Combine(Path.GetTempPath(),"FCC-"+Guid.NewGuid().ToString("N"));
        try {
            Console.OutputEncoding=new UTF8Encoding(false);
            Console.WriteLine("Fast Computer Control "+Assembly.GetExecutingAssembly().GetName().Version.ToString(3)+" | Zeon369258 | GPL-3.0-only");
            Console.WriteLine("https://github.com/Zeon369258/fast-computer-control");
            if (!interactive && (args.Length!=1 || Array.IndexOf(new[]{"--plan","--install","--check"},args[0])<0)) return 2;
            Directory.CreateDirectory(dir);
            using (var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("fcc.zip"))
            using (var zip=new ZipArchive(stream,ZipArchiveMode.Read)) zip.ExtractToDirectory(dir);
            string prefix;
            string python=Python(dir,out prefix);
            string command=prefix+"-I -X utf8 -B install.py ";
            if (!interactive) return Run(python,command+args[0],dir);
            Console.WriteLine("将检查当前用户的 Codex 目录。安装或更新 FCC 技能、规则和 MCP，联网安装依赖，保留配置备份。");
            if (Run(python,command+"--plan",dir)!=0) return 1;
            Console.Write("输入 Y 并回车安装，其他输入取消 / Install? [y/N] ");
            if (!String.Equals(Console.ReadLine(),"y",StringComparison.OrdinalIgnoreCase)) return 0;
            if (Run(python,command+"--install",dir)!=0 || Run(python,command+"--check",dir)!=0) return 1;
            Console.WriteLine("安装验证通过。新开 Codex 会话即可使用。");
            return 0;
        } catch(Exception e) { Console.Error.WriteLine(e.Message); return 1; }
        finally {
            try { if(Directory.Exists(dir)) Directory.Delete(dir,true); }
            catch(IOException) { Console.Error.WriteLine("Temporary files: "+dir); }
            if(interactive) { Console.WriteLine("按回车退出 / Enter to exit"); Console.ReadLine(); }
        }
    }
}
