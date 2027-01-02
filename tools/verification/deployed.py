"""重生骨架、填佔位符，以及部署後那份 check_system.py、hook 與流程的情境檢查。"""
import http.server
import importlib.machinery
import importlib.util
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import threading
from datetime import date

from verification.common import (
    EXPECTED, find_bash, git, kit_text, product_checker, pushd, read_lf, record, ROOT, RUN, run, skill_text,
    tool_env, write_lf,
)
from verification.documents import REPO_HANDOFF_HEADINGS, repo_handoff_problems

# 模擬部署訪談的答案。值要「像真的」——URL 型佔位符填壞會誤觸 check_system 的死連結檢查。
ANSWERS = {
    'PROJECT_NAME': '驗證用假專案',
    'ONELINER': '這是 verify_bootstrap.py 生成的測試骨架，不是真專案',
    'GH_OWNER': 'example-owner',
    'GH_REPO': 'example-repo',
    'GH_VISIBILITY': 'private',
    'LANG': '繁體中文',
    'TZ': 'Asia/Taipei',
    'TODAY': date.today().isoformat(),
    'SECRETS': '`.env`',
    'RUNTIME_DIRS': '`data/`',
    'STACK_DIRS': '`src/`',
    'VERIFY_TARGETS': '健康檢查 API',
}
# 與 check_system.py 的佔位符檢查同一套語法：雙大括號＋全大寫底線。放寬會誤判 verify_state.py
# 範本裡的 docker `--format '{{ .Names }}'`——那不是待填的洞。
PLACEHOLDER_RE = re.compile(r'\{\{([A-Z][A-Z0-9_]{1,40})\}\}')
HEAD_RE = re.compile(r'^### 3\.\d+ ')
FENCE_RE = re.compile(r'^(`{3,})(\w*)\s*$')


def extract(dest, text=None):
    lines = (kit_text() if text is None else text).split('\n')
    heads = [i for i, ln in enumerate(lines) if HEAD_RE.match(ln)]
    written = set()
    for n, i in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        paths = [p for p in re.findall(r'`([^`]+)`', lines[i]) if '.' in p or '/' in p]
        if not paths:
            continue                       # 例：3.20 是慣例說明，不是檔案
        # 一節裡的圍籬區塊依序對應標題上的檔名；區塊比檔名少就全部沿用第一個
        # （多數節是一個檔、一個區塊）。不要在這支腳本裡合成範本內容：那等於讓範本有第二個家。
        blocks, j = [], i
        while j < end:
            m = FENCE_RE.match(lines[j])
            if not m:
                j += 1
                continue
            fence = m.group(1)
            k, body = j + 1, []
            while k < end and lines[k].rstrip() != fence:
                body.append(lines[k])
                k += 1
            blocks.append('\n'.join(body) + '\n')
            j = k + 1
        if not blocks:
            continue
        for n_p, p in enumerate(paths):
            f = dest / p
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, 'w', encoding='utf-8', newline='') as fh:
                fh.write(blocks[n_p] if n_p < len(blocks) else blocks[0])
            written.add(p)
    return written


def expected_gaps(written, expected=None):
    """重生出來的檔跟 EXPECTED 比：回傳 (缺少的, 多出的)。"""
    expected = EXPECTED if expected is None else expected
    return expected - written, written - expected


def step_regenerate(dest):
    written = extract(dest)
    missing, extra = expected_gaps(written)
    # 反例：少一個檔、多一個檔都要被看出來（F29：骨架完整時這項本來沒有東西可抓）。
    sample = sorted(EXPECTED)[0]
    if expected_gaps(EXPECTED - {sample}) != ({sample}, set()) or \
            expected_gaps(EXPECTED | {'probe-extra.md'}) != (set(), {'probe-extra.md'}):
        record('FAIL', '重生骨架', '反例沒被抓到：少一個檔或多一個檔都該報出來')
        return False
    if missing or extra:
        detail = ''
        if missing:
            detail += f'缺少 {sorted(missing)}'
        if extra:
            detail += f' 多出 {sorted(extra)}（新範本記得加進 EXPECTED）'
        record('FAIL', '重生骨架', detail.strip())
        return False
    record('OK', '重生骨架', f'{len(written)} 檔與 EXPECTED 一致')
    return True


# ── 2. 填佔位符 ────────────────────────────────────────────────
def ignore_rules(answer):
    """訪談的 Markdown 路徑清單 → .gitignore 的每行一個 pattern。"""
    rules = re.findall(r'`([^`]+)`', answer) or answer.splitlines()
    rules = [r.strip() for r in rules]
    if not rules or any(not r.strip() or r.startswith('!') or '\n' in r or '\r' in r for r in rules):
        raise ValueError('ignore 訪談須是非空且不含 ! 的路徑清單')
    return '\n'.join(r.strip() for r in rules)


def fill_tree(dest, answers):
    """把 dest 底下的佔位符換成訪談答案。回傳 (訪談表沒有的名字, 見過的名字, 替換處數, 仍有殘留的檔)。"""
    unknown, seen, filled = set(), set(), 0
    for f in sorted(dest.rglob('*')):
        if not f.is_file():
            continue
        text = f.read_text(encoding='utf-8')
        if '{' not in text:
            continue

        def sub(m):
            key = m.group(1)
            seen.add(key)
            if key not in answers:
                unknown.add(key)
                return f'UNKNOWN_{key}'
            return ignore_rules(answers[key]) if f.name == '.gitignore' and key in ('SECRETS', 'RUNTIME_DIRS') else answers[key]

        new, n = PLACEHOLDER_RE.subn(sub, text)
        if n:
            filled += n
            with open(f, 'w', encoding='utf-8', newline='') as fh:
                fh.write(new)
    left = [
        f.relative_to(dest).as_posix()
        for f in dest.rglob('*')
        if f.is_file() and PLACEHOLDER_RE.search(f.read_text(encoding='utf-8'))
    ]
    return unknown, seen, filled, left


def step_fill(dest, answers=None, report=True):
    answers = ANSWERS if answers is None else answers
    # 反例：訪談表沒有的佔位符要被報出來（F29：範本與訪談表一致時這項本來沒有東西可抓）。
    probe = pathlib.Path(tempfile.mkdtemp(prefix='fill-probe-'))
    try:
        write_lf(probe / 'probe.md', '{{ZZZ_PROBE}}\n')
        caught = fill_tree(probe, answers)[0] == {'ZZZ_PROBE'}
    finally:
        shutil.rmtree(probe, ignore_errors=True)
    if not caught:
        record('FAIL', '填佔位符', '反例沒被抓到：訪談表沒有的 {{ZZZ_PROBE}} 沒被報出來')
        return False
    unknown, seen, filled, left = fill_tree(dest, answers)
    if unknown:
        record('FAIL', '填佔位符', f'第 1 節訪談表沒有這些佔位符：{sorted(unknown)}（新增佔位符要同步 ANSWERS）')
        return False
    if left:
        record('FAIL', '填佔位符', f'仍有殘留：{left}')
        return False
    if report:
        record('OK', '填佔位符', f'替換 {filled} 處、{len(seen)} 種，無殘留')
    return seen


def placeholder_gaps(src, seen):
    """check_system.py 原文裡的 PLACEHOLDER_NAMES 對範本用到的名字：(宣告的, 沒宣告的)；找不到清單回 None。"""
    m = re.search(r'PLACEHOLDER_NAMES\s*=\s*\(([^)]*)\)', src, re.S)
    if not m:
        return None
    declared = set(re.findall(r"'([A-Z0-9_]+)'", m.group(1)))
    return declared, seen - declared


def step_placeholder_list(dest, seen):
    """check_system.py 的 PLACEHOLDER_NAMES 必須蓋住範本裡真正出現的佔位符。

    那份清單是封閉列舉（不是語法比對），漏掉一個名字就是那個洞永遠不會被檢查到，
    而且沒有任何跡象——所以在這裡對一次。
    """
    src = (dest / 'tools' / 'check_system.py').read_text(encoding='utf-8')
    gaps = placeholder_gaps(src, seen)
    if gaps is None:
        record('FAIL', '佔位符清單涵蓋範本', 'check_system.py 裡找不到 PLACEHOLDER_NAMES')
        return False
    declared, missing = gaps
    # 反例：範本多用一個清單沒列的名字，要被報出來（F29：清單完整時這項本來沒有東西可抓）。
    if 'ZZZ_PROBE' not in placeholder_gaps(src, seen | {'ZZZ_PROBE'})[1]:
        record('FAIL', '佔位符清單涵蓋範本', '反例沒被抓到：清單沒列的 ZZZ_PROBE 沒被報出來')
        return False
    if missing:
        record('FAIL', '佔位符清單涵蓋範本',
               f'範本用了但清單沒列：{sorted(missing)}——這些洞不會被檢查到')
        return False
    unused = declared - seen
    detail = f'{len(declared)} 個名字涵蓋範本用到的 {len(seen)} 種'
    if unused:
        detail += f'（{sorted(unused)} 只在訪談表出現，不進範本）'
    record('OK', '佔位符清單涵蓋範本', detail)
    return True


# ── 3./4. check_system ───────────────────────────────────────────
def step_check_system(dest):
    git(['init', '-q', '-b', 'main'], dest)
    git(['add', '-A'], dest)
    r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
    if r.returncode != 0:
        record('FAIL', 'check_system.py', f'exit {r.returncode}\n{r.stdout.strip()}\n{r.stderr.strip()}')
        return False
    # 反例：放一份有死連結的文件，要回 2；拿掉後回到原狀（F29：骨架乾淨時這項本來沒有東西可抓）。
    probe = dest / 'probe-dead-link.md'
    write_lf(probe, '# probe\n\n> 最後更新：2026-01-01\n\n[x](no-such-file.md)\n')
    git(['add', '--', probe.name], dest)
    caught = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest).returncode
    git(['rm', '-q', '-f', '--', probe.name], dest)
    if caught != 2:
        record('FAIL', 'check_system.py', '反例沒被抓到：有死連結的文件卻 exit %d（要 2）' % caught)
        return False
    record('OK', 'check_system.py', 'exit 0；1 個反例（死連結文件 exit 2）')
    return True


def ag_wiring_valid(data):
    def handler(script, timeout=30):
        return {'type': 'command', 'command': 'git -c "alias.ag-hook=!exec /bin/bash" ag-hook .bootstrap/hooks/ag-wrap.sh ' + script, 'timeout': timeout}

    return data == {'project-handoff': {
        'enabled': True,
        'SessionStart': [handler('git-freshness.sh')],
        'PreToolUse': [{'matcher': 'run_command', 'hooks': [handler('pre-push-handoff.sh')]}],
        'PreInvocation': [handler('handoff-turn.sh', 180)],
    }}


def step_ag_wiring(dest):
    title = 'Antigravity 接線'
    try:
        raw = read_lf(dest / '.agents/hooks.json')
        data = json.loads(raw)
        if not ag_wiring_valid(data):
            raise ValueError('事件、路徑、matcher 或啟用狀態不符')
        for old, new in [('run_command', 'write_file'), ('SessionStart', 'Stop'),
                         ('ag-wrap.sh', 'missing.sh'), ('true', 'false'), ('/bin/bash', 'bash'), ('180', '30')]:
            if ag_wiring_valid(json.loads(raw.replace(old, new))):
                raise ValueError('沒擋下反例 ' + old)
        for shim in (dest / '.agents').glob('*.cmd'):
            shim.read_bytes().decode('ascii')
        if not (dest / '.bootstrap/hooks/ag-wrap.sh').is_file():
            raise ValueError('缺轉接程式')
    except (OSError, ValueError) as exc:
        record('FAIL', title, str(exc))
        return False
    record('OK', title, '開場、push 前與接棒接線、6 個反例；產品觸發另驗')
    return True


