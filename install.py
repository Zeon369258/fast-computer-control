# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Current-user Windows deployment, inspect before running. No admin required."""
import sys,os,json,hashlib,subprocess,shutil,tomllib,re,datetime,platform
from pathlib import Path
from importlib import metadata
from uuid import uuid4
ROOT=Path(__file__).resolve().parent
NAME='fast-computer-control'
HOME=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex').expanduser().resolve()
SRC=ROOT/NAME
DEST=HOME/'skills'/NAME
RT=HOME/'runtimes'/'fcc080'
PY=RT/'Scripts'/'python.exe'
CFG=HOME/'config.toml'
RULES=HOME/'AGENTS.md'
VERSION='0.8.0'
OLD='2db434a43199e1123e996f2504b55c193d97df861a0644fd903d80faa4a449d7'
OLD={OLD,'e5319b57f7294fdc9ebafede4174bd616eb8ef3de34a907f32345952394867e4','29cd30cf6cde769c9de67259fa411e6148a185a8fc8dc02282c8cf8ed7ef54c3','e3a7173b286bd420e3efa18dbf9f8302e6041bd613d01489549bc961dd490df1','6a3a9f7c3d96a1fc280288ce2335d57f8a8406f33a5b2515f0100ed868078dd3','438aa70059a75249a6bd52b78bc243f01876272f0eb2897309c1f01d066eb7b3','819885bcc5918585ee79dc0d279d993767575c0aa0704b25b9260c0c7b07c692','393c830ac8c923a2a3b5987cd6ecb20125c5d00099360d7e688622d988bd4ea0','afa7cd8c4cf5bbca593185b4964b26684d8210331cdde4c26d019f09f14036a1','b29988c6601d83adc801da9e0efb783d3dd3010e857a16e10f73fa5348784476','083c4f4c4c228a4625256986f9a2961066d5c84cc625553bf9ae755e3217e782','c0356536207093c87dcdb5c1bbae53f48347334d6d2be53cf6cfc8f189268735','6eece1afb453f2b705ea8b62174c224479631f4fe79b815f720562daf57edf98','6062ace5936f50969d09d1aa764d5cf6d26657be37e43a5622886bc815ee6b86','d3888ec3b71fa2f0fc9827010ce6b26ca380ca0cc03b7cc404eed0bba7dd333a','6e1899de58a2a3febfed65eca35d194adbf2a6766054ece1343586f50197cea8','835499c2f4a1191f350e8450f8d300f993f4264eb16dbb63658ca830cb72983a'}
def require(ok,err):
    if not ok:raise RuntimeError(err)
def digest(folder):
    h=hashlib.sha256()
    for p in sorted(x for x in folder.rglob('*') if x.is_file() and '__pycache__' not in x.parts):
        require(not p.is_symlink(),'symlink')
        h.update(p.relative_to(folder).as_posix().encode()+b'\0'+p.read_bytes())
    return h.hexdigest()
def content(p):return p.read_bytes() if p.exists() else b''
def replace(p,b):
    tmp=p.with_name(p.name+'.'+uuid4().hex+'.tmp')
    with tmp.open('xb') as f:f.write(b)
    os.replace(tmp,p)
