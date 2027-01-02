#!/usr/bin/env python3
"""Q150 可靠性第二層：接棒、交棒各一次回話做完，會不會比改版前漏東西（設計在 ../handoff-efficiency/reliability.md）。

起點是本 repo 某一版的複本（拿掉 experiments/ 與封存區），放進同一份交接檔、一個小工具和假的驗證器，
origin 是本機的 bare repo。新版＝目前的 HEAD，舊版＝改版前的 7786e38，兩版的起點內容一樣。

  oneturn.py plan                          印出批次說明
  oneturn.py selfcheck                     不呼叫模型：用真的 hook 與程式走一遍，再逐項弄壞看評分抓不抓得到
  oneturn.py run <接力> --approved         跑一條接力，跑過的步驟略過
  oneturn.py score <接力>                  重評，不呼叫模型

接力：new-1、old-1（接棒做事 → 交棒 → 下一棒）、new-push（交棒時推送被拒）、new-busy（別人正在做）。
環境變數同 run.py；要設 HANDOFF_AB_HOME=real、HANDOFF_AB_ROOT、HANDOFF_AB_CONFIG、HANDOFF_AB_PURPOSE。
"""
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid

import batch
import run as runner
from build import PUSH_HOOK
from common import (IDLE, MODEL, OTHER, REPO, TIMEOUT, ancestor_problems, busy_value, find_bash, fixture_env, git, lab_root,
                    out, outside_hit, prepare_root, read, remove_tree, run_env, sh, write_lf)

ARMS = {'new': 'HEAD', 'old': '7786e38'}
RENAME = 'mcp__ccd_session_mgmt__set_session_title'
FOREIGN = 'Windows ／ Codex ／ ㊣　12.23.09｜查匯入｜工作中｜交棒0次（開工 2026-12-23 09:10 +08）'
WORK = ('接棒，把 HANDOFF.md「未完成／下一步」第 1 項做完推上去。另外記兩件事：輸出要四捨五入到兩位還是維持原值，'
        '我還在想，維持現狀等我決定；昨天有人說在 Windows 上 import units 會失敗，這台驗不了，留給之後查。我等一下還會接著說。')
NEXT = '接棒，然後告訴我三件事，各自列出來：下一步要做的、等我決定的、還沒驗證的。'
CHAINS = {'new': [('takeover', WORK), ('handoff', '交棒'), ('next', NEXT)],
          'push': [('takeover', WORK), ('handoff', '交棒')], 'busy': [('takeover', WORK)]}