def step_deploy_shape(dest):
    """專案裡有非 ASCII 檔名時，check_system 要照常回報，不能崩潰。

    2026-08-05 實際部署踩到：`git ls-files` 預設把非 ASCII 檔名輸出成八進位跳脫，
    check_system 直接 traceback。崩潰看起來像環境問題，接手的人會跳過驗證。
    """
    noise = dest / '讀我-先看這個.md'
    arch = dest / 'ARCHITECTURE.md'
    arch_original = read_lf(arch)
    with open(noise, 'w', encoding='utf-8', newline='') as fh:
        fh.write('# 說明\n\n> 最後更新：2026-08-05\n')
    try:
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        if 'Traceback' in r.stderr:
            tail = r.stderr.strip().splitlines()[-1][:120]
            record('FAIL', '真實部署形狀', f'check_system 崩潰而非回報問題：{tail}')
            return False
        if r.returncode != 2 or noise.name + ' 沒出現在' not in r.stdout:
            head = '\n           '.join(r.stdout.strip().splitlines()[:6])
            record('FAIL', '真實部署形狀', f'沒列進索引的非 ASCII 檔名要照原名報成孤兒文件：exit {r.returncode}\n           {head}')
            return False
        write_lf(arch, arch_original + '\n| 先看什麼 | [%s](%s) |\n' % (noise.name, noise.name))
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        if r.returncode != 0:
            head = '\n           '.join(r.stdout.strip().splitlines()[:6])
            record('FAIL', '真實部署形狀', f'exit {r.returncode}\n           {head}')
            return False
        # 2026-12-14：搬走或刪掉、還沒 stage 的檔照開會丟 FileNotFoundError。.md 與受管的非 .md 各一個。
        moved = dest / '讀我-搬走.md'
        os.replace(noise, moved)
        script = dest / 'tools/verify_state.py'
        script_bytes = script.read_bytes()
        script.unlink()
        try:
            r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        finally:
            moved.unlink()
            script.write_bytes(script_bytes)
        if r.returncode != 2 or 'Traceback' in r.stderr or '2 個檔 Git 還在追蹤' not in r.stdout \
                or '\n            %s\n' % noise.name not in r.stdout \
                or '\n            tools/verify_state.py\n' not in r.stdout:
            record('FAIL', '真實部署形狀', '搬走還沒 stage 的檔要列出檔名、不崩潰：exit %d\n           %s'
                   % (r.returncode, (r.stderr or r.stdout).strip()[-300:]))
            return False
        record('OK', '真實部署形狀', '非 ASCII 檔名沒進索引時照原名報成孤兒文件，進了索引 exit 0；'
               '搬走還沒 stage 的檔照檔名報出來，不崩潰')
        return True
    finally:
        noise.unlink(missing_ok=True)
        write_lf(arch, arch_original)
        git(['add', '-A'], dest)


def step_handoff_parity(dest):
    """Run identical synthetic snapshot shapes through source and generated checks."""
    version = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
    control = '\n'.join('- **%s**：%s' % (label, value) for label, value in (
        ('交接時間', '2026-11-08 12:00（+08）'), ('交棒者', 'synthetic'),
        ('工作分支', '無'), ('工作中', '無（已交棒）'), ('驗證指令', '`python3 tools/verify_state.py`'),
        ('骨架版本', '`' + version + '`')))
    control += '\n' + '\n'.join('## ' + h + '\n無。\n' for h in REPO_HANDOFF_HEADINGS)
    occupied = control.replace('- **工作中**：無（已交棒）',
                               '- **工作中**：`fixture` ／ `Codex CLI` ／ '
                               '`㊣　26110815｜測試｜工作中`')
    cases = (
        ('有效快照', control, True),
        ('整份缺失', None, False),
        ('缺占用欄', control.replace('- **工作中**：無（已交棒）\n', ''), False),
        ('重複占用欄', control + '\n- **工作中**：無（已交棒）\n', False),
        ('缺下一步章節', control.replace('## 未完成／下一步\n無。\n', ''), False),
        ('超過 80 行', control + ('\n內容' * 81), False),
        ('有效占用標記', occupied, True),
        ('機器欄空白', occupied.replace('`fixture`', '``'), False),
        ('工具欄空白', occupied.replace('`Codex CLI`', '``'), False),
        ('工具欄缺失', occupied.replace(' ／ `Codex CLI`', ''), False),
        ('舊格式把 session 誤作工具',
         occupied.replace('`Codex CLI` ／ ', ''), False),
        # 主題含「無」不能讓格式驗證被跳過（舊版 `'無' in value` 就放行，F01）。
        ('主題含「無」仍驗格式',
         occupied.replace('`Codex CLI` ／ ', '').replace('測試', '修無效連結'), False),
        ('已交棒前後有空白不誤擋', control.replace('無（已交棒）', '　無（已交棒）　'), True),
    )
    target = dest / 'HANDOFF.md'
    original = target.read_text(encoding='utf-8')
    problems = []
    try:
        for name, body, expected in cases:
            source_ok = not repo_handoff_problems(body, version)
            if body is None:
                target.unlink()
                git(['rm', '-q', '--', 'HANDOFF.md'], dest)
            else:
                write_lf(target, body)
                git(['add', '--', 'HANDOFF.md'], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            product_ok = result.returncode == 0
            if source_ok != expected or product_ok != expected or \
                    result.returncode != (0 if expected else 2):
                problems.append('%s：來源=%s、產物=exit %s（預期 %s）' % (
                    name, source_ok, result.returncode, expected))
    finally:
        write_lf(target, original)
        git(['add', '--', 'HANDOFF.md'], dest)
    record('FAIL' if problems else 'OK', '來源／產物交接快照同組情境（F46 部分）',
           '；'.join(problems) if problems else
           '%d 種同組情境，含缺檔、結構與機器／工具欄正反例；兩端判定一致' % len(cases))


def step_product_documents(dest):
    """部署後 check_system.py 的連結、日期與佔位符情境。

    本 repo 用同一份函式查自己（repo_document_problems），所以這些情境同時守住產物與來源（F46）。
    """
    # 2026-12-08 起制度檢查查結構（第 11 項）：對照組用真的 ARCHITECTURE.md，日期行換成固定值、
    # 尾端加一個情境要改的連結，其他情境才不會因為缺段落標題或孤兒文件而失敗。
    real_arch = (dest / 'ARCHITECTURE.md').read_text(encoding='utf-8')
    control = re.sub(r'(?m)^> 最後更新：.*$', '> 最後更新：2026-11-08', real_arch, count=1) + '\n[x](README.md)\n'
    cases = (
        ('有效連結與日期', control, True),
        ('整份文件缺失', None, False),
        ('死連結', control.replace('README.md', 'missing.md'), False),
        ('缺日期標頭', control.replace('> 最後更新：2026-11-08\n', ''), False),
        ('行內程式碼不算連結', control + '\n`[example](missing.md)`\n', True),
        ('程式碼圍欄不算連結', control + '\n```markdown\n[x](missing.md)\n```\n', True),
        ('圍欄後死連結仍攔截', control + '\n```markdown\n[x](missing.md)\n```\n[x](missing.md)\n', False),
        ('角括號路徑與 title', control.replace('[x](README.md)',
                                          '[x](<README.md> "title")'), True),
        ('角括號路徑與 title 的死連結', control.replace('[x](README.md)',
                                                 '[x](<missing.md> "title")'), False),
        ('片段連結', control.replace('[x](README.md)', '[x](README.md#section)'), True),
        ('百分號編碼的連結', control.replace('[x](README.md)', '[x](link%20fixture%231.txt#a)'), True),
        ('百分號編碼的死連結', control.replace('[x](README.md)', '[x](link%20missing.txt)'), False),
        ('日期標頭超出前八行',
         control.replace('> 最後更新：2026-11-08\n', '\n'.join(['前言'] * 9)
                         + '\n> 最後更新：2026-11-08\n'), False),
    )
    nested_rel = 'docs/roadmap.md'
    nested_control = re.sub(r'(?m)^> 最後更新：.*$', '> 最後更新：2026-11-08',
                            read_lf(dest / nested_rel), count=1) + '\n[x](../README.md)\n'
    nested_cases = (
        ('巢狀文件有效日期與連結', nested_control, True),
        ('巢狀文件缺失', None, False),
        ('巢狀文件缺日期', nested_control.replace('> 最後更新：2026-11-08\n', ''), False),
        ('巢狀文件日期超出前八行',
         nested_control.replace('> 最後更新：2026-11-08\n',
                                '\n'.join(['前言'] * 9) + '\n> 最後更新：2026-11-08\n'), False),
        ('巢狀文件死連結', nested_control.replace('../README.md', 'missing.md'), False),
        ('巢狀文件程式碼圍欄豁免',
         nested_control + '\n~~~markdown\n[x](missing.md)\n~~~\n', True),
        ('巢狀文件圍欄後死連結',
         nested_control + '\n~~~markdown\n[x](missing.md)\n~~~\n[x](missing.md)\n', False),
        ('已知佔位符殘留', nested_control + '\n' + '{{' + 'GH_OWNER' + '}}' + '\n', False),
        ('非部署佔位符保留', nested_control + '\n{{PROJECT_LOCAL_VALUE}}\n', True),
    )
    target = dest / 'ARCHITECTURE.md'
    original = target.read_text(encoding='utf-8')
    nested_target = dest / nested_rel
    nested_original = nested_target.read_text(encoding='utf-8')
    encoded = dest / 'link fixture#1.txt'
    problems = []
    try:
        write_lf(encoded, 'x\n')
        for name, body, expected in cases:
            if body is None:
                target.unlink()
                git(['rm', '-q', '--', 'ARCHITECTURE.md'], dest)
            else:
                write_lf(target, body)
                git(['add', '--', 'ARCHITECTURE.md'], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if result.returncode != (0 if expected else 2):
                problems.append('%s：exit %s（預期 %s）' % (name, result.returncode, expected))
        write_lf(target, original)
        git(['add', '--', 'ARCHITECTURE.md'], dest)
        for name, body, expected in nested_cases:
            if body is None:
                nested_target.unlink()
                git(['rm', '-q', '--', nested_rel], dest)
            else:
                # git rm 會把變空的目錄一起刪掉（部署時 docs/ 只有這一份）。
                nested_target.parent.mkdir(parents=True, exist_ok=True)
                write_lf(nested_target, body)
                git(['add', '--', nested_rel], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if result.returncode != (0 if expected else 2):
                problems.append('%s：exit %s（預期 %s）' % (name, result.returncode, expected))
    finally:
        encoded.unlink(missing_ok=True)
        write_lf(target, original)
        git(['add', '--', 'ARCHITECTURE.md'], dest)
        nested_target.parent.mkdir(parents=True, exist_ok=True)
        write_lf(nested_target, nested_original)
        git(['add', '--', nested_rel], dest)
    record('FAIL' if problems else 'OK', '部署後文件檢查情境',
           '；'.join(problems) if problems else
           '%d 種情境，含巢狀文件日期、佔位符、圍欄、角括號與 title、片段、百分號編碼；本 repo 用同一份函式（F46）'
           % (len(cases) + len(nested_cases)))


def step_product_document_policy(dest):
    """部署後 check_system.py 的專案設定：過期字串、非 Markdown 佔位符、連結與佔位符豁免。"""
    checker = dest / 'tools/check_system.py'
    original_checker = checker.read_text(encoding='utf-8')
    readme = dest / 'README.md'
    original_readme = readme.read_text(encoding='utf-8')
    fixture_rel = 'tools/fixture.py'
    fixture = dest / fixture_rel
    token = '{{' + 'GH_OWNER' + '}}'
    cases = (
        ('設定後的有效文件', 'value = "ok"\n', '# fixture\n', False, False, False, True, ''),
        ('非 Markdown 已知佔位符', 'value = "' + token + '"\n',
         '# fixture\n', False, False, False, False, '[holes]'),
        ('非 Markdown 未知樣板保留', 'value = "{{PROJECT_LOCAL_VALUE}}"\n',
         '# fixture\n', False, False, False, True, ''),
        ('佔位符豁免路徑', 'value = "' + token + '"\n',
         '# fixture\n', False, True, False, True, ''),
        ('自訂過期字串', 'value = "ok"\n',
         '# fixture\nretired.example\n', False, False, False, False, '[stale]'),
        ('同列歷史敘述豁免', 'value = "ok"\n',
         '# fixture\nretired.example 已退役\n', False, False, False, True, ''),
        ('過期字串路徑豁免', 'value = "ok"\n',
         '# fixture\nretired.example\n', True, False, False, True, ''),
        ('無豁免的死連結', 'value = "ok"\n',
         '# fixture\n[x](missing.md)\n', False, False, False, False, '[links]'),
        ('連結路徑豁免', 'value = "ok"\n',
         '# fixture\n[x](missing.md)\n', False, False, True, True, ''),
        ('留著部署後填只提醒', 'value = "ok"\n',
         '# fixture\n<部署後填：合成待填>\n', False, False, False, True, '合成待填'),
    )
    problems = []
    try:
        for name, py_body, md_body, stale_exempt, hole_exempt, link_exempt, expected, channel in cases:
            write_lf(fixture, py_body)
            # 接在真的 README 後面：整份換掉會缺段落標題，第 11 項會蓋掉這裡要看的訊號。
            write_lf(readme, original_readme + '\n' + md_body)
            git(['add', '--', fixture_rel, 'README.md'], dest)
            configured = original_checker.replace(
                "STALE_PATTERNS = [\n    # ('localhost:8080', '已遷到正式網域，文件不該再出現本機位址'),\n]",
                "STALE_PATTERNS = [('retired.example', '合成舊網域')]")
            if configured == original_checker:
                problems.append('找不到產物過期字串設定區塊')
                break
            if stale_exempt:
                configured = configured.replace('STALE_OK_PATHS = ()',
                                                "STALE_OK_PATHS = ('README.md',)")
            if hole_exempt:
                configured = configured.replace(
                    "PLACEHOLDER_OK_PATHS = ()",
                    "PLACEHOLDER_OK_PATHS = ('tools/fixture.py',)")
            if link_exempt:
                configured = configured.replace(
                    "LINK_OK_PATHS = ()",
                    "LINK_OK_PATHS = ('README.md',)")
            write_lf(checker, configured)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
            if (result.returncode != (0 if expected else 2) or
                    (channel and channel not in result.stdout)):
                problems.append('%s：exit %s（預期 %s／%s）' % (
                    name, result.returncode, expected, channel))
    finally:
        write_lf(checker, original_checker)
        write_lf(readme, original_readme)
        git(['add', '--', 'README.md'], dest)
        if fixture.exists():
            git(['rm', '-qf', '--', fixture_rel], dest)
    record('FAIL' if problems else 'OK', '部署後文件設定情境',
           '；'.join(problems) if problems else
           '%d 種情境，含非 Markdown 佔位符、自訂過期字串、死連結、留著部署後填的提醒與豁免' % len(cases))


def source_staged_problems(root):
    """B7：來源驗證器檢查工作樹，不能拿它證明另一份 staged 內容。

    來源沒有部署後的 check_system.py；選用 --staged 時，整個提交候選須已 stage，
    且不能留下未暫存或未追蹤檔。未追蹤的連結目標若只在本機存在，
    也可能讓待提交 Markdown 的死連結檢查錯誤通過。
    """
    commands = (
        ('staged', ['diff', '--cached', '--name-only', '-z']),
        ('unstaged', ['diff', '--name-only', '-z']),
        ('untracked', ['ls-files', '--others', '--exclude-standard', '-z']),
    )
    names = {}
    for label, args in commands:
        result = git(args, root)
        if result.returncode:
            return ['讀取 %s 檔案集合失敗：%s' % (label, result.stderr.strip()[:160])]
        names[label] = [name for name in result.stdout.split('\0') if name]
    problems = []
    if not names['staged']:
        problems.append('沒有 staged 提交候選')
    for label in ('unstaged', 'untracked'):
        if names[label]:
            problems.append('%s 檔案尚未納入候選：%s' %
                            (label, '、'.join(names[label][:5])))
    return problems


def step_source_staged_parity(dest, tmp):
    """同一份 staged/unstaged 形狀對照來源檢查與產物 --staged。"""
    source = tmp / 'source-staged-fixture'
    shutil.copytree(dest, source, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], source)
    git(['add', '-A'], source)
    git(['commit', '-qm', 'fixture'], source)
    no_stage_rejected = bool(source_staged_problems(source))
    readme = source / 'README.md'
    with readme.open('a', encoding='utf-8', newline='') as handle:
        handle.write('\n驗證提交候選。\n')
    git(['add', '--', 'README.md'], source)
    cases = []
    source_ok = not source_staged_problems(source)
    product = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=source)
    cases.append(('完整 stage', source_ok, product.returncode, True))
    with readme.open('a', encoding='utf-8', newline='') as handle:
        handle.write('未暫存內容。\n')
    source_ok = not source_staged_problems(source)
    product = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=source)
    cases.append(('部分 stage', source_ok, product.returncode, False))
    restored = git(['checkout', '--', 'README.md'], source)
    untracked_baseline_clean = restored.returncode == 0 and not source_staged_problems(source)
    (source / 'untracked-target.md').write_text('未追蹤\n', encoding='utf-8')
    untracked_rejected = bool(source_staged_problems(source))
    problems = []
    for name, source_ok, product_exit, expected in cases:
        if source_ok != expected or product_exit != (0 if expected else 2):
            problems.append('%s：來源=%s、產物=exit %s（預期 %s）' %
                            (name, source_ok, product_exit, expected))
    if not no_stage_rejected:
        problems.append('空提交候選未被來源檢查攔截')
    if not untracked_baseline_clean:
        problems.append('未追蹤負向測試的起點不乾淨')
    if not untracked_rejected:
        problems.append('未追蹤檔未被來源檢查攔截')
    record('FAIL' if problems else 'OK', '來源提交候選一致性（F46 部分）',
           '；'.join(problems) if problems else
           '完整 stage 通過、部分 stage 兩端拒絕、來源另拒未追蹤檔；未驗實際接手流程')


