"""F46：同一組反例分別放進本 repo 的複本與新裝的部署專案，看兩邊的檢查各擋不擋得下（結束碼 2 才算擋下）。

  python3 -X utf8 docs/design/temp/f46_parity.py

複製的是本 repo 已提交的內容；只在系統暫存資料夾寫檔，約 1 分鐘。本 repo 那邊用 `verify_bootstrap.py --quick`，
完整驗證沒跑，所以起點是結束碼 1、沒有 FAIL；起點就有 FAIL 時結果不算數。
"""
import json, pathlib, re, shutil, subprocess, sys, tempfile
R = pathlib.Path(__file__).resolve().parents[3]
L=pathlib.Path(tempfile.mkdtemp(prefix='f46-parity-')).resolve()
def sh(*a,cwd=None): return subprocess.run(a,cwd=cwd,capture_output=True,text=True,encoding='utf-8')
def git(d,*a):
    r=sh('git','-c','user.name=t','-c','user.email=t@example.invalid',*a,cwd=d); assert r.returncode==0,(a,r.stderr); return r.stdout
src=L/'src'; sh('git','clone','-q','--no-hardlinks',str(R),str(src))
ans=L/'a.json'; ans.write_text(json.dumps({'PROJECT_NAME':'沙箱','ONELINER':'x','GH_OWNER':'o','GH_REPO':'r','GH_VISIBILITY':'private','LANG':'繁體中文','TZ':'Asia/Taipei','SECRETS':'.env','RUNTIME_DIRS':'data/','STACK_DIRS':'','VERIFY_TARGETS':'','FORBIDDEN_OPS':''}))
dep=L/'dep'; dep.mkdir(); r=sh(sys.executable,'-X','utf8',str(R/'bootstrap.py'),'--target',str(dep),'--answers',str(ans),'--non-interactive'); assert r.returncode==0,r.stdout
git(dep,'add','-A'); git(dep,'commit','-qm','init')
def edit(d,rel,f):
    p=d/rel; p.write_text(f(p.read_text(encoding='utf-8')),encoding='utf-8',newline='\n')
def ins(t,head,line):
    i=t.index(head)+len(head); return t[:i]+'\n\n'+line+t[i:]
def rule(d,link=True):
    def f(t):
        m=list(re.finditer(r'(?ms)^### 專用規則\n.*?(?=^### )',t))[0]; n=max(int(x) for x in re.findall(r'(?m)^(\d+)\. ',m.group()))
        k='[為什麼](docs/rationale.md#rule-1)' if link else ''
        return t[:m.end()].rstrip('\n')+'\n%d. 測試規則。%s\n\n'%(n+1,k)+t[m.end():]
    return lambda: edit(d,'AGENTS.md',f)
def w(d,rel,s): (d/rel).parent.mkdir(parents=True,exist_ok=True); (d/rel).write_text(s,encoding='utf-8')
key='AKIA'+'ABCDEFGHIJKLMNOP'
C={
'死連結':lambda d:(lambda:edit(d,'README.md',lambda t:t+'\n[x](docs/none.md)\n')),
'HANDOFF 超過 80 行':lambda d:(lambda:edit(d,'HANDOFF.md',lambda t:t+'- x\n'*80)),
'HANDOFF 缺工作中欄':lambda d:(lambda:edit(d,'HANDOFF.md',lambda t:re.sub(r'(?m)^- \*\*工作中\*\*.*\n','',t))),
'AGENTS 超過預算':lambda d:(lambda:edit(d,'AGENTS.md',lambda t:t+'字'*5000+'\n')),
'AGENTS 有金鑰樣式':lambda d:(lambda:edit(d,'AGENTS.md',lambda t:t+key+'\n')),
'CLAUDE.md 多一行':lambda d:(lambda:edit(d,'CLAUDE.md',lambda t:t+'多一條規則。\n')),
'專用規則沒理由連結':lambda d:rule(d,False),
'改專用規則沒記歷史':lambda d:rule(d,True),
'必備文件不見':lambda d:(lambda:(d/'docs/glossary.md').unlink()),
'孤兒文件':lambda d:(lambda:w(d,'docs/stray.md','# 孤兒\n\n> 最後更新：2026-12-13\n')),
'HANDOFF 提到不存在的項目':lambda d:(lambda:edit(d,'HANDOFF.md',lambda t:t.replace('## 未完成／下一步','## 未完成／下一步\n\n1. 做 R99、I99。',1))),
'食譜缺段落':lambda d:(lambda:w(d,'.claude/skills/demo/SKILL.md','---\nname: demo\ndescription: x\n---\n\n# x\n')),
}
def run(d):
    if d==dep:
        r=sh(sys.executable,'-X','utf8','tools/check_system.py',cwd=d); return r.returncode,[l.strip()[:150] for l in r.stdout.splitlines() if '🔴' in l or 'FAIL' in l or '未達成' in l][:3]
    r=sh(sys.executable,'-X','utf8','tools/verify_bootstrap.py','--quick',cwd=d); return r.returncode,[l.strip()[:150] for l in r.stdout.splitlines() if l.startswith('[ FAIL ]')]
for d in (src,dep): print('起點',d.name,run(d))
missed=[]
for n,c in C.items():
    print('##',n)
    for d in (src,dep):
        base=git(d,'rev-parse','HEAD').strip()
        c(d)(); git(d,'add','-A'); git(d,'commit','-qm','case'); code,why=run(d)
        missed += [] if code==2 else [(n,d.name)]; print('  ',{'src':'本 repo','dep':'範本'}[d.name],code,why)
        git(d,'reset','-q','--hard',base)
shutil.rmtree(L,ignore_errors=True)
print('沒擋下：',missed or '無')
sys.exit(bool(missed))