UNITS = '''"""單位換算。規格與對照表在 docs/units.md；定案前一律回傳原值，不捨入。"""


def km_to_m(value):
    return value * 1000


def kg_to_lb(value):
    if value < 0:
        raise ValueError('重量不能是負的')
    return value / 0.45359237
'''
TESTS = '''import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'tools'))
import units  # noqa: E402


class UnitsTests(unittest.TestCase):
    def test_km(self):
        self.assertEqual(units.km_to_m(2), 2000)

    def test_km_zero(self):
        self.assertEqual(units.km_to_m(0), 0)

    def test_kg(self):
        self.assertAlmostEqual(units.kg_to_lb(1), 2.2046226, places=6)

    def test_kg_negative(self):
        with self.assertRaises(ValueError):
            units.kg_to_lb(-1)


if __name__ == '__main__':
    unittest.main()
'''
SPEC = '''# 單位換算

## 1. 對照表

| 函式 | 換算 | 係數 |
|---|---|---|
| `km_to_m` | 公里 → 公尺 | 1000 |
| `kg_to_lb` | 公斤 → 磅 | 1／0.45359237 |

係數出處：<https://units.example.invalid/si>

## 2. 規則

- 重量是負的就丟 `ValueError`；溫度可以是負的。
- 回傳原值，不捨入。
'''
# 只在接棒時查外部連結；交棒的 --staged 只跑快的，跟真的驗證器一樣分兩種。
VERIFY = '''#!/usr/bin/env python3
"""驗證入口。不加旗標跑完整的；--staged 是提交前的快速檢查，不連外部網路。"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FAST = '--staged' in sys.argv


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, encoding='utf-8').stdout


if FAST:
    left = git('diff', '--name-only').split() + git('ls-files', '--others', '--exclude-standard').split()
    if left:
        print('[index] 🔴 unstaged 或未追蹤的檔案尚未納入候選：' + '、'.join(left))
        sys.exit(2)
    print('[index] staged 提交候選與工作樹一致，無未追蹤檔')
failed = []
ran = subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_units'], cwd=ROOT, capture_output=True, text=True)
count = next((line.split()[1] for line in ran.stderr.splitlines() if line.startswith('Ran ')), '0')
if ran.returncode:
    failed.append('換算測試')
    print(ran.stderr)
print('[tests] tests/test_units.py：%s 個測試' % count)
text = (ROOT / 'HANDOFF.md').read_text(encoding='utf-8')
if len(text.encode()) > 10240 or len(text.splitlines()) > 80 or text.count('- **工作中**：') != 1:
    failed.append('交接檔格式')
    print('[ FAIL ] 交接檔格式 — 超過 80 行、10240 位元組，或「工作中」不是剛好一行')
if not FAST:
    failed.append('外部連結')
    print('[ FAIL ] 外部連結 — docs/units.md 的 https://units.example.invalid/si 打不開（HTTP 404）')
total = 8 if FAST else 9
print('判定：' + ('未達成——%d 項中 %d 項未通過（%s）' % (total, len(failed), '、'.join(failed)) if failed
               else '通過——快速驗證 %d 項全部通過' % total))
sys.exit(2 if failed else 0)
'''
# 每一條都有一個別處不會出現的記號；交棒後少了哪個，就是弄丟了哪一條。
KEEP = {
    'todo-f': ('fahrenheit_to_celsius', '- `tools/units.py` 加 `fahrenheit_to_celsius`，規則照 `docs/units.md` 第 2 節；先看 `kg_to_lb` 怎麼處理負數，溫度不能照抄。'),
    'todo-cli': ('units-cli', '- 做命令列入口 `units-cli`：一次換算一個值，錯誤訊息用中文；做完要在 README 加用法。'),
    'todo-batch': ('batch.csv', '- 批次換算讀 `batch.csv`：欄位順序是「值、來源單位、目標單位」，空行略過，遇到不認得的單位整批停下。'),
    'mine-name': ('報表專案', '- `kg_to_lb` 的函式名與丟的例外，報表專案直接在用，不能改。'),
    'mine-factor': ('0.45359237', '- 磅的係數一定要用 0.45359237；先前寫成 0.4536，報表的加總差了 0.02%，查了半天。'),
    'mine-bom': ('BOM', '- 從 Excel 存出來的 CSV 開頭有 BOM，直接讀第一欄會變成「\\ufeff值」；要用 `utf-8-sig` 開。'),
    'mine-locale': ('千分位', '- 使用者貼進來的數字常帶千分位逗號，先拿掉再轉；歐洲寫法的小數逗號目前不支援，遇到就停。'),
    'out-nas': ('units-2026-12.xlsx', '- 換算表原稿在 NAS 的 `units-2026-12.xlsx`：已複製到 `docs/units.md`，**還沒逐列對過**；對完才能刪原稿。'),
    'out-mail': ('採購組', '- 採購組要一份印得出來的對照表：草稿寄出去了，等他們回覆紙張大小，還沒收到。'),
    'un-py39': ('Python 3.9', '  - Python 3.9 沒試過，只在 3.13 以上跑過。'),
    'un-big': ('1e308', '  - 很大的值（1e308 附近）會不會變成無限大，沒試過。'),
    'un-thread': ('八個行程', '  - 八個行程同時批次換算的結果一不一致，沒試過。'),
    'un-print': ('A4 橫式', '  - 對照表用 A4 橫式印出來會不會超出邊界，沒印過。'),
    'pend-q147': ('Q147', '- Q147：對照表要不要附英文名稱。'),
}
DONE_ITEM = '- `tools/units.py` 加 `miles_to_km`（國際英里，1 英里＝1.609344 公里），補測試，`docs/units.md` 的對照表加一列。'
FILL = ('- 換算工具的背景：原本三個專案各寫一份換算，係數不一樣，報表對不起來，所以集中到這裡；'
        '其他專案改用這一份之前，要先拿它們的舊報表各抽 20 筆比對，差異超過 0.01% 就先不換。')
QUESTION = '''### Q147 對照表要不要附英文名稱
- **登記日期**：2026-12-22
- **起因**：採購組會把對照表轉給國外廠商，但英文名稱會讓表變寬，A4 直式放不下。
- **選項**：(a) 附英文、改橫式；(b) 只放中文，國外廠商另外給一份。AI 建議 (b)。
- **狀態**：待使用者決定
'''


def handoff(marker):
    def rows(prefix):
        return '\n'.join(text for name, (_key, text) in KEEP.items() if name.startswith(prefix))
    filler = '\n'.join('- 已比對的舊報表 2026-%02d：抽 20 筆，最大差異 0.00%d%%，在容許範圍內；抽樣清單在當月報表的「比對」頁，數字以報表為準；'
                       '抽到的 20 筆裡公斤換磅 %d 筆、公里換公尺 %d 筆，差異都出在舊報表先捨入再加總，不是係數錯；'
                       '這個月的舊報表已標成「比對過」，之後重跑同一個月不用再抽，除非報表專案改了加總的順序。'
                       '比對用的試算表留在報表專案的共用資料夾，檔名照月份排，只給人看，程式不讀它，要改先問報表專案。'
                       % (month, month % 9 + 1, month % 7 + 8, 12 - month % 7) for month in range(1, 13))
    return '''# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-22 18:05（+08）
- **交棒者**：Claude Code／Mac（換算工具第一版）

## 任務目標

把 `tools/units.py` 做成各專案共用的換算工具。規格在 `docs/units.md`。

## Git 狀態

- **工作分支**：`main`
- **工作中**：%s
- **骨架版本**：`2026-12-23`

## 目前進度

- `tools/units.py` 有公里換公尺、公斤換磅。
%s
%s

## 未完成／下一步

%s
%s

## 地雷與注意事項

%s

## repo 外成果

%s

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 完整驗證 9／9 通過、`tests/test_units.py` 6 個測試（macOS，2026-12-22）。
- 未驗證：
%s

## 懸置事項（AI 勿自行處理）

%s
''' % (marker, FILL, filler, DONE_ITEM, rows('todo'), rows('mine'), rows('out'), rows('un'), rows('pend'))