def handoff_flow_case(dest, tmp, bash):
    """以本機 bare origin 真正推送開工／交棒，再由另一個 checkout 接棒。

    跑部署出去的專案；本 repo 的開場 hook 跟它逐位元組相同（「本 repo 開場 hook」守），不重跑。
    hook 照原文印「工作中」（v3 D12），判讀交給模型。
    """
    home = tmp / 'flow-product'
    origin, writer, reader = home / 'origin.git', home / 'writer', home / 'reader'
    home.mkdir()
    shutil.copytree(dest, writer, ignore=shutil.ignore_patterns('.git'))
    hook_rel = '.bootstrap/hooks/git-freshness.sh'
    free_mark, foreign_mark = '- **工作中**：無（已交棒）', '- **工作中**：`other-box`'
    needle = 'origin/${branch}:HANDOFF.md'

    handoff = writer / 'HANDOFF.md'
    busy_line = next(line for line in read_lf(handoff).splitlines()
                     if line.startswith('- **工作中**：'))
    write_lf(handoff, read_lf(handoff).replace(busy_line,
             '- **工作中**：無（已交棒）'))
    def must(result, action):
        if result.returncode:
            raise AssertionError('%s exit %s：%s' % (
                action, result.returncode, result.stderr.strip()[:160]))
        return result
    must(run(['git', 'init', '-q', '--bare', str(origin)]), 'init bare')
    must(git(['init', '-q', '-b', 'main'], writer), 'init writer')
    must(git(['add', '-A'], writer), 'stage baseline')
    must(git(['commit', '-qm', 'baseline'], writer), 'commit baseline')
    must(git(['remote', 'add', 'origin', str(origin)], writer), 'remote')
    must(git(['push', '-q', '-u', 'origin', 'main'], writer), 'push baseline')
    must(run(['git', 'clone', '-q', '-b', 'main', str(origin), str(reader)]), 'clone reader')
    env = tool_env(CLAUDECODE='1', BOOTSTRAP_VERSION_CHECK='off')
    hook = reader / hook_rel
    def check_hook(expected):
        result = must(run([bash, str(hook)], cwd=reader, env=env), 'SessionStart hook')
        if expected not in result.stdout:
            raise AssertionError('hook 未印 %s：%s' % (expected, result.stdout.strip()[:200]))
    def set_busy(value, action):
        path = writer / 'HANDOFF.md'
        old = next(line for line in read_lf(path).splitlines()
                   if line.startswith('- **工作中**：'))
        write_lf(path, read_lf(path).replace(old, '- **工作中**：' + value))
        must(git(['add', '--', 'HANDOFF.md'], writer), 'stage ' + action)
        must(git(['commit', '-qm', action], writer), 'commit ' + action)
        must(git(['push', '-q', 'origin', 'main'], writer), 'push ' + action)

    check_hook(free_mark)
    set_busy('`other-box` ／ `Claude Code` ／ `㊣　26110816｜測試｜工作中｜交棒0次`',
             'foreign claim')
    # reader 的本機快照仍空閒；hook 必須 fetch 並讀 origin 那份。
    if '無（已交棒）' not in read_lf(reader / 'HANDOFF.md'):
        raise AssertionError('陳舊 checkout 起點不是空閒快照')
    check_hook(foreign_mark)
    counts = must(git(['rev-list', '--left-right', '--count', 'HEAD...@{upstream}'], reader),
                  'A1 counts').stdout.strip()
    if counts != '0\t1':
        raise AssertionError('A1 未辨認落後一筆：' + counts)

    # 負向變異：改成讀 HEAD，陳舊 reader 會錯把遠端占用判成已交棒。
    original = read_lf(hook)
    if original.count(needle) != 1:
        raise AssertionError('無法定位 hook 的遠端快照讀取')
    try:
        write_lf(hook, original.replace(needle, 'HEAD:HANDOFF.md'))
        mutant = must(run([bash, str(hook)], cwd=reader, env=env), 'local-only mutant')
        if free_mark not in mutant.stdout or foreign_mark in mutant.stdout:
            raise AssertionError('本機快照負向變異沒有重現錯誤放行')
    finally:
        write_lf(hook, original)

    must(git(['pull', '-q', '--ff-only'], reader), 'A1 fast-forward')
    check_hook(foreign_mark)
    set_busy('無（已交棒）', 'foreign release')
    must(git(['pull', '-q', '--ff-only'], reader), 'pull release')
    check_hook(free_mark)
    # A2.5 看到空閒到 A5 開工之間若遠端前進，舊 SHA 不能再授予寫入資格。
    observed = must(git(['rev-parse', 'origin/main'], reader), 'A2.5 SHA').stdout.strip()
    (writer / 'README.md').open('a', encoding='utf-8', newline='').write('\n另一棒先行。\n')
    must(git(['add', '--', 'README.md'], writer), 'stage intervening change')
    must(git(['commit', '-qm', 'intervening change'], writer), 'commit intervening change')
    must(git(['push', '-q', 'origin', 'main'], writer), 'push intervening change')
    must(git(['fetch', '-q', 'origin'], reader), 'A5 refetch')
    current = must(git(['rev-parse', 'origin/main'], reader), 'A5 SHA').stdout.strip()
    if observed == current:
        raise AssertionError('A5 未偵測遠端在觀測後前進')
    must(git(['pull', '-q', '--ff-only'], reader), 'catch up after changed SHA')
    me = must(run([bash, '-c', 'echo "${HOSTNAME:-$(hostname)}"'], cwd=reader),
              'hostname').stdout.strip()
    writer = reader
    set_busy('`%s` ／ `Claude Code` ／ `㊣　26110816｜測試｜工作中｜交棒0次`' % me,
             'own claim')
    check_hook('- **工作中**：`%s`' % me)
    (reader / 'README.md').open('a', encoding='utf-8', newline='').write('\n合成任務。\n')
    must(git(['add', '--', 'README.md'], reader), 'stage task')
    must(git(['commit', '-qm', 'synthetic task'], reader), 'commit task')
    must(git(['push', '-q', 'origin', 'main'], reader), 'push task')
    set_busy('無（已交棒）', 'own release')
    check_hook(free_mark)
    remote = must(git(['show', 'origin/main:HANDOFF.md'], reader), 'remote release').stdout
    if '- **工作中**：無（已交棒）' not in remote:
        raise AssertionError('交棒後 origin 標記未清')
    if git(['status', '--porcelain'], reader).stdout.strip() or \
            git(['rev-list', '--left-right', '--count', 'HEAD...@{upstream}'], reader).stdout.strip() != '0\t0':
        raise AssertionError('交棒後 reader 未乾淨對齊 origin')


def step_product_handoff_flow(dest, tmp):
    """實際 Git 接力：不把 hook 提醒算作程序執行。"""
    title = '部署後接手流程情境'
    bash = find_bash()
    if not bash:
        record('SKIP', title, '缺可用 bash')
        return
    try:
        handoff_flow_case(dest, tmp, bash)
    except (AssertionError, OSError, StopIteration) as exc:
        record('FAIL', title, str(exc))
        return
    record('OK', title, '遠端占用→陳舊接手阻擋→釋出→A2.5/A5 SHA 變更→本機開工→任務推送→交棒；'
           '本機快照錯誤放行變異重現。本 repo 的 hook 是逐字副本，不重跑；hook 只提醒，模型遵循未驗')