def parse(b):return tomllib.loads(b.decode('utf-8-sig'))
def plan():
    require(os.name=='nt' and sys.maxsize>2**32 and (3,11)<=sys.version_info[:2]<(3,14),'Use Windows x64 Python 3.11-3.13')
    require(HOME.is_absolute() and HOME!=HOME.parent and HOME.is_dir(),'Check CODEX_HOME')
    require(all(not p.is_symlink() and p.resolve()==p for p in (DEST,CFG,RULES,RT)),'links or junctions: review manually')
    require(digest(SRC)==(ROOT/'skill.sha256').read_text().strip(),'package mismatch')
    current=digest(DEST) if DEST.exists() else None
    require(current in (None,*OLD,digest(SRC)),'Existing Skill differs. Review before merging.')
    a,c=content(RULES),content(CFG)
    txt=a.decode('utf-8-sig')
    block=(SRC/'rules.md').read_text('utf-8').strip()
    rx=r'(?ms)^<!-- FCC:[^>\n]+-->\r?\n.*?^<!-- /FCC -->'
    matches=list(re.finditer(rx,txt))
    require(len(matches)==txt.count('<!-- FCC:')==txt.count('<!-- /FCC -->') and len(matches)<=1,'rules conflict')
    if matches:
        m=matches[0]
        local=m.group().strip().replace('\r\n','\n')
        require(local==block or (current in OLD and local in ((DEST/'rules.md').read_text('utf-8').strip(),(DEST/'rules.md').read_text('utf-8').strip().replace('设备独占、接管','接管'))),'local rule differs')
        if '\r\n' in m.group():block=block.replace('\n','\r\n')
        a2=a.replace(m.group().encode(),block.encode(),1)
    else:a2=a+(b'\n\n' if a else b'')+block.encode()+b'\n'
    cfg=parse(c)
    section=cfg.setdefault('mcp_servers',{})
    params=dict(command=str(PY),args=['-B',str(DEST/'scripts/server.py')],startup_timeout_sec=20,tool_timeout_sec=45)
    if NAME in section:
        prior=section[NAME]
        require(current and prior.get('args')==params['args'] and prior.get('enabled',True),'custom MCP definition')
        path=prior['command']
        require(Path(path) in (PY,HOME/'runtimes/fcc070/Scripts/python.exe',HOME/'runtimes/fcc069/Scripts/python.exe',HOME/'runtimes/fcc068/Scripts/python.exe',HOME/'runtimes/fcc067/Scripts/python.exe',HOME/'runtimes/fcc066/Scripts/python.exe',HOME/'runtimes/fcc065/Scripts/python.exe',HOME/'runtimes/fcc064/Scripts/python.exe',HOME/'runtimes/fcc063/Scripts/python.exe',HOME/'runtimes/fcc062/Scripts/python.exe',HOME/'runtimes/fcc061/Scripts/python.exe',HOME/'runtimes/fcc06/Scripts/python.exe',HOME/'runtimes/fcc051/Scripts/python.exe',HOME/'runtimes/fcc05/Scripts/python.exe',HOME/'runtimes/fcc041/Scripts/python.exe',HOME/'runtimes/fcc04/Scripts/python.exe'),'custom MCP path')
        if path==str(PY):c2=c
        else:
            # Preserve TOML quoting (Codex may rewrite Windows paths as literal strings).
            pairs=[(json.dumps(path),json.dumps(str(PY)))]
            if "'" not in str(PY):pairs.append(("'"+path+"'","'"+str(PY)+"'"))
            matches=[(a1,b1) for a1,b1 in pairs if c.count(a1.encode())==1]
            require(len(matches)==1,'custom command formatting')
            old,new=matches[0]
            c2=c.replace(old.encode(),new.encode(),1)
        prior['command']=str(PY)
    else:
        section[NAME]=params
        c2=c+('\n\n[mcp_servers.'+NAME+']\n'+''.join(k+' = '+json.dumps(v,ensure_ascii=False)+'\n' for k,v in params.items())).encode()
    require(parse(c2)==cfg and a2.count(block.encode())==1,'config delta')
    print('target',platform.node(),HOME,VERSION,'installed',current or 'new',flush=True)
    return a,c,a2,c2,current
def setup():
    if not RT.exists():
        subprocess.run([sys.executable,'-m','venv',str(RT)],check=True)
    require((RT/'pyvenv.cfg').is_file() and PY.exists(),'venv')
    subprocess.run([str(PY),'-m','pip','install','--disable-pip-version-check','--only-binary=:all:','-q','-r',str(SRC/'requirements.txt')],check=True)
def test(folder):
    subprocess.run([str(PY),'-B',str(folder/'scripts/verify.py')],check=True,timeout=60)
def verify():
    a,c,a2,c2,current=plan()
    require(current==digest(SRC) and a==a2 and c==c2,'release missing')
    test(DEST)
    print('VERIFIED',VERSION,current,flush=True)
def install():
    a,c,a2,c2,current=plan()
    if current==digest(SRC) and a==a2 and c==c2 and PY.exists():
        probe = ("from importlib.metadata import version;import sys;"
                 "sys.exit(int(any(version(k)!=v for k,v in "
                 " (line.split('==') for line in sys.argv[1:]))))")
        pins=(SRC/'requirements.txt').read_text('utf8').splitlines()
        if subprocess.run([str(PY),'-I','-c',probe,*pins],stderr=subprocess.DEVNULL).returncode:
            setup()
        return verify()
    setup()
    test(SRC)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]
    bak=HOME/'backups'/('fcc080-'+stamp)
    bak.mkdir(parents=True)
    for p in (RULES,CFG):
        if p.exists():shutil.copy2(p,bak/p.name)
    print('backup',bak,flush=True)
    prepared=bak/'staging'
    shutil.copytree(SRC,prepared,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    require(digest(prepared)==digest(SRC),'copy')
    DEST.parent.mkdir(exist_ok=True)
    require(content(RULES)==a and content(CFG)==c and (digest(DEST) if DEST.exists() else None)==current,'concurrent edit')
    if current:os.replace(DEST,bak/'previous')
    try:
        os.replace(prepared,DEST)
        require(content(CFG)==c,'changed config')
        replace(CFG,c2)
        require(content(RULES)==a,'changed rules')
        replace(RULES,a2)
        verify()
    except BaseException:
        if content(CFG)==c2:replace(CFG,c)
        if content(RULES)==a2:replace(RULES,a)
        if DEST.exists() and digest(DEST)==digest(SRC):os.replace(DEST,bak/'failed')
        if (bak/'previous').exists() and not DEST.exists():os.replace(bak/'previous',DEST)
        raise
if __name__=='__main__':
    {'--install':install,'--check':verify,'--plan':plan}[sys.argv[1] if len(sys.argv)>1 else '--plan']()