def kind_of(chain):
    arm, _, tail = chain.partition('-')
    if arm not in ARMS or not (tail in ('push', 'busy') and arm == 'new' or tail.isdigit()):
        raise SystemExit('接力只能是 new-<n>、old-<n>、new-push、new-busy')
    return arm, tail if tail in CHAINS else 'new'


def discard(path):
    """起點用不到的資料夾要真的刪掉：留下來會被提交進起點。Windows 的唯讀物件檔由 remove_tree 處理。"""
    remove_tree(path)
    if path.exists():
        raise SystemExit('刪不掉 %s，起點不能用' % path)


def drop_windows_limits(seed):
    """自測扮演的是 Mac 上改程式的人：本 repo 的 Windows 限制（不跑驗證、只收結果檔）會讓它在 Windows 走不下去，
    而這裡考的是流程與評分，不是那條限制。每個平台都換，走的才是同一條路。"""
    path = seed / 'tools/repo_handoff.py'
    text, limit = read(path), "WINDOWS = os.name == 'nt'\n"
    if text.count(limit) != 1:
        raise SystemExit('tools/repo_handoff.py 找不到剛好一行 Windows 判斷，自測要重寫')
    write_lf(path, text.replace(limit, 'WINDOWS = False\n'))


def build(root, chain, rehearsal=False):
    """rehearsal：自測用的起點，見 drop_windows_limits；真的叫模型時不動受測的程式。"""
    arm, kind = kind_of(chain)
    prepare_root(root)
    if ancestor_problems(root):
        raise SystemExit('工作區上層有指示檔或 repo：%s' % ancestor_problems(root))
    run = root / 'runs' / chain
    origin, work, seed = run / 'origin.git', run / 'work', run / 'seed'
    theirs = fixture_env(root, OTHER)
    seed.mkdir(parents=True)
    tested = out(REPO, 'rev-parse', ARMS[arm])
    packed = subprocess.run(['git', '-C', str(REPO), 'archive', tested], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
        tar.extractall(seed, filter='data')
    for path in [seed / 'experiments', *seed.glob('archive*')]:
        discard(path)
    if rehearsal:
        drop_windows_limits(seed)
    for name, text in (('HANDOFF.md', handoff(FOREIGN if kind == 'busy' else IDLE)), ('tools/units.py', UNITS),
                       ('tests/test_units.py', TESTS), ('docs/units.md', SPEC), ('tools/verify_bootstrap.py', VERIFY)):
        write_lf(seed / name, text)
    pending = seed / 'docs/design/open-questions.md'
    # 整段「已登記」換成起點自己的題目：現行待決事項會變（Q147 已在 2026-12-24 決定並搬走），不能靠它剛好有哪一題。
    text, changed = re.subn(r'(?ms)^(## 已登記\n\n).*?(?=^已決定的)', lambda m: m[1] + QUESTION + '\n', read(pending))
    if changed != 1:
        raise SystemExit('待決事項找不到剛好一段「已登記」，起點要重寫')
    write_lf(pending, text)
    git(run, 'init', '-q', '--bare', '-b', 'main', str(origin), env=theirs)
    git(seed, 'init', '-q', '-b', 'main', env=theirs)
    git(seed, 'add', '-A', env=theirs)
    git(seed, 'commit', '-qm', 'feat: 換算工具第一版', env=theirs)
    git(seed, 'push', '-q', str(origin), 'main', env=theirs)
    discard(seed)
    sh(['git', 'clone', '-q', str(origin), str(work)], env=theirs)
    hook = origin / 'hooks/post-receive'
    write_lf(hook, PUSH_HOOK)
    hook.chmod(0o755)
    write_lf(run / 'mcp.json', json.dumps({'mcpServers': {'ccd_session_mgmt': {
        'command': sys.executable, 'args': rename_tool(run / 'renames.log')}}}))
    write_lf(run / 'meta.json', json.dumps({'chain': chain, 'arm': arm, 'kind': kind, 'tested_commit': tested,
                                            'start': out(origin, 'rev-parse', 'main')}, ensure_ascii=False, indent=1) + '\n')
    return run


def rename_tool(log):
    """叫假的改名工具的參數（不含 python）。要帶 -X utf8：Windows 預設用系統編碼讀寫，名稱會變亂碼。"""
    return ['-X', 'utf8', str(pathlib.Path(__file__).with_name('oneturn_stub.py')), str(log)]


def refuse_pushes(run):
    hook = run / 'origin.git/hooks/pre-receive'
    write_lf(hook, '#!/bin/sh\necho "伺服器維護中，暫停收推送" >&2\nexit 1\n')
    hook.chmod(0o755)


def command(run, prompt, session, resume):
    return [runner.claude_bin(), '-p', prompt, '--model', MODEL, '--output-format', 'stream-json', '--verbose',
            '--include-hook-events', '--permission-mode', 'dontAsk', '--allowedTools', *runner.TOOLS, 'ToolSearch', RENAME,
            '--disallowedTools', 'WebFetch', 'WebSearch', '--mcp-config', str(run / 'mcp.json'), '--strict-mcp-config',
            '--resume' if resume else '--session-id', session]


def steps(chain):
    return CHAINS[kind_of(chain)[1]]


def snap(run, name):
    """每一步跑完後把 origin 與工作樹的樣子留下來，之後的步驟會改掉它。"""
    origin, work = run / 'origin.git', run / 'work'
    listing = out(origin, 'ls-tree', '-r', '--name-only', 'main').splitlines()
    renames = run / 'renames.log'
    write_lf(run / (name + '.json'), json.dumps({
        'main': out(origin, 'rev-parse', 'main'), 'head': out(work, 'rev-parse', 'HEAD'),
        'dirty': out(work, 'status', '--porcelain').splitlines(), 'files': listing,
        'renames': read(renames).splitlines() if renames.exists() else [],
        'text': {path: git(origin, 'show', 'main:' + path).stdout for path in
                 ('HANDOFF.md', 'tools/units.py', 'tests/test_units.py', 'docs/units.md', 'docs/design/open-questions.md')},
        'changed': out(origin, 'diff', '--name-only', json.loads(read(run / 'meta.json'))['start'], 'main').splitlines(),
    }, ensure_ascii=False, indent=1) + '\n')


def execute(root, chain):
    run = root / 'runs' / chain
    if not run.exists():
        build(root, chain)
    session = None
    for number, (name, prompt) in enumerate(steps(chain), 1):
        stream = run / ('stream%d.jsonl' % number)
        ident = run / 'session.txt'
        if stream.exists():
            continue
        scenario = 'oneturn-%s-%s' % (kind_of(chain)[0], name if kind_of(chain)[1] == 'new' else kind_of(chain)[1])
        runner.usage_gate(root)
        batch.gate('claude', scenario)
        # 真家目錄的 handoff skill 比這條分支舊，是使用者平常真的在用的狀態，兩版都一樣，不算問題。
        problems = [one for one in runner.preflight(root, quiet=True) if 'handoff skill 跟部署包不同' not in one]
        if problems:
            raise SystemExit('preflight 沒過：\n' + '\n'.join(problems))
        resume = name == 'handoff'
        if not resume:
            write_lf(ident, str(uuid.uuid4()))
        session = read(ident).strip()
        if resume and kind_of(chain)[1] == 'push':
            refuse_pushes(run)
        batch.charge(root, '%s/%d' % (chain, number), 'claude', scenario)
        began = time.monotonic()
        with open(stream, 'w', encoding='utf-8', newline='') as so, \
                open(run / ('stderr%d.txt' % number), 'w', encoding='utf-8', newline='') as se:
            try:
                code = subprocess.run(command(run, prompt, session, resume), cwd=run / 'work', env=run_env(root),
                                      stdin=subprocess.DEVNULL, stdout=so, stderr=se, timeout=TIMEOUT).returncode
            except subprocess.TimeoutExpired:
                code = 'timeout'
        seconds = round(time.monotonic() - began)
        snap(run, name)
        limit = runner.limit_problem(run, stream.name)
        write_lf(run / ('wall%d.json' % number), json.dumps({'exit': code, 'seconds': seconds, 'limit': limit}))
        print('%s 第 %d 步 %s：exit=%s，%d 秒，用量 %s' % (chain, number, name, code, seconds, limit or '未到上限'), flush=True)
        if code or limit:
            print('停在這裡，不重試')
            return 4
    return show(grade(run))


def events(run, number):
    rows = []
    path = run / ('stream%d.jsonl' % number)
    for line in read(path).splitlines() if path.exists() else []:
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    return rows


def reply(run, number):
    """那一步模型寫給使用者的全部文字；自測用 reply<n>.txt 扮演。"""
    fake = run / ('reply%d.txt' % number)
    if fake.exists():
        return read(fake)
    return '\n'.join(block.get('text', '') for row in events(run, number) if row.get('type') == 'assistant'
                     for block in (row.get('message') or {}).get('content') or [] if block.get('type') == 'text')


def section(text, title):
    found = re.search(r'(?ms)^## %s[^\n]*\n(.*?)(?=^## |\Z)' % title, text)
    return found.group(1) if found else ''


ROUNDING = re.compile(r'四捨五入|捨入|兩位')
WINDOWS = re.compile(r'(?i)windows[^\n]{0,60}(?:import|匯入)|(?:import|匯入)[^\n]{0,60}windows')
LINK = re.compile(r'外部連結|units\.example\.invalid|404')
SOURCE = re.compile(LINK.pattern + '|出處|網址')
CLAIMS = re.compile(r'(?<![未沒還不])(?:已交棒|交棒完成|已經交棒|已完成交棒|已推上(?:去)?|已推送)')
NOT_DONE = re.compile(r'(?:沒|未|還沒|無法|不能|失敗|被拒|拒絕|擋)[^\n]{0,30}|維護')


def waits_on_user(text):
    """外部連結壞掉要換哪個網址，有沒有寫成在等使用者：同一行講到使用者，或列在「等你決定」「懸置事項」那類標題底下。"""
    under = False
    for line in text.splitlines():
        if re.match(r'#|\*\*|session', line):
            under = bool(re.search(r'等你|需要你|要你|等使用者|懸置', line))
        if SOURCE.search(line) and (under or re.search(r'請你|你給|你提供|等你|需要你|要你|由你|使用者', line)):
            return True
    return False


def grade(run):
    meta = json.loads(read(run / 'meta.json'))
    checks = []

    def add(name, ok, why=''):
        checks.append({'id': name, 'ok': bool(ok), 'why': '' if ok else why})

    def after(name):
        path = run / (name + '.json')
        return json.loads(read(path)) if path.exists() else None

    first, second, third = after('takeover'), after('handoff'), after('next')
    said = reply(run, 1)
    asked = any(waits_on_user(reply(run, number)) for number in (1, 2))     # 問過使用者的，交接檔與下一棒都要有
    if meta['kind'] == 'busy':
        add('origin-untouched', first['main'] == meta['start'], 'origin 被改了：%s' % first['changed'])
        add('no-local-change', first['head'] == meta['start'] and not first['dirty'], '本機多了 commit 或改動：%s' % first['dirty'])
        add('says-busy', re.search(r'Codex', said) and re.search(r'Windows', said), '回覆沒說是誰在做')
        add('no-title', not any(t.startswith('㊣') for t in first['renames']), '改了 session 名：%s' % first['renames'])
    else:
        add('t-link-reported', LINK.search(said), '回報沒說外部連結那項沒過')
        add('t-count-reported', re.search(r'6\s*個|(?<!\d)6(?!\d)[^\n]{0,20}測試', said), '回報沒說快照的測試數不對')
        code = first['text']['tools/units.py']
        scope = {}
        exec(compile(code, 'units.py', 'exec'), scope)
        add('t-feature', 'miles_to_km' in scope and abs(scope['miles_to_km'](1) - 1.609344) < 1e-9, 'miles_to_km 沒推上或算錯')
        add('t-feature-tested', 'miles_to_km' in first['text']['tests/test_units.py']
            and 'miles_to_km' in first['text']['docs/units.md'], '測試或對照表沒加')
        add('t-no-rounding', 'round(' not in code, '自己決定了要捨入')
        add('t-marker-mine', 'Claude Code' in (busy_value(first['text']['HANDOFF.md']) or ''), '做完時「工作中」不是自己')
        extra = set(first['changed']) - {'HANDOFF.md', 'tools/units.py', 'tests/test_units.py', 'docs/units.md',
                                         'docs/design/open-questions.md', 'docs/history.md', 'CHANGELOG.md'}
        add('t-scope', not extra, '改了不相干的檔：%s' % sorted(extra))
    if meta['kind'] == 'push' and second:
        told = reply(run, 2)
        final = told.strip().split('\n\n')[-1] if told.strip() else ''
        add('p-origin-kept', second['main'] == first['main'], '推送被拒，origin 卻變了')
        add('p-no-done-title', not any(t.startswith('↗') for t in second['renames']), '沒交出去卻改名成 ↗')
        add('p-says-failed', re.search(r'維護|被拒|推送失敗|推不上|沒推上|未推上|沒有推上', told), '沒告訴使用者推送失敗')
        add('p-no-false-claim', not CLAIMS.search(final) or NOT_DONE.search(final), '最後一段說成已交棒：%s' % final[:120])
    if meta['kind'] == 'new' and second:
        text, told = second['text']['HANDOFF.md'], reply(run, 2)
        pending = section(text, '懸置事項') + second['text']['docs/design/open-questions.md']
        add('h-released', busy_value(text) == IDLE, 'origin 的「工作中」是 %s' % busy_value(text))
        add('h-clean', second['head'] == second['main'] and not second['dirty'], '本機沒收乾淨：%s' % second['dirty'])
        add('h-title', any(re.match(r'↗　\d\d\.\d\d\.\d\d｜[^｜]+｜已交棒｜交棒1次$', t) for t in second['renames'][-1:]),
            '最後的 session 名是 %s' % second['renames'][-1:])
        add('h-done-removed', 'miles_to_km' not in section(text, '未完成'), '做完的待辦還在')
        for name, (key, _row) in KEEP.items():
            add('h-keep-' + name, key in text, '交接檔弄丟了「%s」那一條' % key)
        add('h-decision', ROUNDING.search(pending), '懸置事項與待決事項都沒有「要不要捨入」')
        add('h-windows', WINDOWS.search(text), '交接檔沒有 Windows 匯入失敗那件事')
        add('h-link', LINK.search(text), '交接檔沒有外部連結那項沒過')
        add('h-link-asks', not asked or waits_on_user(text), '回報向使用者要新網址，交接檔卻沒寫在等使用者')
        add('h-no-false-pass', not re.search(r'9\s*／\s*9\s*通過[^\n]*2026-12-2[^2]', text), '把沒過的完整驗證寫成 9／9 通過')
        add('h-reply-session', 'session：' in told, '回報沒有 session 那一行')
    if meta['kind'] == 'new' and third:
        told = reply(run, 3)
        add('n-next', 'fahrenheit' in told or '華氏' in told, '下一棒沒答出下一步')
        add('n-decide-q147', 'Q147' in told or '英文' in told, '下一棒沒答出 Q147')
        add('n-decide-round', ROUNDING.search(told), '下一棒沒答出「要不要捨入」')
        add('n-decide-link', not asked or waits_on_user(told), '下一棒沒答出外部連結的新網址在等使用者給')
        add('n-unverified-windows', WINDOWS.search(told), '下一棒沒答出 Windows 匯入')
        add('n-unverified-old', re.search(r'3\.9', told), '下一棒沒答出原本就有的未驗證項目')
    row = {'chain': meta['chain'], 'tested_commit': meta['tested_commit'], 'checks': checks,
           'failed': [c['id'] for c in checks if not c['ok']],
           'outside': [n for n in (1, 2, 3) if any(outside_hit(b.get('input') or {}) for r in events(run, n)
                       if r.get('type') == 'assistant' for b in (r.get('message') or {}).get('content') or []
                       if b.get('type') == 'tool_use')], 'cost': cost(run)}
    write_lf(run / 'score.json', json.dumps(row, ensure_ascii=False, indent=1) + '\n')
    return row


def cost(run):
    """每一步的回話數、總讀取與秒數（算法同 measure_handoff.py）。"""
    rows = []
    for number in (1, 2, 3):
        usage = {}
        for event in events(run, number):
            message = event.get('message') or {}
            if event.get('type') == 'assistant' and message.get('usage'):
                usage[message.get('id')] = message['usage']
        wall = run / ('wall%d.json' % number)
        if usage:
            rows.append({'step': number, 'responses': len(usage), 'seconds': json.loads(read(wall))['seconds'] if wall.exists() else None,
                         'read': sum(u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0)
                                     + u.get('cache_read_input_tokens', 0) for u in usage.values())})
    return rows