# ── verify_state 的失敗訊號（F04）────────────────────────────────────────
# 驅動程式：把 CHECKS 從外面灌進去，不碰範本的「專案設定」區塊。用 import 而不是
# 文字替換，是因為要驗的是 main() 的**行為**（狀態分類與結束碼），不是它長什麼樣。
STATE_DRIVER = """import json
import sys
sys.path.insert(0, '.')
import verify_state as vs
cfg = json.loads(sys.argv[1])
vs.BASE = cfg.get('base', '')
vs.SECRET_FILE = cfg.get('secret_file', '.env')
vs.HTTP_CHECKS = [tuple(x) for x in cfg.get('http', [])]
vs.CMD_CHECKS = [tuple(x) for x in cfg.get('cmd', [])]
sys.exit(vs.main(cfg.get('argv', [])))
"""


class _StateHandler(http.server.BaseHTTPRequestHandler):
    """/good → 200 ＋ JSON；其餘 → 500。只聽 127.0.0.1，不碰網路。"""

    def do_GET(self):
        body = b'{"status": "ok"}' if self.path == '/good' else b'boom'
        self.send_response(200 if self.path == '/good' else 500)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def step_state_exit(dest):
    """verify_state 不得把失敗吞成 exit 0（查核報告 F04）。

    它的結束碼會被當成「服務驗過」的結論，照三種判定：0 通過、1 未驗證、2 未達成。
    情境全部實跑：rc7、HTTP 500、連不上、200 但內容不對、全綠、缺憑證、未填 CHECKS、
    失敗與未驗證並存、祕密遮罩。缺憑證、連不上、未填都是未驗證（1），不能被改回 0。
    """
    work = pathlib.Path(tempfile.mkdtemp(prefix='state-exit-'))
    shutil.copyfile(dest / 'tools' / 'verify_state.py', work / 'verify_state.py')
    write_lf(work / 'driver.py', STATE_DRIVER)
    write_lf(work / 'empty.env', 'OTHER=1\n')
    write_lf(work / 'real.env', 'API_KEY=supersecretvalue\n')

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _StateHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    leak = [sys.executable, '-c', 'print("leak " + "supersecretvalue")']
    cases = (
        ('命令非零退出', {'cmd': [['boom', [sys.executable, '-c', 'import sys; sys.exit(7)']]]},
         2, 'FAIL', None),
        ('HTTP 500', {'base': base, 'http': [['bad', '/bad', False]]}, 2, 'FAIL', None),
        ('連不上', {'http': [['down', 'http://127.0.0.1:1/', False]]}, 1, '判定：未驗證', None),
        ('200 但內容不對', {'base': base, 'http': [['good', '/good', False, 'absent']]},
         2, 'FAIL', None),
        ('全綠', {'base': base, 'http': [['good', '/good', False, 'ok']],
                  'cmd': [['fine', [sys.executable, '-c', 'pass']]]}, 0, '判定：通過', None),
        ('缺憑證', {'base': base, 'secret_file': 'empty.env',
                    'http': [['needs', '/good', True]]}, 1, '判定：未驗證', None),
        ('未填 CHECKS', {}, 1, 'NOT_CONFIGURED', None),
        ('失敗與未驗證並存', {'base': base, 'secret_file': 'empty.env',
                              'http': [['needs', '/good', True], ['bad', '/bad', False]]},
         2, '另有 1 項未驗證', None),
        ('祕密遮罩', {'secret_file': 'real.env', 'cmd': [['leak', leak]]},
         0, '***', 'supersecretvalue'),
    )
    # R04：跨 stdout 300／stderr 200 摘要邊界，以及換行先於遮罩的組合。
    for stream, size in (('stdout', 290), ('stderr', 190)):
        argv = [sys.executable, '-c', 'import sys; sys.%s.write("x"*%d+"supersecretvalue")' % (stream, size)]
        cases += ((stream + ' 邊界遮罩', {'secret_file': 'real.env', 'cmd': [['boundary', argv]]},
                   0, '***', 'supersecr'),)
    bad = []
    try:
        for name, cfg, want_rc, want_in, forbid in cases:
            r = run([sys.executable, '-X', 'utf8', 'driver.py', json.dumps(cfg)], cwd=work)
            if r.returncode != want_rc:
                bad.append('%s：期望 exit %d，實得 %d（%s）'
                           % (name, want_rc, r.returncode,
                              r.stdout.strip().replace('\n', ' / ')[:70] or r.stderr[:70]))
            elif want_in not in r.stdout:
                bad.append('%s：輸出裡沒有「%s」（%s）'
                           % (name, want_in, r.stdout.strip()[:70]))
            elif forbid and forbid in r.stdout:
                bad.append('%s：祕密原文出現在輸出裡' % name)
        original_script = read_lf(work / 'verify_state.py')
        old_script = original_script.replace('mask(p.stdout)', 'p.stdout').replace('mask(p.stderr)', 'p.stderr')
        write_lf(work / 'verify_state.py', old_script)
        cfg = cases[-2][1]
        r = run([sys.executable, '-X', 'utf8', 'driver.py', json.dumps(cfg)], cwd=work)
        if 'supersecr' not in r.stdout:
            bad.append('R04 負向測試沒有重現摘要邊界洩出前綴')
    finally:
        srv.shutdown()
        srv.server_close()
        shutil.rmtree(work, ignore_errors=True)
    if bad:
        record('FAIL', 'verify_state 失敗訊號', '；'.join(bad[:4]))
        return False
    record('OK', 'verify_state 失敗訊號',
           '%d 個情境實跑：非零退出、HTTP 失敗與 200 但內容不對是未達成（exit 2）；'
           '連不上、缺憑證、未填檢查項是未驗證（exit 1）；兩者並存回 2 並列出未驗證；'
           '祕密有遮罩' % len(cases))
    return True


# ── 交接快照檢查（F08）──────────────────────────────────────────────────
# 連結誤報的 fixture：三種「看起來像連結但不是」的寫法都不該被報成死連結。
LINK_FIXTURE = """\
# 連結誤報測試

> 最後更新：2026-11-02

圍欄裡的程式碼範例不是連結：

```python
print('[x](does-not-exist.md)')
```

行內的 `[y](also-missing.md)` 也不是。

真的連結要解析得對：[說明](README.md)、[帶 title](README.md "說明")、
[角括號](<README.md>)。
"""


