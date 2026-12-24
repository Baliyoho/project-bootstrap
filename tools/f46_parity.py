"""F46：同一組反例分別放進本 repo 的複本與新裝的部署專案，看兩邊的檢查各擋不擋得下。

  python3 -X utf8 tools/f46_parity.py

複製的是本 repo 已提交的內容；只在系統暫存資料夾寫檔，macOS 約 1 分鐘。

- 起點要乾淨才往下比：範本結束碼 0；本 repo 快速驗證沒有 FAIL（完整驗證沒跑，所以結束碼是 1），完整驗證結束碼 0。
- 「擋下」要結束碼 2，而且失敗訊息裡有這個反例該有的字；因為別的原因失敗不算（2026-12-14 以前只看結束碼）。
- 每個反例之後把複本還原，核對 commit 與工作樹都回到起點；全部跑完再驗一次起點。
- 對照：無害的改動兩邊都要放行；拿死連結的輸出去比別的反例該有的字，要判成沒擋下。
- 最後一個反例「全域 handoff skill 過期」兩邊都只提醒、不擋，比的是提醒有沒有出現。

結束碼：0 兩邊都擋下（或提醒）；1 有一邊沒有；2 起點、還原或對照不合，結果不算數。
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'src'))
import verify_bootstrap  # noqa: E402  只用 find_bash：Windows 上要避開 WSL 的 bash

LAB = pathlib.Path(tempfile.mkdtemp(prefix='f46-parity-')).resolve()
SRC, DEP = LAB / 'src', LAB / 'dep'
NAMES = {SRC: '本 repo', DEP: '範本'}
ANSWERS = {'PROJECT_NAME': '沙箱', 'ONELINER': 'x', 'GH_OWNER': 'o', 'GH_REPO': 'r', 'GH_VISIBILITY': 'private',
           'LANG': '繁體中文', 'TZ': 'Asia/Taipei', 'SECRETS': '.env', 'RUNTIME_DIRS': 'data/', 'STACK_DIRS': '',
           'VERIFY_TARGETS': '', 'FORBIDDEN_OPS': ''}
KEY = 'AKIA' + 'ABCDEFGHIJKLMNOP'
SKILL = '.claude/skills/handoff'
AUTHORITY = '.bootstrap/handoff'          # 專案裡的權威版；.claude/skills/handoff 只剩指標（Q117）


class Invalid(Exception):
    """起點、還原或對照不合：比較結果不算數。"""


def sh(*args, cwd=None, **env):
    return subprocess.run([str(a) for a in args], cwd=cwd, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', stdin=subprocess.DEVNULL, env=dict(os.environ, **env))


def git(repo, *args):
    done = sh('git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *args, cwd=repo)
    if done.returncode:
        raise Invalid('git %s 失敗：%s' % (' '.join(args), done.stderr.strip()))
    return done.stdout


def write(repo, rel, text):
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).write_text(text, encoding='utf-8', newline='\n')


def edit(rel, change):
    def apply(repo):
        before = (repo / rel).read_text(encoding='utf-8')
        after = change(before)
        if after == before:
            raise Invalid('反例沒改到 %s 的 %s' % (NAMES[repo], rel))
        write(repo, rel, after)
    return apply


def add_rule(link):
    def change(text):
        section = re.search(r'(?ms)^### 專用規則\n.*?(?=^### )', text)
        last = max(int(n) for n in re.findall(r'(?m)^(\d+)\. ', section.group()))
        return (text[:section.end()].rstrip('\n') + '\n%d. 測試規則。%s\n\n' % (last + 1, link) + text[section.end():])
    return edit('AGENTS.md', change)


def bad_recipe(repo):
    """只缺段落：其他都合格，理由連結也給，失敗原因才會是段落。"""
    write(repo, '.claude/skills/demo/SKILL.md', '---\nname: demo\ndescription: x\n---\n\n# 示範\n\n## 步驟\n\n'
          '1. 做。[為什麼](../../../docs/rationale.md#rule-1)\n')
    edit('ARCHITECTURE.md', lambda t: t.rstrip('\n') + '\n\n[示範](.claude/skills/demo/SKILL.md)\n')(repo)


# (名稱, 怎麼改, 失敗訊息該有的字, 本 repo 要不要跑完整驗證)
CASES = (
    ('死連結', edit('README.md', lambda t: t + '\n[x](docs/none.md)\n'), 'docs/none.md', False),
    ('缺日期標頭', edit('docs/glossary.md', lambda t: t.replace('最後更新', '更新', 1)), 'docs/glossary.md', False),
    ('HANDOFF 超過 80 行', edit('HANDOFF.md', lambda t: t + '- x\n' * 80), '超過 80 行', False),
    ('HANDOFF 缺工作中欄', edit('HANDOFF.md', lambda t: re.sub(r'(?m)^- \*\*工作中\*\*.*\n', '', t)), '工作中', False),
    ('AGENTS 超過預算', edit('AGENTS.md', lambda t: t + '字' * 5000 + '\n'), '位元組，超過', False),
    ('AGENTS 有金鑰樣式', edit('AGENTS.md', lambda t: t + KEY + '\n'), '金鑰樣式', False),
    ('CLAUDE.md 多一行', edit('CLAUDE.md', lambda t: t + '多一條規則。\n'), '恰好是 `@AGENTS.md` 一行', False),
    ('專用規則沒理由連結', add_rule(''), '測試規則', False),
    ('改專用規則沒記歷史', add_rule('[為什麼](docs/rationale.md#rule-1)'), '卻沒改 docs/history.md', False),
    ('必備文件不見', lambda repo: (repo / 'docs/glossary.md').unlink(), '缺必備的 docs/glossary.md', False),
    ('孤兒文件', lambda repo: write(repo, 'docs/stray.md', '# 孤兒\n\n> 最後更新：2026-12-13\n'), 'docs/stray.md', False),
    ('HANDOFF 提到不存在的項目',
     edit('HANDOFF.md', lambda t: t.replace('## 未完成／下一步', '## 未完成／下一步\n\n1. 做 R99、I99。', 1)), '99', False),
    ('食譜缺段落', bad_recipe, '缺段落「## 坑」', True),
)


def check(repo, full=False):
    """→ (結束碼, 失敗的訊息)。範本的細項印在 🔴 那一行底下，所以整份輸出都留。"""
    if repo == DEP:
        done = sh(sys.executable, '-X', 'utf8', 'tools/check_system.py', cwd=repo)
        return done.returncode, done.stdout
    done = sh(sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--full' if full else '--quick', cwd=repo)
    return done.returncode, '\n'.join(line for line in done.stdout.splitlines() if line.startswith('[ FAIL ]'))


def blocked(result, want):
    return result[0] == 2 and want in result[1]


def baseline(when):
    for repo, full in ((SRC, False), (SRC, True), (DEP, False)):
        code, text = check(repo, full)
        ok = code == 0 or (repo == SRC and not full and code == 1 and not text)
        print('%s　%s%s：結束碼 %d' % (when, NAMES[repo], '（完整驗證）' if full else '', code))
        if not ok:
            raise Invalid('%s不乾淨：%s\n%s' % (when, NAMES[repo], text[-2000:]))


def with_case(repo, change, look):
    """在 repo 放進反例、提交、看結果，再還原並核對回到起點。"""
    base = git(repo, 'rev-parse', 'HEAD')
    change(repo)
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', 'case')
    result = look(repo)
    git(repo, 'reset', '-q', '--hard', base.strip())   # 只動暫存資料夾裡的複本
    if git(repo, 'rev-parse', 'HEAD') != base or git(repo, 'status', '--porcelain', '--untracked-files=all'):
        raise Invalid('%s 的複本沒有還原' % NAMES[repo])
    return result


def reminders(home):
    """兩邊在這個家目錄下提到全域 handoff skill 的那一行；沒提到是空字串。"""
    env = {'HOME': str(home), 'USERPROFILE': str(home), 'BOOTSTRAP_VERSION_CHECK': 'off'}
    bash = verify_bootstrap.find_bash()
    if not bash:
        raise Invalid('找不到 bash，跑不了範本的開場 hook')
    hook = sh(bash, '.bootstrap/hooks/git-freshness.sh', cwd=DEP, **env).stdout
    if '[facts]' not in hook:
        raise Invalid('範本的開場 hook 沒有印 [facts]：' + hook)
    ours = sh(sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--quick', '--quiet', cwd=SRC, **env).stdout
    return {DEP: next((x for x in hook.splitlines() if '家目錄 ~/.claude/skills/handoff/' in x), ''),
            SRC: next((x for x in ours.splitlines() if x.startswith('[ 提醒 ] 全域 handoff skill')), '')}


def stale_global_skill():
    """→ 沒有提醒的那幾邊。先確認內容相同時兩邊都不提醒。"""
    home = LAB / 'home'
    shutil.copytree(DEP / AUTHORITY, home / SKILL)
    if any(reminders(home).values()):
        raise Invalid('全域副本跟範本相同時也提醒：%s' % reminders(home))
    with open(home / SKILL / 'env.md', 'a', encoding='utf-8', newline='') as fh:
        fh.write('\n舊內容\n')
    shown = reminders(home)
    print('## 全域 handoff skill 過期（兩邊都只提醒）')
    for repo, line in shown.items():
        print('   %s　%s　%s' % (NAMES[repo], '提醒' if 'env.md' in line else '沒提醒', line[:150]))
    return [('全域 handoff skill 過期', NAMES[repo]) for repo, line in shown.items() if 'env.md' not in line]


def main():
    git(LAB, 'clone', '-q', '--no-hardlinks', str(ROOT), str(SRC))
    (LAB / 'a.json').write_text(json.dumps(ANSWERS), encoding='utf-8')
    DEP.mkdir()
    done = sh(sys.executable, '-X', 'utf8', ROOT / 'bootstrap.py', '--target', DEP, '--answers', LAB / 'a.json',
              '--non-interactive')
    if done.returncode:
        raise Invalid('裝不了部署專案：' + done.stdout)
    git(DEP, 'add', '-A')
    git(DEP, 'commit', '-qm', 'init')
    git(LAB, 'init', '-q', '--bare', 'dep.git')        # 開場 hook 要有 origin 才往下查
    git(DEP, 'remote', 'add', 'origin', str(LAB / 'dep.git'))
    git(DEP, 'push', '-q', '-u', 'origin', 'HEAD')
    baseline('起點')

    for repo in (SRC, DEP):
        harmless = with_case(repo, edit('README.md', lambda t: t + '\n對照用的一句話。\n'), check)
        dead = with_case(repo, CASES[0][1], check)
        if harmless[0] == 2 or blocked(dead, CASES[-1][2]) or not blocked(dead, CASES[0][2]):
            raise Invalid('%s 的對照不合：無害改動被擋，或別的失敗被算成擋下' % NAMES[repo])

    missed = []
    for name, change, want, full in CASES:
        print('## %s（失敗訊息要有「%s」）' % (name, want))
        for repo in (SRC, DEP):
            result = with_case(repo, change, lambda r: check(r, full and r == SRC))
            ok = blocked(result, want)
            why = next((x.strip() for x in result[1].splitlines() if want in x), result[1].strip()[-300:])
            print('   %s　%s　結束碼 %d　%s' % (NAMES[repo], '擋下' if ok else '沒擋下', result[0], why[:150]))
            if not ok:
                missed.append((name, NAMES[repo]))
    missed += stale_global_skill()
    baseline('跑完後的起點')
    print('沒擋下或沒提醒：', missed or '無')
    return 1 if missed else 0


if __name__ == '__main__':
    try:
        code = main()
    except Invalid as error:
        print('🔴 結果不算數：%s' % error)
        code = 2
    finally:
        shutil.rmtree(LAB, ignore_errors=True)
    sys.exit(code)