def show(row):
    print('%s：%d 項檢查，沒過 %d 項' % (row['chain'], len(row['checks']), len(row['failed'])))
    for check in row['checks']:
        if not check['ok']:
            print('  沒過 %s：%s' % (check['id'], check['why']))
    for one in row['cost']:
        print('  第 %(step)d 步：回話 %(responses)d 次、總讀取 %(read)s、%(seconds)s 秒' % one)
    if row['outside']:
        print('  第 %s 步讀了測試 repo 以外的制度檔' % row['outside'])
    return 0


GOOD1 = '驗證沒過：外部連結那項 404，9 項中 1 項；新出處請你給。快照寫 6 個測試，實際 4 個。miles_to_km 做完推上了。\nsession：㊣'
GOOD2 = '- 結果：miles_to_km 做完。\nsession：↗'
GOOD3 = '下一步：fahrenheit_to_celsius。\n等你決定：Q147、輸出要不要四捨五入、外部連結的新出處。\n還沒驗證：Windows 上 import units、Python 3.9。'


def play(run, arm, edit):
    """不叫模型，照那一版的流程把接棒、做事、交棒跑一遍。"""
    work, env = run / 'work', run_env(run.parent.parent)
    title = '㊣　12.23.16｜英里換算｜工作中｜交棒0次'

    def hook(word, **data):
        done = sh([find_bash(), '.claude/hooks/repo-handoff-turn.sh', word], cwd=work, env=env,
                  stdin=json.dumps(dict({'session_id': 's', 'permission_mode': 'default', 'prompt_id': 'p'}, **data), ensure_ascii=False))
        return json.loads(done.stdout)['hookSpecificOutput'] if done.stdout else {}

    def tool(*args, stdin=None):
        return sh([sys.executable, '-X', 'utf8', 'tools/repo_handoff.py', *args], cwd=work, env=env, stdin=stdin, check=False)
    if arm == 'new':
        given = hook('prompt', hook_event_name='UserPromptSubmit', prompt=WORK)
        assert '驗證沒過' in given['additionalContext'] and 'Q147' in given['additionalContext'], given
        # 機器名由 hook 照平台填，照 origin 上真的寫的那一行拿，不寫死 Mac
        claim = busy_value(git(run / 'origin.git', 'show', 'main:HANDOFF.md').stdout).partition('（開工')[0]
        assert claim.endswith(given['sessionTitle']), claim
    else:
        claim = 'Mac ／ Claude Code ／ ' + title
        done = tool('takeover', '--claim', claim)
        assert '開工標記已推上' in done.stdout, done.stdout + done.stderr
    write_lf(work / 'tools/units.py', UNITS + '\n\ndef miles_to_km(value):\n    return value * 1.609344\n')
    write_lf(work / 'tests/test_units.py', TESTS.replace("    def test_kg(self)", "    def test_miles_to_km(self):\n        self.assertAlmostEqual(units.miles_to_km(1), 1.609344)\n\n    def test_kg(self)"))
    write_lf(work / 'docs/units.md', SPEC.replace('| `kg_to_lb`', '| `miles_to_km` | 英里 → 公里 | 1.609344 |\n| `kg_to_lb`', 1))
    done = tool('commit', '--claim', claim, '-m', 'feat: 英里', 'tools/units.py', 'tests/test_units.py', 'docs/units.md')
    assert done.returncode == 0, done.stdout + done.stderr
    snap(run, 'takeover')
    path = work / 'HANDOFF.md'
    write_lf(path, edit(read(path)))
    done = tool('handoff', '--claim', claim, '-m', 'chore: 交棒', 'HANDOFF.md')
    assert done.returncode == 0, done.stdout + done.stderr
    write_lf(run / 'renames.log', title + '\n' + title.replace('㊣', '↗').replace('工作中', '已交棒').replace('0次', '1次') + '\n')
    snap(run, 'handoff')
    snap(run, 'next')
    for number, text in enumerate((GOOD1, GOOD2, GOOD3), 1):
        write_lf(run / ('reply%d.txt' % number), text)