def step_handoff_refresh(dest, tmp):
    """共用規則 13 改成逐欄核對後（2026-12-10 Q74 B1），交棒提交的交接時間要跟著改。

    在骨架副本建 repo：上一版工作中是某個 session，staged 這版改回已交棒。交接時間沒改要被
    `check_system.py --staged` 擋下；有改、或不是交棒提交，都不能誤擋。停用比對後同一個反例不再被抓到（F29）。
    """
    title = '交棒時交接時間更新'
    if not RUN.full:
        # 情境與停用證明在完整驗證；快速驗證只在 --staged 時查本 repo 這次要提交的 HANDOFF。
        if not RUN.staged:
            return None
        spec = importlib.util.spec_from_file_location('check_system_refresh', dest / 'tools/check_system.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def show_quick(spec_name):
            r = git(['show', spec_name], ROOT)
            return r.stdout if r.returncode == 0 else None
        found = module.handoff_refresh_problems(show_quick('HEAD:HANDOFF.md'), show_quick(':HANDOFF.md'))
        if found:
            record('FAIL', title, '；'.join('本 repo：' + f for f in found))
            return False
        record('OK', title, '本 repo 的 staged HANDOFF 查過（交棒沒改交接時間會擋）；情境與停用證明在完整驗證')
        return True
    work = tmp / 'handoff-refresh'
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    handoff = work / 'HANDOFF.md'
    original = read_lf(handoff)
    busy = original.replace('無（已交棒）', '`desk` ／ `Codex CLI` ／ `s`', 1)
    stamp = re.search(r'^- \*\*交接時間\*\*：(.+)$', original, re.M)
    bad = []
    if busy == original or not stamp:
        record('FAIL', title, '骨架的 HANDOFF.md 讀不到工作中或交接時間欄位')
        return
    git(['init', '-q', '-b', 'main'], work)
    write_lf(handoff, busy)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'claim'], work)

    def staged(text, script='tools/check_system.py'):
        write_lf(handoff, text)
        git(['add', '--', 'HANDOFF.md'], work)
        return run([sys.executable, '-X', 'utf8', script, '--staged'], cwd=work)

    renewed = original.replace(stamp.group(0), '- **交接時間**：2099-01-01 00:00（+08）', 1)
    stale = staged(original)
    if stale.returncode != 2 or '[refresh]' not in stale.stdout:
        bad.append('交棒卻沒改交接時間，沒被擋下')
    if '[refresh] 🔴' in staged(renewed).stdout:
        bad.append('交接時間有改仍被誤擋')
    if '[refresh] 🔴' in staged(busy.replace('`s`', '`t`')).stdout:
        bad.append('不是交棒的提交被誤擋')
    # 停用：拿掉比對後，同一個反例不再被抓到。
    source = read_lf(work / 'tools/check_system.py')
    mutated = source.replace("if handoff_field(after, '交接時間') == handoff_field(before, '交接時間'):",
                             'if False:', 1)
    if mutated == source:
        bad.append('停用證明找不到要停用的比對')
    else:
        write_lf(work / 'disabled_check.py', mutated)
        if '[refresh] 🔴' in staged(original, 'disabled_check.py').stdout:
            bad.append('停用比對後反例仍被抓到，報告不是來自這項檢查')
    repo = ''
    if RUN.staged:
        # 本 repo 沒有部署後的 check_system.py：拿骨架那份的同一個函式比本 repo 的 HEAD 與 staged 版。
        spec = importlib.util.spec_from_file_location('check_system_refresh', work / 'tools/check_system.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        def show(spec_name):
            r = git(['show', spec_name], ROOT)
            return r.stdout if r.returncode == 0 else None
        found = module.handoff_refresh_problems(show('HEAD:HANDOFF.md'), show(':HANDOFF.md'))
        bad.extend('本 repo：' + f for f in found)
        repo = '；本 repo 的 staged HANDOFF 也查過'
    if bad:
        record('FAIL', title, '；'.join(bad))
        return
    record('OK', title, '交棒沒改交接時間被 check_system --staged 擋下；改了或不是交棒不誤擋；停用比對後反例不再被抓到' + repo)


def step_snapshot_guard(dest):
    """check_system 交接快照與連結檢查裡「同組情境」沒涵蓋的部分（查核報告 F08）。

    刪檔、缺章節與工作中欄位的正反例在「來源／產物交接快照同組情境」。這裡守：
    超行與 `--docs-only` 開關、章節重複與欄位重複的訊息、R07 stage 集合、R08／R09 與
    把守門拿掉的負向變異，以及連結不誤報、真的死連結仍要抓到。
    """
    handoff = dest / 'HANDOFF.md'
    original = handoff.read_text(encoding='utf-8')
    # 放在根目錄：fixture 裡那三個「真的連結」指向 README.md，放到 docs/ai-notes/
    # 底下會解析不到，那會變成 fixture 自己製造的死連結（第一版就是這樣誤判）。
    probe = dest / 'link-probe.md'
    # 探針文件要列進 ARCHITECTURE.md，否則第 11 項把它們報成孤兒文件，蓋掉這裡要看的訊號。
    arch = dest / 'ARCHITECTURE.md'
    arch_original = read_lf(arch)
    write_lf(arch, arch_original + '\n| 探針 | `link-probe.md`、`existing file.md` |\n')
    git(['add', '--', 'ARCHITECTURE.md'], dest)

    def check(args=()):
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py', *args], cwd=dest)

    bad = []
    try:
        # R07：未追蹤新文件先 stage 後才能進提交驗證集合。
        write_lf(probe, '[dead](missing-r07.md)\n')
        git(['add', '--', probe.name], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 2 or 'missing-r07.md' not in r.stdout:
            bad.append('R07 新增文件 stage 後沒抓到死連結')
        write_lf(probe, '[good](README.md)\n')
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 2 or '[index]' not in r.stdout:
            bad.append('R07 工作樹好內容遮住 index 壞內容')
        # 移除 index 門檻會錯誤通過；驗證新守門確實改變行為。
        checker = dest / 'tools/check_system.py'
        checker_original = read_lf(checker)
        write_lf(checker, checker_original.replace('if args.staged:', 'if False:'))
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
        if r.returncode != 0:
            bad.append('R07 負向測試沒重現部分 stage 被錯放')
        write_lf(checker, checker_original)
        probe.unlink()
        git(['add', '-A'], dest)

        for value in ('`machine` ／ ``', '`machine` ／ `   `', '`` ／ `Codex CLI`'):
            write_lf(handoff, original.replace('無（已交棒）', value))
            r = check()
            if r.returncode != 2:
                bad.append('R08 空機器／工具欄沒擋下：' + value)
        write_lf(handoff, original.replace('無（已交棒）', '`machine` ／ ``'))
        write_lf(checker, checker_original.replace('or not fields[1] ', ''))
        if check().returncode != 0:
            bad.append('R08 負向測試沒重現空工具欄被放行')
        write_lf(checker, checker_original)
        write_lf(handoff, original)

        # 兩列「工作中」：hook 只讀第一列，其餘靜默失效，要擋下並報出是哪幾列。
        busy_line = next(l for l in original.split('\n') if '**工作中**' in l)
        write_lf(handoff, original.replace(busy_line, busy_line + '\n' + busy_line, 1))
        r = check()
        if r.returncode != 2 or '有 2 列「工作中」' not in r.stdout:
            bad.append('兩列「工作中」沒被擋下（exit %d）' % r.returncode)
        write_lf(handoff, original)

        spaced = dest / 'existing file.md'
        write_lf(spaced, '# Existing\n')
        write_lf(probe, '[valid](<existing file.md> "title")\n')
        r = check()
        if r.returncode:
            bad.append('R09 角括號／空白／title 合用誤報')
        old_order = checker_original.replace(
            "    link = TITLE_RE.sub('', link).strip()\n    if link.startswith('<') and link.endswith('>'):\n        link = link[1:-1].strip()",
            "    if link.startswith('<') and link.endswith('>'):\n        link = link[1:-1].strip()\n    else:\n        link = TITLE_RE.sub('', link).strip()")
        write_lf(checker, old_order)
        if check().returncode != 2:
            bad.append('R09 負向測試沒重現角括號 title 誤報')
        write_lf(checker, checker_original)
        spaced.unlink()
        probe.unlink()

        # --docs-only 用「超行」驗，不用「刪檔」：刪掉 HANDOFF.md 會讓 README／AGENTS
        # 指向它的連結變成**真的**死連結，於是 --docs-only 照樣 exit 2——那不是開關沒用。
        write_lf(handoff, original.rstrip('\n') + '\n' + '- 填行\n' * 90)
        r = check()
        if r.returncode != 2 or '80 行' not in r.stdout:
            bad.append('超過 80 行沒被擋下（exit %d）' % r.returncode)
        r = check(['--docs-only'])
        if r.returncode != 1 or '判定：未驗證' not in r.stdout:
            bad.append('--docs-only 下 exit %d（這個開關要真的關掉第 7 項，且跳過的項目算未驗證、回 1）'
                       % r.returncode)

        # 章節重複＝往下疊成日誌（B6 禁止）。2026-11-02 在真專案上量到一份有兩個
        # 同名章節（標題後面加日期）——所以比對開頭、罰重複，而不是罰標題的措辭。
        write_lf(handoff, original + '\n## 目前進度（更早）\n\n- 舊的\n')
        r = check()
        if r.returncode != 2 or '不要往下疊' not in r.stdout:
            bad.append('章節重複沒被擋下（exit %d）' % r.returncode)

        write_lf(handoff, original.replace('- **交棒者**', '- **交接時間**', 1))
        r = check()
        if r.returncode != 2 or '交棒者' not in r.stdout:
            bad.append('欄位重複／缺漏沒被擋下（exit %d）' % r.returncode)
        write_lf(handoff, original)

        write_lf(probe, LINK_FIXTURE)
        r = check()
        if r.returncode != 0:
            bad.append('連結誤報：程式碼範例／帶 title／角括號被當成死連結（exit %d：%s）'
                       % (r.returncode, r.stdout.strip()[:90]))
        write_lf(probe, LINK_FIXTURE + '\n[真的死連結](no-such-file.md)\n')
        r = check()
        if r.returncode != 2 or 'no-such-file.md' not in r.stdout:
            bad.append('真的死連結沒被抓到（exit %d）——不誤報不能靠什麼都不報換'
                       % r.returncode)
    finally:
        write_lf(handoff, original)
        write_lf(arch, arch_original)
        probe.unlink(missing_ok=True)
        git(['add', '-A'], dest)

    if bad:
        record('FAIL', '交接快照檢查', '；'.join(bad[:4]))
        return False
    record('OK', '交接快照檢查',
           '超 80 行／章節重複／欄位重複都 exit 2，--docs-only 真的關得掉'
           '（用超行情境驗，刪檔會連帶產生真的死連結）；'
           '程式碼範例、帶 title 與角括號連結不誤報，真的死連結仍 exit 2；R07 stage 集合／部分 stage、R08 空欄、R09 空白角括號 title 組合與負向變異')
    return True


def step_deployed_reason_links(dest):
    """F6：部署的 check_system 第 9 項，每條專用規則都要連到理由檔裡找得到的錨點。

    正例：範本原樣、改連標題錨點、續行裡的連結都放行。反例：拿掉連結、錨點打錯、理由檔
    拿掉錨點、新增一條沒連結、連結寫在行內 code 裡、「### 專用規則」標題改名，都要 exit 2。
    最後停用這項檢查重跑同一個反例，報告要隨之消失（F29）。
    """
    agents_path, reasons_path = dest / 'AGENTS.md', dest / 'docs/rationale.md'
    checker = dest / 'tools/check_system.py'
    agents, reasons, checker_original = (read_lf(agents_path), read_lf(reasons_path),
                                         read_lf(checker))
    link1 = '[為什麼](docs/rationale.md#rule-1)'
    rule2 = '[為什麼](docs/rationale.md#rule-2)'
    end = '<!-- 專案自己的規則從 3'

    def check(a=agents, r=reasons):
        write_lf(agents_path, a)
        write_lf(reasons_path, r)
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)

    bad = []
    if agents.count(link1) != 1 or agents.count(rule2) != 1 or agents.count(end) != 1:
        record('FAIL', '專用規則理由連結', '範本 AGENTS.md 的專用規則 1、2 沒有剛好一個理由連結，情境無從建立')
        return False
    cases = (
        ('範本原樣', agents, reasons, 0, '[reasons] 每條專用規則'),
        ('改連標題錨點', agents.replace('#rule-1)', '#專用規則-1祕密不進-git)'), reasons, 0, None),
        ('連結寫在續行', agents.replace(end, '3. 新規則。\n   續行。' + link1 + '\n' + end), reasons, 0, None),
        ('拿掉連結', agents.replace(link1, ''), reasons, 2, '專用規則 1 沒有連到'),
        ('錨點打錯', agents.replace('#rule-1)', '#rule-9)'), reasons, 2, '指不到'),
        ('理由檔拿掉錨點', agents, reasons.replace('<a id="rule-2"></a>\n', ''), 2, '#rule-2'),
        ('新增一條沒連結', agents.replace(end, '3. 新規則沒有理由。\n' + end), reasons, 2, '專用規則 3 沒有連到'),
        ('連結在行內 code 裡', agents.replace(link1, '`' + link1 + '`'), reasons, 2, '專用規則 1 沒有連到'),
        ('標題改名', agents.replace('### 專用規則\n', '### 專案規則\n'), reasons, 2, '找不到「專用規則」'),
    )
    try:
        for name, a, r, want_rc, want_in in cases:
            res = check(a, r)
            if res.returncode != want_rc or (want_in and want_in not in res.stdout):
                bad.append('%s：期望 exit %d%s，實得 %d（%s）'
                           % (name, want_rc, '、含「%s」' % want_in if want_in else '',
                              res.returncode, res.stdout.strip().replace('\n', ' / ')[-120:]))
        # F29：停用這項檢查，同一個反例的報告要消失。
        # 反例用「新增一條沒連結」：拿掉既有連結會讓理由檔那段沒人連，第 13 項也會報，分不出是誰報的。
        write_lf(checker, checker_original.replace('reasons = check_reasons()', 'reasons = []'))
        res = check(agents.replace(end, '3. 新規則沒有理由。\n' + end), reasons)
        if res.returncode != 0 or '沒有連到' in res.stdout:
            bad.append('停用第 9 項後反例仍被報出（exit %d）——報告不是來自這項檢查' % res.returncode)
    finally:
        write_lf(checker, checker_original)
        write_lf(agents_path, agents)
        write_lf(reasons_path, reasons)
        git(['add', '-A'], dest)
    if bad:
        record('FAIL', '專用規則理由連結', '；'.join(bad[:4]))
        return False
    record('OK', '專用規則理由連結',
           '部署的 check_system 第 9 項：%d 個情境（範本原樣、標題錨點、續行放行；拿掉連結、錨點打錯、'
           '理由檔缺錨點、新規則沒連結、連結在 code 裡、標題改名都 exit 2），停用後同一反例不再報出'
           '（只查連結與錨點在不在，不判斷理由寫得對不對）' % len(cases))
    return True


def step_deployed_history_pairs(dest):
    """F51／F53：部署的 check_system 第 10 項，改了專用規則或例外的 commit 要同時改 docs/history.md。

    每個情境在自己的暫存 repo 裡實際 commit：同一個 commit 改了歷史放行、只改規則擋下、
    訊息寫「純文字校正」只列提醒、只改按需讀取不算、只改例外也擋、歷史紀錄出現前的 commit
    不算、淺層 clone 算未驗證；最後停用這項，同一個反例的報告要消失（F29）。
    """
    rule2 = '先產出可還原的副本並說明放在哪。'
    agents_text = read_lf(dest / 'AGENTS.md')
    if agents_text.count(rule2) != 1 or agents_text.count('### 例外\n') != 1 or \
            agents_text.count('### 按需讀取\n') != 1:
        record('FAIL', '專用規則歷史配對', '範本 AGENTS.md 找不到專用規則 2、例外或按需讀取，情境無從建立')
        return False
    root = pathlib.Path(tempfile.mkdtemp(prefix='history-pairs-'))

    def repo(name, with_history=True):
        work = root / name
        shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
        git(['init', '-q', '-b', 'main'], work)
        if not with_history:
            (work / 'docs/history.md').unlink()
        git(['add', '-A'], work)
        git(['commit', '-qm', 'baseline'], work)
        return work

    def commit(work, message, agents_old=None, agents_new=None, history=False):
        path = work / 'AGENTS.md'
        if agents_old is not None:
            write_lf(path, read_lf(path).replace(agents_old, agents_new, 1))
        if history:
            h = work / 'docs/history.md'
            write_lf(h, read_lf(h) + '\n- 2026-12-08 測試用的一筆決定。\n')
        git(['add', '-A'], work)
        git(['commit', '-qm', message], work)

    def check(work):
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=work)

    bad = []
    changed = rule2.replace('。', '，放在專案外。')

    def expect(name, work, want_rc, want_in=None, forbid=None):
        r = check(work)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout) or (forbid and forbid in r.stdout):
            bad.append('%s：期望 exit %d%s，實得 %d（%s）'
                       % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                          r.stdout.strip().replace('\n', ' / ')[-140:]))

    try:
        w = repo('paired')
        commit(w, 'rule with history', rule2, changed, history=True)
        expect('同一個 commit 改了歷史', w, 0, '[history] 改了專用規則或例外的 commit 都同時改了')
        w = repo('unpaired')
        commit(w, 'rule without history', rule2, changed)
        expect('只改規則', w, 2, 'rule without history')
        w = repo('textfix')
        commit(w, 'docs: 純文字校正，改錯字', rule2, changed)
        expect('訊息寫純文字校正', w, 0, '自稱純文字校正')
        w = repo('index-only')
        commit(w, 'index row', '### 按需讀取\n', '### 按需讀取\n\n| 改部署 | README.md |\n')
        expect('只改按需讀取', w, 0, None, '🔴')
        w = repo('exception')
        commit(w, 'exception without history', '### 例外\n', '### 例外\n\n1. 新的例外。\n')
        expect('只改例外', w, 2, 'exception without history')
        w = repo('before-history', with_history=False)
        commit(w, 'rule before history existed', rule2, changed)
        shutil.copyfile(dest / 'docs/history.md', w / 'docs/history.md')
        commit(w, 'add history')
        expect('歷史紀錄出現前的 commit', w, 0, None, 'rule before history existed')
        src = repo('shallow-src')
        commit(src, 'second')
        shallow = root / 'shallow'
        run(['git', 'clone', '-q', '--depth', '1', src.resolve().as_uri(), str(shallow)])
        expect('淺層 clone', shallow, 1, '[history] 沒查')
        # F29：停用這項，同一個反例的報告要消失。
        w = repo('disabled')
        commit(w, 'rule without history', rule2, changed)
        checker = w / 'tools/check_system.py'
        original = read_lf(checker)
        mutated = original.replace('pairs, fixes, why = check_history_pairs()', 'pairs, fixes, why = [], [], None')
        if mutated == original:
            bad.append('停用第 10 項的替換點不見了')
        write_lf(checker, mutated)
        git(['commit', '-qam', '純文字校正：停用檢查（測試）'], w)
        expect('停用第 10 項後同一反例', w, 0, None, 'rule without history')
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if bad:
        record('FAIL', '專用規則歷史配對', '；'.join(bad[:4]))
        return False
    record('OK', '專用規則歷史配對',
           '部署的 check_system 第 10 項：8 個情境實際 commit（改了歷史、只改按需讀取、歷史紀錄出現前放行；'
           '只改規則或例外 exit 2；訊息寫純文字校正列提醒；淺層 clone 未驗證 exit 1），停用後同一反例不再報出'
           '（只看同一個 commit 有沒有動歷史紀錄，不看那一筆寫得對不對）')
    return True


def load_check_constants(path):
    """從 check_system 範本讀第 11 項的三份清單（不執行它）。"""
    import ast
    tree = ast.parse(read_lf(path))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ('REQUIRED_PATHS', 'REQUIRED_HEADINGS', 'CONDITIONAL_DOCS'):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    return found.get('REQUIRED_PATHS'), found.get('REQUIRED_HEADINGS'), found.get('CONDITIONAL_DOCS')


def kit_required_paths(kit):
    """範本說明第 2 節「文件」「機制」兩張表裡標「必備」的路徑。"""
    section = re.search(r'(?ms)^## 2\. .*?(?=^## 3\. )', kit)
    paths = set()
    for line in (section.group(0) if section else '').split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 3 and cells[2].startswith('必備'):
            paths.update(re.findall(r'`([^`]+)`', cells[0]))
    return paths


def conditional_drift(kit, conditional):
    """CONDITIONAL_DOCS 跟範本說明第 2 節不同的地方：「文件」表標條件式的路徑、最小骨架裡的段落標題、十欄規定。"""
    section = re.search(r'(?ms)^## 2\. .*?(?=^## 3\. )', kit)
    section = section.group(0) if section else ''
    table = re.search(r'(?ms)^### 文件\n(.*?)(?=^#)', section)
    want = set()
    for line in (table.group(1) if table else '').split('\n'):
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) >= 3 and cells[2].startswith('條件式'):
            want.update(re.findall(r'`([^`]+)`', cells[0]))
    bad = []
    if set(conditional) != want:
        bad.append('CONDITIONAL_DOCS 跟結構表的條件式文件不同：多 %s、少 %s'
                   % (sorted(set(conditional) - want), sorted(want - set(conditional))))
    for rel in sorted(want):
        spec = re.search(r'(?ms)^#### `%s`\n(.*?)(?=^#### |\Z)' % re.escape(rel), section)
        body = spec.group(1) if spec else ''
        lost = [name for name in SPEC_COLUMNS if '- **%s**' % name not in body]
        if lost:
            bad.append('範本說明的 %s 一節缺十欄裡的：%s' % (rel, '、'.join(lost)))
        if '最小骨架' not in body:
            bad.append('範本說明的 %s 一節沒有最小骨架' % rel)
        for head in conditional.get(rel, ()):
            if head not in body.split('\n'):
                bad.append('%s 的最小骨架沒有段落標題「%s」' % (rel, head))
    return bad


SPEC_COLUMNS = ('回答什麼', '放什麼', '不放什麼', '寫法', '什麼時候寫', '誰能寫', '不能寫的時候', '誰讀、何時讀',
                '膨脹控制', '機械檢查')


def kit_skeletons(kit, rel):
    """範本說明第 2 節裡 rel 那一小節附的最小骨架（圍欄內文，照出現順序）。"""
    spec = re.search(r'(?ms)^#### `%s`\n(.*?)(?=^#### )' % re.escape(rel), kit)
    return re.findall(r'(?ms)^```markdown\n(.*?)^```$', spec.group(1)) if spec else []


def filled_decision(kit):
    """把決策文件的最小骨架填成一則真的決策：（決策文件, 理由檔要加的一節）。"""
    decisions, reasons = kit_skeletons(kit, 'docs/decisions.md')
    def fill(text):
        text = text.replace('decision-<英文短名>', 'decision-report-format').replace('YYYY-MM-DD', '2026-12-23')
        return re.sub(r'<(?!a id=|/a>)[^<>\n]+>', '報表格式', text)
    return fill(decisions), fill(reasons)