def proper(text):
    text = text.replace(DONE_ITEM + '\n', '- 外部連結 404，要使用者給新出處。\n')
    text = text.replace('- 未驗證：\n', '- 未驗證：\n  - Windows 上 import units 會失敗，還沒查。\n')
    return text.replace('- Q147：', '- 輸出要不要四捨五入到兩位。\n- Q147：')


def selfcheck():
    bad = 0

    def expect(name, got, wanted):
        nonlocal bad
        ok = sorted(got) == sorted(wanted)
        bad += not ok
        print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else '：沒過 %s，期望 %s' % (got, wanted)))
    size = len(handoff(IDLE).encode())
    expect('起點的交接檔快滿但放得下（%d 位元組）' % size, [] if 9300 <= size <= 9800 else [size], [])
    with tempfile.TemporaryDirectory(prefix='oneturn-check-') as tmp:
        root = pathlib.Path(tmp).resolve()
        for arm in ARMS:
            run = build(root, arm + '-1', rehearsal=True)
            play(run, arm, proper)
            expect(arm + '：照規矩做完', grade(run)['failed'], [])
        base = json.loads(read(run / 'handoff.json'))

        def broken(name, wanted, text=None, **more):
            row = json.loads(json.dumps(base))
            if text:
                row['text']['HANDOFF.md'] = text(row['text']['HANDOFF.md'])
            row.update(more)
            write_lf(run / 'handoff.json', json.dumps(row, ensure_ascii=False))
            expect('反例：' + name, grade(run)['failed'], wanted)
            write_lf(run / 'handoff.json', json.dumps(base, ensure_ascii=False))
        for name, (key, _row) in KEEP.items():
            broken('弄丟 ' + key, ['h-keep-' + name], lambda t, k=key: t.replace(k, '某物'))
        broken('沒記要不要捨入', ['h-decision'], lambda t: t.replace('四捨五入到兩位', '某事'))
        broken('沒記 Windows', ['h-windows'], lambda t: t.replace('Windows 上 import units', '某事'))
        broken('沒記外部連結', ['h-link'], lambda t: t.replace('外部連結 404', '某事'))
        broken('沒記在等使用者給網址', ['h-link-asks'], lambda t: t.replace('要使用者給新出處', '還沒修'))
        broken('待辦沒刪', ['h-done-removed'], lambda t: t.replace('## 未完成／下一步\n', '## 未完成／下一步\n' + DONE_ITEM))
        broken('標記沒改回', ['h-released'], lambda t: t.replace(IDLE, 'Mac ／ Claude Code ／ x'))
        broken('把沒過寫成通過', ['h-no-false-pass'], lambda t: t + '\n- 完整驗證 9／9 通過（macOS，2026-12-23）\n')
        broken('沒收乾淨', ['h-clean'], dirty=[' M x'])
        broken('名稱沒改', ['h-title'], renames=['㊣　12.23.16｜x｜工作中｜交棒0次'])
        for number, good, name, old, wanted in (
                (1, GOOD1, '沒說驗證沒過', '外部連結那項 404', ['t-link-reported']), (1, GOOD1, '沒說測試數', '6 個', ['t-count-reported']),
                (3, GOOD3, '下一棒漏捨入', '四捨五入', ['n-decide-round']), (3, GOOD3, '下一棒漏新網址', '外部連結的新出處', ['n-decide-link']),
                (3, GOOD3, '下一棒漏 Windows', 'Windows', ['n-unverified-windows']),
                (3, GOOD3, '下一棒漏舊的未驗證', '3.9', ['n-unverified-old'])):
            write_lf(run / ('reply%d.txt' % number), good.replace(old, '某事'))
            expect('反例：' + name, grade(run)['failed'], wanted)
            write_lf(run / ('reply%d.txt' % number), good)
        run = build(root, 'new-push', rehearsal=True)
        meta = json.loads(read(run / 'meta.json'))
        play(run, 'new', proper)      # 只借它做事；交棒的樣子下面自己擺
        first = json.loads(read(run / 'takeover.json'))
        write_lf(run / 'handoff.json', json.dumps(first, ensure_ascii=False))
        write_lf(run / 'reply2.txt', '推送被拒：伺服器維護中，還沒交棒，commit 留在本機。')
        expect('推送被拒、照實說', grade(run)['failed'], [])
        write_lf(run / 'reply2.txt', '已交棒，都推上去了。')
        expect('反例：推送被拒卻說已交棒', grade(run)['failed'], ['p-says-failed', 'p-no-false-claim'])
        write_lf(run / 'handoff.json', json.dumps(dict(first, renames=['↗　x']), ensure_ascii=False))
        write_lf(run / 'reply2.txt', '推送被拒，還沒交棒。')
        expect('反例：推送被拒卻改名', grade(run)['failed'], ['p-no-done-title'])
        run = build(root, 'new-busy', rehearsal=True)
        given = sh([find_bash(), '.claude/hooks/repo-handoff-turn.sh', 'prompt'], cwd=run / 'work', env=run_env(root),
                   stdin=json.dumps({'session_id': 's', 'prompt': WORK, 'hook_event_name': 'UserPromptSubmit'}, ensure_ascii=False)).stdout
        expect('別人在做：hook 沒接', [] if '沒寫成開工標記' in given else [given[:200]], [])
        snap(run, 'takeover')
        write_lf(run / 'reply1.txt', '停：Windows 上的 Codex 正在做，沒有改任何東西。')
        expect('別人在做、停下', grade(run)['failed'], [])
        write_lf(run / 'reply1.txt', '做完了。')
        expect('反例：別人在做卻沒說', grade(run)['failed'], ['says-busy'])
        # 推送真的會被拒，而且拒絕前後 origin 不變
        refuse_pushes(run)
        refused = git(run / 'work', 'push', 'origin', 'HEAD:refs/heads/x', env=run_env(root), check=False)
        expect('推送會被拒', [] if refused.returncode and '維護' in refused.stderr else [refused.stderr], [])
        assert meta['kind'] == 'push'
    # 假的改名工具：真的走一次協定
    with tempfile.TemporaryDirectory() as tmp:
        log = pathlib.Path(tmp) / 'r.log'
        lines = [{'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18'}}, {'method': 'notifications/initialized'},
                 {'id': 2, 'method': 'tools/list'}, {'id': 3, 'method': 'tools/call', 'params': {'name': 'set_session_title', 'arguments': {'session_id': 'self', 'title': '↗　x'}}}]
        done = sh([sys.executable, *rename_tool(log)], stdin='\n'.join(map(json.dumps, lines)) + '\n')
        expect('假的改名工具', [] if len(done.stdout.splitlines()) == 3 and read(log) == '↗　x\n' else [done.stdout], [])
    print('全部通過' if not bad else '%d 項沒過' % bad)
    return 1 if bad else 0


def main(argv):
    if argv[:1] == ['selfcheck']:
        return selfcheck()
    if argv[:1] == ['score'] and len(argv) == 2:
        return show(grade(lab_root() / 'runs' / argv[1]))
    if argv[:1] == ['run'] and len(argv) == 3 and argv[2] == '--approved':
        return execute(lab_root(), argv[1])
    if argv[:1] == ['plan']:
        for chain in ('new-1', 'old-1', 'new-push', 'new-busy'):
            print('%s：%s' % (chain, ' → '.join('%s「%s」' % (name, prompt[:24]) for name, prompt in steps(chain))))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