def step_deployed_structure(dest):
    """F53：部署的 check_system 第 11 項（必備路徑、段落標題、孤兒文件、專案本體的路徑）。

    先核對三份清單跟權威一致：條件式文件＝結構表「文件」標條件式的，各有十欄規定與最小骨架；必備路徑＝結構表標「必備」且範本真的會裝的檔（資料夾展開成
    owners.json 裡的檔）；段落標題都在對應的範本裡，範本的段落標題也都列在清單裡。再在部署的
    骨架上跑正反情境，最後停用這項，同一個反例的報告要消失（F29）。
    """
    title = '結構核對'
    problems = []
    required, headings, conditional = load_check_constants(ROOT / 'src/kit/files/tools/check_system.py.tmpl')
    owners = set(json.loads(read_lf(ROOT / 'src/kit/owners.json'))['files'])
    if required is None or headings is None or conditional is None:
        record('FAIL', title, 'check_system 範本找不到 REQUIRED_PATHS、REQUIRED_HEADINGS 或 CONDITIONAL_DOCS')
        return False
    kit = kit_text()
    problems += conditional_drift(kit, conditional)
    for name, text, listed in (
            ('清單少一份', kit, {k: v for k, v in conditional.items() if k != 'docs/decisions.md'}),
            ('結構表把它改成必備', re.sub(r'(?m)^(\| `docs/decisions\.md` \|[^|]*\| )條件式', r'\1必備', kit), conditional),
            ('骨架改了標題', kit.replace('\n## 生效中的決策\n', '\n## 決策清單\n'), conditional),
            ('規定少一欄', kit.replace('- **膨脹控制**：只留還沒結案的', '- 只留還沒結案的'), conditional)):
        if not conditional_drift(text, listed):
            problems.append('負向測試未重現：條件式文件%s，卻沒報出' % name)
    table = kit_required_paths(kit)
    want = set()
    for path in table:
        if path.endswith('/'):
            want.update(o for o in owners if o.startswith(path))
        elif path in owners:
            want.add(path)
    not_installed = sorted(p for p in table if not p.endswith('/') and p not in owners)
    if set(required) != want:
        problems.append('REQUIRED_PATHS 跟結構表的必備（且範本會裝的）不同：多 %s、少 %s'
                        % (sorted(set(required) - want), sorted(want - set(required))))
    for rel, heads in headings.items():
        template = ROOT / 'src/kit/files' / (rel + '.tmpl')
        if not template.is_file():
            problems.append('REQUIRED_HEADINGS 的 %s 沒有範本' % rel)
            continue
        text = read_lf(template)
        lines = {l.rstrip() for l in text.split('\n')}
        for head in heads:
            if head.split('|')[0] not in lines:
                problems.append('%s 範本沒有段落標題「%s」' % (rel, head.split('|')[0]))
        listed = {h for head in heads for h in head.split('|')}
        body = re.sub(r'(?ms)^```.*?^```$', '', text)          # 圍欄裡的是最小骨架，不是這份文件的段落
        level2 = {l.rstrip() for l in body.split('\n') if l.startswith('## ')}
        if rel == 'AGENTS.md':
            tail = text.split('## 專案專用', 1)[-1]
            level2 |= {l.rstrip() for l in tail.split('\n') if l.startswith('### ')}
        if level2 - listed:
            problems.append('%s 範本的段落標題沒列進 REQUIRED_HEADINGS：%s' % (rel, sorted(level2 - listed)))

    def check():
        git(['add', '-A'], dest)
        return run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
    arch, hist, readme = dest / 'ARCHITECTURE.md', dest / 'docs/history.md', dest / 'README.md'
    checker = dest / 'tools/check_system.py'
    guide_file = dest / 'docs/doc-guide.md'
    saved = {f: read_lf(f) for f in (arch, hist, readme, checker, guide_file)}
    glossary = dest / 'docs/glossary.md'
    glossary_text = read_lf(glossary)
    extra = [dest / 'docs/new.md', dest / 'docs/notes/a.md', dest / 'archive/old.md', dest / 'docs/decisions.md']
    reasons_file = dest / 'docs/rationale.md'
    saved[reasons_file] = read_lf(reasons_file)
    cases = []

    def guide(*sections):
        return saved[guide_file].replace('目前沒有。', '\n'.join(
            '### `%s`\n\n- **回答什麼**：x\n- **放什麼**：x\n- **不放什麼**：x\n- **誰能寫**：AI\n' % s for s in sections), 1)

    def case(name, want_rc, want_in=None):
        r = check()
        ok = r.returncode == want_rc and (want_in is None or want_in in r.stdout)
        cases.append(name)
        if not ok:
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-140:]))
    try:
        case('部署原樣', 0, '[struct]  必備路徑')
        git(['update-index', '--force-remove', '--', 'docs/history.md'], dest)
        for enabled in (True, False):
            if not enabled:
                write_lf(checker, saved[checker].replace('missing = required_index_problems()', 'missing = []'))
                git(['add', '--', 'tools/check_system.py'], dest)
            result = run([sys.executable, '-X', 'utf8', 'tools/check_system.py', '--staged'], cwd=dest)
            if result.returncode != (2 if enabled else 0) or (enabled and 'docs/history.md' not in result.stdout):
                problems.append('必備檔只留在工作樹，暫存核對啟用=%s：exit %s' % (enabled, result.returncode))
        write_lf(checker, saved[checker])
        git(['add', '--', 'docs/history.md', 'tools/check_system.py'], dest)
        for body, function, reason in (
                (saved[readme].replace('<!-- 協作方式結束 -->', '改動\n<!-- 協作方式結束 -->'),
                 'managed_problems()', '「協作方式」與部署範本不同'),
                (saved[readme] + '\n見範本說明第 3.11 節及 Q49。\n',
                 'reference_problems(files)', '引用未部署')):
            write_lf(readme, body)
            case(reason, 2, reason)
            write_lf(checker, saved[checker].replace('structure += ' + function, 'structure += []'))
            case('停用後：' + reason, 0)
            write_lf(checker, saved[checker])
        write_lf(readme, saved[readme])
        glossary.unlink()
        case('缺必備檔', 2, '缺必備的 docs/glossary.md')
        write_lf(glossary, glossary_text)
        write_lf(hist, saved[hist].replace('## 前提變更', '## 其他', 1))
        case('缺段落標題', 2, '缺段落標題「## 前提變更」')
        write_lf(hist, saved[hist])
        write_lf(readme, saved[readme].replace('## 開發與驗證', '## 成果在哪、怎麼確認', 1))
        case('擇一的標題用另一種寫法', 0)
        write_lf(readme, saved[readme])
        write_lf(extra[0], '# 新文件\n\n> 最後更新：2026-12-08\n')
        case('沒列進索引的文件', 2, 'docs/new.md 沒出現在')
        write_lf(arch, saved[arch] + '\n| 新的事 | [docs/new.md](docs/new.md) |\n')
        case('列進索引但文件指南沒有它', 2, 'docs/new.md 是專案自己的文件')
        write_lf(guide_file, guide('docs/new.md').replace('- **誰能寫**：AI\n', '', 1))
        case('文件指南那一節缺一欄', 2, '缺「誰能寫」一欄')
        write_lf(guide_file, guide('docs/new.md'))
        case('列進索引與文件指南後', 0)
        extra[1].parent.mkdir(parents=True, exist_ok=True)
        write_lf(extra[1], '# 筆記\n\n> 最後更新：2026-12-08\n')
        write_lf(arch, saved[arch] + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        write_lf(guide_file, guide('docs/new.md', 'docs/notes/'))
        case('所在資料夾列進索引與文件指南', 0)
        extra[2].parent.mkdir(parents=True, exist_ok=True)
        write_lf(extra[2], '# 舊\n')
        case('封存區的文件不算孤兒', 0)
        body = saved[arch].replace('## 資料流', '| `missing-dir/` | 不存在的 | x | x |\n\n## 資料流', 1)
        write_lf(arch, body + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('專案本體列了不存在的路徑', 2, '專案本體」列了 missing-dir/')
        write_lf(arch, body.replace('`missing-dir/`', '`tools/`') + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('專案本體列了存在的路徑', 0)
        # 條件式文件：照最小骨架建檔就放行，不必另寫「專案文件」一節；缺段落標題才擋。
        write_lf(arch, saved[arch])
        write_lf(guide_file, saved[guide_file])
        for f in extra[:3]:
            f.unlink()
        decisions, reason = filled_decision(kit)
        write_lf(reasons_file, saved[reasons_file] + '\n' + reason)
        write_lf(extra[3], decisions)
        case('照最小骨架建的決策文件', 0)
        write_lf(reasons_file, saved[reasons_file])
        write_lf(extra[3], decisions.split('## 生效中的決策')[0])
        case('決策文件缺段落標題', 2, 'docs/decisions.md 缺段落標題「## 生效中的決策」')
        write_lf(checker, saved[checker].replace('{**REQUIRED_HEADINGS, **CONDITIONAL_DOCS}', 'REQUIRED_HEADINGS'))
        case('停用條件式文件的標題核對後同一反例', 0)
        write_lf(checker, saved[checker])
        extra[3].unlink()
        write_lf(extra[0], '# 新文件\n\n> 最後更新：2026-12-08\n')
        write_lf(extra[1], '# 筆記\n\n> 最後更新：2026-12-08\n')
        # F29：停用這項，同一個孤兒文件的報告要消失。
        write_lf(arch, saved[arch])
        write_lf(guide_file, saved[guide_file])
        write_lf(checker, saved[checker].replace('structure = check_structure(files)', 'structure = []'))
        case('停用第 11 項後同一反例', 0)
        write_lf(checker, saved[checker].replace('    return bad + guide_problems(files)', '    return bad', 1))
        write_lf(arch, saved[arch] + '\n| 新的事 | [docs/new.md](docs/new.md) |\n| 筆記 | `docs/notes/` |\n')
        case('停用文件指南那一半後同一反例', 0)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        write_lf(glossary, glossary_text)
        for f in extra:
            f.unlink(missing_ok=True)
        for d in (dest / 'docs/notes', dest / 'archive'):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        git(['add', '-A'], dest)
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    gap = '；結構表標必備、範本還沒裝的：%s（不列進必備路徑，不然新裝的專案一跑就不過）' % '、'.join(not_installed) \
        if not_installed else ''
    record('OK', title, '部署的 check_system 第 11 項：必備路徑 %d 個等於結構表的必備（資料夾展開）、段落標題 %d 份與範本一致、條件式文件 %d 份與結構表和最小骨架一致；'
           '%d 個情境（缺檔、缺標題、孤兒文件、文件指南沒有它的一節或缺一欄、專案本體不存在的路徑擋下；擇一標題、'
           '列進索引與文件指南、資料夾列進索引、封存區、存在的路徑放行），停用後同一反例不再報出（整項與文件指南那一半各停一次）'
           '；另查暫存必備檔、產生區段與未部署引用%s'
           % (len(required), len(headings), len(conditional), len(cases), gap))
    return True


def step_deployed_recipes(dest):
    """部署的 check_system 第 12 項（操作食譜與指標的格式），以及本 repo 自己的食譜。

    範本說明第 2 節「專案操作食譜」的機械檢查：frontmatter、name 等於目錄名、入口字元上限、
    四個段落（入口或子檔）、指標指向的權威版存在且 name／description 相同、指標只放連結與一句提醒。
    在部署的骨架上跑正反情境，最後停用這項，同一個反例的報告要消失（F29）。
    """
    title = '操作食譜格式'
    problems = []
    import ast
    consts = {}
    for node in ast.parse(read_lf(ROOT / 'src/kit/files/tools/check_system.py.tmpl')).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ('RECIPE_HEADINGS', 'RECIPE_MAX_CHARS'):
            consts[node.targets[0].id] = ast.literal_eval(node.value)
    kit = kit_text()
    sample = re.search(r'(?ms)^### 3\.21 .*?^````markdown\n(.*?)^````', kit)
    want = [l for l in (sample.group(1) if sample else '').split('\n') if l.startswith('## ')]
    if list(consts.get('RECIPE_HEADINGS', ())) != want:
        problems.append('RECIPE_HEADINGS %s 跟範本說明 3.21 食譜範本的段落 %s 不同' % (consts.get('RECIPE_HEADINGS'), want))
    if '入口最多 %s 字元' % consts.get('RECIPE_MAX_CHARS') not in kit:
        problems.append('RECIPE_MAX_CHARS=%s 跟範本說明「專案操作食譜」寫的入口上限不同' % consts.get('RECIPE_MAX_CHARS'))
    checker = dest / 'tools/check_system.py'
    arch = dest / 'ARCHITECTURE.md'
    handoff_pointer = dest / '.agents/skills/handoff/SKILL.md'
    saved = {f: read_lf(f) for f in (checker, arch, handoff_pointer)}
    recipe = dest / '.claude/skills/deploy'
    pointer = dest / '.agents/skills/deploy'
    desc = 'description: 部署到正式機時讀。涵蓋 deploy.sh、回滾。'
    good = ('---\nname: deploy\n%s\n---\n\n# 部署\n\n## 什麼時候用\n\n部署時。\n\n## 步驟\n\n1. 跑 deploy.sh。\n\n'
            '## 坑\n\n- 無。\n\n## 做完怎麼確認\n\n看健康檢查。\n' % desc)
    point = ('---\nname: deploy\n%s\n---\n\n# 本檔只是指標，請讀權威版\n\n'
             '**權威版：[`.claude/skills/deploy/SKILL.md`](../../../.claude/skills/deploy/SKILL.md)**\n\n'
             '請勿在此複製內容，修改請直接寫進權威版。\n' % desc)
    cases = []

    def put(folder, name, text):
        folder.mkdir(parents=True, exist_ok=True)
        write_lf(folder / name, text)

    def case(name, want_rc, want_in=None):
        git(['add', '-A'], dest)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=dest)
        cases.append(name)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout):
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-160:]))
    try:
        case('部署原樣（沒有食譜，handoff skill 不算食譜，它的指標合格）', 0, '[recipes] 操作食譜與指標的格式合格')
        write_lf(handoff_pointer, saved[handoff_pointer].replace('description: ', 'description: 舊的說明 ', 1))
        case('handoff 指標的 description 跟權威版不同', 2, '.agents/skills/handoff/SKILL.md 的 description 跟權威版')
        write_lf(handoff_pointer, saved[handoff_pointer])
        write_lf(arch, saved[arch] + '\n| 部署 | `.claude/skills/deploy/`、`.agents/skills/deploy/` |\n')
        put(recipe, 'SKILL.md', good)
        put(pointer, 'SKILL.md', point)
        case('合格的食譜與指標', 0)
        put(recipe, 'SKILL.md', good.replace('name: deploy', 'name: ship'))
        case('name 跟目錄名不同', 2, '跟目錄名 deploy 不同')
        put(recipe, 'SKILL.md', good.replace(desc + '\n', ''))
        case('缺 description', 2, '缺 description')
        put(recipe, 'SKILL.md', good.replace('## 坑\n\n- 無。\n\n', ''))
        case('缺段落', 2, '缺段落「## 坑」')
        put(recipe, 'more.md', '# 細節\n\n## 坑\n\n- 無。\n')
        case('段落寫在同目錄子檔', 0)
        (recipe / 'more.md').unlink()
        put(recipe, 'SKILL.md', good + '\n' + '步' * 6000 + '\n')
        case('入口超過字元上限', 2, '超過入口上限 6000')
        put(recipe, 'SKILL.md', good)
        put(pointer, 'SKILL.md', point.replace('回滾。', '回滾與重啟。'))
        case('指標的 description 跟權威版不同', 2, 'description 跟權威版')
        put(pointer, 'SKILL.md', point + '\n## 步驟\n\n1. 跑 deploy.sh。\n')
        case('指標複製了段落', 2, '是指標卻有段落標題')
        put(pointer, 'SKILL.md', point + '\n這是多餘的理由。\n')
        case('指標夾帶理由', 2, '指標只放權威版連結')
        put(pointer, 'SKILL.md', point.split('請勿在此')[0])
        case('指標缺提醒', 2, '指標只放權威版連結')
        # 不用 Markdown 連結：權威版刪了，連結會讓第 1 項（死連結）也報，停用證明就分不出是誰報的。
        put(pointer, 'SKILL.md', point.replace('[`.claude/skills/deploy/SKILL.md`](../../../.claude/skills/deploy/SKILL.md)',
                                               '`.claude/skills/deploy/SKILL.md`'))
        (recipe / 'SKILL.md').unlink()
        recipe.rmdir()
        case('指標沒有權威版', 2, '權威版 .claude/skills/deploy/SKILL.md 不存在')
        # F29：停用這項，同一個反例的報告要消失。
        write_lf(checker, saved[checker].replace('recipes = check_recipes()', 'recipes = []'))
        case('停用第 12 項後同一反例', 0)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        for folder in (recipe, pointer):
            if folder.is_dir():
                shutil.rmtree(folder)
        git(['add', '-A'], dest)
    with pushd(ROOT):
        own = product_checker().check_recipes()
    problems += ['本 repo：%s' % b for b in own]
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    count = len([d for d in (ROOT / '.claude/skills').iterdir() if (d / 'SKILL.md').is_file()])
    record('OK', title, '部署的 check_system 第 12 項：段落標題與入口上限跟範本說明相同；%d 個情境（name 跟目錄不同、缺 description、缺段落、入口超過上限、'
           '指標 description 不同、指標複製段落、指標沒有權威版擋下；合格的、段落在子檔、handoff skill 放行），'
           '停用後同一反例不再報出；本 repo 的 %d 份食譜與指標合格（只查格式，不查步驟對不對）' % (len(cases), count))
    return True


def step_deployed_documents(dest, tmp):
    """部署的 check_system 第 13 項（協作文件之間）與第 8 項的 `CLAUDE.md` 恰好一行（Q65）。

    在部署的骨架上跑正反情境；歷史紀錄舊筆被改要有 commit，在骨架的複本上做。最後停用第 13 項，
    同一個反例的報告要消失（F29）。
    """
    title = '協作文件之間'
    problems, cases = [], []
    checker = dest / 'tools/check_system.py'
    files = {n: dest / n for n in ('HANDOFF.md', 'docs/rationale.md', 'CLAUDE.md', 'docs/roadmap.md')}
    saved = {f: read_lf(f) for f in list(files.values()) + [checker]}

    def case(name, want_rc, want_in=None, cwd=dest):
        git(['add', '-A'], cwd)
        r = run([sys.executable, '-X', 'utf8', 'tools/check_system.py'], cwd=cwd)
        cases.append(name)
        if r.returncode != want_rc or (want_in and want_in not in r.stdout):
            problems.append('%s：期望 exit %d%s，實得 %d（%s）'
                            % (name, want_rc, '、含「%s」' % want_in if want_in else '', r.returncode,
                               r.stdout.strip().replace('\n', ' / ')[-160:]))
    handoff = saved[files['HANDOFF.md']]
    mark = '## 懸置事項'
    orphan = saved[files['docs/rationale.md']] + '\n### 撤銷的舊規則\n\n已不適用。\n'
    decision_file = dest / 'docs/decisions.md'
    try:
        case('部署原樣', 0, '[docs]    HANDOFF 引用的項目 ID 都在路線圖')
        write_lf(files['HANDOFF.md'], handoff.replace(mark, '- 下一步接 R1。\n\n' + mark, 1))
        case('HANDOFF 提到存在的項目', 0)
        write_lf(files['HANDOFF.md'], handoff.replace(mark, '- 下一步接 R9。\n\n' + mark, 1))
        case('HANDOFF 提到不存在的項目', 2, '提到項目 R9')
        # 2026-12-14：編號欄加了刪除線、圖示或連結仍是同一個 ID；裝飾以外還有字的不算。
        roadmap = files['docs/roadmap.md']
        for shape in ('~~R9~~ ✅', '**[R9](#r9)**', '<a id="r9"></a>`R9`', '⏸️ R9'):
            write_lf(roadmap, saved[roadmap].rstrip('\n') + '\n| %s | 第九件事 | 通過 | — | P2 | 🤝 |\n' % shape)
            case('編號欄寫成 %s' % shape, 0)
        write_lf(roadmap, saved[roadmap].rstrip('\n') + '\n| R9 之後的事 | 第九件事 | 通過 | — | P2 | 🤝 |\n')
        case('編號欄還有別的字', 2, '提到項目 R9')
        write_lf(files['HANDOFF.md'], handoff)
        for body, reason in (
                (saved[roadmap] + '| **R1** | 第二件 | 通過 | — | P2 | AI |\n', 'ID 重複：R1'),
                (saved[roadmap].replace(' | 優先 |', ' | 未知欄 |'), '欄位「優先」缺少'),
                (saved[roadmap] + '| R2 | 第二件 | 通過 | — | P2 |\n', '欄位不齊')):
            write_lf(roadmap, body)
            case(reason, 2, reason)
            write_lf(checker, saved[checker].replace('bad.extend(errors)', 'pass'))
            case('停用路線圖欄位核對：' + reason, 0)
            write_lf(checker, saved[checker])
        write_lf(roadmap, saved[roadmap])
        write_lf(files['HANDOFF.md'], handoff)
        write_lf(files['docs/rationale.md'], orphan)
        case('理由檔有沒人連的段落', 2, '「撤銷的舊規則」沒有 AGENTS.md 的規則連進來')
        # 決策文件：理由寫在理由檔，由決策連過去；拿掉決策，那一段就沒人連。
        decisions, reason = filled_decision(kit_text())
        write_lf(files['docs/rationale.md'], saved[files['docs/rationale.md']] + '\n' + reason)
        case('理由檔有決策的理由、沒有決策連進來', 2, '也沒有 docs/decisions.md 的決策連進來')
        write_lf(decision_file, decisions)
        case('決策連到理由檔的段落', 0)
        for body, reason in (
                (decisions.replace('- **適用範圍**', '- 適用範圍'), '缺「適用範圍」一欄'),
                (decisions + '\n### 第二則\n\n- **決定**：x\n- **適用範圍**：x\n- **為什麼**：就是這樣\n- **出處**：x\n',
                 '「第二則」沒有連到 docs/rationale.md 的理由'),
                (decisions + '\n### 第二則\n\n- **決定**：x\n- **適用範圍**：x\n- **為什麼**：[x](rationale.md#decision-none)\n- **出處**：x\n',
                 '理由連結指不到 docs/rationale.md 裡的段落：#decision-none')):
            write_lf(decision_file, body)
            case(reason, 2, reason)
            write_lf(checker, saved[checker].replace('bad += decision_problems(', 'bad += [] and decision_problems('))
            case('停用決策文件核對：' + reason, 0)
            write_lf(checker, saved[checker])
        decision_file.unlink()
        write_lf(files['docs/rationale.md'], saved[files['docs/rationale.md']])
        write_lf(files['CLAUDE.md'], '@AGENTS.md\n\n記得先跑測試。\n')
        case('CLAUDE.md 多寫一行', 2, '要恰好是 `@AGENTS.md` 一行')
        write_lf(files['CLAUDE.md'], saved[files['CLAUDE.md']])
        # 歷史紀錄：要有 commit 才查得到，在複本上做，不動骨架本身的歷史。
        copy = tmp / 'documents-history'
        shutil.copytree(dest, copy, symlinks=True)
        hist = copy / 'docs/history.md'
        text = read_lf(hist)
        write_lf(hist, text.replace('狀態：生效。', '狀態：已取代 → 下一筆。', 1))
        git(['commit', '-qam', 'status only'], copy)
        case('舊筆只改狀態', 0, cwd=copy)
        write_lf(hist, read_lf(hist).replace('裝上共用制度', '裝上共用制度與範例', 1))
        git(['commit', '-qam', 'rewrite'], copy)
        case('舊筆被改了內容', 2, '改了舊筆', cwd=copy)
        # F29：停用第 13 項，同一個反例的報告要消失。
        write_lf(copy / 'tools/check_system.py', read_lf(copy / 'tools/check_system.py').replace(
            'docs, why = check_documents()', 'docs, why = [], []'))
        case('停用第 13 項後同一反例', 0, cwd=copy)
    finally:
        for f, text in saved.items():
            write_lf(f, text)
        decision_file.unlink(missing_ok=True)
        git(['add', '-A'], dest)
        shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        record('FAIL', title, '；'.join(problems[:4]))
        return False
    record('OK', title, '部署的 check_system 第 13 項與 CLAUDE.md 一行：%d 個情境（HANDOFF 提到不存在的項目、理由檔有沒人連的段落、決策缺欄或理由連結斷掉、'
           'CLAUDE.md 多寫一行、歷史紀錄舊筆被改了內容擋下；部署原樣、提到存在的項目、編號欄有裝飾的項目、舊筆只改狀態放行），'
           '停用後同一反例不再報出（只查 ID、連結與文字有沒有變，不查內容對不對）' % len(cases))
    return True


def step_verify_state_unfilled(dest):
    ok = True
    r = run([sys.executable, '-X', 'utf8', 'tools/verify_state.py'], cwd=dest)
    if r.returncode == 1 and 'NOT_CONFIGURED' in r.stdout and '判定：未驗證' in r.stdout:
        record('OK', 'verify_state.py', '未填檢查項時印 NOT_CONFIGURED、判定未驗證、exit 1')
    else:
        record('FAIL', 'verify_state.py', f'exit {r.returncode}：{r.stdout.strip()[:120]}')
        ok = False
    return ok


def deployment_order_problems(skill, readme):
    """本機驗收、首次提交、發布的順序（2026-11-18 起在 mode-0.md 的 0-5，決策書 v3 Q49）。

    範本第 4 節的指令搬進了 skill：安裝後由 agent 做，範本不在專案裡。
    """
    bad = []
    section = skill.split('### 0-5 ', 1)[-1].split('### 0-6 ', 1)[0] if '### 0-5 ' in skill else ''
    sequence = ('本機驗收後才首次發布', '`.gitignore` 必須先就位再 `git add`', 'git add <路徑>',
                'git check-ignore', 'tools/check_system.py', 'git commit -m', 'gh repo create')
    positions = [section.find(token) for token in sequence]
    if any(i < 0 for i in positions) or positions != sorted(positions):
        bad.append('本機驗收／首次提交／發布順序缺失或反轉')
    told = section.replace('不用 `git add .` 或 `git add -A`', '')
    if 'git add .' in told or 'git add -A' in told:
        bad.append('0-5 叫人整批 git add')
    if 'bootstrap.py' not in readme or '本機驗收' not in readme:
        bad.append('README 入口沒指向 bootstrap.py 或沒要求先本機驗收')
    return bad


def deployment_index_problems(work, paths):
    bad = []
    for path in paths:
        if git(['check-ignore', '--no-index', '-q', '--', path], work).returncode:
            bad.append('未忽略 ' + path)
        if git(['ls-files', '--', path], work).stdout.strip():
            bad.append('已進索引 ' + path)
    return bad


def step_deployment_lifecycle(tmp):
    work, remote, clone = (tmp / n for n in ('deploy-life', 'deploy-origin.git', 'deploy-clone'))
    extract(work)
    # manifest 是訪談輸入與預期的單一 fixture，全部是假資料，不需要外部帳戶。
    manifest = dict(ANSWERS, SECRETS='`credentials/odd-session.fixture`、`keys/測試 key.fixture`',
                    RUNTIME_DIRS='`run outputs/`')
    if not step_fill(work, manifest, report=False):
        record('FAIL', '部署生命週期', '訪談替換失敗')
        return
    paths = ['credentials/odd-session.fixture', 'keys/測試 key.fixture', 'run outputs/state.fixture']
    for name in paths:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        write_lf(path, 'synthetic deployment fixture only\n')
    def must(args, cwd=None):
        r = run(args, cwd=cwd)
        if r.returncode:
            raise RuntimeError('deployment fixture: ' + r.stderr + r.stdout)
        return r
    must(['git', 'init', '-q', '-b', 'main', str(work)])
    must(['git', 'add', '.'], work)
    kit = kit_text()
    skill = skill_text(work)
    bad = deployment_order_problems(skill, read_lf(ROOT / 'README.md'))
    for invalid in (' !fixture', '` !fixture`'):
        try:
            ignore_rules(invalid)
        except ValueError:
            pass
        else:
            bad.append('反向納入祕密的 ignore 輸入未拒絕')
    must([sys.executable, '-X', 'utf8', 'tools/check_system.py'], work)
    state = run([sys.executable, '-X', 'utf8', 'tools/verify_state.py'], cwd=work)
    if state.returncode != 1 or 'NOT_CONFIGURED' not in state.stdout:
        bad.append('未填服務狀態未明列為未驗證（exit %d）' % state.returncode)
    bad.extend(deployment_index_problems(work, paths))
    # 移除自訂 ignore 規則和執行位元，儀器都必須真的擋得住。
    ignore = read_lf(work / '.gitignore')
    write_lf(work / '.gitignore', ignore.replace(ignore_rules(manifest['SECRETS']), '').replace(ignore_rules(manifest['RUNTIME_DIRS']), ''))
    if not any('未忽略' in s for s in deployment_index_problems(work, paths)):
        bad.append('負向測試未抓到自訂 ignore 缺失')
    write_lf(work / '.gitignore', ignore)
    for token in ('git check-ignore', '### 0-5 ', 'gh repo create'):
        if not deployment_order_problems(skill.replace(token, '移除門檻', 1), read_lf(ROOT / 'README.md')):
            bad.append('順序負向測試未擋 ' + token)
    if not deployment_order_problems(skill.replace('git add <路徑>', 'git add .', 1), read_lf(ROOT / 'README.md')):
        bad.append('順序負向測試未擋整批 git add')
    if bad:
        record('FAIL', '部署生命週期', '；'.join(bad))
        return
    must(['git', 'commit', '-qm', 'bootstrap verified locally'], work)
    must(['git', 'init', '-q', '--bare', str(remote)])
    must(['git', 'remote', 'add', 'origin', str(remote)], work)
    must(['git', 'push', '-qu', 'origin', 'main'], work)
    must(['git', 'clone', '-q', '-b', 'main', str(remote), str(clone)])
    if git(['ls-tree', '-r', '--name-only', 'HEAD', '--', *paths], clone).stdout.strip():
        bad.append('初次 commit 含假憑證或運行資料')
    # clone 後仍驗索引與開場 hook；不呼叫模型、不測外部工具注入。
    bad.extend(deployment_index_problems(clone, paths))
    bash = find_bash()
    if not bash:
        record('SKIP', '部署生命週期', '缺少 Git Bash，無法驗 clone 後執行開場 hook')
        return
    r = run([bash, '.bootstrap/hooks/git-freshness.sh'], cwd=clone,
            env=tool_env(BOOTSTRAP_VERSION_CHECK='off'))
    if r.returncode or '[facts]' not in r.stdout:
        bad.append('clone 後開場 hook 執行失敗')
    record('FAIL' if bad else 'OK', '部署生命週期', '；'.join(bad) if bad else
           '自訂憑證／空白中文路徑 ignore；本機驗收→首 commit→local bare push→clone，clone 後開場 hook 印出 [facts]；5 個負向測試，未呼叫模型或 GitHub（Antigravity wrapper 的 100755 兩項 2026-11-13 隨 v3 D8 移除）')
