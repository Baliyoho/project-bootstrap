#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 協作專案管理骨架的安裝程式（v2027-01-02）。

用法：
  python3 bootstrap.py --target <專案資料夾>            # 安裝：程式會問訪談題目
  python3 bootstrap.py --target <專案資料夾> --answers answers.json --non-interactive
  python3 bootstrap.py update --target <專案資料夾>     # 更新預演；加 --write 才寫入

只用 Python 標準函式庫，需要 Python 3.12 以上；只寫本機檔案，不碰網路、不推送。
已存在的同名檔一律不覆寫，新內容寫到旁邊的 <路徑>.bootstrap-new。
"""
# 產物，不要手改：由 project-bootstrap 的 tools/build_kit.py 從 src/kit/、
# src/project_bootstrap/installer.py 與 tools/sync_project.py 產生（需求決策書 v3 Q49）。
import copy
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

# Python 版本下限看 pyproject.toml 的 requires-python（決策書 v3 Q49）。在 main() 裡擋，
# 不在 import 時擋：sync_project.py 與測試在較舊的 Python 上也要能 import 本模組。
MIN_PY = (3, 12)

ANSWERS_FILE = '.bootstrap/answers.json'
SIDECAR = '.bootstrap-new'
PENDING = '<部署後填>'
PLACEHOLDER_RE = re.compile(r'\{\{([A-Z][A-Z0-9_]{1,40})\}\}')
# 清單型的答案：Markdown 裡寫成反引號清單，`.gitignore` 裡每行一個 pattern。
LIST_KEYS = ('SECRETS', 'RUNTIME_DIRS', 'STACK_DIRS')
IGNORE_KEYS = ('SECRETS', 'RUNTIME_DIRS')
# 答案檔會進 Git，所以答案裡不得有祕密。只擋常見的金鑰樣式；擋不到的格式仍靠人。
SECRET_PATTERNS = (
    re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----'),
    re.compile(r'\b(?:sk|rk|pk)-[A-Za-z0-9_-]{20,}'),
    re.compile(r'\bgh[pousr]_[A-Za-z0-9]{20,}'),
    re.compile(r'\bgithub_pat_[A-Za-z0-9_]{20,}'),
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
    re.compile(r'\bxox[abposr]-[A-Za-z0-9-]{10,}'),
    re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b'),
    re.compile(r'[A-Za-z0-9+/_=-]{40,}'),
)

# 訪談題目（範本第 1 節的表）。judgment=True 的題目有判斷空間，程式只記下使用者的
# 原話；留空或怎麼落實，列進安裝後 agent 的第一批工作。
QUESTIONS = (
    {'key': 'PROJECT_NAME', 'prompt': '專案名稱', 'default': 'folder', 'required': True},
    {'key': 'ONELINER', 'prompt': '一句話說明它是什麼、給誰用（可留空，之後由 agent 補）'},
    {'key': 'GH_OWNER', 'prompt': 'GitHub 帳號或組織（可留空，建 repo 前由 agent 問你）'},
    {'key': 'GH_REPO', 'prompt': 'GitHub repo 名', 'default': 'folder', 'required': True},
    {'key': 'GH_VISIBILITY', 'prompt': 'repo 公開或私有（private／public）', 'default': 'private',
     'required': True, 'choices': ('private', 'public')},
    {'key': 'LANG', 'prompt': '跟 AI 溝通的語言', 'default': '繁體中文', 'required': True},
    {'key': 'TZ', 'prompt': '時區（IANA 名稱，例如 Asia/Taipei）', 'default': 'tz', 'required': True},
    {'key': 'SECRETS', 'prompt': '絕不進 Git 的憑證檔，用逗號分隔', 'default': '.env', 'required': True,
     'list': True},
    {'key': 'RUNTIME_DIRS', 'prompt': '絕不進 Git 的運行／資料目錄，用逗號分隔（可留空）', 'list': True},
    {'key': 'STACK_DIRS', 'prompt': '專案主要程式目錄，用逗號分隔（可留空）', 'list': True},
    {'key': 'VERIFY_TARGETS', 'prompt': '「一鍵驗證」該查什麼（可留空；由 agent 寫進 verify_state.py）',
     'judgment': True},
    {'key': 'FORBIDDEN_OPS', 'prompt': '有沒有已知「絕對不能做」的操作（可留空；由 agent 寫成 AGENTS.md 的規則）',
     'judgment': True},
)
KEYS = tuple(q['key'] for q in QUESTIONS) + ('TODAY',)


class InstallError(Exception):
    pass


# ── 範本與答案 ──────────────────────────────────────────────────

def load_kit(source):
    """開發用：從 src/kit/ 讀出跟 bootstrap.py 內嵌的同一份資料。"""
    source = pathlib.Path(source)
    templates = {}
    for path in sorted((source / 'files').rglob('*')):
        if path.is_file():
            rel = path.relative_to(source / 'files').as_posix()
            if not rel.endswith('.tmpl'):
                raise InstallError('範本少了 .tmpl：' + rel)
            with open(path, encoding='utf-8', newline='') as fh:
                templates[rel[:-len('.tmpl')]] = fh.read().replace('\r\n', '\n')
    owners = json.loads((source / 'owners.json').read_text(encoding='utf-8'))['files']
    return {'version': kit_version(templates), 'owners': owners, 'templates': templates}


def kit_version(templates):
    """骨架版本取自 AGENTS.md 共用制度開始標記；驗證器另外釘住它跟 VERSION 相同。"""
    match = re.search(r'共用制度開始 source: src/kit v([0-9][0-9.-]*)', templates.get('AGENTS.md', ''))
    if not match:
        raise InstallError('AGENTS.md 範本沒有共用制度的版本標記')
    return match.group(1)


def split_list(value):
    """答案裡的路徑清單。有反引號就取反引號內，否則以逗號、頓號或換行分隔。"""
    value = value or ''
    items = re.findall(r'`([^`]+)`', value) or re.split(r'[,，、\n]', value)
    return [i.strip() for i in items if i.strip()]


def secret_problems(answers):
    bad = []
    for key, value in sorted(answers.items()):
        for pattern in SECRET_PATTERNS:
            if isinstance(value, str) and pattern.search(value):
                bad.append('%s 看起來含金鑰或權杖，答案檔會進 Git，不收' % key)
                break
    return bad


def check_answers(answers):
    """缺題、多題、清單格式與祕密。回傳問題清單；空的才可以寫檔。"""
    bad = ['不認得的題目 %s' % k for k in sorted(set(answers) - set(KEYS))]
    for q in QUESTIONS:
        value = answers.get(q['key'], '')
        if not isinstance(value, str):
            bad.append('%s 必須是字串' % q['key'])
            continue
        if q.get('required') and not value.strip():
            bad.append('%s 必填' % q['key'])
        if q.get('choices') and value and value not in q['choices']:
            bad.append('%s 只能是 %s' % (q['key'], '／'.join(q['choices'])))
        if q.get('list'):
            for item in split_list(value):
                if item.startswith('!') or '`' in item:
                    bad.append('%s 的「%s」不能用 ! 反向納入或含反引號' % (q['key'], item))
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', answers.get('TODAY', '')):
        bad.append('TODAY 要是 YYYY-MM-DD')
    return bad + secret_problems(answers)


def blank_keys(answers):
    """留空、要由 agent 補的題目（必填題不會留空）。"""
    return [q['key'] for q in QUESTIONS if not q.get('required') and not answers.get(q['key'], '').strip()]


def render(rel, text, answers):
    """換掉一個範本的佔位符。範本用到訪談沒有的題目就停，不猜。"""
    def sub(match):
        key = match.group(1)
        if key not in answers:
            raise InstallError('%s 用到訪談沒有的佔位符 %s' % (rel, key))
        value = answers[key]
        if key in LIST_KEYS:
            items = split_list(value)
            if rel == '.gitignore' and key in IGNORE_KEYS:
                return '\n'.join(items) if items else '# （%s 尚未指定，見 HANDOFF.md）' % key
            return '、'.join('`%s`' % i for i in items) if items else PENDING
        return value.strip() or PENDING
    return PLACEHOLDER_RE.sub(sub, text)


# ── 換行與雜湊 ──────────────────────────────────────────────────

def eol_rules(gitattributes):
    rules = []
    for line in gitattributes.split('\n'):
        parts = line.split()
        if not parts or parts[0].startswith('#'):
            continue
        for attr in parts[1:]:
            if attr.startswith('eol='):
                rules.append((parts[0], attr[4:]))
    return rules


def eol_for(rel, rules):
    """依 .gitattributes 決定寫檔的換行；最後一條符合的規則勝出，跟 Git 一樣。"""
    eol = 'lf'
    for pattern, value in rules:
        subject = rel if '/' in pattern else rel.rsplit('/', 1)[-1]
        if fnmatch.fnmatchcase(subject, pattern):
            eol = value
    return eol


def encode(text, eol):
    text = text.replace('\r\n', '\n')
    if eol == 'crlf':
        text = text.replace('\n', '\r\n')
    return text.encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_bytes(path, data, executable=False):
    """先寫同目錄暫存檔再換名：中斷時不會留下半個檔。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(data)
        if os.name == 'posix':
            # mkstemp 開出來是 0600；照一般建檔的 umask 給權限，hook 另加執行位元。
            mask = os.umask(0)
            os.umask(mask)
            os.chmod(tmp, (0o777 if executable else 0o666) & ~mask)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def hash_problems(target, expected):
    """寫完逐檔讀回來比對。expected 是 {相對路徑: 位元組}。"""
    bad = []
    for rel, data in expected.items():
        try:
            got = (target / rel).read_bytes()
        except OSError as e:
            bad.append('%s 讀不回來：%s' % (rel, e))
            continue
        if digest(got) != digest(data):
            bad.append('%s 雜湊不符（寫入 %s，讀回 %s）' % (rel, digest(data)[:12], digest(got)[:12]))
    return bad


# ── 安裝 ────────────────────────────────────────────────────────

def install_order(kit):
    """`.gitignore` 先寫：之後任何人 git add，祕密規則都已就位。HANDOFF 最後寫。"""
    rels = sorted(kit['templates'])
    first = [r for r in ('.gitignore', '.gitattributes') if r in rels]
    last = [r for r in ('HANDOFF.md',) if r in rels]
    return first + [r for r in rels if r not in first and r not in last] + last


def target_problems(target):
    """不能裝的位置與已經裝過的資料夾。"""
    home = pathlib.Path.home().resolve()
    resolved = target.resolve()
    if resolved == home or resolved == pathlib.Path(resolved.anchor) or resolved.parent == home and resolved.name in ('Desktop', 'Documents', 'Downloads'):
        return ['%s 是家目錄、磁碟根目錄或大目錄，請先建一個專案資料夾' % target]
    if target.exists() and not target.is_dir():
        return ['%s 不是資料夾' % target]
    if (target / ANSWERS_FILE).exists() or (target / '.claude/skills/handoff/SKILL.md').exists():
        return ['%s 已經裝過骨架；要更新跑 `bootstrap.py update`，要接手走 handoff 的模式 A' % target]
    leftovers = sorted(p.relative_to(target).as_posix() for p in target.rglob('*' + SIDECAR)) if target.exists() else []
    if leftovers:
        return ['上一次安裝留下的 %s 還在：%s；先處理掉再裝' % (SIDECAR, '、'.join(leftovers))]
    return []


def first_tasks(conflicts, blanks, answers):
    """安裝後 agent 的第一批工作，照決策書 v3 Q49 的順序。"""
    tasks = ['補寫 `ARCHITECTURE.md` 的「專案本體」、`README.md` 與 `docs/roadmap.md`，照實寫；'
             '還沒有程式碼就寫「尚未有程式碼」。']
    tasks.append('核對專用規則 1、2，在 `docs/rationale.md` 的對應段落補入實際理由與日期。'
                 '驗收時逐段檢查：空白或仍有「部署後填」就列為未完成，已有理由的保留，不編造事故。')
    hint = answers.get('VERIFY_TARGETS', '').strip()
    tasks.append('填 `tools/verify_state.py` 要查證的項目（%s）。'
                 % ('訪談的答案：「%s」' % hint if hint else '訪談沒有答案，先問使用者'))
    if conflicts:
        tasks.append('合併 %s 衝突檔：%s。安裝程式沒有覆寫原檔，新內容在旁邊；照 mode-0 的 0-4 合進原檔後刪掉 `%s`。'
                     % (SIDECAR, '、'.join('`%s`' % r for r in conflicts), SIDECAR))
    asks = [k for k in blanks if k not in ('VERIFY_TARGETS', 'FORBIDDEN_OPS')]
    forbidden = answers.get('FORBIDDEN_OPS', '').strip()
    if asks or not forbidden:
        tasks.append('回答訪談中留空的題目：%s。答案寫回 `%s`，檔案裡的 `%s` 換成實際值。'
                     % ('、'.join(asks + ([] if forbidden else ['FORBIDDEN_OPS（絕對不能做的操作）'])) ,
                        ANSWERS_FILE, PENDING))
    if forbidden:
        tasks.append('把訪談說的「絕對不能做」寫成 `AGENTS.md` 的專用規則（接著專用規則的編號），結尾附連到 `docs/rationale.md` 錨點的理由連結，理由與日期寫進那份：「%s」。' % forbidden)
    tasks.append('建 GitHub repo（owner／repo 名與 public／private 先問使用者確認）、照 mode-0 的 0-5 '
                 '本機驗收後首次推送，再跑 0-6 的遠端與工具驗收並回報。')
    return tasks


def handoff_text(template, written, conflicts, blanks, answers, now):
    """HANDOFF.md：「工作中」是「無（已交棒）」，下一步列第一批工作，從模式 0 的 0-4 繼續。"""
    text = template.replace('HH:MM', now.strftime('%H:%M'), 1)
    lines = text.split('\n')
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith('## 未完成'))
    except StopIteration:
        raise InstallError('HANDOFF.md 範本沒有「## 未完成」一節')
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    body = ['', '安裝後的第一批工作，做法在 `.bootstrap/handoff/mode-0.md`：', '']
    body += ['%d. %s' % (n, t) for n, t in enumerate(first_tasks(conflicts, blanks, answers), 1)]
    if '**工作中**：無（已交棒）' not in text:
        raise InstallError('HANDOFF.md 範本的「工作中」不是「無（已交棒）」')
    return '\n'.join(lines[:start + 1] + body + [''] + lines[end:])


def plan_install(target, kit, answers, now, lib=None):
    """算出要寫的檔：{寫到哪: (位元組, 範本路徑)}，與衝突清單。不寫任何東西。"""
    rules = eol_rules(kit['templates'].get('.gitattributes', ''))
    rendered = {rel: render(rel, kit['templates'][rel], answers) for rel in install_order(kit)}
    conflicts = [rel for rel in rendered if (target / rel).exists() or (target / rel).is_symlink()]
    if (target / ANSWERS_FILE).exists():
        conflicts.append(ANSWERS_FILE)
    blanks = blank_keys(answers)
    rendered['HANDOFF.md'] = handoff_text(rendered['HANDOFF.md'], rendered, conflicts, blanks, answers, now)
    # 已經有同名檔的寫到旁邊，專案那一份不是我們寫的，不記。
    written = {} if lib is None else {rel: lib.owned_digest(rel, text) for rel, text in rendered.items()
                                      if rel not in conflicts}
    rendered[ANSWERS_FILE] = answers_text(kit, answers, written)
    writes = {}
    for rel, text in rendered.items():
        dest = rel + SIDECAR if rel in conflicts else rel
        writes[dest] = (encode(text, eol_for(rel, rules)), rel)
    return writes, conflicts, blanks


def answers_text(kit, answers, written):
    data = {'schema': 1, 'kit_version': kit['version'],
            'answers': {k: answers.get(k, '') for k in KEYS},
            'written': {rel: d for rel, d in sorted(written.items()) if d}}
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def git_init(target, enabled=True):
    """只在不屬於任何 Git 工作樹時 `git init -b main`；不 add、不 commit、不碰網路。"""
    if not enabled:
        return 'skip   git init（--no-git-init）'
    git = shutil.which('git')
    if not git:
        return 'skip   git init（找不到 git；agent 首次發布前再做）'
    inside = subprocess.run([git, '-C', str(target), 'rev-parse', '--is-inside-work-tree'],
                            capture_output=True, text=True)
    if inside.returncode == 0 and inside.stdout.strip() == 'true':
        return 'skip   git init（已經在 Git 工作樹裡）'
    done = subprocess.run([git, 'init', '-q', '-b', 'main', str(target)], capture_output=True, text=True)
    if done.returncode:
        done = subprocess.run([git, 'init', '-q', str(target)], capture_output=True, text=True)
        if done.returncode == 0:
            subprocess.run([git, '-C', str(target), 'symbolic-ref', 'HEAD', 'refs/heads/main'],
                           capture_output=True, text=True)
    if done.returncode:
        return 'FAIL   git init：%s' % (done.stderr.strip() or done.stdout.strip())
    return 'ok     git init（main，沒有 add、沒有 commit）'


def install(target, kit, answers, now=None, init_git=True, out=print, lib=None):
    """寫檔、逐檔比對雜湊、必要時 git init。回傳 exit code。"""
    target = pathlib.Path(target)
    now = now or datetime.datetime.now()
    problems = target_problems(target) + check_answers(answers)
    if problems:
        for p in problems:
            out('FAIL   ' + p)
        return 2
    try:
        writes, conflicts, blanks = plan_install(target, kit, answers, now, lib)
    except InstallError as e:
        out('FAIL   ' + str(e))
        return 2
    executable = {rel for rel in kit['templates'] if rel.endswith('.sh')}
    written = []
    for dest, (data, rel) in writes.items():
        try:
            write_bytes(target / dest, data, executable=rel in executable)
        except OSError as e:
            # 寫到一半失敗不回滾：刪檔比留檔危險，改成講清楚寫了哪些，讓人決定。
            out('FAIL   %s 寫入失敗：%s；已寫入 %s' % (dest, e.strerror or e, '、'.join(written) or '無'))
            out('       排除原因（權限、磁碟空間）後，刪掉上面已寫入的檔再重裝；重裝會拒絕已有骨架的資料夾')
            return 2
        written.append(dest)
        out(('SIDE   %s（%s 已存在，沒覆寫）' % (dest, rel)) if dest != rel else 'write  ' + dest)
    bad = hash_problems(target, {dest: data for dest, (data, rel) in writes.items()})
    for p in bad:
        out('FAIL   ' + p)
    note = git_init(target, init_git)
    out(note)
    out('')
    out('骨架 v%s 已寫入 %d 個檔%s；逐檔雜湊%s。' % (
        kit['version'], len(writes), '，%d 個衝突寫成 %s' % (len(conflicts), SIDECAR) if conflicts else '',
        '有 %d 個不符' % len(bad) if bad else '全部相符'))
    if not bad and not note.startswith('FAIL'):
        first = 'HANDOFF.md' + (SIDECAR if 'HANDOFF.md' in conflicts else '')
        mode = '.bootstrap/handoff/mode-0.md'
        if mode in conflicts:
            mode += SIDECAR
        out('下一步：在這個資料夾開 Claude Code、Codex 或 Antigravity，說「請繼續首次建制，讀 %s，從 0-4 處理 %s 的第一批工作」。'
            % (mode, first))
    return 1 if bad or note.startswith('FAIL') else 0


# ── 訪談 ────────────────────────────────────────────────────────

def detect_tz():
    zone = os.environ.get('TZ', '')
    if '/' in zone:
        return zone.lstrip(':')
    try:
        real = os.path.realpath('/etc/localtime')
    except OSError:
        return ''
    return real.split('zoneinfo/', 1)[1] if 'zoneinfo/' in real else ''


def defaults(target):
    folder = pathlib.Path(target).resolve().name
    return {'folder': folder, 'tz': detect_tz()}


def interview(target, preset, interactive=True, ask=input, out=print):
    """題目一次問完。preset（答案檔與 --set）有值的題目不再問。"""
    base = defaults(target)
    answers = {'TODAY': preset.get('TODAY') or datetime.date.today().isoformat()}
    for q in QUESTIONS:
        key = q['key']
        default = q.get('default', '')
        default = base.get(default, default) if default in base else default
        if key in preset:
            answers[key] = preset[key]
            continue
        if not interactive:
            answers[key] = default
            continue
        while True:
            shown = ' [%s]' % default if default else ''
            value = ask('%s%s：' % (q['prompt'], shown)).strip() or default
            probe = dict(answers, **{key: value})
            errors = [e for e in check_answers(probe) if e.startswith(key)]
            if not errors:
                answers[key] = value
                break
            out('  ' + '；'.join(errors))
    return answers


def read_preset(path, pairs):
    preset = {}
    if path:
        data = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
        preset.update(data.get('answers', data) if isinstance(data, dict) else {})
    for pair in pairs or ():
        if '=' not in pair:
            raise InstallError('--set 要寫成 KEY=VALUE：' + pair)
        key, value = pair.split('=', 1)
        preset[key.strip()] = value
    unknown = sorted(set(preset) - set(KEYS))
    if unknown:
        raise InstallError('不認得的題目：' + '、'.join(unknown))
    return {k: str(v) for k, v in preset.items()}


# ── 更新 ────────────────────────────────────────────────────────

def missing_files(target, kit, plan):
    """範本有、專案沒有，而且這次計畫也不會寫或搬過去的檔。"""
    coming = {path for path, _, _ in plan.writes} | {new for _, new, _ in plan.moves}
    return [rel for rel in sorted(kit['templates'])
            if not (target / rel).exists() and target / rel not in coming]


def edited_shared(target, plan, lib, written):
    """這次會換掉的共用部分 → (跟上次寫入的不同, 沒有上次紀錄)。只提示，不擋（F18b）。"""
    edited, unknown = [], []
    for _, text, rel in plan.writes:
        current = lib.project_read(target, plan, rel)
        mine = None if current is None else lib.owned_digest(rel, current)
        if mine is None or mine == lib.owned_digest(rel, text):
            continue
        if rel not in written:
            unknown.append(rel)
        elif written[rel] != mine:
            edited.append(rel)
    return edited, unknown


def update(target, kit, lib, write=False, out=print):
    """只動 core 與 adapter 擁有的部分（owners.json），project 的內容不碰。

    算計畫、套用與失敗即停全部交給 sync_project.py 的 sync／apply_plan（lib），本函式只
    負責把內嵌範本依答案檔填好，放進暫存資料夾當權威版。
    """
    target = pathlib.Path(target)
    path = target / ANSWERS_FILE
    if not path.exists():
        out('FAIL   找不到 %s：這個資料夾不是用 bootstrap.py 裝的，或答案檔被刪了' % ANSWERS_FILE)
        return 2
    data = json.loads(path.read_text(encoding='utf-8'))
    answers = {k: str(v) for k, v in data.get('answers', {}).items()}
    problems = secret_problems(answers)
    if problems:
        for p in problems:
            out('FAIL   ' + p)
        return 2
    rules = eol_rules(kit['templates'].get('.gitattributes', ''))
    with tempfile.TemporaryDirectory(prefix='bootstrap-update-') as tmp:
        gen = pathlib.Path(tmp)
        for rel, text in kit['templates'].items():
            filled = render(rel, text, dict({k: '' for k in KEYS}, **answers))
            (gen / rel).parent.mkdir(parents=True, exist_ok=True)
            (gen / rel).write_bytes(encode(filled, eol_for(rel, rules)))
        plan = lib.sync(target, gen)
        authority = {rel: lib.owned_digest(rel, lib.read(gen / rel)) for rel in kit['templates']}
    out('骨架 v%s → %s' % (data.get('kit_version', '?'), target))
    for line in plan.msgs:
        out(line)

    def report_missing():
        # 合併函式遇到缺檔只印一行 skip；不在結尾再講一次，人只看得到「全部相符」（2026-12-14）。
        missing = missing_files(target, kit, plan)
        if missing:
            out('缺檔   範本有、這個專案沒有的 %d 個檔，沒更新也沒比對：%s' % (len(missing), '、'.join(missing)))
            out('       update 不補裝：誤刪的用 git 還原；新版才有的另在空資料夾安裝一份再搬過來。補完跑 tools/check_system.py')

    if plan.errors:
        out('FAIL   有 %d 個檔算不出來，整個專案零寫入' % len(plan.errors))
        return 2
    written = data.get('written') if isinstance(data.get('written'), dict) else {}
    edited, unknown = edited_shared(target, plan, lib, written)
    if edited:
        out('注意   %d 個檔的共用部分跟上次安裝或更新寫入的不同（就地改過，或用別的方式更新過），會換成新版：%s'
            % (len(edited), '、'.join(edited)))
    if unknown:
        out('注意   %d 個檔的共用部分沒有上次寫入的紀錄，看不出有沒有就地改過，會換成新版：%s'
            % (len(unknown), '、'.join(unknown)))
    if edited or unknown:
        out('       要留的內容先移到專案自己的檔；換掉之後只能用 git 找回，沒提交過的找不回來')
    if not write:
        out('預演：%d 個檔要改；加 --write 才寫入' % plan.changed)
        report_missing()
        return 0
    done, error = lib.apply_plan(plan)
    if error:
        out('FAIL   %s 寫入失敗：%s；已寫入 %s' % (error[0], error[1], '、'.join(done) or '無'))
        return 2
    expected = {rel: text.encode('utf-8') for path, text, rel in plan.writes}
    bad = hash_problems(target, expected)
    for p in bad:
        out('FAIL   ' + p)
    if not bad:
        data['kit_version'] = kit['version']
        data['written'] = {}
        for rel, digest in sorted(authority.items()):
            current = lib.read(target / rel) if digest else None
            if current is not None and lib.owned_digest(rel, current) == digest:
                data['written'][rel] = digest
        try:
            write_bytes(path, (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        except OSError as e:
            out('FAIL   %s 寫入失敗：%s；其他 %d 個檔已更新，只有版本紀錄沒寫上，排除原因後再跑一次 update --write'
                % (ANSWERS_FILE, e.strerror or e, len(done)))
            return 2
    out('已更新 %d 個檔；寫入的 %d 個逐檔讀回比對，雜湊%s。不 commit、不 push：照 handoff 的模式 B 收尾。'
        % (len(done), len(expected), '有 %d 個不符' % len(bad) if bad else '全部相符'))
    report_missing()
    if bad:
        out('更新：未達成')
        return 1
    lib.report_update(target, out)
    return 0


# ── 入口 ────────────────────────────────────────────────────────

def main(argv, kit, lib):
    if sys.version_info < MIN_PY:
        print('需要 Python %d.%d 以上，這台是 %d.%d' % (MIN_PY + sys.version_info[:2]))
        return 2
    for stream in (sys.stdout, sys.stderr):
        if (getattr(stream, 'encoding', '') or '').lower().replace('-', '') != 'utf8':
            try:
                stream.reconfigure(encoding='utf-8', errors='replace')
            except (AttributeError, ValueError):
                pass
    parser = argparse.ArgumentParser(
        prog='bootstrap.py',
        description='AI 協作專案管理骨架 v%s：安裝（預設）或更新。只寫本機檔案，不碰網路。' % kit['version'])
    parser.add_argument('command', nargs='?', choices=('install', 'update'), default='install')
    parser.add_argument('--target', default='.', help='專案資料夾（預設：目前資料夾）')
    parser.add_argument('--answers', help='答案檔（JSON）；有的題目不再問')
    parser.add_argument('--set', action='append', metavar='KEY=VALUE', help='直接給一題的答案，可重複')
    parser.add_argument('--non-interactive', action='store_true', help='不問：沒給的題目用預設，必填題沒有預設就失敗')
    parser.add_argument('--no-git-init', action='store_true', help='不要在目標資料夾 git init')
    parser.add_argument('--write', action='store_true', help='update 用：實際寫入（預設只預演）')
    parser.add_argument('--version', action='version', version=kit['version'])
    args = parser.parse_args(argv)
    target = pathlib.Path(args.target)
    if args.command == 'update':
        return update(target, kit, lib, write=args.write)
    try:
        preset = read_preset(args.answers, args.set)
    except (InstallError, OSError, ValueError) as e:
        print('FAIL   ' + str(e))
        return 2
    problems = target_problems(target)
    if problems:
        for p in problems:
            print('FAIL   ' + p)
        return 2
    interactive = not args.non_interactive and sys.stdin.isatty()
    answers = interview(target, preset, interactive=interactive)
    return install(target, kit, answers, init_git=not args.no_git_init, lib=lib)


# ── 內嵌的範本 ─────────────────────────────────────────────
OWNERS = {
 ".agents/hooks.json": {
  "marker": "none",
  "owner": "adapter",
  "update": "whole"
 },
 ".agents/skills/handoff/SKILL.md": {
  "owner": "adapter",
  "update": "whole"
 },
 ".agents/skills/self-check/SKILL.md": {
  "owner": "adapter",
  "update": "whole"
 },
 ".bootstrap/handoff.py": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/SKILL.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/env.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/mode-0.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/mode-a-stop.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/mode-a.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff/mode-b.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/handoff_turn.py": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/hooks/ag-wrap.sh": {
  "owner": "adapter",
  "update": "whole"
 },
 ".bootstrap/hooks/codex-hook.cmd": {
  "owner": "adapter",
  "update": "whole"
 },
 ".bootstrap/hooks/git-freshness.sh": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/hooks/handoff-turn.sh": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/hooks/pre-push-handoff.sh": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/self-check/SKILL.md": {
  "owner": "core",
  "update": "whole"
 },
 ".bootstrap/self-check/report.tmpl": {
  "marker": "none",
  "owner": "core",
  "update": "whole"
 },
 ".claude/settings.json": {
  "keys": [
   "hooks",
   "permissions.deny"
  ],
  "owner": "adapter",
  "update": "wiring"
 },
 ".claude/skills/handoff/SKILL.md": {
  "owner": "adapter",
  "update": "whole"
 },
 ".claude/skills/self-check/SKILL.md": {
  "owner": "adapter",
  "update": "whole"
 },
 ".codex/hooks.json": {
  "keys": [
   "hooks"
  ],
  "owner": "adapter",
  "update": "wiring"
 },
 ".codex/rules/handoff.rules": {
  "owner": "adapter",
  "update": "whole"
 },
 ".gitattributes": {
  "owner": "project",
  "regions": [
   {
    "insert": "end",
    "name": "換行規則"
   }
  ],
  "update": "regions"
 },
 ".gitignore": {
  "owner": "project",
  "regions": [
   {
    "insert": "end",
    "name": "祕密與本機檔"
   }
  ],
  "update": "regions"
 },
 "AGENTS.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "共用制度"
   },
   {
    "insert": "end",
    "name": "按需讀取"
   }
  ],
  "update": "regions"
 },
 "ARCHITECTURE.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "end",
    "name": "共用結構"
   }
  ],
  "update": "regions"
 },
 "CLAUDE.md": {
  "marker": "none",
  "owner": "core",
  "update": "whole"
 },
 "HANDOFF.md": {
  "owner": "project",
  "update": "lines"
 },
 "README.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "end",
    "name": "協作方式"
   }
  ],
  "update": "regions"
 },
 "docs/doc-guide.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "共用文件規定"
   }
  ],
  "update": "regions"
 },
 "docs/glossary.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "檔頭"
   },
   {
    "insert": "end",
    "name": "共用名詞"
   }
  ],
  "update": "regions"
 },
 "docs/history.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "檔頭"
   }
  ],
  "update": "regions"
 },
 "docs/rationale.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "檔頭"
   },
   {
    "insert": "end",
    "name": "共用規則的理由"
   }
  ],
  "update": "regions"
 },
 "docs/roadmap.md": {
  "owner": "project",
  "regions": [
   {
    "insert": "before-first-h2",
    "name": "檔頭"
   }
  ],
  "update": "regions"
 },
 "tools/check_system.py": {
  "owner": "core",
  "project_regions": [
   "專案設定"
  ],
  "update": "region"
 },
 "tools/verify_state.py": {
  "owner": "project",
  "update": "seed"
 }
}
UPDATES = {rel: entry['update'] for rel, entry in OWNERS.items()}
RETIRED_DATA = {"moves": [{"digests": ["1973ed022d620ca3d6c8156fd5c72c6b8e95be078fc00e9803a9784ac681ce7b", "1dfce7172f6ed9a1e34dad734c5eafb000f9a82d8e753687196996c87abfdc86", "2958b0c94561b153dc09f0b25033be68778eae21c0523f63776f0949289abcca", "5cc78137d6a74f2e8bf2b59d5252de7dd7e581d7a790dd4442a6b545586183eb", "5ebd2f2c2ecd933d14651e6878dedd9634a8d2ed2373b6d2b91edb9e450af47a", "6236b6230297367459a69d48ca50e31cc399b389eac38f345e710a784b4049a0", "6ea673a3c7e7077851e87f3fa33f6284901d68cfdd69fab4a9dd2c8d02ddef91", "92e4a9479a1dc7b22146cbec644aa9ee4c3598a21841a7fac905fd6cf00f31bd", "9c1bd56ac6193a8670d8b35cf5d6d84b976690818d973bdacef8c1f8d9180812", "9c3d4f2e4b7f784d434e2eb09f94eac7d25136aea7f834425ccf79f8c4ab104b", "b0a78692afa7ac74e764d232c951af5be7a1c9123d90c3503aed6081435c4a3f", "b42e3b80c7f02a4a90f19606d125cb643baea8fbb2ed28a972ca57ff67250376", "bd110f690d840dafbcd8d724e3487241b869c08745ef6ed7129b361a9c503637", "c0917a4c349d1f2e0bf287729246654f2cf9cd7ff5959a03813b99670352a179", "c7b7038c623d10515525e0b68c1a4cd7cc39abe481ad0693dcc53955490982b7", "c877cc385a351bed00447dcab53826488c4b64985799c2a7177383247c1ccf5a", "ce76866ed807ad3f42f4dd711718af9ab6015333aa523c4a1b52568b0c921576", "d59acd5333454b16439935245ee452785ae09fc8657d87204467b7f64cad43d1", "dd3ece0214778ecdca9c63e399d2c82e5c1dba9576db403a0bc2734ee28ea73d", "deb6d474237f3b222d7846d5f8e6ea6e6877a8461104ebcda419c9d66a685b62", "e35fdab8d5dafc8adf12db957e9b2f1087ed307f60a866360836107e8dce7535", "faaba6ccf4b418503204a1b41e3010bf47cdabe1c10369a2cdc214b033cdc96c"], "from": ".claude/skills/handoff/mode-a.md", "to": ".bootstrap/handoff/mode-a.md"}, {"digests": ["07bb1f9c0f4c783785b136075a408d7dbd999810e5f8fb4c571c945791813557", "0fb188308dac0af448b0050069fc7b10c945f9333d3ac59f95a89051e18f43f4", "1a22a86cfb1456bf9386feeeac7df418c5160eb6647ce478839687b07c286110", "29a4b72175dc50ab4ac2e4e5def049e66ae90adf16f1a18d6541ca6673361394", "47d66fc0c097aa43afc420eca34b854f08ed9d630df0603879cb98b2df5b4245", "48a55b1d88b15daab623c7fefa542acafbe1e80116b06dd5d2d5d65061affa52", "4ee72ff7c81b3a1f654fee34560dc453b5d0dcf27ab1dd973860d933a22d211a", "54d3fdf83c690c74311621c37a01266a8e279ebd5d05cc241c6d9bc65c07f729", "5fb7df3bd939246e009641605bfc237e17c6d03757446ef6ac049246b69c6db8", "67633eea30b1fa08e5a944213a2dfd400171169822e6503ad070006c1208e19d", "6e6986c818c5bfa6b3e8260003373ab13d8d41a03c0d5b000e9867ab8429fc4b", "70afd8ea54273839b0d2e1a0667bf84cebf899c85d1591dec423e5977ed932f9", "7fe0fd9ee5fbecdbb6eba66940455d3dfc5c2c9310229da86eee0b6af24a2c1a", "8836aa0be35a837fb6bdfa11d24640db1379935e5727271c3737706becbe07e6", "8d662041807a26bcc91afe594495a169309f4e6be34689e41558e88cffac492d", "9606f9bf9ddeb36227daefb4b4516336f848a4161745180bf48a5e249c92db4a", "9943f261e4242574e8ac1dccaa9a936fa11f7dbdcc9ea593dbb5bdca6f3f1a24", "9a47d3b0874194f365307b8a6bc3c7c91ac366f6f79586321ea842922f789aab", "9c35dc9370d0854768a2abd9bef47b4794ae296a684ed394f53d6df0c47abd83", "9dbf7086744a81885153d41e70424f6a03fb611bf2113640d2d05d39ef622358", "c1e05462af2bc6ddeba4c6cdd3edb03b520727e053ab0c6a911510425b8b0cf5", "c475704faf23438d3400455a17fe119938915cd70d493b7eb1a44ca6353410a8", "d40c9bc0c9caf0b161e92eb6be225a0ecbb62d2ad738f5b80f26fa5efbfb818b", "e270e90fa0354917dc48e639a576d788d2f1c2e36dc4ccbedb1c1b346467dbec", "eb4ce6ca89868dbd6ba99994706377ca2fbaa7a0bb9fb06aab033d1274ef2fe4", "f0be0443181fb3d64ce7ab15156cf01db7047e88885a7c23186376bd92c6b857"], "from": ".claude/skills/handoff/mode-a-stop.md", "to": ".bootstrap/handoff/mode-a-stop.md"}, {"digests": ["05a4c425d20afc9574509a0c3791f9d5d9741ffb1975516071b53b2a0c254f7a", "09624422cce67f72fb54535bb0e51e8d7d59863d31aa6dd97dd0d3824a819cd7", "09d10103ee85ebf1986ae670d9dafded893891b802074b89481e33a1ef44ef8b", "1160e98f13cc48731a0e70c8c60dda8acd6f8302a1770cde2c95b176a18fc8df", "11e2e04072b95d130e76f977d32de645f081f43e3e52f90f8ccb63b022565a94", "17d741a565b8e23856a6244ad2e687296e578ccab652d54f0e4f6057d5688ad4", "2276a0d627ad8be70fee26ad365d5289cdc62279919678c7f34d31f0c03c2dfb", "43b57a9fb0ed8dee4344c9f044e39f383dd802b389cb551cf2da679f1ca5572f", "513ec173969316a1b3282b066d9777f683a7b177b798817a68667ef28ee67c1a", "5570ee3eeee0a5ec3434f09180cc3a209b386cd064fc018903bdf91c78ae1921", "5fb11c32657de0be0878f462fb8e782f6eb86c593adde2ebaab08564e9d329f7", "62fef30d3d3c91339925b8a9fcb4a3d0f86d0f0acc3d8093981942daad4a8505", "6d6bd9ac1ac0f1c9c153eefb6020430552899a80a821f768201677573119bf90", "7965c66532f0df96ea4350dfbef467c82083154b1ba24e80aea46a9832c99b1c", "84c54d47bfc68cfb40042ee38eb75538feab76b54badc024cdef0637de284c15", "8646545b67c2662e6cf2d5accd4b435293d2819c540cbe08637fa72fde35aa91", "91e311fecf6ba94511f8f920d2a400e50ef8a112bbce3923d0e9ccdb04187cc7", "949e648b779bc5366315f55c92c881f24ac4da90acd8b615a2a14c9de6aec6c1", "954bceb24fdb0110cdbc05fc0a2d0d72fabff302a56d9c9fe1d02bdf852d8b84", "96c0033fd85df790a5163ea5d0a4051c59907760b5905069e6159749ef564e7a", "a9d9569de3b020ff7da05763f283f05c759ead2c10295cf6f1d7b39601914955", "b13a3a17507530c298c988cac6eb4e6b51ab97cdfb78d6cfdcba88e64ed53bb2", "b5fbd437f6e48281148e7f8492c531c8dd61bf98abe45d554bcdd8bdd94cfac7", "b7f8cbd0b427a23b9b8e6d9cb365084df6e6fc0181b8dd990a4976fd9f4786ff", "b8f6dfbda60b006e11371bea92c6779d91a32b3e841c1b29a103f009369647bf", "bb99fbe331961cdcc6a6f3138d2b2d4514247438edeebbdb004d13ce8cd7f74c", "d7debb4eff90cb2fbb72a707ff6dd50c80b0af868084b0e47f53176d8f6210e7", "e3c9ad2caf66b3e0a437833eea939e7f4335633b49b4d6b0acb8168a86e7dba1", "f5baa7a5f89dc7a0333fdd0edd7b67f9fab128432afab884d52da7ce355ceaed"], "from": ".claude/skills/handoff/mode-b.md", "to": ".bootstrap/handoff/mode-b.md"}, {"digests": ["03828efad66a68008690337961bbdef1bf5d1e117bc503b0749aab6a5a5d766a", "0a2afdd92fe458faa2b63b25c900a793d0ff4ebcc6b09b4d200defbfc1e45ba8", "1380e8c7fc148303cff53a98c16274d8097c3ed4f5e087daaeefbd028ec91d77", "13e21f2c6992f15634a8449e664e615792d901851a708f0077086d563d806555", "3216af933323cb900561f92ee412f00dcc212978d7354d23fd2ba926d420515e", "3b349041f788966fc5fbf0fe2388ca09a77db11870d400f2f6eabdc7e1f1e751", "3f208b94f07c3f99a3776ca770faad1d36831f7a96ce3f8eef5e74f08c0ae610", "449cad828f10b01baeb62598406b632a85134ab35234f5be6fb24964b7b276d8", "4555b607218fb7aa35db8a18b222747ba6d17f12053abad9828bce4fe71a4b18", "49621b64d5ff04f6e47a800758fb0cb62218e8fabed36dbfa7c15a50799950ce", "4baa16cf8e662fc6aaf5bfc480b92892adfbc80085a8d7672fc737e524fd8c5c", "598400531293f9674a4b18afe1916bd92f067cb39d0cc3ab3c47680d0359f95f", "5aa43e0a321936980751b83923e4e3989caa07450727b6d1574df22fe98e38e3", "6d5421463ffc75ce09d65ae6feb8ca3ec45c394deb9f2c14a44d7f28872af190", "7ff9ac6f1b8511d24ff1615fec3411c42bd3e7eddcfa337e9c98f79533130d43", "820fa1e40572bdc08da5533c3e504dffd9478290e77668d67c4b1c8a747000c6", "866faebd420facd2ab9d7412505b11a2432280f4a3fef22471248d0209c43e4f", "90a203f0eaa708ee156b92a51a9072a8df7bcc4fb8ee2686a8d89d9725399160", "be35c4078a69882c176deadc297fb3e40d25562b26b78629663d80fbf263c315", "c01ed19457b0eb9e748e9459f928e2f4d06fd39d679051536e03ea985e9568b7", "c79b0f64caac15b12e810081fca0f793e63b0dfad44dc9f4e0d04a49ac02a7b0", "e2696b7cabcb19d5b857d1e555fedef8840ff7ccd0e4c55c45f319de03a4fc59", "e54af3f02448360b35dfb4576631c345fe344fa201bc8cc456e359e2e5d2e078", "f5ceb2feb6a8da97e6ca74f70e9c6621c1e4c7c54c19459bc127677fd9b504fd", "fa0c54c2ec0c018f25379ed88d6bd23a1ed9be85a07eaf57796a606820866ae6", "fa15b464fbae955f09ce90ad1c705781f14f7666fc3933e3a128f7f7fd2f9c1f"], "from": ".claude/skills/handoff/mode-0.md", "to": ".bootstrap/handoff/mode-0.md"}, {"digests": ["06bf4e11ebc203f3e2e0ebd8b6d28da6a8737c43ceb305518c2605f2b9d894f2", "1fe931bcca60a715e334ec21b8398c45ef87489a14c04ead5479f02f14bb84ac", "2338729b4df5270a7e5be5fd9d4238eec8fead13b2749990e6405df77566984b", "29f837f35df604e88c924e4f30114fe52fececda47bb9bf7384deb11b7f94901", "31fb375c87653cb46794858dd45c0f38da7cec04c9d9f312bf74439c8bcf5d10", "373c528ded1b717b6942311a6624ab6c75b2835d4b8adae1235075317e81184b", "3d63cc673d858750b4daf8409737de0a914e9e75e6dec115a20907aee7197e80", "4171d95a2055eea4ac554a488304983b86c7539b5eeb203a4f073f6c1c2996ed", "42bc78e2b7153d620ca82960d74f3db90807603c50078420d0f9ef11fae8b788", "49263fd2e1d7708e9fdde8be5dec5b5b03af0a59c58c9b00dce895d97bf5653d", "4ec2bceff185f48cf9c2885be8715fc059c0d3b062e64840822b648f32950bf1", "60ba8eeda27bfaf36cec057234d7421fa58cdee0a869cb68ca7bd39f03505a8f", "6b53295885ca001d60868a95b2202894981ab5d28ad540c3af55294b33729f13", "6c001df5bff8d21c45f07bce9788ea953ecea36c25659f7074360f23ba0c1d72", "6e95e3d3b656d44fc7287cfa0d999285dfc2a1da1f61dbf48fff09654dd5ddb6", "700cff792f058dc06b4aa5547508e71371c6116484b1855b02952d5ba00c9cfc", "70e6f2d6a9fdf7fe978b8b2d4e445b9647a25c0d07834637cb612fb55a16d351", "7268ea2cabecf1598a48d812eaf7a9b3a6cf31480a5fc74b38fb6634e324cf7e", "75e569526329cb322d0c0a442bff169b35135b5982ace6a4f62471d6c1a322c4", "787148b56d93e4a5a2697616a507d5d74218330910ef85605f4a531cd9c30e44", "83a8b36841de00e3432e33872d5f5eab0837f2c9aa7cd9139e29763b14375a45", "9117323374c04fa8dee5472bf48a5b954d2272842737d25edeb846d976317e43", "a82d1aea873796943db66028cf7bf267e25d50ae988400597b10e1fd757551bc", "d6736da9bd037de1b9e4a91033659b88223481c5da431c7dc8b0211e7d7748ce", "d8049aea834f04e006db8dcf1cf7abce5f4bc6babfc3eb9f113129ce5cba5a75", "db13c8a3e5a2498165d644e7d84171960b146b07af93c59d654b732aaa409415", "dd3c308a666c87583428294dcc9ddc032ad18a043beb0178734131c1eccdb867", "e08a0726d59b020f9cac87cb30b89f60ebf3b4236763ae0ac073cf4a232d19e6", "ecf657467b6043d2eb93a6279ae8ddfff479302c6bc7c1fefbff1d068dc030fa", "f3a1cbb06d27cdcc48d2c7db214b451bc4b4cc888793cb1d0b25204313b9a9b8", "fcd4bcce234a898fabee62758070c59526e3570b7790d42ac502b97fbe2de27e"], "from": ".claude/skills/handoff/env.md", "to": ".bootstrap/handoff/env.md"}, {"digests": ["b26814794575b2acaca578241be2a9cfad47c302c4a140545651f34d99b8db09"], "from": ".claude/skills/self-check/report.tmpl", "to": ".bootstrap/self-check/report.tmpl"}, {"digests": ["0bc6dd7393d5dcb854408705297bbb416846e607ecb4935586fb75fd1424fe98", "24c0b879e35c4d74e1c973bffc0f4b869e55b16212ab8e3cdf9c4df0de19ec54", "2f8a02c6d26c4d29df39a2522de651e87c024d7d3fc0c1327be2d85fd8f810ed", "3606af272406e667f67cb062f629e74bda9359241c090d878b8b0b45c2ded23c", "3f4adfda680a3c30f74f36db79979c59e69c749dfe0b5d9f3770b169a0fd8cc0", "5cddc0d719974b6f23ebe118a84a8ee7967bdfab8fb17b1cf1e6e254141e5df5", "6135e73f174ef9392b2fd5a0df38d0ad66c16221af67742c1b4520e606cc3322", "9aee08ab633239cf6b0843a15fb9937fda46f0ba8b02d927c2b39e841fb1f4e8", "9c17eb753767b665a8e03b1bcdf0400ad93b4226b6e4965edcdf4e97c8f16fed", "a909fd78a6e8773709549d5cc9594c0690367518a8592021fb5c5a803745642a", "b5a0c8245fb4fee814464f5ddca1e8af381a791f0fc36a8b58259740213e0e1b", "ba10644313152834ace5c054c759762128d8057f99da8e16aef03b1cab313d92"], "from": ".claude/hooks/git-freshness.sh", "to": ".bootstrap/hooks/git-freshness.sh"}, {"digests": ["1ba6cc602e73429d328f1d4768f6844c057af4e6dfd2c9f1515ab3dadcebac34", "22c82d5c5e77fb141ee94c43816887cca8945c458c791d1a3b4b3497011c4db2", "479b8a418824539137f17233b3ff5f2e3d88921b5beb2a26959de438e3d83967", "73a3e5d32b9eb0a0175e10a2b69a95492ed520e77e0503f74e058b8d1fecc974", "8ae4e64fb8d532ff8789547caa1e1be528f04045aa7718d71125a9a072ac8443", "9f56c0f20446a57836cdc620e9b0e5d6d329f085fe8d9ecec9bedb4021dac23f", "ae793b4fb9943398c8df42e4ef6c3ecf48bdfec3b658dfaed51e41686d586aee", "c72f2864038748d40e3118f19a18dc440fb9711a7ef4345873ded63890f4dbd0", "dd9b1d27af65c8eff095bffc3ce1f8fb78411d27d159b86ccd1f298094ceae67", "f172f100bb1c2cd1f03bf0d788523a80d8b5aeb04cdba5a168c14167b0709376"], "from": ".claude/hooks/pre-push-handoff.sh", "to": ".bootstrap/hooks/pre-push-handoff.sh"}, {"digests": ["18348a1d838141226e1e6ff921fd59f84a616e5ac9c6cd3f98b3443ec4f58e50", "3736c81d770383de7b1d72f5b21f522e362af162688ea19b85ae3f58c3bff663", "de83c0779265a62bdf74f7863b02411511ecf3bdcf6ffa015ac9910b8985d50d", "f3b05fe164233ffc613940768781995d65c6e0d8b984116f14203e1190d1c836"], "from": ".claude/hooks/ag-wrap.sh", "to": ".bootstrap/hooks/ag-wrap.sh"}, {"digests": ["1b99fa63707e4f9b7640116253cfe4a8658c7934cd860ac2166c409cec0c4ebb", "430109892deb01622555af9ba725bfc62dd0350899e32772b49f3d131ecf9109", "4d45643df7c220739f3bb523f40965acb277a28da11e7c94fa68273bf2b03394", "4f92ef330e2ec620b74183fd4551884e23343a47f9d2b0109dbbfea4d635beae", "bbc09a554a2ddfb8027c5d9f930243f9714fe05cc1d454cb45a1f10a4f641583", "ce949f78761a05a1c86fc91822bf361e0ec15e7fee0d1284b5faaf6a3f5eeb70", "ea539638dddc8a42ffa0bc197f766c1d52a6893abb48031d62ad7520c37d17b0", "f7554c01cdf2c039e14e1baf538fdd05b26bdb1fd0919563c43dcc9a4a33817e"], "from": ".claude/hooks/codex-hook.cmd", "to": ".bootstrap/hooks/codex-hook.cmd"}], "replace": {".agents/hooks.json": ["364e277aced45986cd5646ca58a36642e093857cf25982031e236d6b7bac2b66", "7f2df6ad00ca8b079574d8ef108087342bfbbc3c2b8111dc61a8bf4d641502f5", "92d0ddee7891e2fd3bf960cd64af4807aa627bd38adbc08c1451080cc317982e"]}}
RETIRED = tuple((m['from'], m['to'], frozenset(m['digests'])) for m in RETIRED_DATA['moves'])
REPLACEABLE = {rel: frozenset(v) for rel, v in RETIRED_DATA['replace'].items()}
TEMPLATES = {}
TEMPLATES['.agents/hooks.json'] = '{\n  "project-handoff": {\n    "enabled": true,\n    "SessionStart": [\n      {\n        "type": "command",\n        "command": "git -c \\"alias.ag-hook=!exec /bin/bash\\" ag-hook .bootstrap/hooks/ag-wrap.sh git-freshness.sh",\n        "timeout": 30\n      }\n    ],\n    "PreToolUse": [\n      {\n        "matcher": "run_command",\n        "hooks": [\n          {\n            "type": "command",\n            "command": "git -c \\"alias.ag-hook=!exec /bin/bash\\" ag-hook .bootstrap/hooks/ag-wrap.sh pre-push-handoff.sh",\n            "timeout": 30\n          }\n        ]\n      }\n    ],\n    "PreInvocation": [\n      {\n        "type": "command",\n        "command": "git -c \\"alias.ag-hook=!exec /bin/bash\\" ag-hook .bootstrap/hooks/ag-wrap.sh handoff-turn.sh",\n        "timeout": 180\n      }\n    ]\n  }\n}\n'
TEMPLATES['.agents/skills/handoff/SKILL.md'] = '---\nname: handoff\ndescription: 交接制度的參考檔（按需讀取，不是必讀）：接棒時 git 狀態不正常（落後、領先、分岔、fetch 失敗、來源不明的未提交變更、別人的「工作中」標記）怎麼判讀與處理；交棒時 HANDOFF.md 怎麼覆寫、怎麼安全提交與 push；中途同步；在還沒有這套制度的資料夾裡把骨架建起來（模式 0 建制）。規則本身在專案 AGENTS.md 的共用制度一節，衝突時以那裡為準。Triggers on 合併分支、併 main、接手、接棒、交棒、收工、換機器、同步進度、建制、導入這套制度、建立交接機制、幫我建 HANDOFF、新專案骨架、handoff、hand off、resume work、bootstrap project、set up handoff。\n---\n\n<!-- source: src/kit v2027-01-02 — 本檔只是指標，改內容請改權威版 -->\n\n# 本檔只是指標，請讀權威版\n\n**權威版：[`.bootstrap/handoff/SKILL.md`](../../../.bootstrap/handoff/SKILL.md)**\n\n請勿在此複製內容，修改請直接寫進權威版。\n'
TEMPLATES['.agents/skills/self-check/SKILL.md'] = '---\nname: self-check\ndescription: 使用者說「自檢」或「覆核」時才讀，不自動跑。目的只是整理專案的結構與文件，不是確保交接。「自檢」：以 docs/doc-guide.md（含文件設計原則）、ARCHITECTURE.md、AGENTS.md 與 tools/check_system.py 檢查專案結構與文件，找放錯、重複、過時、斷掉、可合併拆開拿掉的檔與段落；報告照 report.tmpl 寫進 docs/check/checking-YYMMDD.md，只報告不修。「覆核」：找 docs/check/ 最新一份自檢報告，照規範覆核（最多兩位覆核者，只填預留的覆核位置）。Triggers on 自檢、覆核、整理文件、結構檢查、文件整理、self-check、review report。\n---\n\n<!-- source: src/kit v2027-01-02 — 本檔只是指標，改內容請改權威版 -->\n\n# 本檔只是指標，請讀權威版\n\n**權威版：[`.bootstrap/self-check/SKILL.md`](../../../.bootstrap/self-check/SKILL.md)**\n\n請勿在此複製內容，修改請直接寫進權威版。\n'
TEMPLATES['.bootstrap/handoff.py'] = '#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""接棒、中途提交與交棒的機械步驟，一條指令做完（交接程序的正常路徑）。\n\nsource: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n\n用法（在專案裡任何位置都可以；沒有 python 就用 python3）：\n  python -X utf8 .bootstrap/handoff.py takeover [--claim "機器 ／ 工具 ／ session 名" [-m 訊息]]\n  python -X utf8 .bootstrap/handoff.py commit --claim "機器 ／ 工具 ／ session 名" -m "訊息" 檔案 [檔案 ...]\n  python -X utf8 .bootstrap/handoff.py handoff --claim "機器 ／ 工具 ／ session 名" -m "訊息" [--edit -] [--unchanged] [檔案 ...]\n\n-m 可以給多次，每個一段；也可以改用 -F 檔案（-F - 從標準輸入讀），兩種只能用一種。\n\n--claim：開工時寫進「工作中」的身分，至少要有機器與工具兩段（共用規則 1）。commit 與 handoff 拿它跟\n  origin 上的「工作中」去掉開工時間後逐段比對，完全相同才往下做；缺段、只是其中一部分都停（共用規則 1、13）。\n\ntakeover：fetch 一次，印 git 狀態與 origin 上的 HANDOFF.md 全文。本機跟 origin 一致、工作樹乾淨、站在\n  「工作分支」上時，跑 tools/verify_state.py 與 tools/check_system.py（只記錄不修，共用規則 3），結束碼取兩者較差的。\n  跑 verify_state.py 時帶環境變數 VERIFY_STATE_REUSE=1：測試很久的專案可以讓它在程式沒改時沿用上次的完整結果；\n  範本的 verify_state.py 不理會它，一律完整跑。交棒也帶。\n  不加 --claim 只讀，不寫檔。git 狀態不正常、fetch 失敗或分支不對是 3，這時不驗證也不寫標記，判讀見\n  handoff skill 的 mode-a-stop.md。\n  --claim：先把本機帶到該做事的地方。工作樹乾淨、沒有領先、origin 上的「工作中」是空的時候，換到「工作分支」寫的分支、\n  離開已完全併入預設分支的分支、快轉到 origin（只用 git switch 與 merge --ff-only），再用快轉後的程式從頭跑一次；\n  換不過去就停。其他情形不動，照上面停下。\n  驗證跑完（不論結果）且 origin 上的「工作中」是「無（已交棒）」時，把那一行改成開工標記，只提交\n  HANDOFF.md；push 前再 fetch，origin 跟剛才不同就停。origin 上已是同一身分就不重寫；是別人就停、不寫。\n  寫成功後印中途提交的指令與交棒步驟，之後使用者說交棒就照它做（共用規則 14）。--hook 由接棒的 hook（handoff_turn.py）用：步驟由 hook 給，這裡不印。\ncommit：中途提交。fetch 確認本機不落後、origin 上的「工作中」是 --claim 的身分；逐檔 git add 指定的檔，staged\n  裡有沒指定的檔就停；git diff --cached --check 與 tools/check_system.py --staged 都過才 commit，再 push 到 origin\n  同名分支（不 force），fetch 後印 origin 的「工作中」。任何一步失敗就停在那裡，不 reset、不 force、不 stash。\nhandoff：交棒提交。其他欄位由呼叫者逐欄改好（共用規則 13），或用 --edit 給改法（檔名，- 是標準輸入；格式見 apply_edits），\n  有一條對不上就整批不套用；除了本程式改的行跟接棒時一模一樣就停，逐欄核對過、真的沒有要改的才加 --unchanged；\n  「交棒者」沒寫這一棒的工具名也停，--unchanged 跳不過。本程式把「工作中」改回「無（已交棒）」、交接時間\n  改成當下，先跑 tools/check_system.py --staged（不過就不提交），再跑 tools/verify_state.py（結果寫進 HANDOFF.md，不擋），\n  寫完結果再跑一次 --staged，過了才 commit 與 push。HANDOFF.md 太大、太多行、沒留空間給下一棒的開工標記就停，除了 --edit 的改法不改別的。\n  push 失敗後重跑同一行：本機的交棒 commit 還沒推上、工作樹乾淨、origin 上仍是自己，就只重推，不另提交。\n同一個資料夾一次只讓一支會寫檔的（takeover --claim、commit、handoff）跑，另一支停下、什麼都不改。這只管程式跑的那幾秒，\n  跟「工作中」標記無關：標記仍是給人看的訊號，不是鎖。\n結束碼：0 通過；1 驗證有未驗證的項目；2 驗證有未達成；3 停下（原因印在最後幾行）。\n"""\nimport argparse\nimport datetime\nimport errno\nimport os\nimport pathlib\nimport re\nimport shutil\nimport subprocess\nimport sys\n\nROOT = pathlib.Path(__file__).resolve().parent.parent\nSTOP = 3\nFREE = \'無（已交棒）\'\nHANDOFF = \'HANDOFF.md\'\nVERIFY_STATE = \'tools/verify_state.py\'\nCHECK_SYSTEM = \'tools/check_system.py\'\nVERIFIED = \'- 交棒提交的驗證（`handoff` 自動填，不手寫）：\'\n# 跟 tools/check_system.py 的 HANDOFF_MAX_BYTES 同一個數字。交棒時留空間給下一棒寫開工標記與本程式寫驗證結果。\nHANDOFF_MAX_BYTES = 10 * 1024\nHANDOFF_RESERVE = 400\nHANDOFF_MAX_LINES = 80          # 同上，跟 tools/check_system.py 同一個數字\n# 叫模型寫到這裡為止，超過上面的上限才退回；中間留給它估不準的新內容（2026-12 的 26 次退回，第一次最多超出 639）。\nHANDOFF_TARGET_BYTES = 9000\nHANDOFF_TARGET_LINES = 75\nHEAVY_MARGIN = 1000             # 離目標多近才列出較大的行\nHEAVY_LINE = 150                # 多大的行才列\nHEAVY_HEAD = 12                 # 列出的開頭至少幾個字；對到別行就加長\nREUSE = \'VERIFY_STATE_REUSE\'\nSETTLED = \'HANDOFF_SETTLED\'     # 接棒換過分支或快轉過、正在重跑；一次接棒只換一次，不來回跳\nrerun = False                   # main() 讀完就從環境拿掉，免得傳進專案的驗證程式\nPLATFORMS = {\'darwin\': \'macOS\', \'win32\': \'Windows\', \'linux\': \'Linux\'}\nNEXT_CLAIM = \'[next] 開工標記已推上：改 session 名（共用規則 15）跟接棒回報同一次送出\'\n# 只印交棒的寫法時，不讀 mode-b.md 的工具會自己 git commit、git push，跳過制度檢查（2027-01-01 Antigravity CLI 2／2）。\nNEXT_COMMIT = (\'[next] 交棒前要提交並推送時用這一條，不要自己 git commit、git push：它先跑制度檢查，過了才提交並推上去\\n\'\n               \'{python} -X utf8 .bootstrap/handoff.py commit --claim "{claim}" -m "<訊息>" <檔…>\')\nCLAIMED = \'[claim] 開工標記已推上\'\nREPORT = (\'回報寫給沒看過 HANDOFF.md 的人，400 字以內，細節連到 HANDOFF.md：現況、驗證判定（沿用的要寫明沿用哪一次）、跟快照不同的地方、下一步、等使用者決定的事；\'\n          \'這次才發現證據不足的逐項寫，快照本來就列的未驗證寫項數並連到 HANDOFF.md。沒有不一致就不必再查別的檔。\')\nEDIT_FORM = \'\'\'@@ 換 <那一行的開頭，夠認出唯一一行就好>\n<新的整行，可以多行>\n@@ 刪 <那一行的開頭>\n@@ 加 <那一行的開頭；新內容插在它後面>\n<新的行>\n@@ 改 <全文只出現一次的字串>\n<換成的字串>\nEDIT\'\'\'\nEDIT_RULES = (\n    \'逐欄核對、改成當下狀態：「交棒者」寫這一棒的工具；做完的待辦與過時的刪掉，不寫經過與 commit hash；驗證只寫實際跑過的，沒跑的列「未驗證」；\'\n    \'等使用者決定或要使用者給的事都要有，寫明在等使用者；repo 外成果寫位置與待辦。「工作中」、交接時間、「交棒提交的驗證」由程式改。\')\nPOWERSHELL = (\'   PowerShell 沒有 <<\\\'EDIT\\\'：把改法（不含最後的 EDIT）存成專案外的 UTF-8 檔，改用 --edit <那個檔>。\\n\'\n              if sys.platform == \'win32\' else \'\')\nHANDOFF_STEPS = \'\'\'[handoff-steps] 使用者要求交棒時照這三步，不必再讀別的檔（共用規則 14）；程式停下、或有沒做完的工作要收，才讀 .bootstrap/handoff/mode-b.md：\n1. 今天學到的先寫進該放的維護文件，接著一條指令做完：\n{python} -X utf8 .bootstrap/handoff.py handoff --claim "{claim}" -m "chore: 交棒，<一句話>" --edit - [其他檔] <<\'EDIT\'\n{form}\n{powershell}   {rules}寫到 {rows} 行、{limit} 位元組以內（一個中文字 3 位元組）；超過 {most_rows} 行或 {most} 位元組會退回。\n2. 印出 push 成功後，改 session 名：↗、已交棒、次數加 1（工具不能改名就跳過）。\n3. 回報 5 行內：結果、驗證、分支與 commit、接手最容易搞砸的一件事、session：<標題>。\'\'\'\nNEXT_HANDOFF = \'[next] push 成功：照共用規則 15 把 session 名改成 ↗、交棒次數加 1，跟交棒回報同一次送出\'\n\n\ndef next_steps(claim):\n    """接棒後給模型的中途提交指令與交棒步驟；沒有交棒 hook 的工具靠它（handoff_turn.py 也用）。"""\n    return NEXT_COMMIT.format(python=interpreter(), claim=claim) + \'\\n\' + HANDOFF_STEPS.format(\n        python=interpreter(), claim=claim, form=EDIT_FORM, rules=EDIT_RULES, powershell=POWERSHELL,\n        rows=HANDOFF_TARGET_LINES, limit=HANDOFF_TARGET_BYTES, most_rows=HANDOFF_MAX_LINES,\n        most=HANDOFF_MAX_BYTES - HANDOFF_RESERVE)\n\n\ndef git(*args, check=False, stdin=None):\n    done = subprocess.run([\'git\', \'-c\', \'core.quotePath=false\', *args], cwd=ROOT, capture_output=True, text=True,\n                          encoding=\'utf-8\', errors=\'replace\', input=stdin)\n    if check and done.returncode:\n        raise SystemExit(\'git %s 失敗：%s\' % (\' \'.join(args), (done.stderr or done.stdout).strip()))\n    return done\n\n\ndef out(*args):\n    return git(*args, check=True).stdout.strip()\n\n\ndef state():\n    """→ (分支, 落後, 領先, 未提交清單)；fetch 或 origin 分支有問題時回傳 None 並印原因。"""\n    branch = out(\'rev-parse\', \'--abbrev-ref\', \'HEAD\')\n    if git(\'fetch\', \'--quiet\', \'origin\').returncode:\n        print(\'[git] fetch origin 失敗：不知道本機是不是最新\')\n        return None\n    counts = left_right(branch)\n    if counts is None:\n        print(\'[git] origin 上沒有分支 %s\' % branch)\n        return None\n    behind, ahead = counts\n    dirty = [line for line in git(\'status\', \'--porcelain\', \'--untracked-files=all\').stdout.splitlines() if line]\n    return branch, behind, ahead, dirty\n\n\ndef left_right(branch):\n    """→ (本機落後, 領先)，跟 origin 同名分支比；origin 上沒有這條分支回傳 None。"""\n    counts = git(\'rev-list\', \'--left-right\', \'--count\', \'origin/%s...HEAD\' % branch)\n    return None if counts.returncode else tuple(int(n) for n in counts.stdout.split())\n\n\ndef interpreter():\n    return \'python3\' if shutil.which(\'python3\') and sys.platform != \'win32\' else \'python\'\n\n\ndef busy_lines(text):\n    return [line for line in text.splitlines() if \'**工作中**\' in line]\n\n\ndef origin_text(branch):\n    return git(\'show\', \'origin/%s:%s\' % (branch, HANDOFF)).stdout\n\n\ndef field(line):\n    """「- **工作中**：值」→ 值（去頭尾空白）。"""\n    return line.partition(\'：\')[2].strip()\n\n\ndef origin_busy(branch):\n    return busy_lines(origin_text(branch))\n\n\ndef is_free(lines):\n    return len(lines) == 1 and field(lines[0]).strip(\'`\') == FREE\n\n\ndef identity(text):\n    """「`機器` ／ `工具` ／ `session 名`，2026-… 開工」→ 各段；去掉開工時間、反引號與空白。缺機器或工具回傳 None。"""\n    text = text.strip()\n    if \'\\n\' in text:\n        return None\n    text = re.sub(r\'（開工[^（）]*）$\', \'\', text)\n    text = re.sub(r\'，[^，]*開工$\', \'\', text)\n    parts = tuple(part.strip(\' \\t\\u3000`\').strip() for part in text.split(\'／\'))\n    if len(parts) < 2 or not all(parts) or \'｜\' in parts[1]:\n        return None\n    return parts\n\n\ndef is_mine(lines, mine):\n    return mine is not None and len(lines) == 1 and identity(field(lines[0])) == mine\n\n\ndef describe(lines):\n    return \'；\'.join(lines) or \'讀不到那一行\'\n\n\ndef bad_claim(text):\n    print(\'[claim] 停：--claim 至少要寫「機器 ／ 工具」，可以再加「 ／ session 名」；收到的是「%s」；沒有改任何東西\' % text)\n    return STOP\n\n\ndef stamp_now():\n    """→ (當下時間, \'+08\' 或 \'+05:30\' 這種時區)。"""\n    when = datetime.datetime.now().astimezone()\n    offset = when.strftime(\'%z\')\n    return when, offset[:3] if offset.endswith(\'00\') else offset[:3] + \':\' + offset[3:]\n\n\ndef run_check(name, *extra, reuse=False):\n    """跑專案的一支驗證程式 → (結束碼, 判定那一行)。沒有這支就算未驗證（1）。reuse：准它沿用上次的完整結果。"""\n    path = ROOT / name\n    if not path.exists():\n        print(\'[verify] 沒有 %s：這一項未驗證\' % name)\n        return 1, \'沒有 %s\' % name\n    env = {key: value for key, value in os.environ.items() if key != REUSE}\n    done = subprocess.run([sys.executable, \'-X\', \'utf8\', name, *extra], cwd=ROOT, capture_output=True, text=True,\n                          encoding=\'utf-8\', errors=\'replace\', env=dict(env, **{REUSE: \'1\'}) if reuse else env)\n    kept = [line for line in done.stdout.splitlines() if line.strip()]\n    print(\'\\n\'.join(kept))\n    if done.stderr.strip():\n        print(done.stderr.strip())\n    verdict = next((line for line in reversed(kept) if line.startswith(\'判定：\')), \'沒印判定\')\n    print(\'[verify] %s：exit=%d\' % (\' \'.join((name,) + extra), done.returncode))\n    return done.returncode, verdict\n\n\ndef worst(*codes):\n    """兩個驗證結果合成一個結束碼：有未達成（2）就是 2，有未驗證（其他非 0）就是 1。"""\n    return 2 if 2 in codes else (1 if any(codes) else 0)\n\n\ndef work_branch(text):\n    """HANDOFF.md 的「工作分支」寫的分支名；寫「無」或讀不出來回傳 None。"""\n    rows = [line for line in text.splitlines() if \'**工作分支**\' in line]\n    if len(rows) != 1 or field(rows[0]).startswith(\'無\'):\n        return None\n    name = re.search(r\'`([^`\\s]+)`\', field(rows[0]))\n    return name.group(1).split(\'@\')[0].strip() if name else None\n\n\ndef default_branch():\n    """origin 的預設分支名；本機沒記就當 main。"""\n    done = git(\'symbolic-ref\', \'--short\', \'refs/remotes/origin/HEAD\')\n    return done.stdout.strip().partition(\'/\')[2] or \'main\'\n\n\ndef after_merge(branch, main):\n    """branch 已完全併進預設分支時該去哪條（預設分支的「工作分支」，寫「無」就是預設分支）；還沒併、預設分支指定的\n    就是 branch、或讀不到它的 HANDOFF.md 時回傳 None。留在併完的分支上接棒，標記等於沒佔住預設分支。\n    跟預設分支停在同一個 commit 時也換：剛開的分支要先寫進「工作分支」才會留著。"""\n    if branch == main or git(\'merge-base\', \'--is-ancestor\', \'origin/\' + branch, \'origin/\' + main).returncode:\n        return None\n    text = origin_text(main)\n    target = work_branch(text) or main\n    return None if not text or target == branch else target\n\n\ndef settle(branch, behind, ahead, dirty):\n    """接棒（--claim）前把本機帶到該做事的地方：換到「工作分支」、離開已併入預設分支的分支、快轉到 origin。\n    → 動過沒有；該換卻換不過去回傳 None。\n\n    只在工作樹乾淨、沒有領先、origin 上的「工作中」是空的時候動，不會弄丟東西；其他情形留給 takeover 照舊停下。"""\n    if dirty or ahead or not is_free(origin_busy(branch)):\n        return False\n    moved, why, wanted = False, \'HANDOFF.md 的「工作分支」\', work_branch(origin_text(branch))\n    if wanted in (None, branch):\n        main = default_branch()\n        target = after_merge(branch, main)\n        if target == main and not is_free(origin_busy(main)):\n            print(\'[branch] 停：%s 已併入 %s，該在 %s 接棒，但它的「工作中」不是「%s」（%s）；沒換分支，沒寫開工標記\'\n                  % (branch, main, main, FREE, describe(origin_busy(main))))\n            return None\n        if target:\n            wanted, why = target, \'%s 已併入 %s\' % (branch, main)\n    if wanted and wanted != branch:\n        if rerun:\n            print(\'[branch] 停：已經換到 %s，它的 HANDOFF.md 又把「工作分支」寫成 %s；沒寫開工標記\' % (branch, wanted))\n            return None\n        switched = git(\'switch\', \'--quiet\', wanted)\n        if switched.returncode:\n            print(\'[branch] 停：該換到 %s（%s），git switch %s 失敗：%s；沒寫開工標記\'\n                  % (wanted, why, wanted, switched.stderr.strip()))\n            return None\n        print(\'[branch] 已從 %s 換到 %s（%s）\' % (branch, wanted, why))\n        branch, moved = wanted, True\n        counts = left_right(branch)\n        if counts is None:\n            print(\'[branch] 停：origin 上沒有分支 %s；沒寫開工標記\' % branch)\n            return None\n        behind, ahead = counts\n    if behind and not ahead and is_free(origin_busy(branch)):\n        news = out(\'log\', \'--oneline\', \'-10\', \'HEAD..origin/\' + branch)\n        out(\'merge\', \'--ff-only\', \'--quiet\', \'origin/\' + branch)\n        print(\'[git] 本機原本落後 %d 個 commit，已快轉：\\n%s\' % (behind, news))\n        moved = True\n    return moved\n\n\ndef takeover(args):\n    mine = identity(args.claim) if args.claim is not None else None\n    if args.claim is not None and mine is None:\n        return bad_claim(args.claim)\n    now = state()\n    if now is None:\n        return STOP\n    branch, behind, ahead, dirty = now\n    if mine is not None:\n        moved = settle(branch, behind, ahead, dirty)\n        if moved is None:\n            return STOP\n        if moved:       # 快轉後這支程式與驗證程式都可能換了版本，用新的從頭跑\n            sys.stdout.flush()\n            return subprocess.run([sys.executable, \'-X\', \'utf8\', __file__, *sys.argv[1:]], cwd=ROOT,\n                                  env=dict(os.environ, **{SETTLED: \'1\'})).returncode\n    seen = out(\'rev-parse\', \'origin/\' + branch)\n    print(\'[git] 分支 %s；本機落後 origin %d 個 commit、領先 %d 個；HEAD %s，origin %s\' % (\n        branch, behind, ahead, out(\'rev-parse\', \'--short\', \'HEAD\'), seen[:7]))\n    print(\'[git] 未提交或未追蹤 %d 個檔%s\' % (len(dirty), (\'：\' + \'；\'.join(dirty[:10])) if dirty else \'\'))\n    print(\'[git] 最近 commit（origin）：\')\n    print(out(\'log\', \'--oneline\', \'-3\', \'origin/\' + branch))\n    text = origin_text(branch)\n    print(\'[handoff] 以下是 origin/%s 的 %s\' % (branch, HANDOFF))\n    print(text.rstrip() or \'（origin 上沒有 %s）\' % HANDOFF)\n    if behind or ahead or dirty:\n        print(\'[verify] 沒跑：本機跟 origin 不一致或有未提交的檔，照 mode-a-stop.md 的 A1 判讀\'\n              + (\'；也沒寫開工標記\' if args.claim else \'\'))\n        return STOP\n    wanted = work_branch(text)\n    if wanted and wanted != branch:\n        print(\'[branch] 停：HANDOFF.md 的「工作分支」是 %s，目前在 %s；先 git switch %s 再重跑（mode-a.md 的 A2）\'\n              % (wanted, branch, wanted))\n        return STOP\n    command = [line for line in text.splitlines() if \'**驗證指令**\' in line]\n    if command and VERIFY_STATE not in command[0]:\n        print(\'[verify] HANDOFF.md 的驗證指令不是 %s：除了下面兩項，照它另外跑一次（共用規則 3）：%s\'\n              % (VERIFY_STATE, field(command[0])))\n    code = worst(run_check(VERIFY_STATE, reuse=True)[0], run_check(CHECK_SYSTEM, \'--quiet\')[0])\n    if mine is None:\n        return code\n    busy = busy_lines(text)\n    if is_mine(busy, mine):\n        print(\'[claim] origin 上的「工作中」已經是本 session，不重寫：%s\' % busy[0])\n        return code\n    if not is_free(busy):\n        print(\'[claim] 沒寫：origin 上的「工作中」不是「%s」（%s），照 mode-a-stop.md 的 A2.5 停下來\'\n              % (FREE, describe(busy)))\n        return STOP\n    path = ROOT / HANDOFF\n    local = path.read_text(encoding=\'utf-8\')\n    when, offset = stamp_now()\n    line = busy[0]\n    claimed = line[:line.index(\'：\') + 1] + \'%s，%s (%s) 開工\' % (\n        \' ／ \'.join(\'`%s`\' % part for part in mine), when.strftime(\'%Y-%m-%d %H:%M\'), offset)\n    path.write_text(local.replace(line, claimed, 1), encoding=\'utf-8\', newline=\'\\n\')\n    message = paragraphs(args.m) if args.m else \'chore(handoff): %s 開工\\n\' % mine[0]\n    if stage([str(path)]) is None:\n        return STOP\n    done = commit_staged(message)\n    if done:\n        return done\n    if git(\'fetch\', \'--quiet\', \'origin\').returncode:\n        print(\'[push] 沒推：再 fetch 失敗，不知道 origin 有沒有前進；開工 commit 留在本機，這次沒有標記保護\')\n        return STOP\n    if out(\'rev-parse\', \'origin/\' + branch) != seen:\n        print(\'[push] 沒推：origin 在接棒後前進了，開工 commit 留在本機；照 mode-a-stop.md 的 A1 判讀，這次沒有標記保護\')\n        return STOP\n    pushed = push_and_confirm(branch, mine)\n    if pushed:\n        print(\'[claim] push 沒成功就不是「已標記」：問使用者要不要在沒有標記保護的狀態下繼續\')\n        return pushed\n    if args.hook:\n        print(CLAIMED)\n        return code\n    print(NEXT_CLAIM)\n    print(\'[next] \' + REPORT)\n    print(next_steps(\' ／ \'.join(mine)))\n    return code\n\n\ndef paragraphs(parts):\n    """多個 -m → 一則訊息，每個一段。"""\n    return \'\\n\\n\'.join(part.strip() for part in parts if part.strip()) + \'\\n\'\n\n\ndef read_message(args):\n    if args.m is None and args.F is None:\n        raise SystemExit(\'要給 -m 或 -F\')\n    if args.F is not None and (args.m is not None or len(args.F) > 1):\n        raise SystemExit(\'-m 跟 -F 只能用一種，-F 只能給一次；沒有改任何東西\')\n    message = paragraphs(args.m) if args.m is not None else (\n        sys.stdin.read() if args.F[0] == \'-\' else pathlib.Path(args.F[0]).read_text(encoding=\'utf-8\'))\n    if not message.strip():\n        raise SystemExit(\'commit 訊息是空的\')\n    return message\n\n\ndef holds(branch, mine, verb):\n    """origin 上的「工作中」是不是 mine；不是就印原因。"""\n    busy = busy_lines(origin_text(branch))\n    if is_mine(busy, mine):\n        return True\n    print(\'[%s] 沒做：origin 上的「工作中」不是「%s」（%s），照共用規則 1、4 停下來；沒有改任何東西。\'\n          \'是「%s」就先用 takeover --claim 寫開工標記\' % (verb, \' ／ \'.join(mine), describe(busy), FREE))\n    return False\n\n\ndef ready(args, verb):\n    """commit 與 handoff 共用的前置檢查 → (分支, 領先, 未提交清單, 身分)，或結束碼。"""\n    mine = identity(args.claim)\n    if mine is None:\n        return bad_claim(args.claim)\n    now = state()\n    if now is None:\n        return STOP\n    branch, behind, ahead, dirty = now\n    if behind:\n        print(\'[git] 本機落後 origin %d 個 commit：先同步再%s，沒有改任何東西\' % (behind, verb))\n        return STOP\n    return branch, ahead, dirty, mine\n\n\ndef commit(args):\n    message = read_message(args)\n    got = ready(args, \'提交\')\n    if isinstance(got, int):\n        return got\n    branch, _ahead, _dirty, mine = got\n    if not holds(branch, mine, \'commit\'):\n        return STOP\n    staged = stage(args.files)\n    if staged is None:\n        return STOP\n    code = gate()\n    if code:\n        return code\n    return commit_staged(message) or push_and_confirm(branch, mine)\n\n\nEDIT = re.compile(r\'^@@ (換|刪|加|改) (.+)$\')\n\n\ndef apply_edits(text, script):\n    """照 script 改 text；→ (改好的全文, 問題清單)。有問題時全文不能用。\n\n    一條改法一個「@@ 動作 對象」，下面到下一個 @@ 為止是新內容：換＝整行換掉、刪＝整行刪掉、加＝插在那一行後面，\n    對象是那一行的開頭；改＝換掉一段字串，對象是那段字串。對象都要剛好對到一處：對錯行會改掉別的事，寧可停。\n    只給行的開頭是為了少寫字，HANDOFF.md 的一行常有兩三百字。"""\n    steps, problems = [], []\n    for line in script.replace(\'\\r\\n\', \'\\n\').split(\'\\n\'):\n        found = EDIT.match(line)\n        if found:\n            steps.append((found.group(1), found.group(2).rstrip(), []))\n        elif line.startswith(\'@@\'):\n            problems.append(\'看不懂「%s」\' % line)\n        elif steps:\n            steps[-1][2].append(line)\n        elif line.strip():\n            problems.append(\'第一個 @@ 之前有內容「%s」\' % line[:40])\n    if not steps:\n        problems.append(\'沒有任何改法\')\n    for action, target, body in steps:\n        while body and not body[-1].strip():\n            body.pop()\n        if action in \'換加\' and not body or action == \'刪\' and body:\n            problems.append(\'「%s %s」%s新內容\' % (action, target[:40], \'不該有\' if body else \'沒有\'))\n            continue\n        if action == \'改\':\n            hits = text.count(target)\n            if hits == 1:\n                text = text.replace(target, \'\\n\'.join(body), 1)\n        else:\n            lines = text.split(\'\\n\')\n            rows = [i for i, line in enumerate(lines) if line.startswith(target)]\n            hits = len(rows)\n            if hits == 1:\n                keep = lines[rows[0]:rows[0] + 1] if action == \'加\' else []\n                lines[rows[0]:rows[0] + 1] = keep + body\n                text = \'\\n\'.join(lines)\n        if hits != 1:\n            problems.append(\'「%s %s」對到 %d 處，要剛好 1 處\' % (action, target[:40], hits))\n    return text, problems\n\n\ndef heavy_lines(text):\n    """快滿時給模型看的清單：哪幾行大、各佔多少，由大到小；還不到目標附近或沒有大的行就回傳空字串。\n\n    模型寫改法時算不準位元組，刪不夠就退回，多跑一趟要重讀整段對話（2026-12 部署專案 34 次交棒有 26 次）。\n    每行附的開頭只對到那一行，可以直接當 @@ 的對象。標題與程式自己會改的行不列。"""\n    rows, found = text.split(\'\\n\'), []\n    if len(text.encode(\'utf-8\')) <= HANDOFF_TARGET_BYTES - HEAVY_MARGIN:\n        return \'\'\n    for row in rows:\n        size = len(row.encode(\'utf-8\')) + 1\n        if size < HEAVY_LINE or row.startswith((\'#\', VERIFIED, \'- **交接時間**\')) or \'**工作中**\' in row:\n            continue\n        for length in range(HEAVY_HEAD, len(row) + 1):\n            head = row[:length].rstrip()\n            if sum(other.startswith(head) for other in rows) == 1:\n                found.append((size, head))\n                break\n    return (\'較大的行（位元組與那一行的開頭，可以直接當 @@ 的對象；刪掉整行就少這麼多）：\\n%s\\n\' % \'\\n\'.join(\n        \'%d %s\' % one for one in sorted(found, key=lambda one: -one[0]))) if found else \'\'\n\n\ndef by_hand(text):\n    """HANDOFF.md 要由人或模型核對的行：去掉本程式自己會改的三行與結尾空行。"""\n    return [line.rstrip() for line in text.rstrip().splitlines()\n            if \'**工作中**\' not in line and not line.startswith((\'- **交接時間**：\', VERIFIED))]\n\n\ndef untouched(text, mine):\n    """這一棒有沒有動過 HANDOFF.md：text 跟開工標記那個 commit 的版本比，中途提交過的更新也算動過。\n\n    Antigravity CLI 漏了 --edit，標記照樣解除，過時的「還沒有 commit」留給下一棒（2027-01-02）。"""\n    start = None\n    for commit in git(\'log\', \'--first-parent\', \'--format=%H\', \'--\', HANDOFF).stdout.split():\n        old = git(\'show\', \'%s:%s\' % (commit, HANDOFF)).stdout\n        if not is_mine(busy_lines(old), mine):\n            break\n        start = old\n    return start is not None and by_hand(start) == by_hand(text)\n\n\ndef stale_author(text, mine):\n    """「交棒者」那一行沒寫這一棒的工具名就回傳那一行；寫了、或沒有剛好一行（欄位由 check_system 管）回傳 None。\n\n    只比工具名的第一個字（Claude、Codex、Antigravity），CLI 或 App 怎麼寫都認。停下時模型直接加 --unchanged\n    就交棒（Antigravity CLI，2027-01-02），所以這一項 --unchanged 也跳不過。"""\n    rows = [line for line in text.splitlines() if line.startswith(\'- **交棒者**：\')]\n    return rows[0] if len(rows) == 1 and mine[1].split()[0].lower() not in rows[0].lower() else None\n\n\ndef handoff(args):\n    if args.edit == \'-\' and args.F == [\'-\']:\n        raise SystemExit(\'--edit - 跟 -F - 不能一起用：標準輸入只有一份；沒有改任何東西\')\n    message = read_message(args)\n    got = ready(args, \'交棒\')\n    if isinstance(got, int):\n        return got\n    branch, ahead, dirty, mine = got\n    resumed = resume(branch, ahead, dirty, mine)\n    if resumed is not None:\n        return resumed\n    if not holds(branch, mine, \'handoff\'):\n        return STOP\n    if refuse_missing(args.files):      # 要在改 HANDOFF.md 之前查\n        return STOP\n    path = ROOT / HANDOFF\n    text = path.read_text(encoding=\'utf-8\')\n    if args.edit is not None:\n        script = sys.stdin.read() if args.edit == \'-\' else pathlib.Path(args.edit).read_text(encoding=\'utf-8-sig\')\n        text, problems = apply_edits(text, script)\n        if problems:\n            print(\'[edit] 沒交棒：--edit 有 %d 條不能用，整批沒套用，沒有改任何東西：\\n%s\'\n                  % (len(problems), \'\\n\'.join(\'  - \' + one for one in problems)))\n            return STOP\n    lines = text.split(\'\\n\')\n    local = [i for i, line in enumerate(lines) if \'**工作中**\' in line]\n    stamps = [i for i, line in enumerate(lines) if line.startswith(\'- **交接時間**：\')]\n    if len(local) != 1 or len(stamps) != 1:\n        print(\'[handoff] 沒交棒：本機 %s 的「工作中」或「交接時間」不是剛好一行；沒有改任何東西\' % HANDOFF)\n        return STOP\n    author = stale_author(text, mine)\n    if author:\n        if args.edit is not None:       # 改法留著，重跑時只要再給這一條\n            path.write_text(text, encoding=\'utf-8\', newline=\'\\n\')\n        print(\'[handoff] 沒交棒：%s的「交棒者」沒寫這一棒的工具「%s」，還是之前的內容：%s；%s。加 --unchanged 也跳不過\'\n              % (HANDOFF + \' \', mine[1], author, \'--edit 已套用到本機，重跑同一行，--edit 只給還沒改的\' if args.edit is not None\n                 else \'沒有改任何東西。讀一遍 HANDOFF.md 逐欄核對（目前進度、未完成／下一步、驗證、懸置事項），\'\n                      \'把「交棒者」跟過時的用 --edit 一起給，重跑同一行\'))\n        return STOP\n    if not args.unchanged and untouched(text, mine):\n        print(\'[handoff] 沒交棒：%s 除了程式自己改的行，跟接棒時一模一樣；沒有改任何東西。沒做事也要逐欄核對\'\n              \'（交棒者、目前進度、未完成／下一步、驗證、懸置事項），把過時的用 --edit 一起給，重跑同一行。\'\n              \'每一欄都核對過、真的沒有要改的，才加 --unchanged 重跑\' % HANDOFF)\n        return STOP\n    line = lines[local[0]]\n    freed = line[:line.index(\'：\') + 1] + FREE\n    size = len(\'\\n\'.join(lines).replace(line, freed, 1).encode(\'utf-8\'))\n    # 制度檢查也會擋行數，但那要等專案的測試跑完；驗證結果那一行還沒有的話，等一下會多一行。\n    rows = len(text.splitlines()) + (not any(one.startswith(VERIFIED) for one in lines))\n    over = []\n    if size > HANDOFF_MAX_BYTES - HANDOFF_RESERVE:\n        over.append(\'有 %d 位元組，交棒時最多 %d（上限 %d，留 %d 給下一棒的開工標記與驗證結果）\' % (\n            size, HANDOFF_MAX_BYTES - HANDOFF_RESERVE, HANDOFF_MAX_BYTES, HANDOFF_RESERVE))\n    if rows > HANDOFF_MAX_LINES:\n        over.append(\'有 %d 行（含驗證結果那一行），超過 %d\' % (rows, HANDOFF_MAX_LINES))\n    if over:\n        if args.edit is not None:       # 改法留著，重跑時只要再給刪減的那幾條，不必整批重寫\n            path.write_text(text, encoding=\'utf-8\', newline=\'\\n\')\n        print(\'[handoff] 沒交棒：%s %s；%s\' % (HANDOFF, \'、\'.join(over), (\n            \'--edit 已套用到本機，重跑同一行，--edit 只給要再刪減的\' if args.edit is not None\n            else \'先精簡再重跑，沒有改任何東西\')))\n        print(\'[handoff] 一次刪到 %d 位元組、%d 行以內，不要只刪到剛好。%s\' % (\n            HANDOFF_TARGET_BYTES, HANDOFF_TARGET_LINES, heavy_lines(text)))\n        return STOP\n    when, offset = stamp_now()\n    lines[local[0]] = freed\n    lines[stamps[0]] = \'- **交接時間**：%s（%s）\' % (when.strftime(\'%Y-%m-%d %H:%M\'), offset)\n    path.write_text(\'\\n\'.join(lines), encoding=\'utf-8\', newline=\'\\n\')\n    print(\'[handoff] 本機 %s：工作中改回「%s」，%s\' % (HANDOFF, FREE, lines[stamps[0]][2:]))\n    files = list(args.files)\n    if not any(pathlib.Path(name).resolve() == path for name in files):\n        files.append(str(path))\n    if stage(files) is None:\n        return failed_handoff(STOP)\n    code = gate()       # 先查交接檔：不到一秒；有問題就不必等專案的測試跑完才知道\n    if code:\n        return failed_handoff(code)\n    service, service_verdict = run_check(VERIFY_STATE, reuse=True)\n    value = VERIFIED + \'%s %s（%s）：%s exit=%d（%s）；%s --staged 通過\' % (\n        PLATFORMS.get(sys.platform, sys.platform), when.strftime(\'%Y-%m-%d %H:%M\'), offset,\n        VERIFY_STATE, service, service_verdict.removeprefix(\'判定：\'), CHECK_SYSTEM)\n    if record(path, value):\n        if stage(files) is None:\n            return failed_handoff(STOP)\n        print(\'[verify] %s 寫了驗證結果，再驗一次要提交的內容\' % HANDOFF)\n        code = gate()\n        if code:\n            return failed_handoff(code)\n    code = commit_staged(message) or push_and_confirm(branch, None)\n    if code:\n        return failed_handoff(code)\n    print(NEXT_HANDOFF)\n    return 0\n\n\ndef failed_handoff(code):\n    print(\'[handoff] 沒交棒完成：%s 的改動留在本機，照上面的原因處理後重跑（--edit 給過的不要再給）\'\n          \'（push 失敗時交棒 commit 也留在本機，重跑同一行會直接重推它，不另提交）\' % HANDOFF)\n    return code\n\n\ndef record(path, value):\n    """把交棒提交的驗證結果寫進 HANDOFF.md（取代舊的那一行，沒有就加在「驗證指令」下一行）；→ 有沒有寫。"""\n    text = path.read_text(encoding=\'utf-8\').split(\'\\n\')\n    found = [i for i, line in enumerate(text) if line.startswith(VERIFIED)]\n    anchor = [i for i, line in enumerate(text) if line.startswith(\'- **驗證指令**\')]\n    if len(found) == 1:\n        text[found[0]] = value\n    elif not found and len(anchor) == 1:\n        text.insert(anchor[0] + 1, value)\n    else:\n        print(\'[handoff] 沒寫驗證結果：%s 找不到剛好一行「驗證指令」或「交棒提交的驗證」\' % HANDOFF)\n        return False\n    path.write_text(\'\\n\'.join(text), encoding=\'utf-8\', newline=\'\\n\')\n    print(\'[handoff] %s 寫入：%s\' % (HANDOFF, value[2:]))\n    return True\n\n\ndef is_handoff_commit(rev, mine):\n    """rev 是不是把 mine 的「工作中」改回「無（已交棒）」的那個 commit。"""\n    after, before = git(\'show\', \'%s:%s\' % (rev, HANDOFF)), git(\'show\', \'%s~1:%s\' % (rev, HANDOFF))\n    if after.returncode or before.returncode:\n        return False\n    return is_free(busy_lines(after.stdout)) and is_mine(busy_lines(before.stdout), mine)\n\n\ndef resume(branch, ahead, dirty, mine):\n    """上一次 handoff 已 commit 但 push 失敗（或其實推上了）時接續 → 結束碼；不是這種情況回傳 None。"""\n    if not is_handoff_commit(\'HEAD\', mine):\n        return None\n    head = out(\'rev-parse\', \'--short\', \'HEAD\')\n    if not ahead:\n        if not is_free(busy_lines(origin_text(branch))):\n            return None\n        print(\'[handoff] 已交棒完成：origin 已有本 session 的交棒 commit %s，「工作中」是「%s」；沒有改任何東西\'\n              % (head, FREE))\n        if dirty:\n            print(\'[handoff] 但本機還有未提交或未追蹤的檔：%s；交棒完成要求本機沒有留下沒推的東西\' % \'；\'.join(dirty[:10]))\n            return STOP\n        print(NEXT_HANDOFF)\n        return 0\n    if dirty:\n        print(\'[handoff] 本機已有沒推上的交棒 commit %s，但還有未提交或未追蹤的檔：%s；沒有重推，先處理這些檔\'\n              % (head, \'；\'.join(dirty[:10])))\n        return STOP\n    if not holds(branch, mine, \'handoff\'):\n        return STOP\n    print(\'[handoff] 上一次的交棒 commit 還沒推上，重推（已驗證過，不另提交、不再驗證）：\')\n    print(out(\'log\', \'--oneline\', \'origin/%s..HEAD\' % branch))\n    code = push_and_confirm(branch, None)\n    if code == 0:\n        print(NEXT_HANDOFF)\n    return code\n\n\ndef refuse_missing(files):\n    """指定的檔在工作樹、index 與上一個 commit 都沒有（多半是檔名打錯）→ 印出來並回傳 True，什麼都不 stage。\n\n    git rm --ignore-unmatch 對不存在的路徑也回 0；不先查，打錯的檔會被默默跳過、其餘照樣提交並推送（2026-12-22）。\n    """\n    missing = []\n    for name in files:\n        path = pathlib.Path(name).resolve()\n        if path.exists() or not path.is_relative_to(ROOT):\n            continue\n        rel = path.relative_to(ROOT).as_posix()\n        if not (git(\'--literal-pathspecs\', \'ls-files\', \'-z\', \'--\', rel).stdout\n                or git(\'ls-tree\', \'-z\', \'HEAD\', \'--\', rel).stdout):\n            missing.append(name)\n    if missing:\n        print(\'[git] 找不到指定的檔：%s（工作樹、index 與上一個 commit 都沒有，檔名打錯？）；沒有 stage、沒有提交\'\n              % \'、\'.join(missing))\n    return bool(missing)\n\n\ndef stage(files):\n    """逐檔 stage（不用 -A）→ staged 清單；失敗或 staged 裡有沒指定的檔回傳 None（staged 保留）。"""\n    if refuse_missing(files):\n        return None\n    wanted = set()\n    for name in files:\n        path = pathlib.Path(name).resolve()\n        if not path.is_relative_to(ROOT):\n            print(\'[git] %s 不在這個專案裡\' % name)\n            return None\n        # 工作樹上已刪的檔照指定的路徑記成刪除；git add 一個不在 index 也不在工作樹的路徑會失敗。\n        verb = (\'add\', \'--\') if path.exists() else (\n            \'--literal-pathspecs\', \'rm\', \'--cached\', \'--ignore-unmatch\', \'-q\', \'--\')\n        if git(*verb, str(path)).returncode:\n            print(\'[git] git add %s 失敗\' % name)\n            return None\n        wanted.add(path.relative_to(ROOT).as_posix())\n    staged = [name for name in git(\'diff\', \'--cached\', \'--name-only\', \'-z\', check=True).stdout.split(\'\\0\') if name]\n    extra = [name for name in staged if name not in wanted\n             and not any(name.startswith(w.rstrip(\'/\') + \'/\') for w in wanted)]\n    print(\'[staged] \' + (\'、\'.join(staged) if staged else \'（空）\'))\n    if not staged:\n        print(\'[git] 沒有可提交的改動\')\n        return None\n    if extra:\n        print(\'[git] staged 裡有沒指定的檔：%s；停下來，staged 保留\' % \'、\'.join(extra))\n        return None\n    return staged\n\n\ndef gate():\n    """提交前：空白錯誤與制度檢查 --staged，都過才回 0（staged 保留）。"""\n    spaces = git(\'diff\', \'--cached\', \'--check\')\n    if spaces.returncode:\n        print((spaces.stdout or spaces.stderr).strip())\n        print(\'[commit] 沒提交：git diff --cached --check 抓到空白錯誤；staged 保留\')\n        return STOP\n    code = run_check(CHECK_SYSTEM, \'--staged\', \'--quiet\')[0]\n    if code:\n        print(\'[commit] 沒提交：%s --staged 沒通過；staged 保留\' % CHECK_SYSTEM)\n        return code\n    return 0\n\n\ndef commit_staged(message):\n    done = git(\'commit\', \'-q\', \'-F\', \'-\', stdin=message)\n    if done.returncode:\n        print(\'[commit] 失敗：\' + (done.stderr or done.stdout).strip())\n        return STOP\n    print(\'[commit] \' + out(\'log\', \'--oneline\', \'-1\'))\n    return 0\n\n\ndef push_and_confirm(branch, mine):\n    """push 到 origin 同名分支（不 force），再 fetch 印 origin 的「工作中」。mine：push 後它應該是這個身分；\n    None 表示應該是「無（已交棒）」。"""\n    push = git(\'push\', \'origin\', \'HEAD:refs/heads/\' + branch)\n    if push.returncode:\n        print(\'[push] 失敗，commit 留在本機：\' + (push.stderr or push.stdout).strip())\n        return STOP\n    fetched = git(\'fetch\', \'--quiet\', \'origin\').returncode == 0\n    head, remote = out(\'rev-parse\', \'--short\', \'HEAD\'), out(\'rev-parse\', \'--short\', \'origin/\' + branch)\n    print(\'[push] HEAD %s，origin/%s %s%s\' % (head, branch, remote, \'\' if head == remote else \'（不一致）\'))\n    if not fetched:\n        print(\'[push] push 已回報成功，但之後的 fetch 失敗：沒能再次確認 origin 現況\')\n    busy = busy_lines(origin_text(branch))\n    print(\'[handoff] origin 上的 \' + (\'；\'.join(busy) if len(busy) == 1 else\n                                      \'「工作中」不是剛好一行（%d 行），停下來查\' % len(busy)))\n    expected = is_free(busy) if mine is None else is_mine(busy, mine)\n    if len(busy) == 1 and not expected:\n        print(\'[handoff] origin 上的「工作中」跟預期不同，停下來查\')\n    return 0 if head == remote and expected else STOP\n\n\ndef hold_folder():\n    """同一個資料夾一次只讓一支會寫檔的程式跑 → (能不能往下做, 要留到結束的鎖)。\n\n    兩個 session 同時接棒時，一支會讀到另一支寫到一半的 HANDOFF.md，把空檔推上 origin（2026-12-23）。\n    用作業系統的檔案鎖：程式結束或被殺就自動放掉，留下的空檔不必清。鎖不了（沙箱不准寫 .git、檔案系統不支援）\n    不是有人在跑，說一聲、照沒有鎖的時候做；真的寫不了，後面的 git 會停。"""\n    handle = None\n    try:\n        handle = open(ROOT / out(\'rev-parse\', \'--git-path\', \'handoff-mutex\'), \'a\')\n        try:\n            import fcntl\n        except ImportError:         # Windows\n            import msvcrt\n            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)\n        else:\n            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)\n    except OSError as error:\n        if handle and error.errno in (errno.EAGAIN, errno.EACCES, errno.EDEADLK):\n            handle.close()\n            print(\'[lock] 停：同一個資料夾有另一支接棒、提交或交棒程式正在跑；沒有改任何東西，等它跑完再重跑同一行\')\n            return False, None\n        print(\'[lock] 沒鎖上（%s），照常往下做；這段時間不要在同一個資料夾開另一個 session 接棒或交棒\' % error)\n    return True, handle\n\n\ndef main():\n    # Windows 沒帶 -X utf8 時照系統編碼（如 cp950）讀寫，工具照 UTF-8 讀就是亂碼（2027-01-02 Codex CLI）。\n    for stream in (sys.stdin, sys.stdout, sys.stderr):\n        if stream is not None:\n            stream.reconfigure(encoding=\'utf-8\', errors=stream.errors)\n    parser = argparse.ArgumentParser(description=__doc__.split(\'\\n\')[0])\n    sub = parser.add_subparsers(dest=\'cmd\', required=True)\n    t = sub.add_parser(\'takeover\')\n    t.add_argument(\'--claim\', help=\'把 origin 上空著的「工作中」寫成這個身分並 push（機器 ／ 工具 ／ session 名）\')\n    t.add_argument(\'-m\', action=\'append\', help=\'開工標記的 commit 訊息，可給多次\')\n    t.add_argument(\'--hook\', action=\'store_true\', help=\'由接棒的 hook 呼叫：不印改名、回報與交棒步驟\')\n    for name in (\'commit\', \'handoff\'):\n        p = sub.add_parser(name)\n        p.add_argument(\'--claim\', required=True, help=\'本 session 開工時寫的身分；跟 origin 上的「工作中」不同就停\')\n        p.add_argument(\'-m\', action=\'append\', help=\'commit 訊息，可給多次，每個一段\')\n        p.add_argument(\'-F\', action=\'append\', help=\'從檔案讀 commit 訊息；- 是標準輸入\')\n        if name == \'handoff\':\n            p.add_argument(\'--edit\', help=\'套用到 HANDOFF.md 的改法：檔名，或 - 表示標準輸入\')\n            p.add_argument(\'--unchanged\', action=\'store_true\', help=\'逐欄核對過，HANDOFF.md 真的沒有要改的\')\n        p.add_argument(\'files\', nargs=\'+\' if name == \'commit\' else \'*\')\n    args = parser.parse_args()\n    global rerun\n    rerun = bool(os.environ.pop(SETTLED, None))\n    lock = None\n    # 只讀的接棒不寫檔，不必等；換過分支後重跑的那支，鎖還在叫它的那支手上。\n    if (args.cmd != \'takeover\' or args.claim is not None) and not rerun:\n        free, lock = hold_folder()\n        if not free:\n            return STOP\n    try:\n        return {\'takeover\': takeover, \'commit\': commit, \'handoff\': handoff}[args.cmd](args)\n    finally:\n        if lock:\n            lock.close()\n\n\nif __name__ == \'__main__\':\n    sys.exit(main())\n'
TEMPLATES['.bootstrap/handoff/SKILL.md'] = '---\nname: handoff\ndescription: 交接制度的參考檔（按需讀取，不是必讀）：接棒時 git 狀態不正常（落後、領先、分岔、fetch 失敗、來源不明的未提交變更、別人的「工作中」標記）怎麼判讀與處理；交棒時 HANDOFF.md 怎麼覆寫、怎麼安全提交與 push；中途同步；在還沒有這套制度的資料夾裡把骨架建起來（模式 0 建制）。規則本身在專案 AGENTS.md 的共用制度一節，衝突時以那裡為準。Triggers on 合併分支、併 main、接手、接棒、交棒、收工、換機器、同步進度、建制、導入這套制度、建立交接機制、幫我建 HANDOFF、新專案骨架、handoff、hand off、resume work、bootstrap project、set up handoff。\n---\n\n<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 交接與同步程序（參考檔入口）\n\n> **這個目錄是按需讀取的參考，不是制度成立的前提。** 必守的條件在專案 `AGENTS.md` 的共用制度一節；本目錄的步驟與它衝突時以 `AGENTS.md` 為準，使用者明確指示仍優先。\n>\n> 在程序細節上，**核心優先序：SKILL.md**（含同目錄的模式檔）優先於專案實例。專案自己的 override 寫在 `AGENTS.md` 的專用規則，只可加嚴；舊專案留著的 `docs/ai-notes/handover-protocol.md`（2026-11-17 起不再部署）是不同步的專案實例，升級時須人工遷移。不得在單一專案就地修改共用 skill，回範本修正再同步。模式 0 的權威是 project-bootstrap 的安裝程式 `bootstrap.py`。\n\n接棒或交棒時，Antigravity 桌面 App 不預先詢問模式；遇 `.git/` 寫入遭拒（`Operation not permitted`）依 [env.md 的沙箱阻擋處理](env.md#桌面-app-的權限模式與沙箱阻擋)停下提醒切換 Turbo。\n\n## 適用判斷（先做這一步）\n\n| 專案根目錄的狀態 | 走哪裡 |\n|---|---|\n| 使用者要繼續首次建制，且安裝程式留下的第一批工作尚未完成 | 優先讀 `mode-0.md` 的 0-4，依安裝輸出找交接檔，不重裝。既有專案缺遠端仍照模式 A 停下 |\n| 有 `AGENTS.md` ＋ `HANDOFF.md` | 適用，需要細節時往下找 |\n| 沒有，而且使用者**明講**要導入這套制度（建交接機制／建骨架／bootstrap） | **模式 0 建制** |\n| 沒有，使用者也沒提 | **本程序不適用**。直接做他要的事，**不要憑空建立交接檔案**；最多問一句「要不要導入這套交接制度？」，他說要才走模式 0 |\n\n專案沒有 `tools/verify_state.py`／`tools/check_system.py` 也能用：對應步驟改為「跳過並在回報寫明沒有該工具」，**不要自己發明驗證**。\n\n## 需要細節時讀哪個檔\n\n| 情況 | 模式 | 讀 |\n|---|---|---|\n| 這個資料夾還沒有這套制度，使用者要求建起來 | **0 建制** | `mode-0.md` |\n| 接棒、續作、換機器；已交棒後又要改檔 | **A 接棒** | `mode-a.md`（正常路徑，跑 `.bootstrap/handoff.py takeover`）；開場 `[facts]` 有不正常的值讀 `mode-a-stop.md` |\n| **使用者要求**交棒／收工／換人接手 | **B 交棒** | 正常照 hook 或 `takeover` 印的步驟；停下或有沒做完的工作讀 `mode-b.md` |\n| 工作告一段落；想拉最新或推一個安全點 | **C 同步** | `mode-b.md` 的 C 節 |\n| 開場沒有 `[facts]`；在 Codex 或 Windows 上：指令跑得久、hook 接線有改、Git 寫不進 `.git` | 任何模式 | `env.md`（依工具、依平台各讀一節） |\n\n- **使用者沒要求就不得自行交棒**：告一段落時自己判斷要不要 commit／push（C），不改 `↗`、不加次數。A5 開工標記與 C 中途安全點都不宣稱交棒。\n- **交棒時把半成品推到新分支**：推完要切回原持有開工標記的分支（例如 `main`），把那裡 `HANDOFF.md` 的「工作分支」寫成新分支、「工作中」改回 `無（已交棒）` 再推，下一棒才找得到。細節在 `mode-b.md` 的 B1。\n- **接棒時本機落後就先同步**：快轉成功後重讀 `HANDOFF.md`，再決定「未完成／下一步」的第 1 項；快轉前讀到的是舊版，照它做會重做或漏做。細節在 `mode-a-stop.md` 的 A1。\n- **模式檔與本檔同目錄**：專案有 `.bootstrap/handoff/` 就讀那裡（各工具 skill 目錄裡的 `SKILL.md` 只是指向它的指標），沒有就讀全域 `~/.claude/skills/handoff/`（Codex 與 Antigravity 是 `~/.agents/skills/handoff/`）。\n- 要改、質疑或想繞過任何一條規則之前，先讀專案 `docs/rationale.md` 的「共用規則的理由」。`mode-a.md` 與 `mode-a-stop.md`、`mode-b.md`、`mode-0.md` 衝突時以後三者為準；`env.md` 只寫環境差異，不改變共用狀態的判讀；它們全部與 `AGENTS.md` 衝突時以 `AGENTS.md` 為準。\n\n## 禁止的操作與停下來問的情況\n\n規則只在 `AGENTS.md`：禁止的操作是共用規則 7，停下來問的情況是共用規則 4、8，這裡不重寫，以免兩份各自演化。各種 git 異常（落後、領先、分岔、fetch 失敗、不能 fast-forward、遠端意外前進、沒有 upstream、來源不明的未提交變更、別人的「工作中」標記）怎麼判讀，在 `mode-a-stop.md`。\n\n規則沒列、這套程序另外要停下來問使用者的：\n\n- 功能分支要併進預設分支：要使用者驗收；文件與基建分支驗證過可以自己併（`mode-b.md` 的分支模型）。\n- 憑證缺失，或要跨機器搬憑證。\n- 建制（模式 0）：資料夾不是空的、已有 Git 歷史或 README；要覆蓋既有的 `.gitignore`／`README.md`；建 GitHub repo 與第一次 push。\n\n## session 命名（每則訊息都適用）\n\n格式、兩種狀態、何時改與交棒計數的規則在 `AGENTS.md` 共用規則的「session 命名」那一條，這裡不重寫，以免兩份各自演化。時間戳用開場 `[facts]` 第一行印的 `MM.DD.HH`。那一條沒講到的情況（漏改名、舊標題沒次數、續聊）在 `mode-b.md` 的「session 命名細則」；為什麼要改名在 `docs/rationale.md` 的共用規則 15。\n'
TEMPLATES['.bootstrap/handoff/env.md'] = '<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 工具與平台差異（按需讀取）\n\n本檔只寫環境怪癖與操作提醒，**不改變共用狀態的判讀**。「工作中」標記、`HANDOFF.md`、交棒完成的定義、push 前 hook 的行為，在各工具與平台都一樣，照 `AGENTS.md` 的共用制度與模式檔；本檔和它們衝突時以它們為準。\n\n先讀你所在工具的一節，再讀平台的一節。沒寫的就是目前沒有已知差異。\n\n**新增條目的條件**：觀察到重複發生的失敗，寫明工具版本、平台與日期。只限某工具或平台、會讓交接結果不同的規則（例如只在 Windows 擋下某種推送）不放這裡；它屬於共用制度，要各工具與平台一起加，並先經對照實測與使用者決定。\n\n## 開場沒有 [facts] 時依序查\n\n出現症狀才查，不必每次接棒都查版本。查到原因後照實回報，不把缺了開場事實的狀態當成正常。\n\n1. 手動重跑開場 hook（`AGENTS.md` 寫了路徑）。有輸出，表示 hook 本身正常，問題在工具沒有載入接線，往下查；沒有輸出或報錯，看 stderr。\n2. Codex：專案要先被信任。未信任的專案不載入專案的 `.codex/hooks.json`，開場就沒有 `[facts]`（`0.169.0-alpha.11.1` 會在 stderr 印 `Untrusted project-local configuration is disabled`；macOS，2026-11-16 連續兩格重現）。專案信任與 hook 審核是兩件事，兩者都要過，驗收方法見下方「hook 接線有改或同步過」。\n3. Windows：開場 hook 依序用 `python3`、`python` 產生輸出，WindowsApps 的 `python3` 別名可能找得到卻執行失敗（Codex CLI `0.166.0`，2026-11-16）。兩者都失敗時 hook 會在 stderr 報錯，回報使用者需要可執行的 Python。\n4. 回報時寫明工具與版本（例如 `codex --version`）。同一台機器可能有多個版本：2026-11-16 的 Mac 上，Codex App 外掛內附 `0.167.0-alpha.3.2`、ChatGPT App 內附 `0.169.0-alpha.11.1`，`PATH` 上一個都沒有。\n\n## Codex\n\n### 跑得久的指令\n\n驗證仍照專案要求執行；省的是工具往返與輸出，不省檢查。每次往返都重送整段上下文：2026-11-14 一次接棒，兩次驗證共空等 15 次呼叫，超過一半的輸入來自空等。以下是 Codex 桌面 App 2026-11-14 的實測用法，參數上限以當前工具 schema 為準：\n\n- `exec_command` 可先等 30000 ms；有 `session_id` 才用 `write_stdin` 等結果，勿每一兩秒輪詢。若透過 `functions.exec`，外層也要設 `// @exec: {"yield_time_ms": 60000}`，否則內層等 60 秒，外層仍在 30 秒交回。可在同一段 JS 先 `await exec_command`，尚未結束再 `await write_stdin` 等 30000 ms；超過一分鐘仍未完才回報進度並繼續等，不丟棄執行中的 promise。\n- 已在上下文讀過的規則不再整份讀；正常接棒不展開理由與歷史。必要的獨立讀取合併一批；驗證、stage、commit、fetch 比對、push 等有相依的動作維持順序，任一步失敗就停。\n- 成功驗證只回傳摘要與 exit code，完整輸出留本機暫存日誌；FAIL／SKIP 要讀細節。工具提供摘要選項才使用，不猜選項或吞掉結束碼。交棒已取得的結果依 B7 的失效條件決定是否重跑。\n\n### hook 接線有改或同步過\n\n**Codex hook 接線有改或同步過，就重新檢查信任並驗收實際執行。** 在互動 CLI 的 `/hooks` 或桌面 App 的 Hooks 設定審核當前定義，再於新 session 送出一則最小測試訊息；確認 hook 成功、輸出確實進入 context。只看檔案或信任狀態不算驗收：2026-11-01 在 Windows 的真專案上量到 hook 已信任，卻因 PATH 的 `bash` 指向缺少 `/bin/bash` 的 WSL 而 exit 1。模型呼叫仍依專案原有的額度與授權規則，不因這一項自動取得授權。\n\n### 全域 skill 位置\n\n專案沒有 `.bootstrap/handoff/` 時，讀 `~/.agents/skills/handoff/`（跟 Antigravity 共用一份）。舊位置 `~/.codex/skills/handoff/` 還留著時，Codex 會把兩份都列出來，可能讀到舊版（macOS CLI `0.174.0`，2026-12-23 用 `codex debug prompt-input` 核對）：裝好新位置後，請使用者移走舊的那份。\n\n## Antigravity CLI 與桌面 App\n\n### 桌面 App 的權限模式與沙箱阻擋\n\n只適用於 Antigravity 桌面 App。\n\n- 接棒與交棒時**不預先詢問**使用者是否為 Turbo，直接執行 Git 步驟（如 `git fetch`、`git add`、`git commit`）。\n- 辨識 App 與 CLI：桌面 App 的殼層環境會有 `ANTIGRAVITY_LS_ADDRESS` 與 `ANTIGRAVITY_CONVERSATION_ID`（並附內建 `conversations` 技能）。\n- 若執行 Git 操作時因終端沙箱無法寫入 `.git/`（例如 `.git/FETCH_HEAD`、`.git/index.lock` 或 `refs/...lock` 報 `Operation not permitted`），即暫停並請使用者查看輸入框旁的 Local Permissions，由使用者決定是否切換至 Turbo；不自行開啟 Turbo。切換前不修改交接檔、不提交、不推送，也不宣告交接完成。\n\n### 工具與平台差異\n\n- 2026-12-15 macOS CLI 1.5.25 與 App 2.41.1 實測：hook 程序從 `.agents/` 執行，輸入的 cwd 卻是工作區。在新對話送出第一則訊息後查開場事實。缺少時手動跑開場 hook 核對；hook 失敗可能直接放行。\n- 專案接線放 `.agents/hooks.json`。全域 handoff 裝在 `~/.agents/skills/handoff/`（跟 Codex 共用一份），複製完整六檔。舊位置 `~/.gemini/config/skills/handoff/` 優先，還留著就會讀到舊版：裝好新位置後，請使用者移走舊的那份。\n- **auto 模式擋本機提交**：2026-12-16 macOS CLI 1.5.25 實測，預設 auto 模式下，互動與非互動都一樣：`git add`、`git commit` 建立 `.git/index.lock` 回傳 128（Operation not permitted），fetch 寫 `.git/FETCH_HEAD` 回傳 255；allow 規則解不開。開工標記與交棒都要提交：遇到這個錯誤，請使用者離開 auto 模式（Shift+Tab 或設定 `agentMode`）並逐次核准，或自己在使用者層設定加 `command(git commit)` 等 allow 規則。\n- **非互動 `agy -p` 的提交看安全判斷**：2026-12-17 macOS CLI 1.5.25 日誌，沙箱擋下 `.git` 寫入後改要求不經沙箱執行時，auto 模式另以模型判斷是否放行（日誌 `autorun: safety gate`）。判斷不放行或判斷服務 503 時，非互動模式自動拒絕（`soft-denying tool confirmation`）並結束對話，沒有回覆。同一類提交有時放行、有時被拒；指令越單純越可能放行，但沒有保證。\n- **Windows CLI 預設 auto 沙箱與 1.6.0 headless 拒權**：2026-12-17（CLI 1.5.31／1.5.32）與 2026-12-18（CLI 1.6.0）Windows 11 實測，預設 `auto` 沙箱除封鎖 `.git/index.lock`（`Permission denied`）外，推往本機 bare origin 時 MSYS2 `sh.exe` 會報 `NtCreateDirectoryObject ... 0xC0000022`，沙箱內呼叫 `python`／`py` 也可能遭拒；PowerShell 沙箱常先印出 `InitializeDefaultDrives 作業失敗`（未碰受限路徑時仍可 exit 0）。在 1.6.0 非互動 `agy -p` 轉沙箱外執行時，串接多條 Git 指令（如 `git add ...; git commit ...; git push`）特別容易遭 safety-gate 要求詢問而被 headless 自動拒絕（`stderr` 報 `required the "command" permission`、無回覆、`result.denied_actions` 含 `command`）。拆成單純指令可降低拒率，但穩定寫入與推送仍需使用者主動離開 `auto` 模式或逐次核准。\n- **App 的 Request Review（預設）與 Auto 都擋本機提交**。2026-12-16 macOS App 2.41.1 實測，兩種設定下 `git commit` 都無法建立 `.git/index.lock`（128），另測 `git fetch origin`（Request Review 接在 push 後，Auto 接在 commit 後），都無法開啟 `.git/FETCH_HEAD`（255）。Turbo 對該對話的所有指令都不設限，是否切換由使用者決定。使用者同意時，在輸入框旁的 Local Permissions 選 Turbo，只套用到該對話。實測可暫存、提交、推送至本機 origin 並 fetch。網路遠端未驗證。\n- **剛信任的工作區，第一個互動對話不載入專案 hook**：沒有開場事實，也沒有 push 前提醒。開新對話再開工。範本不改使用者層設定。推送回傳 0 卻報 `main.lock` 錯時，先核對遠端實際提交，不要重推。\n- 桌面 App 可透過內建 `conversations` 技能（`ConversationService/UpdateConversation`）依共用規則 15 改對話標題。CLI 的 `/title` 只改終端機標題；無法改對話名時依共用規則 15 回報不適用。\n\n## Claude Code\n\n- 家目錄 `~/.claude/skills/handoff/` 與專案 `.claude/skills/handoff/` 都有時，Skill 工具載入的是家目錄那份（2.1.321，2026-11-12 實測）。專案的那份只是指標；專案有 `.bootstrap/handoff/` 就改讀那裡（入口「模式檔與本檔同目錄」那條）。\n\n## Windows\n\n- **開場沒有 `[facts]`**：照上方「開場沒有 [facts] 時依序查」，Windows 特有的是第 3 步的 `python3` 別名。\n- **文件寫的 `python3` 指令**：WindowsApps 的 `python3` 別名找得到但不能用（exit 49、沒有輸出），文件裡寫成 `python3 -X utf8 …` 的指令照抄會失敗，改用 `python`，先用 `python --version` 確認版本夠新（Claude Code，2026-12-11；開場 hook 的同一個別名見上方第 3 步）。\n- **驗證與測試跑得比 macOS 久**：原生 Windows 上一次完整驗證可能要二到四分鐘，常超過指令工具的預設等待（120 秒）。2026-11-16 在一台 Windows 11 上連跑三次，分別是 224、234、244 秒；2026-12-11 另一台 Windows 11 是 110–130 秒，機器之間差很多。約九成花在子程序密集的測試（真的建 Git repo、起子程序比對），同一套在 macOS 上快得多。做法：提高該次指令的 timeout，或丟到背景再取結果。逾時不是驗證失敗，別把它寫成沒過；也不要為了避開上限只跑一部分就宣稱通過。（數字是在 Claude Code 的指令工具下量的；Codex 的等待設定見上方「跑得久的指令」。）\n- **開場 fetch 撞 `.lock`**：IDE 或 Git 圖形工具的背景 fetch（例如 VS Code 系的 `git.autofetch`）跟開場 hook 同時跑，或中斷後留下 `.git/refs/remotes/origin/*.lock`、`.git/FETCH_HEAD.lock`，開場會報 `fetch origin 失敗` 並附 `cannot lock ref`；hook 已等 2 秒重試過一次（Windows 11，2026-12-19）。先看有沒有 `git` 程序還在跑（工作管理員或 `tasklist | findstr git`），有就等它結束再手動重跑 fetch；確定沒有程序在用，才由使用者決定刪掉那個 `.lock`，AI 不自行刪。常撞就請使用者在該工作區關掉背景 fetch（設定 `"git.autofetch": false`）。這是共用制度的「fetch 失敗」：照實回報，沒同步前不改檔。\n- **工作區沙箱下的 Git 更新**：若已授權的 Git 操作被沙箱拒絕寫入 `.git`，用 Codex 的單次命令審核核准該操作，並保留目前的工作區沙箱。推送後核對遠端分支與本機追蹤參照。Windows 實測 HTTP 推送可以在遠端收到 commit 且命令回傳 0 時，仍因無法鎖定 `.git` 而留下舊追蹤參照（Codex CLI `0.166.0`，2026-11-16）。\n\n## macOS\n\n- **指令工具跑在 zsh 上**：macOS 的預設殼層是 zsh，下面三種寫法跟 bash 不同，而且常常不報錯，只是結果不對（zsh 5.9，Claude Code 桌面 App，2026-11-17 踩到）：\n  - 管線的結束碼是 `${pipestatus[1]}`，不是 bash 的 `PIPESTATUS`。提交指令要用 `&&` 綁住驗證的結束碼，不要靠管線之後再讀。\n  - `echo =====` 會被當成 `=` 開頭的檔名展開而失敗；印分隔線改用 `echo ----` 或加引號。\n  - 沒加引號的 `$變數` 不會被拆成多個參數。拿它裝多個 git pathspec，會變成一個比對不到任何檔的 pathspec，結果是「零命中」而不是錯誤；多個參數要逐個寫出或用陣列。\n'
TEMPLATES['.bootstrap/handoff/mode-0.md'] = '<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 模式 0：建制\n\n> B6、B9 在 `mode-b.md`；「session 命名」見入口 `SKILL.md`。\n>\n> 按需讀取的參考；必守的條件在 `AGENTS.md` 的共用制度一節，衝突時以它為準。\n>\n> 建制就是「跑安裝程式，再處理第一批工作」；遠端與工具驗收在 0-6。\n\n## 0. 建制（這個資料夾還沒有這套制度）\n\n**這一模式是「跑安裝程式，再處理第一批工作」，不是交接。** 寫檔、換佔位符、比對雜湊與 `git init` 都由 `bootstrap.py` 做；agent 只做需要理解專案的部分，也就是安裝程式寫進 `HANDOFF.md` 的第一批工作。本節只是執行順序與停止判準。\n\n### 0-1 先確認你在對的資料夾、對的情境\n\n```bash\npwd && ls -a && git status -sb\n```\n\n| 看到 | 動作 |\n|---|---|\n| 空資料夾 | 標準情境，往下走 |\n| 明確要繼續首次建制，且確認安裝程式的第一批工作尚未完成 | 直接到 0-4，不重跑安裝。不能只憑沒有 origin 或 upstream 判定 |\n| 已有 `.bootstrap/answers.json`、`.bootstrap/handoff/` 或 `.claude/skills/handoff/` | **這不是建制**：要接手走模式 A；要升級骨架跑 `python3 bootstrap.py update`（先預演，加 `--write` 才寫入） |\n| 已有程式碼、README 或 Git 歷史 | 可以裝，但**先跟使用者確認**：安裝程式不覆寫任何同名檔，新內容寫到旁邊的 `<路徑>.bootstrap-new`，之後在 0-4 合併 |\n| 這是家目錄、桌面或某個大目錄 | **停**：先確認資料夾。灑錯地方的檔案沒人會逐一刪乾淨（安裝程式也會拒絕家目錄與桌面） |\n\n🚫 使用者點頭之前不要跑安裝程式。\n\n### 0-2 自動取得最新正式版\n\n使用者已指定安裝檔時，直接用指定檔跑 0-3。其餘情況不要問路徑，也不要搜尋本機。先備妥 0-3 的參數，把下段存到專案外的新暫存目錄，命名為 `install.py`。用 Python 3.12 以上執行，結束後清掉自己建立的暫存檔。只有取得或核對失敗時才說明原因，請使用者提供可信的 `bootstrap.py`。不要改抓其他來源或略過驗證。\n\n```python\nimport hashlib\nimport json\nfrom pathlib import Path\nimport re\nimport subprocess\nimport sys\nimport tempfile\nfrom urllib.request import urlopen\n\ndef fetch(path):\n    url = "https://raw.githubusercontent.com/Baliyoho/project-bootstrap/" + path\n    with urlopen(url, timeout=30) as response:\n        if response.geturl() != url:\n            raise ValueError("下載來源改變")\n        return response.read()\n\nrelease = json.loads(fetch("main/docs/releases.json"))[-1]\ntag = release["tag"]\nif (release["result"] != "通過" or tag != "v" + release["version"]\n        or not re.fullmatch(r"v[0-9]{4}-[0-9]{2}-[0-9]{2}([.][0-9]+)?", tag)):\n    raise ValueError("發布紀錄不符")\ndata = fetch(tag + "/bootstrap.py")\nif hashlib.sha256(data).hexdigest() != release["bootstrap_sha256"]:\n    raise ValueError("bootstrap.py SHA-256 不符")\nprint("已核對", tag, flush=True)\nwith tempfile.TemporaryDirectory() as folder:\n    script = Path(folder) / "bootstrap.py"\n    script.write_bytes(data)\n    raise SystemExit(subprocess.call([sys.executable, "-I", "-X", "utf8", str(script), *sys.argv[1:]]))\n```\n\n🔴 **絕對不要憑記憶重刻骨架。** 憑印象生出來的版本，缺的永遠是最貴的那部分——每條規則後面的「為什麼」、hook 的邊界條件、`check_system.py` 那幾項檢查。看起來像那套制度，實際上擋不住任何事，而且沒有任何跡象；下一棒會以為自己有防護網。\n\n### 0-3 跑安裝程式（訪談由程式問）\n\n以下指令會下載、核對並安裝一次。若使用者指定安裝檔，把 `install.py` 的路徑換成指定檔。看到「已核對」後若安裝失敗，照安裝錯誤處理，不再問路徑。\n\n```bash\npython3 -I -X utf8 "<暫存目錄>/install.py" --target "<專案資料夾>"\n```\n\n訪談題目由程式一次問完。拿不到的答案就**留空**，不要自己編一個看起來合理的值——編出來的網址、憑證檔名會被下一棒當成事實，然後照著它去連一個不存在的東西。留空的題目在檔案裡寫成 `<部署後填>`，並列進第一批工作。\n\n不能互動時用答案檔或參數：`--answers <檔案.json>`、`--set KEY=VALUE`（可重複）、`--non-interactive`。答案存在專案的 `.bootstrap/answers.json`，日後 `update` 會用；**答案裡不得有祕密**，程式看到金鑰樣式會拒絕。\n\n安裝程式不碰網路、不 commit、不推送、不建 GitHub repo；不在任何 Git 工作樹裡時會 `git init -b main`（不 add、不 commit），已經在 Git 工作樹裡就不動（`--no-git-init` 可關掉）。**exit 0 才往下**；非 0 照它印的原因回報，不要手動補檔。\n\n### 0-4 第一批工作（寫在 `HANDOFF.md` 的「未完成／下一步」）\n\n先讀安裝訊息指定的 `HANDOFF.md`，遇到同名檔就讀 `HANDOFF.md.bootstrap-new`。確認是首次建制再繼續 0-4 到 0-6。已有遠端協作歷史的專案先走模式 A；遠端失聯或無法確認狀態時停下。逐項做：\n\n- **合併 `*.bootstrap-new`**：原檔是專案的，新內容是骨架的。比對兩份，把骨架的部分合進原檔：`AGENTS.md` 把共用制度那一段（開始到結束標記）整段放進原檔、標記外的專案內容不動；`.gitignore` 只補缺的行；`.claude/settings.json` 只補骨架那兩支 hook 的接線，專案自己的設定原樣保留。合完刪掉 `.bootstrap-new`。拿不準的停下來問使用者。\n- **補寫需要理解專案的檔**：`ARCHITECTURE.md` 的「專案本體」、`README.md`、`docs/roadmap.md`。\n  `ARCHITECTURE.md` 的「專案本體」這時候通常還是空的，**照實寫「尚未有程式碼」**——不要先畫一個想像中的架構，那會被下一棒當成既成事實去對齊。\n- **核對專用規則的理由**：循 `AGENTS.md` 的連結讀 `docs/rationale.md`。空白或仍有「部署後填」的段落要補入實際理由與日期；已有理由的保留。資料不足就問使用者。\n- **填 `tools/verify_state.py` 的檢查項**，依訪談的「一鍵驗證該查什麼」；沒有答案就先問使用者。\n- **回答留空的題目**：問使用者，答案寫回 `.bootstrap/answers.json`，檔案裡的 `<部署後填>` 換成實際值。訪談說的「絕對不能做」寫成 `AGENTS.md` 的專用規則（接著專用規則的編號），附理由與日期。\n- **建 GitHub repo 與首次推送**：照 0-5、0-6。\n\n### 0-5 本機驗收後才首次發布\n\n⚠️ **`.gitignore` 必須先就位再 `git add`**。順序反了祕密就進第一個 commit，之後刪不掉——那是要重建 repo 的等級。\n安裝程式第一個寫的就是 `.gitignore`，但 0-4 合併過的話要再看一次。\n\n```bash\ngit status --porcelain\n```\n\n確認清單裡沒有憑證／運行資料後，**逐檔** `git add <路徑>`，不用 `git add .` 或 `git add -A`，再看 staged 清單：\n\n```bash\ngit diff --cached --name-only\n```\n\n依訪談逐一執行 `git check-ignore -- <憑證或運行路徑>`，必須列出該路徑；不要以檔案還沒建立為理由略過。核對 staged 清單沒有任何憑證或運行資料。關鍵字掃描只能降低風險，不能涵蓋所有祕密格式。接著跑兩個本機檢查：\n\n```bash\npython3 -X utf8 tools/check_system.py\npython3 -X utf8 tools/verify_state.py\n```\n\n（Windows 上沒有 `python3` 就用 `python`。）文件必須 exit 0；服務 FAIL／ERROR 不得當通過，SKIP／NOT_CONFIGURED 明列原因與待配置事項。`SKILL.md` 前三行必須是 frontmatter，壞掉 skill 就不會被載入，整套自動化靜默失效。核對 `ARCHITECTURE.md` 與 `HANDOFF.md` 是實況。\n\n這些本機驗收全部完成才建立第一個 commit：\n\n```bash\ngit commit -m "chore: bootstrap project management skeleton"\n```\n\n建 GitHub repo 與第一次 push 前**先問使用者確認**（owner／repo 名、public 或 private）：這是外部動作，不是本機檔案操作。\n需先裝好 `gh` 並登入：\n\n```bash\ngh repo create <owner>/<repo> --private --source=. --remote=origin --push\n```\n\n沒有 `gh` 就到 GitHub 網頁開一個空 repo，然後 `git remote add origin <網址>` 與 `git push -u origin main`。最後 `git status -sb` 確認 upstream 有對齊（hook 需要 upstream 才能比對）。遠端與工具注入尚未驗證，留到 0-6，不可預先寫成通過。\n\n### 0-6 遠端與工具驗收\n\n0-5 已先完成本機驗收。這一節補遠端、runtime 與工具實際注入的驗收；逐項回報，全過或明列不適用／未配置才算交代完整，未驗證不能宣稱通過。\n\n- [ ] `python -X utf8 tools/check_system.py` → `判定：通過`（一次涵蓋死連結與**殘留佔位符**；佔位符那一項掃 `.md`／`.py`／`.sh`／`.json`／`.gitignore`／`.gitattributes` 的 tracked 檔，所以要先 `git add`）\n- [ ] `python -X utf8 tools/verify_state.py` → 可執行（尚未填檢查項時印 `NOT_CONFIGURED`，正常）\n- [ ] `bash .bootstrap/hooks/git-freshness.sh` → 印出三行 `[facts]`：時間（含 session 名用的 `MM.DD.HH`）與本機、落後 0 領先 0、origin 上「工作中」那一行的原文。印「origin 上沒有分支」表示 0-5 沒做完\n- [ ] **子目錄也要有防護**：`cd tools && sh -c \'bash "$(git rev-parse --show-cdup).bootstrap/hooks/git-freshness.sh"\'; cd ..` → 要印出跟在根目錄一樣的 `[facts]`。**要跑的是 `.claude/settings.json`／`.codex/hooks.json` 裡原始的那一串命令**，不是直接拿完整路徑跑腳本——後者在任何 cwd 都會過，測不到入口。hook 的 `command` 以 session 的 cwd 執行，而人會從子目錄開 session（`cd tools && claude`）；舊接線在那裡是 exit 127，而 **SessionStart 失敗跟「檢查過了沒事」在畫面上一模一樣**\n- [ ] **工作中標記看得見**：把 `HANDOFF.md` 的「工作中」改成 `` `假機器名` ／ `Claude Code` ``，commit、push，再跑 `bash .bootstrap/hooks/git-freshness.sh` → 第三行要印出那個值的原文；改回「無（已交棒）」、commit、push 後再跑 → 要印回 `無（已交棒）`。**驗完記得改回來**\n- [ ] **共用制度版本提示**：`printf 2099-01-01 > .claude/.bootstrap-version && bash .bootstrap/hooks/git-freshness.sh` → 要多印一行「共用制度落後」。快取裡放的是**上游最新版**，所以要餵一個比本機**新**的值。**驗完刪掉那個快取檔**（`rm .claude/.bootstrap-version`），否則 12 小時內都會拿到假答案\n- [ ] `.bootstrap/handoff/SKILL.md` 與指標 `.claude/skills/handoff/SKILL.md` 都存在，前三行是 `---` / `name: handoff` / `description: ...`（frontmatter 壞掉 skill 就不會被載入）；`.bootstrap/handoff/` 有 `mode-a.md`、`mode-a-stop.md`、`mode-b.md`、`mode-0.md`、`env.md` 五個檔，六個檔檔頭的 `source:` 版本相同（少一個，入口就會指向不存在的檔）\n- [ ] **`CLAUDE.md` 只有 `@AGENTS.md` 這一行 import**，不是「去讀 AGENTS.md」那種句子——有 `CLAUDE.md` 時 Claude Code 不會自己讀 `AGENTS.md`，而用文字請它去讀不保證它真的開那個檔。開一個 session 問它「`AGENTS.md` 的共用規則 1 是什麼」，答得出來才算接上\n- [ ] `ARCHITECTURE.md` 存在且有「最後更新」標頭（`check_system.py` 會擋），「專案本體」那節寫的是**實況**——還沒有程式碼就照實寫，不要先畫一個想像中的架構\n- [ ] 在 Claude Code 打 `/handoff` 看得到這個 skill\n- [ ] pre-push hook 會放行無關指令：`echo \'{"tool_input":{"command":"git status"}}\' | bash .bootstrap/hooks/pre-push-handoff.sh; echo $?` → `0`\n- [ ] 接棒交棒 hook 不吵無關的對話：`echo \'{"prompt":"今天天氣"}\' | bash .bootstrap/hooks/handoff-turn.sh prompt; echo $?` → 只印 `0`\n- [ ] `git log --stat -1` 確認第一個 commit **沒有**含憑證或運行資料\n- [ ] 關掉 session 重開一次，確認 hook 在對話開頭自動跑\n\n**跨工具（只驗你真的會用的那幾個，用不到的不必建檔）**\n\n- [ ] **可攜層**：`AGENTS.md` 有共用制度一節（開始與結束標記之間 ≤ 40 行）——**這一項不能跳過**，它是唯一不需要任何設定就會被讀到的那一層（**「讀得到」不等於「照做」**），其餘都只是輔助\n- [ ] **Codex CLI**：`.codex/hooks.json` 與 `.bootstrap/hooks/codex-hook.cmd` 存在且接線路徑全是相對路徑（`grep -n \':[\\\\/]\' .codex/hooks.json` 應無輸出——絕對路徑在別台機器會靜默失效）；**專案要先被信任**（否則整層 `.codex/` 被跳過）；Windows 的 `commandWindows` 要指向 `.bootstrap/hooks/codex-hook.cmd`，該檔也必須在場；然後**開一次互動式 `codex`**——它開場就會問「Hooks need review」，選 `Trust all and continue`（想一條條看就選 `Review hooks`）。🔴 **這一項不能只看檔案在不在**，而且有三個會讓你誤判的點：①**信任綁 `hooks.json` 的絕對路徑，所以每個專案都要各做一次**，審過一個不會全通；②**在那個 session 裡送出一句話才驗得到**——互動 TUI 開場不跑 `SessionStart`，它跟著第一個 turn 才跑（`0.166.0`，2026-11-01），所以再開一個 session、盯著開場看是**保證看不到**的；③**不要去畫面上找 `[facts]`**——Codex 把 hook 的輸出當 developer context 餵給模型、不顯示給人，所以要驗就問 agent 一個不必複述的是非題（「只回 YES／NO：你的 context 裡有沒有以 `[facts]` 開頭的行」），或暫時讓 hook 自己寫一個檔。`codex exec` 從頭到尾不問也不印，**不能拿它當驗收手段**\n- [ ] **Codex skill 來源**：`codex debug prompt-input` 會印一張「Skill roots」表，確認裡面有 `~/.agents/skills`（全域副本放這裡）與本專案的 `.agents/skills`，而且 `handoff` 沒有另外從 `~/.codex/skills` 列出舊的一份。這比問模型「你有哪些 skill」可靠，也不花一次模型呼叫\n- [ ] **Codex 桌面 App**：它**有** hooks（App `26.506` 起有 in-app 信任審核，Settings 裡找 Hooks），而且跟 CLI 共用 `~/.codex`。全域 skill 放 `~/.agents/skills/handoff/`，跟 Antigravity 共用；舊位置的處理見 `env.md`\n- [ ] **Antigravity CLI 與桌面 App**：分別在新對話送出第一則訊息，核對開場事實、`AGENTS.md` 末段與 handoff 指標指向的六檔。在測試專案核對 push 前提醒的攔阻與放行。\n- [ ] **Codex 指標檔**：`.agents/skills/handoff/SKILL.md` 存在，內容只有指標、沒有複製程序內容\n- [ ] **共通的真正驗收**（不論哪個工具）：在專案裡講一句「我要接手這個專案」，agent 應該先 `git fetch`、讀 `AGENTS.md` ＋ `HANDOFF.md`，回報 3–5 行才動手。它直接開始翻程式碼就是沒接上——改用明講版：「請先讀 `.bootstrap/handoff/SKILL.md`，照 A 模式接棒」\n- [ ] **另一台機器**：clone 後重跑上面「python 可執行」與「hook 自動跑」兩項。`python` 不存在就用 `python3`；Windows 需要 Git for Windows 附的 bash\n- [ ] `HANDOFF.md` 的「本機能力」已填實際狀況\n- [ ] 沒有留下 `*.bootstrap-new`：每一份都已合進原檔並刪掉（0-4）。留著的話，下一棒分不出哪一份才是現行的\n\n### 0-7 回報\n\n第一次發布後，origin 上的「工作中」是 `無（已交棒）`；之後要再推送，先照 A5 寫開工標記，否則 push 前 hook 會擋。\n\n建制本身就是第一段工作，所以照 **B6** 更新 `HANDOFF.md`（任務目標＝骨架已就緒；做完的第一批工作從「未完成／下一步」拿掉、現在的狀態寫進「目前進度」，沒做完的留著），再照 B9 收尾。回報 ≤5 行：裝了哪一版、驗收結果、repo 與分支、**還沒填的洞**、下一棒第一件事。\n'
TEMPLATES['.bootstrap/handoff/mode-a-stop.md'] = '<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 模式 A：完整判讀與異常處理\n\n> `mode-a.md` 是正常路徑的摘要，衝突時以本檔為準。文內的「session 命名」見入口 `SKILL.md` 與 `mode-b.md` 的「session 命名細則」；B 各步驟在 `mode-b.md`。\n>\n> 按需讀取的參考；必守的條件在 `AGENTS.md` 的共用制度一節，衝突時以它為準。\n\n### A／B／C 狀態轉移\n\n| 狀態 | 前提 | 允許操作 | 成功證據 | 失敗處理 |\n|---|---|---|---|---|\n| 待接棒 | 尚未取得寫入資格 | A1 同步、A2 定位分支、A2.5 查占用 | fetch exit 0；乾淨；ahead=0、behind=0；origin 標記可依 A2.5 續行 | fetch 失敗／ahead-only／分岔／未知 dirty：停下回報，等待指示 |\n| 已定位 | A1／A2／A2.5 通過 | A3 讀取、A4 驗證並記錄差異、A5 回報 | 驗證結束碼、FAIL／ERROR／SKIP／NOT_CONFIGURED 與差異已列出 | 未驗證不可寫成通過；只讀記錄，修檔延至 A5 開工成功後 |\n| 開工中 | A5 回報完成且確定要改檔 | 只提交 HANDOFF 開工標記，fetch 確認遠端未意外前進後 push | push exit 0；origin 的工作中欄位是本 session | push 失敗停止修改，詢問是否接受沒有標記保護；遠端意外前進則停下 |\n| 工作中 | A5 開工成功 | 執行已授權任務；C 推安全點走 B7 → B8 | 最終文件檢查 exit 0；push exit 0；本地與 upstream 對齊；origin 仍是本 session 工作中 | 驗證失敗修正或明記風險；fetch／push 失敗不宣稱同步成功 |\n| 待交棒 | B1–B6 已完成 | B7 驗最終快照並安全提交，再走 B8 | 最終文件檢查 exit 0；push exit 0；工作樹乾淨且與 upstream 對齊；origin 標記為無（已交棒） | 最終文件檢查失敗不可發布；fetch／push 失敗不交棒、不加次數 |\n| 只讀交棒 | 使用者要求交棒且符合共用規則 13 的只讀條件 | 只改名並回報，N 不變 | 遠端已交棒且無待交付成果 | 無法確認時不改成已交棒 |\n| 已交棒 | B8 成功且遠端標記已清 | B9 改名並增加一次；新訊息依續聊規則恢復活動 | origin 工作中欄位與 session 回報可核對 | 改名失敗如實回報，重試不重複計數；再改檔前重走 A |\n\n**證據的範圍**：驗證工具不存在或專案另有驗證入口時，依 AGENTS.md 執行並明記替代指令／不適用原因；不可把缺工具當成 exit 0。狀態表不把服務 FAIL／SKIP 自動變成通過，也不把工作中標記當成互斥鎖。\n每個狀態的允許操作與失敗處理照表走，不自行猜例外；為什麼要列狀態見 `docs/rationale.md` 的共用規則 14。\n\n---\n\n## A. 接棒\n\n### A1 先同步 Git（未同步前不要相信本機任何文件，包括 HANDOFF）\n\n```bash\ngit status -sb && git fetch origin && git status -sb && git log --oneline -3\n```\n\n判讀表——**只有前兩列可以自己往下走**：\n\n| 看到 | 動作 |\n|---|---|\n| 乾淨、落後 origin | `git pull --ff-only` 後重讀 `HANDOFF.md` 再繼續 |\n| 乾淨、與 origin 一致 | 直接繼續 |\n| 乾淨但 ahead-only（ahead > 0、behind = 0） | **停**：列出未推送 commit 與來源，等待使用者指示；不得自動 push、reset 或把它當成已同步 |\n| fetch 失敗（非零退出） | **停**：保留錯誤輸出，遠端新鮮度未知；不得用舊 tracking ref 宣稱同步完成 |\n| 有未提交變更，來源不明 | **停**：貼 `git status --porcelain` 與 `git diff --stat`，問使用者這是誰留下的 |\n| 已分岔（同時 ahead＋behind） | **停**：回報落後／領先數與雙方 commit 標題，等指示 |\n| pull 不能 fast-forward | **停**：不要 rebase／merge 到一半才問 |\n| 沒有 upstream | **停**：回報，不要自行 `push -u` 建立 |\n\n🚫 全程禁止：`reset --hard`、`push --force`、自行 `stash`、覆寫他人 commit、刪 branch。\n\nfetch 成功後才判讀；用 `git rev-parse --abbrev-ref --symbolic-full-name @{upstream}` 確認 upstream，再用 `git rev-list --left-right --count HEAD...@{upstream}` 取得 ahead／behind（左／右）。PowerShell 請把 `@{upstream}` 引號包住。pull 成功後重查 `git status --porcelain` 與計數，乾淨且兩者為 0 才進 A2。detached HEAD、無法讀取計數或 upstream 不對應 `origin/<當前分支>` 時停下回報，不猜比較對象。\n\n### A2 站對分支\n\n讀 `HANDOFF.md` 的「工作分支」：\n\n- 寫「無」→ 待在預設分支（通常 `main`）。\n- 指向 `feature/...` → **那條才是主幹，`main` 可能明顯落後**。要續作就 `git switch <branch>`；不要因為 `main` 是預設分支就以為它最新。\n- 要開新分支 → 從**現在的主幹**開，不是從 `main` 開。\n\n**切換到工作分支後重跑 A1**（含 fetch、upstream、dirty 與 ahead／behind 判讀），再讀該分支的 HANDOFF 並走 A2.5；不可沿用切換前的通過結果。切換失敗就停下，禁止自動 stash。\n\n### A2.5 檢查這條分支有沒有人正在工作（跨機器誤接棒防呆）\n\n**本制度支援接力式 single-writer。「工作中」是協調訊號，不是互斥鎖。** 同一工作樹不得同時有兩個 writer；機器／工具／可變 session 標題不是穩定 owner token。A2.5 到 A5 仍有時間窗，Git 的 non-fast-forward 拒絕不能保護共用 index 與未提交檔案。\n**時間戳不代表租約到期，不得自動奪取 writer**；未知是否仍在工作時，保留標記並請使用者確認。原子 claim 尚未實作，也未做並行實驗，不宣稱有並行互斥保證。\n\n**站對分支之後、讀文件之前**，看該分支 `HANDOFF.md` 的「工作中」欄位：\n\n```bash\ngit show "origin/$(git rev-parse --abbrev-ref HEAD):HANDOFF.md" | grep -F "**工作中**"\n```\n\n讀 `origin/` 那一份、**不讀本機的**——此刻可能還沒 pull，本機那份是舊快照。\n同時記錄觀測到的 `origin/<當前分支>` SHA，A5 再 fetch 時必須與此值比對；不能只看 ahead／behind 或標記文字。\n\n| 看到 | 動作 |\n|---|---|\n| `無（已交棒）` | 正常，往下走 |\n| 沒有這個欄位 | 這個專案的骨架還沒升級到有這個機制，照舊往下走——但**別把「沒有欄位」當成「沒人在做」**，這一輪沒有防呆，心裡要有數。欄位由 **A5** 寫標記時一併補上，那也就是這個專案的升級點 |\n| 指向**別台**機器 | **停**，見下方三個選項 |\n| 指向**這台**機器，工具欄是**你自己這個工具** | 多半是你自己還開著的另一個 session。核對標記裡的 session 名與開工時間對不對得上你開過的那一個；對不上就照「別台機器」處理 |\n| 指向**這台**機器，工具欄是**別的工具** | **停**，照下方三個選項處理（選項 1 的「回那台機器」換成「回那個工具的 session」）。**這比跨機器更急**：跨機器至少是兩份磁碟，同機器通常就是同一個資料夾，兩個 agent 會即時互相覆寫 |\n| 指向**這台**機器，**沒有工具欄**（舊格式） | 當成「別的工具」處理。分不出來的時候**不要往放行的方向猜** |\n\n**指向別台機器時不要自己決定**，把這三個選項給使用者：\n\n1. **回那台機器走完交棒**（預設建議）——那台的未提交變更只在那台的磁碟上，這裡拿不到\n2. 使用者確認那台已經沒在跑 → 授權在這裡接手，由本 session 清掉舊標記並照 **A6** 回推補交接\n3. 這次只讀不寫 → 不接棒、不寫標記、不動任何檔案\n\n> **工具名由寫標記的那一棒自己填，不看環境變數。** 模型知道自己是哪個工具，三個平台都一致；\n> 而環境變數在「從一個工具的殼層啟動另一個工具」時會被繼承——Codex 的 session 會自稱 Claude Code。\n> 坑：側欄有沒有 `㊣` 不能當判準，只有部分工具有側欄。\n\n> 標記為什麼寫在開工而不是收工，見 `docs/rationale.md` 的共用規則 1。\n> **它救不回什麼**：A 那些未提交的變更仍然只在 A 的磁碟上。標記只讓你知道「有東西在那台機器」，東西還是得回去拿。\n\n### A3–A5 正常路徑在 `mode-a.md`\n\n讀 `AGENTS.md` ＋ `HANDOFF.md`、跑 `.bootstrap/handoff.py takeover`、回報、要改檔時加 `--claim` 寫開工標記，步驟只寫在 `mode-a.md`。下面只寫那裡沒寫的判讀。\n**不要**為了「先了解全貌」把 `docs/` 全讀一遍——那是 token 黑洞，也不會讓你更準。\n\n### A4 驗證結果的判讀\n\n**一律跑**，不是「有憑證才跑」：不需要憑證的本機與公開檢查照樣會動，缺憑證只讓需要它的那幾層記 SKIPPED；寫成「有憑證才跑」，整支腳本會被一個不相干的前提擋掉。\n與 HANDOFF 的「專案驗證與期望快照」比對。不一致時**以實況為準**，此步只記錄差異與結束碼、不修改專案檔案；到 A5 回報且開工標記 push 成功後，才修文件並註記絕對日期。FAIL／ERROR 是待修問題，SKIP／NOT_CONFIGURED 是未驗證，不能寫成通過。\n\n🔴 **標 SKIPPED 前先排除「設定沒帶到」**：連線失敗 ≠ 本機沒有憑證。先確認該機器的憑證路徑／環境變數是不是沒設，是不是暫時性網路錯誤（重試 2–3 次）。確認憑證真的不存在才寫 `SKIPPED（本機未配置）`。**不得**從系統資料庫、其他主機、Git history 或別台機器自行挖取／搬運憑證。\n\n### A5 改名與開工標記的判讀\n\n**首次接棒回報完就改 session 名稱**成 `㊣\u3000MM.DD.HH｜<主題>｜工作中｜交棒<N>次`（規則見「session 命名」）；**已交棒後續聊在收到新訊息時就先恢復工作中，不等 A5**。然後把實際結果寫進模板最後那行 `session：`——改了就寫改成什麼，工具沒有這個能力就寫 `不適用：<原因>` 並附交棒次數，不必為此停下來問使用者。**那一行不能省**：寫不出來就是沒做，而這是唯一看得出來的地方。這一步跟下面的開工標記是兩件事，**不要等它**。\n\n**確定要動手改東西，才寫開工標記。** 只讀、只問問題的 session 不寫——那會在預設分支的歷史裡堆一堆沒有內容的 commit，而被灌爆的歷史沒人會認真看。\n**開工標記是協調訊號，不是互斥鎖**；先確認同一工作樹只有一個 writer。遠端 SHA 與 A2.5 觀測值不同就停止；失敗的開工不能當一般 merge 衝突合併。push 後重讀 owner 只確認遠端標記內容，不等於取得原子 claim。\n\n`takeover --claim` 只提交 `HANDOFF.md`：這是開工 push 例外，不走 B6 清標記、不宣稱交棒；push 成功後重讀 origin 的工作中欄位，確認是本 session，才開始任務修改。\n\n程式寫進「工作中」的樣子（舊專案沒有這一欄，就先在「Git 狀態」那節補一列 `- **工作中**：無（已交棒）` 再跑）：\n\n```markdown\n- **工作中**：`desk-win` ／ `Claude Code` ／ `㊣\u300010.30.09｜匯入格式｜工作中｜交棒0次`，2026-10-30 09:12 (+08) 開工\n```\n\n- **工具欄不能省**。少了它，同一台機器換個工具就分不出是不是你自己，\n  而同機器通常就是同一個工作樹——兩個 agent 即時互相覆寫，比跨機器那個洞更貴。`check_system.py` 第 6 項會擋。\n- **工具名用慣用寫法**（`Claude Code`／`Codex CLI`／`Antigravity CLI`／`Antigravity App`）：下一棒靠這個字串分辨是不是同一個工具。\n- 記 session 名稱比只記機器名有用——有側欄的工具可以直接拿它把那個 session 點開。\n\n**push 失敗就不是「已標記」**：明確告訴使用者「這次沒有標記保護，別台機器不會知道我在做」，問他要不要在這個狀態下繼續。**不要靜默往下做**——你會以為有保護，實際上沒有。（名稱照樣是 `㊣`——它說的是「這個 session 在做事」，不是「標記已經在 origin 上」。）\n\n規則一句話：**側欄講的是這個 session，HANDOFF 講的是這條分支。** 一般交棒等 push 成功，只讀交棒依共用規則 13 核對遠端後改名，N 不變。\n\n### A6 回推補交接（只有在 A1 判定「前一輪漏交棒」時才走）\n\n前一輪做完沒交棒，工作樹留著未提交變更，`HANDOFF.md` 停在更早的狀態。\n**這種情況下最貴的損失不是那個 commit，是知識**——理由與取捨會永久消失，\n只有留在磁碟上的東西救得回來：數字查得回來，當時為什麼選這組參數、哪條路試過但放棄、\n哪些結果在非基準組態下取得，都只在那個 session 裡。會花錢、或會產生無法重現之產物的\n那一輪，不交棒就等於沒做。開工標記只縮小這個洞：前一台在標記推上去之前就關掉時，\norigin 上什麼都沒有，它也救不回前一台的未提交變更。\n\n1. 先**唯讀**盤點產物：新產出的結果目錄、檔案 mtime、`git reflog`、結果檔裡的\n   費用／參數。算出實際花了多少錢——`HANDOFF.md` 的費用欄多半已經錯了。\n2. 問使用者三件事：**要不要收斂進這條分支**、**有沒有已知該留／該刪的東西**、\n   **要不要補跑未完成的部分**（會花錢的一律等他點頭）。\n3. **先落地知識（B2）再 commit（B7）**，讓知識與產生它的程式碼進同一批 commit。\n4. 回推寫成的段落**一定要標明「這是事後回推、當時無記錄」**，\n   **不要替它補理由**——編出來的理由會變成下一棒眼中的既成事實。\n5. 修掉 `HANDOFF.md` 裡與實況矛盾的陳述，然後照 B 模式正常收工。\n\n> 三層防呆（SessionStart／`hooks.json`／pre-push）與 `SessionEnd` 都擋不住這件事，所以這是**程序責任，不是工具責任**（理由見 `docs/rationale.md` 的共用規則 1）。\n'
TEMPLATES['.bootstrap/handoff/mode-a.md'] = '<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 模式 A：接棒（正常路徑）\n\n> 對話裡有「[接棒] hook 已接棒完成」就已經做完，不必讀本檔。必守的條件在 `AGENTS.md` 的共用制度一節，衝突時以它為準。本檔只寫「一切正常」的走法；任何一步跟這裡寫的不一樣，讀同目錄的 `mode-a-stop.md`（完整判讀表、占用處理、漏交棒補救）。A1–A4 不修改任何檔案。\n\n## A1＋A2.5 同步與占用：讀開場的 [facts]\n\n開場 hook 會 fetch 一次，印出幾行 `[facts]`：時間（含 session 名用的 `MM.DD.HH`）、本機、分支；與 `origin/<當前分支>` 的落後與領先、origin 的短 SHA、未提交檔數、本機 `HANDOFF.md` 跟 origin 那份不同時另註一句；origin 那份 `HANDOFF.md` 的「工作中」原文。只報事實，判讀由你做。\n\n一切正常的樣子：fetch 成功、落後 0、領先 0、未提交 0、「工作中」是 `無（已交棒）`。這時記下 origin 的 SHA（A5 要比對），往下走。\n\n**它是快照，不是通行證。** 下列情況先重跑一次 `bash .bootstrap/hooks/git-freshness.sh`，以新輸出為準：已交棒後續聊要改檔、之後切換過分支、工具沒有跑 hook 或開場找不到 `[facts]`。\n\n任何一個值不是上面那樣（含腳本跑不起來、專案沒有這支 hook）：不要自己判斷「大概沒事」，讀 `mode-a-stop.md` 的 A1 與 A2.5 照表走。\n\n## A2 站對分支\n\n要改檔時 `takeover --claim` 自己換到「工作分支」、離開已併完的分支並快轉，換不過去就停。只讀時自己看 `HANDOFF.md` 的「工作分支」：指向別條分支就 `git switch <branch>`（切換失敗就停，禁止自動 stash），**切換後重做 A1**。要開新分支，從現在的主幹開，不是從 `main` 開。\n\n## A3 最小讀取\n\n只讀 `AGENTS.md` ＋ `HANDOFF.md`；其他文件等任務真的碰到再讀。\n\n## A4 驗證：跑交接程式\n\n```bash\npython -X utf8 .bootstrap/handoff.py takeover\n```\n\n`python` 不存在就用 `python3`。它 fetch 一次，印 git 狀態與 origin 的 `HANDOFF.md`，狀態正常才跑 `tools/verify_state.py` 與 `tools/check_system.py`（只記錄，不修）；git 狀態不正常、不在「工作分支」上時印原因、不驗證，結束碼 3，照 `mode-a-stop.md` 判讀。HANDOFF 的驗證指令不是 `verify_state.py` 時它會提醒，照那條另外跑。把結果跟「專案驗證與期望快照」比對，以實況為準，差異留到開工標記推上去之後才修。FAIL／ERROR 是待修問題，SKIP／NOT_CONFIGURED 是未驗證，都不能寫成通過；要把連線失敗標成 SKIPPED 之前，先讀 `mode-a-stop.md` 的 A4。專案沒有 `.bootstrap/handoff.py` 是還沒升級到這一版，照該專案 `.claude/skills/handoff/` 裡的舊版程序做。\n\n## A5 回報後才動手\n\n用 Markdown 條列回報（不重述整份 HANDOFF；避免純文字單換行被折疊成一段）：\n\n```markdown\n- **Git**：<分支>、<與 origin 關係>、<工作分支>\n- **驗證**：<verify_state 關鍵值／SKIPPED 與原因>\n- **現況**：<用自己的話講一句現在做到哪>\n- **下一步**：<我打算做的第一件事>\n\nsession：㊣\u3000<MM.DD.HH｜主題>｜工作中｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次\n```\n\n改 session 名稱跟回報同一次送出（規則在 `AGENTS.md` 共用規則的「session 命名」那一條）。**只讀、只問問題的 session 不寫開工標記。** 確定要改檔才寫，寫完才開始改；要寫就在上面那一行加 `--claim`，一次做完驗證與開工標記：\n\n```bash\npython -X utf8 .bootstrap/handoff.py takeover --claim "desk-win ／ Claude Code ／ ㊣\u300010.30.09｜匯入格式｜工作中｜交棒0次"\n```\n\n`--claim` 用全形斜線 `／` 分三段：機器 ／ 工具 ／ session 名（第三段可省）。**工具欄不能省**，寫慣用名（`Claude Code`／`Codex CLI`／`Antigravity App`／`Antigravity CLI`）；之後的 `commit`、`handoff` 都帶同一串。程式只在 origin 的「工作中」是 `無（已交棒）` 時寫，只提交 `HANDOFF.md`；push 前重新 fetch，遠端 SHA 跟 A1 記下的不同就停；push 後重讀 origin 的「工作中」確認是本 session。origin 上是別人就停，照 `mode-a-stop.md` 的 A2.5。\n\n**push 失敗就不是「已標記」**：告訴使用者這次沒有標記保護，問要不要在這個狀態下繼續，不要靜默往下做。開工標記是協調訊號，不是互斥鎖；這次 push 是開工例外，不算交棒、不加次數。\n'
TEMPLATES['.bootstrap/handoff/mode-b.md'] = '<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案與全域副本 -->\n\n# 模式 B：交棒；模式 C：中途同步\n\n> A／B／C 狀態轉移表與 A 各步驟在 `mode-a-stop.md`；文內的「session 命名」見入口 `SKILL.md` 與本檔最後的「session 命名細則」。\n>\n> 按需讀取的參考；必守的條件在 `AGENTS.md` 的共用制度一節，衝突時以它為準。\n\n## B. 交棒\n\n**正常交棒不必讀本檔**：照 hook 或接棒時 `takeover --claim` 印的三步做（共用規則 14）。程式停下、有沒做完的工作要收、或那幾步已經不在對話裡，才照下面做。\n\n**只有使用者要求交棒／收工／換人接手才走 B**；agent 自己覺得告一段落時走 C，不得自行交棒（理由見 `docs/rationale.md` 的共用規則 13）。\n\n**先判斷只讀交棒（共用規則 13、15）**。使用者明確要求交棒且本輪僅只讀接棒或續聊時，先 fetch，核對遠端 `HANDOFF.md`、工作樹與未推提交。逐一確認 origin 工作分支上的「工作中」為 `無（已交棒）`、本 session 無未交付成果（含 repo 外）、無需提交或推送，才可只改為 `↗ 已交棒`，保留時間、主題與 N。不改檔、不提交、不推送，不跑交接程式。回報遠端依據與 `session：` 行後結束。若是自己的開工標記，照常走 B1–B9。別人占用、fetch 失敗或證據不足時停下回報，不改成已交棒。\n\n一般交棒九步，**順序就是執行順序**，做完一步再下一步。\n\n### 交接程式做哪幾步\n\nB1 的標記核對、B3、B4、B6 的「工作中」與交接時間、B7、B8，以及 B9 第 2 點，由一條指令做完：\n\n```bash\npython -X utf8 .bootstrap/handoff.py handoff --claim "<開工時寫的同一串>" -m "chore: 交棒：<一句話>" [其他要一起提交的檔…]\n```\n\n`python` 不存在就用 `python3`。你要做的是它前後要判斷的部分：B1 的未完成工作怎麼收、B2 知識落地、B5、B6 其他欄位逐欄改成當下狀態（用編輯工具改有變的段落，或把改法用 `--edit -` 一起交給它，格式見 `handoff.py` 的 `apply_edits`；不必整份重寫），然後跑它；成功後做 B9 的改名與回報。它任何一步不對就停在那裡、印原因：origin 上的「工作中」不是本 session、本機落後、`HANDOFF.md` 跟接棒時一模一樣（逐欄核對過、真的沒有要改的才加 `--unchanged`）、`check_system.py --staged` 沒過、`HANDOFF.md` 太大、push 被拒，都照該步的規則處理，不要繞過它手動提交。push 失敗後重跑同一行只重推同一個交棒 commit。`verify_state.py` 的結果它會寫進 `HANDOFF.md` 的「交棒提交的驗證」那一行，不擋提交；跟期望快照不同時由你改期望快照。\n\n### B1 收斂到安全點\n\n**動任何檔案、提交或推送前先核對占用。** 先 `git fetch origin`，從 origin 上持有開工標記的分支讀取 `HANDOFF.md`，記下該分支的 SHA。用本 session 開工時已確認推送的完整標記比對，含機器、工具、當時的 session 名（有填時）及開工時間。同一台機器、同一工具或使用者請你交棒，都不足以證明標記屬於本 session。\n\n**標記屬於別人、缺失、已釋回或無法確認歸屬就停下**，回報遠端狀態，不改檔、不提交、不推送。fetch 失敗也停下。坑：同機器同工具的新 session 會把舊 session 的標記當成自己的釋回，所以在第一步就核對。\n\n**使用者明確確認舊標記與工作屬於自己時，照 `mode-a-stop.md` A2.5 選項 2 接手。** 例如使用者說「上一個 session 斷線了，工作中標記和未提交修改都是我們自己的，請交棒」。本 session 先把「工作中」改成自己、推上並重讀遠端確認，再走 A6 與本程序其餘步驟。只說「請交棒」或只是同機器同工具，不算確認。\n\n未完成的東西二選一：完成並驗證；或 commit／push 到分支並在 HANDOFF 標明風險與已知安全 commit。\n**不留來源不明的工作樹**，也不要把半成品併進 `main`。\n\n**分支模型**（要開分支或併 `main` 時讀）：判準是「需不需要使用者驗收」。\n\n| 類型 | 例 | 能不能自己併 `main` |\n|---|---|---|\n| 功能分支（需驗收） | `feature/<ID>-<slug>` | 不能，要使用者驗收通過才併 |\n| 文件／基建分支（不需驗收） | `docs/cleanup`、`chore/…` | 能，驗證通過（`check_system.py`＋`verify_state.py`）即可併 |\n\n- 文件／基建變更不得被功能驗收阻塞：文件被關在某個功能的驗收閘門後面，接手者「先同步 `main`」就拿到過期文檔集。小型文件修正可直接在 `main`，成批整理才開分支。\n- 功能分支若已成為事實上的主幹（`main` 明顯落後），新分支從該分支開，不要從 `main` 開，否則是在過期基礎上工作，日後必定衝突；開之前先在回報裡說明。\n- 本輪做不完就 push 分支，並在 HANDOFF 記錄分支名、已知安全 commit、未完成內容與風險。\n- **在預設分支（或其他原分支）寫了開工標記，但本次改把半成品推到新分支交棒時**：推完新分支後，切回原持有開工標記的分支（例如 `main`），更新該分支的 `HANDOFF.md`（把「工作分支」寫成新分支、「工作中」改回 `無（已交棒）`）並提交推送，讓下一棒從原分支接手找得到新分支且不被舊標記擋下。\n\n### B2 持久知識落地（今天學到的寫進 repo，不要留在對話裡）\n\n哪一份寫什麼、什麼時候寫，只有一個家：`docs/doc-guide.md` 的「內容放哪」。要寫下任何東西之前先看那一段，本檔不另列一張表——兩張表遲早會分岔。\n\n規則：**附絕對日期**（寫 `2026-08-05`，不要寫「今天」「上週」）；**每個事實只有一個家**，其他地方只放指標；新開一份文件要回頭在 `ARCHITECTURE.md`「找什麼看哪份」補上一列，否則沒人找得到它。做過兩次以上而且踩過坑的操作步驟，寫成 `.claude/skills/<slug>/SKILL.md`。\n\n### B3 服務驗證\n\n交接程式跑 `tools/verify_state.py`，結果寫進 `HANDOFF.md`，不擋提交。\n\n### B4 文檔驗證（動過任何 `.md` 就必跑）\n\n交接程式在提交前跑 `tools/check_system.py --staged`：\n\n**exit 2 表示要修**（死連結／過期字串／缺日期標頭）。這些 `verify_state.py` 一項都查不到。\n\n### B5 條件式例行檢查\n\n本專案若有固定流程（部署、版本號 bump、測試、備份），對照 `AGENTS.md` 的規則：這輪有動到就執行並記錄；沒動到就在 HANDOFF 明記「不適用」。\n**不要靜默略過**——接手者無法分辨「沒做」與「不用做」。\n\n**hook 接線有改或同步過，就驗收實際執行**；Codex 的信任審核與驗收方法見 `env.md` 的「Codex」。\n\n### B6 更新 `HANDOFF.md`（逐欄核對、改成當下狀態，≤80 行，不累積歷史）\n\n照專案現有 `HANDOFF.md` 的章節與欄位改，不自創、不刪欄；每一欄放什麼、缺欄位怎麼補，看 `docs/doc-guide.md` 的「`HANDOFF.md`」一節。整份不見了就先用 `git show` 取回最近一版再改。容易寫錯的幾欄：\n\n- **任務目標**：還在進行的目標，不寫上一棒做了什麼。\n- **工作分支**：有就連同已知安全 commit 一起寫；`main` 落後主幹要註明。\n- **目前進度**：各部分現在是驗證過、半成品還是還沒開始；都沒有就寫「無進行中的工作」。\n- **地雷與注意事項**：只放現在壞掉的、還不清楚的、暫時的陷阱；長期的做法寫成操作食譜，不放這裡。\n- **期望快照**：目前實際的關鍵輸出；沒能查的寫「未驗證」與原因。\n\n逐欄核對、改成當下狀態即可（共用規則 13）：用編輯改過時的段落，沒變的留著，不必整份重寫；「工作中」與交接時間由交接程式改。\n\n⚠️ **不要在 HANDOFF 裡寫它自己的最終 commit hash**——提交 HANDOFF 的當下就過時了。最終 hash 放交棒回覆（B9）。\n⚠️ **「工作中」欄位要改回 `無（已交棒）`。** 這一欄是更新時最容易被原封不動抄過去的——交棒了卻還寫著「工作中」，下一棒會被擋在 A2.5，然後回頭去找一台其實已經收工的機器。\n⚠️ 過時的改掉或刪掉，整份只寫現在：不寫 commit hash、改動前後的數字、「這一棒做了…」；經過由 Git 與歷史紀錄查。\n\n### B7 安全提交\n\nB6 覆寫完成後跑交接程式：它逐檔 stage 指定的檔（**不要無腦 `git add -A`**），印出 staged 清單（等於 `git diff --cached --name-only`），有沒指定的檔就停；再跑 `git diff --cached --check` 與 `tools/check_system.py --staged`，exit 0 才提交發布。祕密與金鑰樣式由 `check_system.py --staged` 擋。服務程式、設定或驗證依據若在 B3 後改過，連 B3 也重跑：交接程式每次都重跑 `verify_state.py`，以最後一次為準。\n\n要一起提交的檔由你列，列之前看過：\n確認沒有憑證、運行資料、備份、實際業務資料後才 commit。\n\n### B8 發布\n\n推送會釋回標記前，交接程式 fetch 後比對 B1 的占用分支 SHA 與完整標記：本機落後，或 origin 上的「工作中」不是本 session，兩者任一對不上就停下，不推送。push 不加 force，之間遠端前進了就被拒。fetch 失敗 → **停下**，遠端新鮮度未知；遠端意外前進或 push 被拒，回報並等待使用者指示。\n**push 失敗就不是完成交棒**，不要在回覆裡寫「已交棒」。\n坑：push 完才想起沒更新 `HANDOFF.md`，下一棒拿到過期狀態；push 前提醒只涵蓋一部分情況，不能當發布保證。\n\n### B9 收尾與回報（≤5 行）\n\n三件事，**依序做，回報是最後一件**。坑：B1–B8 全做對的 session 最常漏的就是改名（理由見 `docs/rationale.md` 的共用規則 15）。\n\n1. **push 成功之後**才照共用規則 15 把 N 加 1、改成 `↗ 已交棒`。push 失敗就不要改、不要加次數——那不算交棒。漏改過名、重試或跨多個 repo 收尾，見「session 命名細則」。\n2. 確認推上去的那一份「工作中」真的已經清掉（本機改對了但沒推上去，下一棒看到的還是舊的）：\n   交接程式最後印的 origin「工作中」那一行就是證據。\n\n3. 用 Markdown 條列回報（照這個模板，避免純文字單換行被折疊成一段）：\n\n   ```markdown\n   - **結果**：<做完什麼>\n   - **驗證**：<B3／B4 的結果；跳過的項目寫原因>\n   - **分支／最終 commit**：<branch> @ <hash>，已 push／未 push\n   - **接手最容易搞砸**：<一件事>\n\n   session：↗\u3000<MM.DD.HH｜主題>｜已交棒｜交棒<N>次（已改）／不適用：<本工具不能改名>；交棒<N>次\n   ```\n\n   **`session：` 那一行不能省**——它是改名這條規則唯一的守門人（理由見 `docs/rationale.md` 的共用規則 15）。寫不出來就是沒做。\n\n---\n\n## C. 中途同步（還沒要交棒）\n\n- 拉最新：照 A1 判讀表走，異常一樣停。\n- 推安全點：這是中途 push 例外，**時機由 agent 自行判斷**，跑 `python -X utf8 .bootstrap/handoff.py commit --claim "<開工時寫的同一串>" -m "<訊息>" <檔…>`（它照 B7 → B8 核對、驗證、推送）；保留本 session 的「工作中」標記，不走 B6 的釋出標記與 B9 的交棒計數。origin 的「工作中」仍是本 session 時，**不必為這次 push 更新 HANDOFF**；只有做了破壞性或高風險的改動、中途斷線會讓下一棒誤判時，才補一行風險，並照 B7 驗最終文件。成功後重讀 origin 標記仍是本 session。不得把中途同步說成已交棒。\n- **建議交棒（只建議，不動手）**：一段工作做完、回報之前，工具讀得到上下文用量（例如 Claude Code 桌面 App 的 `get_usage`）就讀一次，照實寫出數字；達 70% 在回覆加一行「上下文 <N>%，建議交棒；要交棒請說『交棒』」，然後照常續作或等指示，不自行走 B。同一門檻只提一次，使用者沒要交棒，到 85% 再提一次。讀不到用量就不拿用量當理由，**不要估算**。\n- **換機器前一定要 push，下一台機器一定要先 fetch。**\n- **single writer**：同一時間只有一個 agent／一台機器可以改 `main` 與 `HANDOFF.md`。要換手就先交棒。\n\n---\n\n## session 命名細則\n\n格式、時間戳、主題長度、兩種狀態與 N 何時加 1，都照 `AGENTS.md` 共用規則 15；理由見 `docs/rationale.md` 的共用規則 15。這裡只寫那一條沒講到的情況。\n\n- **工具不能改名**：跳過，不為此停下來問使用者。沒有改名能力的工具，以同一 session 最近一次 `session：` 回報保存 N；上下文壓縮後也從標題或這一行恢復。有工具但呼叫失敗，照實寫失敗，不能宣稱已改。\n- **一次成功交棒只加一次**：同一輪跨多個 repo 收尾，必要的 push 全部成功後才加 1。改名失敗後重試、重複回報同一次交棒，都用同一個 N；開工標記與模式 C 中途同步不加、不改名。\n- **舊標題沒有次數**：先查本 session 的成功交棒回報，不拿別的 session 或整個 repo 的交棒數代替。只知道至少交棒一次，就寫 `交棒≥1次`，之後成功一次變成 `交棒≥2次`；確定尚未交棒才填 0。\n- **漏了開工時的改名**：`MM.DD.HH` 從 `HANDOFF.md`「工作中」欄位抄，已經改回「無（已交棒）」就 `git show <開工那個 commit>:HANDOFF.md`。不要用現在的時間重算：那會寫成交棒的小時，而且沒有任何徵兆。\n- **已交棒後續聊**：只讀續聊不改 HANDOFF、不 commit、不 push，也不為了結束回答再交棒。續聊要改檔前重新走 A1–A5，重查 origin 的工作中標記：前次交棒已釋出分支，另一個 session 可能已接手。續聊回覆必須有 `session：` 一行。\n- **主題**：取自 `HANDOFF.md` 的任務目標，壓成動詞＋受詞，不寫「更新文件」這種放哪個 session 都成立的詞；`待指派` 在第一件事確定後就地改一次。同一天同一個主題開第二個 session 才加數字（`匯入格式2`）。模式 0 建制寫 `骨架建制`。\n- **側欄的 `㊣` 不證明 origin 上有開工標記**：防呆看 `HANDOFF.md` 的欄位（A2.5），側欄只給人看。\n- **改完規則、同步完副本之後**：當下開著的 session 不保證採用新版，舊 session 要明確重新讀取新版 skill，或重開；原本的時間與次數照舊。\n'
TEMPLATES['.bootstrap/handoff_turn.py'] = '#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""接棒與交棒用最少的模型回話做完（共用規則 14）。由 .bootstrap/hooks/handoff-turn.sh 呼叫。\nClaude Code 接下面全部；Codex 與 Antigravity（第二個參數 codex、antigravity）只接 prompt 的「接棒」。\n\nsource: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n\nstdin 是 Claude Code 格式的 hook JSON（Codex 相同，Antigravity 由 ag-wrap.sh 轉），stdout 是 hook 的回答；跟接棒、交棒無關時什麼都不印。\n每多回一次話就重讀整段對話，所以把不需要判斷的步驟搬到模型回話之前與之後；實際動作都交給 .bootstrap/handoff.py。\n\nprompt（UserPromptSubmit）\n  「接棒」：跑 .bootstrap/handoff.py takeover --claim（換分支、快轉、驗證、推開工標記），設 session 名，輸出放進對話。\n    模型只寫回報，一次回話；在桌面 App 裡，之後做事時順便用改名工具再設一次名稱。\n    「接棒，做某事」也算；問句、只讀或說不要的不動，交給模型。\n  「交棒」：只讀不寫。fetch 後把狀態、HANDOFF.md 全文、剩多少位元組與步驟放進對話，模型不必先查。\n    這一棒中途對話被壓縮過的話，另附這一棒的 commit 與使用者說過的話，讓模型拿原始紀錄核對。\ntitle（set_session_title 的 PreToolUse、PostToolUse，只看本 session）\n  改成「↗」之前：還沒真的交棒就擋下改名（共用規則 15：推上後才改）。\n  改成「↗」之後：這一輪是只說「交棒」的那一輪，就結束這一輪，不再叫模型。\nhook 出任何例外都不擋使用者：印一行原因，照 .bootstrap/handoff/ 的程序由模型自己做。\n"""\nimport contextlib\nimport datetime\nimport importlib.util\nimport json\nimport os\nimport pathlib\nimport re\nimport subprocess\nimport sys\n\nROOT = pathlib.Path(__file__).resolve().parent.parent\nsys.dont_write_bytecode = True      # 載入交接程式不留 __pycache__：專案的 .gitignore 不一定排除它\nPROGRAM = \'.bootstrap/handoff.py\'\n_spec = importlib.util.spec_from_file_location(\'bootstrap_handoff\', ROOT / PROGRAM)\nrh = importlib.util.module_from_spec(_spec)\n_spec.loader.exec_module(rh)\n\nCLAUDE = \'Claude Code\'\nOTHERS = {\'codex\': \'Codex\', \'antigravity\': \'Antigravity\'}      # 接線給的第二個參數；沒有就是 Claude Code\nTOOL = CLAUDE               # main() 照接線改\nHOST = \'CLAUDE_CODE_HOST_SESSION_ID\'      # 桌面 App 自己的 session 編號：/clear 會換掉對話 ID，這個不變；CLI 沒有\n# hook 設的名稱（sessionTitle），桌面 App 會轉成半形，並當成已經同步過、不再送出去，手機的遠端連線就停在\n# 「mac-兩個英文字」這種預設代號（2026-12-25）。用改名工具設的照原樣存、也會送到手機，所以接棒後第一次做事時\n# 順便用它再設一次。CLI 沒有這個工具，不必設。\nRENAME = \'mcp__ccd_session_mgmt__set_session_title\'\n# Claude Code 單一欄位超過 10,000 字就改成存檔加 2,000 字預覽，模型會少看到內容；留一點餘裕。\nLIMIT = 9500\nOTHER_LIMIT = 12000         # 其他工具沒有這個上限（Codex 的接線寫了不截），但還要放交棒步驟\nTAIL = 1500                 # 太長時結尾留這麼多：驗證判定、推送結果（接棒）或懸置事項（交棒）都在結尾\nSOURCES = \'HANDOFF.md，驗證細節重跑 tools/verify_state.py\'\nTAKEOVER_SECONDS = 170      # 比 settings.json 給這支 hook 的 180 秒短，逾時才有機會說明\nSPLIT = r\'[，,。.、；;：:！!\\s]+\'\n# 桌面 App 會把 hook 設的名稱轉成半形（㊣→正、全形空格→空格、｜→|），用改名工具設的則照原樣；兩種都要認得。\nTITLE = re.compile(r\'^[㊣正↗][\u3000 ](\\d\\d\\.\\d\\d\\.\\d\\d)[｜|]([^｜|]*)[｜|][^｜|]*[｜|]交棒(\\d+)次$\')\n\n\ndef classify(prompt):\n    """→ (\'takeover\', 同一則交代的工作)、(\'handoff\', 是不是只說交棒) 或 None。"""\n    text = prompt.strip()\n    # 問號在中間也算提問（「少了基本指令？例如 接棒、交棒」）；誤放過只是交給模型自己做，誤認會叫模型去交棒。\n    if not text or re.search(r\'[？?]|[嗎呢]$\', text):\n        return None\n    found = re.match(r\'(?:請|先|請先)?接棒吧?(?:%s(.*))?$\' % SPLIT, text, re.S)\n    if found:\n        rest = (found.group(1) or \'\').strip()\n        return None if re.search(r\'唯讀|只讀|只看|不要|不用|不寫|別|先不|怎麼|什麼\', rest) else (\'takeover\', rest)\n    parts = [part for part in re.split(SPLIT, text) if part]\n    # 「交棒了」多半是說別的對話已經交完（2026-12-29），不算；「可以交棒了」是叫這裡交。\n    if len(text) <= 60 and any(re.fullmatch(r\'(?:先|請|那|就|好|可以|直接|現在|幫我|然後)*(?:交棒吧?|可以交棒了)\', part) for part in parts):\n        return \'handoff\', len(parts) == 1\n    return None\n\n\ndef state_path():\n    return ROOT / rh.out(\'rev-parse\', \'--git-path\', \'handoff-turn.json\')\n\n\ndef load():\n    try:\n        data = json.loads(state_path().read_text(encoding=\'utf-8\'))\n        return data if isinstance(data, dict) else {}\n    except (OSError, ValueError):\n        return {}\n\n\ndef save(data):\n    data[\'sessions\'] = dict(list(data.get(\'sessions\', {}).items())[-10:])\n    state_path().write_text(json.dumps(data, ensure_ascii=False), encoding=\'utf-8\')\n\n\ndef machine():\n    return {\'darwin\': \'Mac\', \'win32\': \'Windows\'}.get(sys.platform, sys.platform)\n\n\ndef working_title(old, rest, now=None):\n    """接棒後的 session 名：已照格式的沿用時間、主題與次數（共用規則 15），否則從 0 開始。"""\n    kept = TITLE.match(old or \'\')\n    if kept:\n        return \'㊣\u3000%s｜%s｜工作中｜交棒%s次\' % kept.groups()\n    topic = rest if rest and len(rest) <= 10 and \'｜\' not in rest and \'／\' not in rest and \'\\n\' not in rest else \'待指派\'\n    return \'㊣\u3000%s｜%s｜工作中｜交棒0次\' % ((now or datetime.datetime.now()).strftime(\'%m.%d.%H\'), topic)\n\n\ndef done_title(old, plus):\n    kept = TITLE.match(old or \'\')\n    if not kept:\n        return \'↗\u3000<接棒時的 MM.DD.HH>｜<主題，10 字內>｜已交棒｜交棒<原次數%s>次\' % (\'加 1\' if plus else \'\')\n    when, topic, count = kept.groups()\n    return \'↗\u3000%s｜%s｜已交棒｜交棒%d次\' % (when, \'<主題，10 字內>\' if topic == \'待指派\' else topic, int(count) + plus)\n\n\ndef context(event, text, **more):\n    return {\'hookSpecificOutput\': dict(hookEventName=event, additionalContext=text, **more)}\n\n\ndef host():\n    """桌面 App 的 session 編號。只有 Claude Code 算：在它的殼層裡啟動別的工具時，這個變數會被繼承。"""\n    return os.environ.get(HOST) if TOOL == CLAUDE else None\n\n\ndef fit(head, body, where):\n    """head 一定留，body 太長時從中間截並說明去哪讀。不從結尾截：驗證沒過時輸出最長，\n    截掉的剛好是判定，模型會以為接棒正常（2026-12-23 故障測試）。"""\n    limit = LIMIT if TOOL == CLAUDE else OTHER_LIMIT\n    if len(head) + len(body) > limit:\n        note = \'\\n…（超過 hook 能放的長度，中間沒放：讀 %s）…\\n\' % where\n        body = body[:limit - len(head) - len(note) - TAIL] + note + body[-TAIL:]\n    return head + body\n\n\ndef current():\n    return rh.out(\'rev-parse\', \'--abbrev-ref\', \'HEAD\')\n\n\ndef names(data):\n    """本 session 在紀錄裡用的名字，先試前面的：App 的 session 編號、對話 ID（CLI，與加上編號之前的紀錄）。"""\n    return [name for name in (host(), data.get(\'session_id\')) if name]\n\n\ndef record(known, data):\n    """本 session 接棒時的 (開工標記, 寫在哪條分支)；沒接過回傳 None。早一版只存標記，分支當成現在這條。"""\n    kept = next(filter(None, map(known.get(\'sessions\', {}).get, names(data))), None)\n    if isinstance(kept, str):\n        kept = {\'claim\': kept}\n    return kept and (kept[\'claim\'], kept.get(\'branch\') or current())\n\n\ndef remember(known, data, claim, branch):\n    """talk 是看過接棒內容的那段對話：/clear 之後標記還是自己的，但新對話什麼都不知道，要再給一次。"""\n    known.setdefault(\'sessions\', {})[(names(data) or [\'\'])[0]] = {\n        \'claim\': claim, \'branch\': branch, \'talk\': data.get(\'session_id\', \'\')}\n    save(known)\n\n\ndef cleared(known, data):\n    """標記是本 session 的，但這段對話沒看過接棒內容（中間 /clear 過）。"""\n    kept = known.get(\'sessions\', {}).get(host())\n    return isinstance(kept, dict) and kept.get(\'talk\', data.get(\'session_id\')) != data.get(\'session_id\')\n\n\ndef left_on(kept):\n    """本 session 的標記寫在另一條分支、origin 上還沒改回 → 那條分支名；沒有就回傳 None。\n\n    在工作分支接棒、併進 main 後在 main 交棒時，main 的「工作中」是空的，看起來像已經交完；\n    那條分支的標記會一直掛著，擋住下一棒（2026-12-23 故障測試）。"""\n    if not kept or kept[1] == current():\n        return None\n    claim, branch = rh.identity(kept[0]), kept[1]\n    if not rh.is_mine(rh.origin_busy(branch), claim):\n        return None\n    if rh.git(\'fetch\', \'--quiet\', \'origin\', branch).returncode:      # 分支在 origin 上刪掉了就沒有東西要收\n        return None if rh.git(\'ls-remote\', \'--exit-code\', \'--heads\', \'origin\', branch).returncode == 2 else branch\n    return branch if rh.is_mine(rh.origin_busy(branch), claim) else None\n\n\ndef run_takeover(*more):\n    done = subprocess.run([sys.executable, \'-X\', \'utf8\', PROGRAM, \'takeover\', \'--hook\', *more],\n                          cwd=ROOT, capture_output=True, text=True, encoding=\'utf-8\', errors=\'replace\',\n                          timeout=TAKEOVER_SECONDS)\n    return done.stdout + ((\'\\n\' + done.stderr.strip()) if done.stderr.strip() else \'\')\n\n\ndef after_clear(known, data, rest, kept):\n    """/clear 之後再說接棒：標記已經是自己的，不重推，只把現況再給一次。fetch 後不是自己的了就回傳 None，照一般接棒做。"""\n    output = run_takeover()\n    away = kept[1] != current()\n    ours = left_on(kept) if away else rh.is_mine(rh.origin_busy(kept[1]), rh.identity(kept[0]))\n    if \'[handoff] 以下是\' not in output or not ours:\n        return None\n    old = data.get(\'session_title\') or \'\'\n    title = working_title(old, \'\') if TITLE.match(old) else rh.identity(kept[0])[-1]\n    renaming = bool(TITLE.match(old)) and old != title and in_app()\n    remember(known, data, *kept)\n    head = (\'[接棒] origin 上的開工標記「%s」本來就是本 session（/clear 之前）推上的：沒有重推，也不用再跑 takeover 或讀 HANDOFF.md。\'\n            \'沒提交或沒推的改動可能是 /clear 之前做到一半的，先看內容，不要丟掉。\\n\' % kept[0])\n    if away:\n        head += \'標記寫在分支 %s，現在卻在 %s：下面是現在這條的內容，先確認要在哪條做，交棒要回 %s。\\n\' % (kept[1], current(), kept[1])\n    head += verdict(output) + report(rest, title, renaming)\n    return context(\'UserPromptSubmit\', fit(head, output, SOURCES))\n\n\ndef verdict(output):\n    failed = re.findall(r\'^\\[verify\\] (\\S+)[^：\\n]*：exit=([1-9]\\d*)\', output, re.M)\n    return (\'驗證沒過（%s）：接棒只記錄不修，回報一開頭就寫，並列出沒過的項目。\\n\'\n            % \'、\'.join(\'%s exit=%s\' % one for one in failed)) if failed else \'\'\n\n\ndef in_app():\n    return bool(host())\n\n\ndef again(kept):\n    """讀不到 session 名的工具再次接棒時的舊名稱：沿用上次開工標記的時間與主題，次數加 1（那一棒已經不在 origin 上）。"""\n    found = kept and TITLE.match(rh.identity(kept[0])[-1])\n    return \'㊣\u3000%s｜%s｜工作中｜交棒%d次\' % (found.group(1), found.group(2), int(found.group(3)) + 1) if found else \'\'\n\n\ndef report_elsewhere(rest, title, claim):\n    """Codex、Antigravity 接棒之後要模型做的事：沒有交棒的 hook，所以交棒步驟現在就給。"""\n    name = (\'session 名：有改名工具（Codex 桌面版的 set_thread_title）就跟回報同一次送出，改成「%s」，回報最後一行寫 session：%s；\'\n            \'沒有就寫 session：不適用：工具不能改名；交棒%s次。\\n\' % (title, title, TITLE.match(title).group(3)))\n    first = (\'使用者同一則訊息還交代了工作，直接開始做；接棒回報（驗證判定、跟快照不同的地方）併進做完時的回報。\\n\' if rest else\n             \'這一輪只寫回報，除了改名不呼叫工具。\' + rh.REPORT + \'\\n\')\n    return first + name + rh.next_steps(claim) + \'\\n\'\n\n\ndef report(rest, title, renaming):\n    """接棒之後要模型做的事。renaming：名稱之後還要用改名工具再設一次（只在桌面 App）。\n\n    接棒那一輪不改名：回報後面接著工具呼叫的話，桌面 App 的對話紀錄多半只留約 100 字的摘要（2026-12-25 起 16 次有 14 次）。"""\n    later = (\'第一次用工具時，同一則訊息順便用 ToolSearch 載入 %s；再下一次用工具時，順便用它把 self 改成「%s」\'\n             \'（主題還是「待指派」就換成這次的工作，10 字內）：hook 設的名稱在桌面 App 會變成半形，也不會送到手機。不要為此多回一次話。\\n\'\n             % (RENAME, title)) if renaming else \'\'\n    if rest:\n        return (\'使用者同一則訊息還交代了工作，直接開始做；接棒回報（驗證判定、跟快照不同的地方、session 名）併進做完時的回報。\\n\' + later)\n    return (\'這一輪只寫回報，不呼叫工具、不開任務清單、不用 wrap_up（AGENTS.md 共用規則 14）。\' + rh.REPORT\n            + \'回報最後一行寫 session：%s\\n\' % title\n            + (\'這一輪也不改名，等使用者交代工作：\' + later if later else \'\'))\n\n\ndef takeover(data, rest):\n    known = load()\n    kept = record(known, data)\n    if kept and rh.is_mine(rh.origin_busy(kept[1]), rh.identity(kept[0])):    # 接過棒、還沒交：沒有東西要推\n        if not cleared(known, data):\n            return None\n        answer = after_clear(known, data, rest, kept)\n        if answer:\n            return answer\n    title = working_title(data.get(\'session_title\') if TOOL == CLAUDE else again(kept), rest)\n    claim = \'%s ／ %s ／ %s\' % (machine(), TOOL, title)\n    # 訊息帶完整身分：交棒時靠它找到這一棒從哪個 commit 開始\n    output = run_takeover(\'--claim\', claim, \'-m\', \'chore(handoff): 接棒，\' + claim)\n    if rh.CLAIMED not in output:\n        return context(\'UserPromptSubmit\', fit(\n            \'[接棒] hook 已替你跑過 takeover，但沒寫成開工標記，也沒改 session 名；原因在下面的輸出。\'\n            \'照 AGENTS.md 共用規則 4 判讀，細節讀 .bootstrap/handoff/mode-a-stop.md；處理好再自己跑 .bootstrap/handoff.py takeover --claim。\\n\', output, SOURCES))\n    remember(known, data, claim, current())\n    if TOOL != CLAUDE:\n        return context(\'UserPromptSubmit\', fit(\n            \'[接棒] hook 已接棒完成：開工標記「%s」已推上。不要再跑 takeover 或讀 HANDOFF.md。\\n\' % claim\n            + verdict(output) + report_elsewhere(rest, title, claim), output, SOURCES))\n    head = (\'[接棒] hook 已接棒完成：開工標記「%s」已推上，session 名已設好。不要再跑 takeover 或讀 HANDOFF.md。\\n\' % claim)\n    head += (verdict(output) + report(rest, title, in_app())\n             + \'使用者說交棒時 hook 會印步驟；沒印就照 .bootstrap/handoff/mode-b.md。\\n\')\n    return context(\'UserPromptSubmit\', fit(head, output, SOURCES), sessionTitle=title)\n\n\nSTEPS = \'\'\'步驟（整個交棒一次回話做完：不開任務清單、不先查別的、不用 wrap_up）。同一則訊息依序送出：\n1. 先寫回報，5 行內：這次的結果、驗證了什麼與沒驗證什麼、接手最容易搞砸的一件事、等使用者決定的事，最後一行「session：{title}（推上後才會變成這個名字）」。推送還沒發生，不要寫成已交棒。\n2. 接著一支 Bash。今天學到的先寫進該放的維護文件，放在同一支裡：\n{python} -X utf8 .bootstrap/handoff.py handoff --claim "{claim}" -m "chore: 交棒，<一句話>" --edit - [其他檔] <<\'EDIT\'\n{form}\n{powershell}   {rules}\n3. 最後用 {rename} 把 self 改成「{title}」。沒推上時 hook 會擋下改名，照原因處理；推上了 hook 會結束這一輪。這個工具還沒載入的話，跟第 2 步同時載入，下一次回話再改名。\n第 2 步停下、或有沒做完的工作要收，才讀 .bootstrap/handoff/mode-b.md。\n\'\'\'\nREAD_ONLY = \'\'\'origin 上的「工作中」已經是「無（已交棒）」。本 session 沒有未交付成果時照共用規則 13 只讀交棒：同一則訊息先寫回報（含 session：{title}），再用 {rename} 把 self 改成「{title}」，不改檔、不提交；還有成果沒交付就停下來告訴使用者。\n\'\'\'\n\n\ndef typed(entry):\n    """使用者自己打的字，壓成一行；工具結果、系統附的內容、壓縮摘要與子代理的都回傳空字串。"""\n    if entry.get(\'type\') != \'user\' or any(entry.get(key) for key in (\'isMeta\', \'isCompactSummary\', \'isSidechain\')) \\\n            or (entry.get(\'origin\') or {}).get(\'kind\', \'human\') != \'human\':\n        return \'\'\n    body = (entry.get(\'message\') or {}).get(\'content\')\n    if isinstance(body, list):\n        parts = [part for part in body if isinstance(part, dict)]\n        body = \'\' if any(part.get(\'type\') == \'tool_result\' for part in parts) else \' \'.join(\n            part.get(\'text\') or \'\' for part in parts if part.get(\'type\') == \'text\')\n    return \' \'.join(re.sub(r\'(?s)<system-reminder>.*?</system-reminder>\', \' \', body).split()) if isinstance(body, str) else \'\'\n\n\ndef squeezed(data, claim, room):\n    """這一棒中途對話被壓縮過 → 交棒前要核對的原始紀錄（最多 room 字）；沒壓縮過、讀不到對話紀錄就是空字串。\n\n    Claude Code 會把閒置約一小時的長對話自動換成摘要，回來說交棒時，模型手上只剩摘要（2026-12-25 發生過，那次沒漏）。"""\n    found = rh.git(\'log\', \'-1\', \'--format=%H %ct\', \'--fixed-strings\', \'--grep=\' + claim).stdout.split()\n    start = int(found[1]) - TAKEOVER_SECONDS if found else 0        # 「接棒，做某事」說在開工 commit 之前\n    said, last = [], None\n    try:\n        with open(data.get(\'transcript_path\') or \'\', encoding=\'utf-8\', errors=\'replace\') as lines:\n            for line in lines:\n                if \'"user"\' not in line and \'compact_boundary\' not in line:\n                    continue\n                try:\n                    entry = json.loads(line)\n                    when = datetime.datetime.fromisoformat(entry[\'timestamp\'].replace(\'Z\', \'+00:00\')).astimezone()\n                    if when.timestamp() < start:\n                        continue\n                    if entry.get(\'subtype\') == \'compact_boundary\':\n                        last = when, (entry.get(\'compactMetadata\') or {}).get(\'preTokens\') or \'?\'\n                    elif typed(entry):\n                        said.append((when, typed(entry)))\n                except (ValueError, KeyError, TypeError, AttributeError):\n                    continue\n    except OSError:\n        return \'\'\n    if not last:\n        return \'\'\n    commits = rh.git(\'log\', \'--format=%h %s\', \'-15\', found[0] + \'..HEAD\').stdout.splitlines() if found else []\n    text = (\'[壓縮] 這段對話在這一棒中途壓縮過（最近一次 %s，%s token 換成摘要），你記得的不完整。先拿下面的原始紀錄核對再寫：\'\n            \'使用者做的決定、給的限制、交代了還沒做的事，HANDOFF.md 或維護文件都要有；對不出結果的寫「未驗證」並在回報說，不要照摘要補。\\n\'\n            \'這一棒的 commit：\\n%s\\n壓縮前使用者說過的話（新的在前）：\\n\') % (\n                last[0].strftime(\'%m-%d %H:%M\'), last[1], \'\\n\'.join(\'- \' + line[:100] for line in commits) or \'- 無\')\n    said = [(when, words) for when, words in said if when <= last[0]]\n    for shown, (when, words) in enumerate(reversed(said)):\n        line = \'- %s %s\\n\' % (when.strftime(\'%H:%M\'), words if len(words) <= 160 else words[:160] + \'…\')\n        if len(text) + len(line) > room - 200:\n            return text + \'- （更早的 %d 則放不下，在 %s）\\n\' % (len(said) - shown, data[\'transcript_path\'])\n        text += line\n    return text\n\n\ndef room(now, target, unit):\n    """離目標還有多少；超過就說至少要刪多少。"""\n    return \'還能加 %d %s\' % (target - now, unit) if now <= target else \'至少要刪 %d %s，新寫的另外抵掉\' % (now - target, unit)\n\n\ndef handoff(data, alone):\n    with contextlib.redirect_stdout(sys.stderr):      # 它會印原因，不能混進 hook 的 JSON\n        now = rh.state()\n    if now is None:\n        return context(\'UserPromptSubmit\', \'[交棒] hook 沒能 fetch origin 或 origin 沒有這條分支：照 AGENTS.md 共用規則 4 處理，先不要交棒。\')\n    branch, behind, ahead, dirty = now\n    busy = rh.origin_busy(branch)\n    free = rh.is_free(busy)\n    known, session = load(), data.get(\'session_id\', \'\')\n    kept = record(known, data)\n    elsewhere = left_on(kept)\n    if elsewhere:\n        return context(\'UserPromptSubmit\', (\n            \'[交棒] 先不要交棒：本 session 的開工標記寫在分支 {0}，origin 上還掛著，現在卻在 {1}；從這裡交棒會留下沒人收的標記。\'\n            \'先確認工作樹乾淨、{1} 的 commit 都推上，換回 {0}，再照 .bootstrap/handoff/mode-b.md 交棒。改成「↗」在那之前會被擋下。\'\n        ).format(elsewhere, branch))\n    mine = kept and kept[0]\n    held = rh.field(busy[0]) if len(busy) == 1 else \'\'\n    parts = rh.identity(held)\n    claim = \' ／ \'.join(parts) if parts else \'<origin 上的「工作中」，去掉開工時間>\'\n    if free:\n        whose = \'沒有人在做\'\n    elif mine and rh.is_mine(busy, rh.identity(mine)):\n        whose = \'是本 session 推上的\'\n    elif mine:\n        whose = \'不是本 session 接棒時寫的「%s」，照共用規則 4 停下來\' % mine\n    else:\n        whose = \'hook 沒有本 session 的接棒紀錄，先確認是你在這段對話裡推上的；不是就停下來\'\n    text = (ROOT / \'HANDOFF.md\').read_text(encoding=\'utf-8\')\n    size = len((text.replace(held, rh.FREE, 1) if held else text).encode(\'utf-8\'))\n    rows = len(text.splitlines())\n    title = done_title(data.get(\'session_title\'), 0 if free else 1)\n    head = \'\\n\'.join([\n        \'[交棒] hook 已 fetch：分支 %s；本機落後 origin %d 個 commit、領先 %d 個；未提交或未追蹤 %d 個檔%s\' % (\n            branch, behind, ahead, len(dirty), (\'：\' + \'；\'.join(dirty[:10])) if dirty else \'\'),\n        \'origin 上的「工作中」：%s（%s）\' % (held or \'讀不到剛好一行\', whose),\n        \'HANDOFF.md 交棒時 %d 位元組、%d 行；這次寫到 %d 位元組、%d 行以內：%s；%s（一個中文字 3 位元組；超過 %d 位元組或 %d 行會退回，多跑一趟）\' % (\n            size, rows, rh.HANDOFF_TARGET_BYTES, rh.HANDOFF_TARGET_LINES, room(size, rh.HANDOFF_TARGET_BYTES, \'位元組\'),\n            room(rows, rh.HANDOFF_TARGET_LINES, \'行\'), rh.HANDOFF_MAX_BYTES - rh.HANDOFF_RESERVE, rh.HANDOFF_MAX_LINES),\n        (READ_ONLY if free else STEPS).format(title=title, claim=claim, rename=RENAME,\n                                             python=rh.interpreter(), form=rh.EDIT_FORM, rules=rh.EDIT_RULES, powershell=rh.POWERSHELL)])\n    if alone:\n        known[\'handoff\'] = {\'session\': session, \'prompt\': data.get(\'prompt_id\')}\n        save(known)\n    body = \'以下是本機 HANDOFF.md 現在的全文：\\n\' + text\n    if parts:\n        head += squeezed(data, claim, max(1500, LIMIT - len(head) - len(body)))\n    heavy = \'\' if free else rh.heavy_lines(text)\n    if len(head) + len(heavy) + len(body) <= LIMIT:     # 放不下就不列：全文與步驟比較要緊\n        head += heavy\n    return context(\'UserPromptSubmit\', fit(head, body, \'HANDOFF.md\'))\n\n\ndef undelivered(data):\n    """還不能說已交棒的原因；可以就回傳 None。只看本機記的 origin：handoff 推完已經 fetch 過。"""\n    branch = current()\n    counts = rh.left_right(branch)\n    if counts is None:\n        return \'origin 上沒有分支 %s\' % branch\n    if counts[1]:\n        return \'本機還有 %d 個 commit 沒推上\' % counts[1]\n    if not rh.is_free(rh.origin_busy(branch)):\n        return \'origin 上的「工作中」還不是「%s」\' % rh.FREE\n    changed = rh.git(\'status\', \'--porcelain\', \'--untracked-files=no\').stdout.splitlines()\n    if changed:         # 未追蹤的不擋：可能不是這份工作的（共用規則 7）\n        return \'還有沒提交的改動：%s\' % \'、\'.join(line[3:] for line in changed[:5])\n    elsewhere = left_on(record(load(), data))\n    if elsewhere:\n        return \'本 session 的開工標記還掛在 origin 的分支 %s 上\' % elsewhere\n    return None\n\n\ndef same_turn(turn, data):\n    """turn 是不是這一則訊息記下的；沒有訊息編號就當成不是，寧可讓模型多回一次話。"""\n    return bool(turn and turn.get(\'prompt\')) and turn == {\'session\': data.get(\'session_id\'), \'prompt\': data.get(\'prompt_id\')}\n\n\ndef rename(data):\n    given = data.get(\'tool_input\') or {}\n    title = given.get(\'title\') or \'\'\n    if given.get(\'session_id\') != \'self\':\n        return None\n    if not title.startswith(\'↗\'):\n        return None\n    reason = undelivered(data)\n    if data.get(\'hook_event_name\') == \'PreToolUse\':\n        return reason and {\'hookSpecificOutput\': {\n            \'hookEventName\': \'PreToolUse\', \'permissionDecision\': \'deny\',\n            \'permissionDecisionReason\': \'還沒交棒，不能改成 ↗（共用規則 15）：%s。看上一個指令的輸出，處理好再改名。\' % reason}}\n    if reason:\n        return None\n    known = load()\n    turn = known.pop(\'handoff\', None)\n    for name in names(data):\n        known.get(\'sessions\', {}).pop(name, None)\n    save(known)\n    if not same_turn(turn, data):\n        return None\n    return {\'continue\': False, \'stopReason\': \'交棒完成：%s 已推上，session 名已改成「%s」。\' % (\n        rh.out(\'log\', \'--oneline\', \'-1\'), title)}\n\n\ndef main():\n    global TOOL\n    TOOL = OTHERS.get((sys.argv[2:] or [\'\'])[0], CLAUDE)\n    sys.stdout.reconfigure(encoding=\'utf-8\')\n    data, answer = {}, None\n    try:\n        data = json.loads(sys.stdin.buffer.read().decode(\'utf-8\'))\n        if sys.argv[1] == \'title\':\n            answer = rename(data)\n        elif data.get(\'permission_mode\') != \'plan\':\n            asked = classify(data.get(\'prompt\') or \'\')\n            if asked and (TOOL == CLAUDE or asked[0] == \'takeover\'):      # 其他工具交棒照接棒時給的步驟做\n                answer = {\'takeover\': takeover, \'handoff\': handoff}[asked[0]](data, asked[1])\n    except (Exception, SystemExit) as error:\n        if sys.argv[1:2] == [\'prompt\']:\n            answer = context(\'UserPromptSubmit\', \'[hook] 接棒／交棒的 hook 沒跑完（%s：%s）。先看 git 狀態與 origin 上的「工作中」，\'\n                             \'再照 .bootstrap/handoff/ 的程序自己做。\' % (type(error).__name__, error))\n    if answer:\n        # 其他工具的輸出多經過一層轉接（Windows 的 PowerShell、ag-wrap.sh），只用 ASCII 就不怕編碼不同\n        print(json.dumps(answer, ensure_ascii=TOOL != CLAUDE))\n\n\nif __name__ == \'__main__\':\n    main()\n'
TEMPLATES['.bootstrap/hooks/ag-wrap.sh'] = '#!/usr/bin/env bash\n# source: src/kit v2027-01-02 — Antigravity transport only. Keep policy in the shared hooks.\nset -eu\ncd "$(dirname "$0")/../.."\n# PreInvocation 每次呼叫模型前都會觸發：最近一則訊息沒提到接棒就不起 Python。\nif [ "${1:-}" = handoff-turn.sh ]; then\n  payload=$(cat)\n  case "$payload" in\n    *接棒*|*u63a5*) exec <<< "$payload" ;;\n    *) printf \'{}\\n\'; exit 0 ;;\n  esac\nfi\nfor py in python3 python; do\n  if "$py" -X utf8 -c \'import sys; sys.exit(sys.version_info < (3, 8))\' </dev/null 2>/dev/null; then\n    exec "$py" -X utf8 -c \'\nimport json, subprocess, sys\n\ndef adapt(script):\n    event = json.load(sys.stdin)\n    if not isinstance(event, dict):\n        return {}\n    kind = event.get("hookEventName")\n    if script == "git-freshness.sh" and kind == "SessionStart":\n        raw = subprocess.check_output([sys.argv[2], ".bootstrap/hooks/git-freshness.sh"], input=b"")\n        if not raw.strip():\n            return {}\n        facts = json.loads(raw)["hookSpecificOutput"]["additionalContext"]\n        return {"injectSteps": [{"systemMessage": {"systemMessage": facts}}]}\n    if script == "pre-push-handoff.sh" and kind == "PreToolUse":\n        tool = event.get("toolCall")\n        if not isinstance(tool, dict) or tool.get("name") != "run_command":\n            return {}\n        args = tool.get("args")\n        command = args.get("CommandLine") if isinstance(args, dict) else None\n        if not isinstance(command, str):\n            return {}\n        body = json.dumps({"tool_input": {"command": command}}).encode()\n        result = subprocess.run([sys.argv[2], ".bootstrap/hooks/pre-push-handoff.sh"],\n                                input=body, capture_output=True)\n        if result.returncode == 2:\n            return {"decision": "deny", "reason": result.stderr.decode("utf-8")}\n        if result.returncode == 0:\n            return {"decision": "allow"}\n    if script == "handoff-turn.sh" and kind == "PreInvocation":\n        # Only the first model call of a turn; subagents share the workspace but not the handoff.\n        talk = event.get("conversationId")\n        if event.get("invocationNum") != 0 or event.get("rootConversationId") not in (None, "", talk):\n            return {}\n        body = json.dumps({"prompt": event.get("lastUserInput") or "", "session_id": talk or ""}).encode()\n        raw = subprocess.check_output([sys.argv[2], ".bootstrap/hooks/handoff-turn.sh", "prompt", "antigravity"], input=body)\n        if not raw.strip():\n            return {}\n        text = json.loads(raw)["hookSpecificOutput"]["additionalContext"]\n        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}\n    return {}\n\ntry:\n    print(json.dumps(adapt(sys.argv[1])))\nexcept (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError):\n    print("{}")\n\' "${1:-}" "$BASH"\n  fi\ndone\nprintf \'{}\\n\'\n'
TEMPLATES['.bootstrap/hooks/codex-hook.cmd'] = '@echo off\nrem source: src/kit v2027-01-02 - authority is the kit; edit it first, then sync.\nrem Codex Windows launcher. Plumbing only; rules stay in the existing .sh files.\nrem ASCII-only, LF-only, no labels or multiline parenthesised blocks. See section 3.17.\nsetlocal\nif "%~1"=="" >&2 echo [codex-hook] ERROR: missing script argument.\nif "%~1"=="" exit /b 1\nset "BASH="\nfor /f "delims=" %%G in (\'where git 2^>nul\') do if not defined BASH if exist "%%~dpG..\\bin\\bash.exe" set "BASH=%%~dpG..\\bin\\bash.exe"\nif not defined BASH if exist "%ProgramFiles%\\Git\\bin\\bash.exe" set "BASH=%ProgramFiles%\\Git\\bin\\bash.exe"\nif not defined BASH if exist "%ProgramFiles(x86)%\\Git\\bin\\bash.exe" set "BASH=%ProgramFiles(x86)%\\Git\\bin\\bash.exe"\nif not defined BASH if exist "%LOCALAPPDATA%\\Programs\\Git\\bin\\bash.exe" set "BASH=%LOCALAPPDATA%\\Programs\\Git\\bin\\bash.exe"\nif not defined BASH >&2 echo [codex-hook] ERROR: Git Bash not found; hook did not run. Install Git for Windows and retry.\nif not defined BASH exit /b 1\nrem Codex 0.166.0 treats stdout starting with [ as JSON. Keep a plain-text first line.\nrem With extra arguments (handoff-turn.sh) stdout is JSON already, so no header.\nif "%~2"=="" echo Git status check:\n"%BASH%" "%~dp0%~1" %2 %3\nexit /b %ERRORLEVEL%\n'
TEMPLATES['.bootstrap/hooks/git-freshness.sh'] = '#!/usr/bin/env bash\n# source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n# SessionStart hook：fetch 一次，只報事實，不下指示。\n# 用 SessionStart JSON 把最多 5 行 [facts] 放進 context；Codex 會把裸的 [facts] 誤認為壞 JSON。只讀：不 pull、不 push、不寫任何檔。\n# 怎麼判讀交給模型與 AGENTS.md 的共用制度；舊版的判讀表、全綠行與工具身分猜測在 2026-11-13 移除，\n# 理由與 E1 對照實測見 project-bootstrap 的 experiments/handoff-ab/RESULTS.md。\n\ncd "$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0\nbranch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 0\nme=${HOSTNAME:-$(hostname 2>/dev/null || uname -n 2>/dev/null)}\n\nfacts=\'\'\nemit() { facts="${facts}${facts:+\n}$1"; }\nfinish() {\n  local py json output\n  [ -n "$facts" ] || return\n  json=\'import json, sys\nprint(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": sys.stdin.read()}}, ensure_ascii=False))\'\n  # Windows 的 python3 可能只是一個 PATH 找得到、實際執行會失敗的別名。它沒讀輸入就結束時，printf 會抱怨 Broken pipe，不是錯誤，不印。\n  for py in python3 python; do\n    if output=$(printf \'%s\' "$facts" 2>/dev/null | "$py" -X utf8 -c "$json" 2>/dev/null) && [ -n "$output" ]; then\n      printf \'%s\\n\' "$output"\n      return\n    fi\n  done\n  printf \'%s\\n\' \'Git facts unavailable: neither python3 nor python could encode SessionStart JSON\' >&2\n  exit 1\n}\ntrap finish EXIT\n\n# 第 1 行：時間（含 session 名用的 MM.DD.HH）、本機、分支\nemit "[facts] 時間 $(date \'+%Y-%m-%d %H:%M %z\')（session 名用 $(date +%m.%d.%H)）；本機 ${me}；分支 ${branch}"\n\n# 第 2 行：與 origin 的關係\n# 背景 fetch（IDE 的 git.autofetch 等）同時在跑會撞 .lock：等 2 秒重試一次。\n# 仍失敗就印 git 的第一行錯誤；殘留的 .lock 不自動刪，那可能是別的程序正在用。\nfetch_origin() { fetch_err=$(git fetch --quiet origin 2>&1); }\nfetch_ok=1\nretried=\'\'\nif ! fetch_origin; then\n  fetch_ok=0\n  case $fetch_err in\n    *\'cannot lock\'*|*\'.lock\'*)\n      sleep 2\n      retried=\'，等 2 秒重試過一次\'\n      fetch_origin && fetch_ok=1 ;;\n  esac\nfi\nif [ "$fetch_ok" -eq 0 ]; then\n  reason=$(printf \'%s\\n\' "$fetch_err" | tr -d \'\\r\' | grep -m1 -E \'^(fatal|error):\')\n  [ -n "$reason" ] || reason=$(printf \'%s\\n\' "$fetch_err" | tr -d \'\\r\' | grep -m1 \'[^[:space:]]\')\n  emit "[facts] fetch origin 失敗：不知道本機是不是最新（${reason:-git 沒印原因}${retried}）"\n  exit 0\nfi\ncounts=$(git rev-list --left-right --count "origin/${branch}...HEAD" 2>/dev/null)\ndirty=$(git status --porcelain 2>/dev/null | wc -l | tr -d \' \')\nif [ -z "$counts" ]; then\n  emit "[facts] origin 上沒有分支 ${branch}；未提交或未追蹤 ${dirty} 個檔"\n  exit 0\nfi\nbehind=$(echo "$counts" | awk \'{print $1}\')\nahead=$(echo "$counts" | awk \'{print $2}\')\n# 讀 origin 的、不讀本機的：此刻還沒 pull，本機那份可能是舊的。第 3 行也用這份。\nremote_handoff=$(git show "origin/${branch}:HANDOFF.md" 2>/dev/null)\n# 本機那份跟 origin 不同也是事實：落後時先讀本機那份，會照舊進度做事。\nstale=\'\'\nif [ -n "$remote_handoff" ] && [ -f HANDOFF.md ] \\\n  && [ "$(printf \'%s\' "$remote_handoff" | tr -d \'\\r\')" != "$(tr -d \'\\r\' < HANDOFF.md)" ]; then\n  stale=\'；本機 HANDOFF.md 跟 origin 那份不同\'\nfi\nemit "[facts] 已 fetch：本機落後 origin/${branch} ${behind} 個 commit、領先 ${ahead} 個（origin=$(git rev-parse --short "origin/${branch}" 2>/dev/null)）；未提交或未追蹤 ${dirty} 個檔${stale}"\n\n# 第 3 行：origin 那份 HANDOFF 的「工作中」。\n# 照原文印出，不解析、不判讀；有幾列就說幾列，讓重複的欄位看得見。\nif [ -n "$remote_handoff" ]; then\n  busy=$(printf \'%s\\n\' "$remote_handoff" | grep -F \'**工作中**\')\n  busy_n=$(printf \'%s\\n\' "$busy" | grep -c \'[^[:space:]]\' || true)\n  if [ "$busy_n" -gt 1 ]; then\n    emit "[facts] origin 上的 HANDOFF 有 ${busy_n} 列「工作中」，第一列：$(printf \'%s\\n\' "$busy" | head -1)"\n  else\n    emit "[facts] origin 上的 HANDOFF：${busy:-讀不到「工作中」那一行}"\n  fi\nfi\n\n# 第 4 行（非預設分支、有新條目才印）：本分支分出之後，預設分支的歷史紀錄「前提變更」一節新增的條目。\n# 別的分支改了兩邊都依賴的前提並合進預設分支，這條分支的接棒者要在開工時就知道。\n# 只比條目在不在（只往後加），一筆印標題，多筆印條數與最新一筆，全文在那一節。\nmain=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)\nmain=${main#origin/}\n[ -n "$main" ] || main=main\nif [ "$branch" != "$main" ] && base=$(git merge-base HEAD "origin/${main}" 2>/dev/null); then\n  premises() {\n    git show "$1:docs/history.md" 2>/dev/null \\\n      | awk \'/^## 前提變更/{f=1;next} /^## /{f=0} f && /^- / && $0 != "- 無。"\'\n  }\n  old=$(premises "$base")\n  new=$(premises "origin/${main}" | while IFS= read -r line; do\n    printf \'%s\\n\' "$old" | grep -qxF -- "$line" || printf \'%s\\n\' "$line"\n  done)\n  new_n=$(printf \'%s\' "$new" | grep -c \'^- \' || true)\n  if [ "$new_n" -gt 0 ]; then\n    last=$(printf \'%s\\n\' "$new" | tail -1)\n    title=$(printf \'%s\\n\' "$last" | sed -n \'s/^- \\*\\*\\([^*]*\\)\\*\\*.*/\\1/p\')\n    [ -n "$title" ] || title=${last#- }\n    if [ "$new_n" -eq 1 ]; then\n      emit "[facts] 本分支分出後 origin/${main} 的前提變了：${title}（docs/history.md「前提變更」）"\n    else\n      emit "[facts] 本分支分出後 origin/${main} 的前提變了 ${new_n} 筆，最新：${title}（其餘見 docs/history.md「前提變更」）"\n    fi\n  fi\nfi\n\n# 第 5 行（有差異才印）：共用制度的版本與上游不同，或家目錄的 handoff skill 跟專案那份不同；兩件都有時併成一行。\nnotes=""\nnote() { notes="${notes}${notes:+；}$1"; }\n# 版本取自 AGENTS.md 共用制度開始標記裡的 source: 標記。抓不到（離線、沒有 curl）就安靜跳過。\n# 結果快取 12 小時。關掉：BOOTSTRAP_VERSION_CHECK=off\nUPSTREAM_VERSION_URL=https://raw.githubusercontent.com/Baliyoho/project-bootstrap/main/VERSION  # fork 的人改這一行\nif [ "${BOOTSTRAP_VERSION_CHECK:-}" != off ] && [ -f AGENTS.md ]; then\n  # 2026-12-08 起標記寫 src/kit；還沒更新共用制度的專案仍是 PROJECT-BOOTSTRAP.md，兩種都認。\n  mine=$(sed -n \'s|.*共用制度開始 source: src/kit v\\([0-9][0-9.-]*\\).*|\\1|p\' AGENTS.md | head -1)\n  [ -n "$mine" ] || mine=$(sed -n \'s|.*共用制度開始 source: PROJECT-BOOTSTRAP\\.md v\\([0-9][0-9.-]*\\).*|\\1|p\' AGENTS.md | head -1)\n  cache=.claude/.bootstrap-version\n  # 本 repo 的 origin/main 已在上面成功 fetch；只在它確為權威來源時讀取該 ref。\n  # 其他專案沒有這個 ref，仍沿用 12 小時快取與上游 HTTP。\n  origin_url=$(git remote get-url origin 2>/dev/null)\n  authority=0\n  case "$origin_url" in\n    https://github.com/Baliyoho/project-bootstrap|https://github.com/Baliyoho/project-bootstrap.git|git@github.com:Baliyoho/project-bootstrap|git@github.com:Baliyoho/project-bootstrap.git)\n      authority=1\n      latest=$(git show origin/main:VERSION 2>/dev/null | tr -d \'\\r\\n \\t\') ;;\n  esac\n  if [ "$authority" -eq 1 ]; then\n    if [[ "$latest" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}(\\.[0-9]+)?$ ]]; then\n      printf \'%s\' "$latest" > "$cache" 2>/dev/null\n    else\n      latest=\'\'\n    fi\n  else\n    if [ -n "$(find "$cache" -mmin -720 2>/dev/null)" ]; then\n      latest=$(cat "$cache" 2>/dev/null)\n    else\n      latest=$(curl -fsS --max-time 5 "$UPSTREAM_VERSION_URL" 2>/dev/null | tr -d \'\\r\\n \\t\')\n      if [[ "$latest" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}(\\.[0-9]+)?$ ]]; then\n        printf \'%s\' "$latest" > "$cache" 2>/dev/null\n      fi\n    fi\n  fi\n  [[ "$latest" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}(\\.[0-9]+)?$ ]] || latest=\'\'\n  # 版本號是 YYYY-MM-DD 或 YYYY-MM-DD.N；序號補成三位數後日期與序號能一起比字典序。\n  verkey() {\n    _d=${1%%.*}\n    _n=${1#"$_d"}\n    _n=${_n#.}\n    [ -n "$_n" ] || _n=0\n    case $_n in *[!0-9]*) _n=0 ;; esac\n    printf \'%s.%03d\' "$_d" "$_n"\n  }\n  if [ -n "$mine" ] && [ -n "$latest" ]; then\n    km=$(verkey "$mine")\n    kl=$(verkey "$latest")\n    if [ "$km" != "$kl" ]; then\n      if [ "$(printf \'%s\\n%s\\n\' "$km" "$kl" | sort | head -1)" = "$km" ]; then\n        note "共用制度落後：本機 v${mine}，上游 v${latest}（更新方法見 project-bootstrap 的 README）"\n      else\n        note "共用制度比上游新：本機 v${mine}，上游 v${latest}"\n      fi\n    fi\n  fi\nfi\n\n# 家目錄的 handoff skill 與專案那份不同：實測 Claude Code 2.1.321 會用家目錄那份蓋掉專案的同名 skill。逐檔比內容，只有一邊有的檔也算不同。\nhome_skill=${HOME:-}/.claude/skills/handoff\nif [ -f .bootstrap/handoff/SKILL.md ] && [ -n "${HOME:-}" ] && [ -d "$home_skill" ]; then\n  skill_diff=\'\'\n  for f in .bootstrap/handoff/*.md "$home_skill"/*.md; do\n    [ -f "$f" ] || continue\n    name=${f##*/}\n    case " $skill_diff " in *" $name "*) continue ;; esac\n    cmp -s ".bootstrap/handoff/$name" "$home_skill/$name" || skill_diff="$skill_diff $name"\n  done\n  [ -n "$skill_diff" ] && note "家目錄 ~/.claude/skills/handoff/ 與本專案的 handoff skill 不同（${skill_diff# }）；Claude Code 載入的是家目錄那份"\nfi\n[ -n "$notes" ] && emit "[facts] ${notes}"\nexit 0\n'
TEMPLATES['.bootstrap/hooks/handoff-turn.sh'] = '#!/usr/bin/env bash\n# source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案\n# 接棒與交棒的 hook（AGENTS.md 共用規則 14），實際動作在 .bootstrap/handoff_turn.py。\n# 用法：handoff-turn.sh prompt（UserPromptSubmit）｜title（set_session_title 的 PreToolUse 與 PostToolUse）\n# Codex 與 Antigravity 只接 prompt，後面多一個參數 codex 或 antigravity（3.17、3.27）。\n# 每則訊息都會觸發，所以先用字串篩掉無關的：不輸出任何東西、不起 Python，對話不會因此變長。\npayload=$(cat)\ncase "$1:$payload" in\n  prompt:*接棒*|prompt:*交棒*|prompt:*u63a5*|prompt:*u4ea4*|title:*↗*|title:*u2197*) ;;\n  *) exit 0 ;;\nesac\ncd "$(dirname "$0")/../.." || exit 0\n# Windows 的 python3 可能只是一個 PATH 找得到、實際執行會失敗的別名。\nfor py in python3 python; do\n  if "$py" -c \'\' 2>/dev/null; then\n    printf \'%s\' "$payload" | "$py" -X utf8 .bootstrap/handoff_turn.py "$@"\n    exit 0\n  fi\ndone\nexit 0\n'
TEMPLATES['.bootstrap/hooks/pre-push-handoff.sh'] = '#!/usr/bin/env bash\n# PreToolUse hook：AI push 提醒（不是 Git 原生 pre-push／發布保證）\n# 起因：push 完才想起沒寫 HANDOFF，下一棒拿到過期狀態。\n# 只看殼層指令（tool_input.command）裡的字面 git push、目前分支與 origin 追蹤 ref，不解析選項／remote／refspec。\n# GUI／script 可能漏判，指令裡僅提到 git push 也可能誤擋；檢查已提交的 HANDOFF 差異，\n# 同一條指令先 git commit 再 push 時，也看這次要提交的內容。\n# origin 沒人開工時，整批提交裡沒有任何一版 HANDOFF 寫過開工標記就擋，改了 HANDOFF 的別處也一樣（跳過開工）。\n# 其他情況（非 push 指令、非殼層工具、feature 分支中途推進度、判斷不了）一律放行——寧可漏擋，不要誤擋。\n# 退出碼：0＝放行；2＝擋下並把 stderr 交給模型（模型會看到訊息並改走交棒程序）。\n# 停用：啟動 AI 工具前，在它的環境設 HANDOFF_HOOK=off。寫在 git push 指令前面無效：hook 在指令執行前跑，讀的是工具的環境。\n# source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n\n[ "$HANDOFF_HOOK" = "off" ] && exit 0\n\npayload=$(cat 2>/dev/null)\ncase "$payload" in\n  *\'git push\'*) ;;\n  *) exit 0 ;;\nesac\n# 2026-11-12：只看 "command" 這個欄位，不看整段 payload。Codex 的 PreToolUse\n# 沒有 matcher（3.17），每個工具呼叫都會跑到這裡；舊版拿整段 stdin 比對，編輯工具的內容只要\n# 提到 git push 就被擋，Claude Code（matcher 只放殼層工具）卻不會，兩個工具結果不同。\n# 欄位值可能是 JSON 字串或字串陣列，兩種都收；JSON 字串裡的 \\" 跳脫不會讓比對提早結束。\n# 只用 grep、不另外依賴直譯器：這支會被抄進各專案，Git Bash 只保證有 grep。\ncmd=$(printf \'%s\' "$payload" \\\n  | grep -oE \'"command"[[:space:]]*:[[:space:]]*("([^"\\\\]|\\\\.)*"|\\[([^]"]|"([^"\\\\]|\\\\.)*")*\\])\')\nprintf \'%s\' "$cmd" \\\n  | grep -qF \'git push\' || exit 0\n# 2026-12-19：模型常把 git add、git commit、git push 串成一條指令。hook 在整條指令執行前就跑，\n# 當下 commit 還不存在，舊版判成「沒有要推的」而放行（macOS 兩工具實測都如此）。\n# 指令裡有 git commit 時，改看這次要提交的：HANDOFF 已 staged，或指令裡寫了 HANDOFF.md。\n# 2026-12-22：先拿掉雙引號裡的字（多半是提交訊息），而且 git push 要接在 && || ; ( 或換行後面才算串接；\n# 只在提交訊息裡提到 git push 的單純 commit 不擋。包在 bash -c "…" 裡的串接會漏擋，照「寧可漏擋」。\nbare=$(printf \'%s\' "$cmd" | LC_ALL=C sed -E \'s/\\\\"([^"\\\\]|\\\\[^"])*\\\\"//g\')\npending=\nprintf \'%s\' "$bare" | grep -qF \'git commit\' \\\n  && printf \'%s\' "$bare" | grep -qE \'(&&|\\|\\||;|\\(|\\\\n)[[:space:]]*git push\' && pending=1\n\nroot=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0\ncd "$root" || exit 0\n[ -f HANDOFF.md ] || exit 0                    # 沒有這套交接制度就不管\n\nbranch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null) || exit 0\nmain=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)\nmain=${main#origin/}\n[ -n "$main" ] || main=main\n[ "$branch" = "$main" ] || exit 0               # feature 分支中途推進度不擋\n\ngit rev-parse --quiet --verify "refs/remotes/origin/$branch" >/dev/null 2>&1 || exit 0\n[ -n "$pending" ] || [ -n "$(git rev-list "origin/$branch..HEAD" 2>/dev/null)" ] || exit 0   # 沒有要推的 commit\n# 2026-11-12：origin 上的「工作中」不是「無（已交棒）」＝有人開工、還沒交棒，\n# 這次 push 是中途安全點，不必更新 HANDOFF。看不出是哪個 session，別台機器的標記也會放行——\n# 那種情況本該在 A2.5 停下，這支只是提醒，寧可漏擋。沒有這一欄或讀不到 origin 的檔都照舊往下查。\ngit show "origin/$branch:HANDOFF.md" 2>/dev/null | grep -F \'**工作中**\' | grep -vqF \'無（已交棒）\' && exit 0\n\n# 2026-12-23：origin 沒人開工時，這批提交只要有一版 HANDOFF 寫過開工標記就放行（含開工後又交棒、合併開過工的分支）。\nclaim() { grep -F \'**工作中**\' | grep -vqF \'無（已交棒）\'; }\nfor c in $(git rev-list --full-history "origin/$branch..HEAD" -- HANDOFF.md 2>/dev/null); do\n  git show "$c:HANDOFF.md" 2>/dev/null | claim && exit 0\ndone\n\ntouched=                                       # 這次推送改了 HANDOFF.md\nchanged=$(git diff --name-only "origin/$branch..HEAD" 2>/dev/null)\nprintf \'%s\\n\' "$changed" | grep -qx \'HANDOFF.md\' && touched=1\nif [ -n "$pending" ]; then\n  # 已 staged 的看 index；指令會帶進去的看工作樹。\n  if git diff --cached --name-only 2>/dev/null | grep -qx \'HANDOFF.md\'; then\n    touched=1\n    git show \':HANDOFF.md\' 2>/dev/null | claim && exit 0\n  fi\n  # git commit -a、git add -A／-u／. 會把改過的 HANDOFF.md 一起帶進這次提交\n  if printf \'%s\' "$cmd" | grep -qF \'HANDOFF.md\' \\\n    || { printf \'%s\' "$bare" \\\n      | grep -qE \'git (commit[^&|;]*[[:space:]](-[A-Za-z]*a[A-Za-z]*|--all)|add[[:space:]]+(-A|--all|-u|\\.))([[:space:]"\\\\]|$)\' \\\n      && ! git diff --quiet -- HANDOFF.md 2>/dev/null; }; then\n    claim < HANDOFF.md && exit 0\n    # 指令提到 HANDOFF.md、檔案卻還沒改：可能是同一條指令才要寫開工標記，現在看不出來，放行。\n    [ -n "$touched" ] || ! git diff --quiet HEAD -- HANDOFF.md 2>/dev/null || exit 0\n    touched=1\n  fi\nfi\n# 未提交的 staged／unstaged 修改不會隨 push 上傳，不可據此放行；例外只有上面「同一條指令會先提交」那段。\nif [ -n "$touched" ]; then\n  # origin 的 HANDOFF 沒有「工作中」這一欄就判斷不了，放行。\n  git show "origin/$branch:HANDOFF.md" 2>/dev/null | grep -F \'**工作中**\' | grep -qF \'無（已交棒）\' || exit 0\n  >&2 echo "[handoff-check] AI push 提醒：這次推送改了 HANDOFF.md，整批提交卻都沒有開工標記；origin 的「工作中」是「無（已交棒）」，別台機器看不出你在做。"\n  >&2 echo "[handoff-check] 先 git fetch：origin 已前進或已有人開工，就停下來問使用者。沒有的話，照 A5 把 HANDOFF.md 的「工作中」寫成自己、提交，再推一次；要交棒再照 B 模式把它改回來。"\n  >&2 echo "[handoff-check] 不要為了通過而繞過；在指令前面加 HANDOFF_HOOK=off 無效。"\n  exit 2\nfi\n\n>&2 echo "[handoff-check] AI push 提醒：目前 $branch 相對 origin 的已提交差異（含這條指令要先提交的）沒有更新 HANDOFF.md（沒要提交的修改不算）。"\n>&2 echo "[handoff-check] origin 的「工作中」是「無（已交棒）」：中途 push 先照 A5 寫開工標記再推；使用者要求交棒才走 handoff skill 的 B 模式並在 B7 驗最終快照。"\n>&2 echo "[handoff-check] 若真的只是中途推進度：改推 feature 分支；不能改就停下來問使用者。在指令前面加 HANDOFF_HOOK=off 無效。"\nexit 2\n'
TEMPLATES['.bootstrap/self-check/SKILL.md'] = '---\nname: self-check\ndescription: 使用者說「自檢」或「覆核」時才讀，不自動跑。目的只是整理專案的結構與文件，不是確保交接。「自檢」：以 docs/doc-guide.md（含文件設計原則）、ARCHITECTURE.md、AGENTS.md 與 tools/check_system.py 檢查專案結構與文件，找放錯、重複、過時、斷掉、可合併拆開拿掉的檔與段落；報告照 report.tmpl 寫進 docs/check/checking-YYMMDD.md，只報告不修。「覆核」：找 docs/check/ 最新一份自檢報告，照規範覆核（最多兩位覆核者，只填預留的覆核位置）。Triggers on 自檢、覆核、整理文件、結構檢查、文件整理、self-check、review report。\n---\n\n<!-- source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步 -->\n\n# 結構與文件自檢與覆核\n\n## 什麼時候用\n\n目的只有一個：整理這個專案的結構與文件，找出放錯地方、重複、過時、斷掉、該合併拆開或拿掉的檔與段落。不是用來確保交接：交接程序、hook、Git 守門、「工作中」標記與模型遵循行為都不在範圍（那些由 `tools/check_system.py`、`HANDOFF.md` 的驗證指令與交接程序管）；看到這類問題，只在報告「未驗證範圍」記一行「範圍外」，不列進總表。\n\n兩個指令，都要使用者在聊天中說才做，不自動跑、不排程；交棒、改規則或跑完檢查都不算觸發：\n\n- **「自檢」**（或明確要求整理、檢查專案結構與文件）：走 A 段，產出一份新報告。\n- **「覆核」**（或叫你覆核某份自檢報告）：走 B 段，覆核一份現成報告。單說「覆核」就是指自檢報告；使用者明講要覆核別的東西（PR、某個檔）時不套這份食譜。\n- 使用者在聊天中對報告項目做了決定：走 C 段記下來。\n\n報告只列問題，不修：要修哪些由使用者看完報告再指派；改 `AGENTS.md` 規則、例外或文件寫法權限照 [AGENTS.md](../../AGENTS.md) 共用規則 11。\n\n## 步驟\n\n**A. 自檢**（照一般規則：開工前接棒、推上自己的「工作中」，見 `AGENTS.md` 共用規則 1）\n\n1. **定基準**：讀 [文件指南](../../docs/doc-guide.md)（含「文件設計原則」「內容放哪」與各文件規定）、[ARCHITECTURE.md](../../ARCHITECTURE.md)、[AGENTS.md](../../AGENTS.md)（規則與例外）、[docs/history.md](../../docs/history.md) 的決定紀錄與 [docs/roadmap.md](../../docs/roadmap.md)；這些是檢查標準與排除誤報的依據。`docs/check/` 裡還有沒結案的報告，就先讀，已列過的問題不重複開編號，在新報告的小節證據裡寫「同前一份 C-NN」。\n2. **先跑機械檢查**：執行 `python -X utf8 tools/check_system.py`（沒有 `python` 用 `python3`），記下 exit code 與輸出；剛部署留著的 `<部署後填>` 提醒如實記錄，不當成系統壞掉。\n3. **逐項比對**：對照 [文件指南](../../docs/doc-guide.md) 的「文件設計原則」、文件分工與十欄規定，逐檔核對專案所有現行文件（根目錄固定名稱檔與 `docs/` 下各檔），找放錯位置、現況混經過、重述別處事實、過時描述、斷掉或懸空的指向、未列入查找索引的檔、命名不合規範。判定只用共用規則 12 的三種：通過、未達成、未驗證；未達成再分「沒做完」（路線圖排在後面、已知待辦）與「已壞」（應已成立卻不成立）。\n4. **找可合併、拆開、拿掉的檔與段落**：每個候選寫證據（重複或空洞的段落）、引用者（`grep` 找連結與程式讀取點），以及要跟著改的連結與程式。\n5. **排除誤報**：每筆問題列出前，確認它不是 `AGENTS.md` 已宣告的例外、路線圖排在後面的待辦、`docs/history.md` 已決的事，或程式刻意比對的固定字串；並親自開檔看原文，不憑 grep 片段或記憶下判定。\n6. **寫報告**：複製 [report.tmpl](report.tmpl) 成 `docs/check/checking-YYMMDD.md`（日期用當天；同一天已有就加 `-2`、`-3`），只填內容、不改版面：\n   - 標題、段落順序、表格欄位、每個小節的六行固定字樣（證據、為什麼算問題、建議處理、覆核 1、覆核 2、使用者決定）都照範本，不增刪、不改名、不換順序。\n   - 編號是 `C-01` 起的流水號，總表一列對一個 `### C-NN` 小節；寫下後不改、不重排、不重用。總表格子只放短字，不放換行、程式碼或長句，長的放小節。\n   - 判定只寫四種之一：`通過`、`未達成（沒做完）`、`未達成（已壞）`、`未驗證`。總表只列後三種與合併拆分候選；通過的檢查項寫在總表下那一行。\n   - 類別寫對應基準（如 `文件設計原則 4`、`文件分工`、`制度檢查`），合併拆分候選寫 `合併拆分`。\n   - 提出者只填自己那一格；覆核欄、覆核行一律留 `—`，使用者決定一律留 `待定`。沒有內容的段落寫「無」，不刪段落。\n7. **更新入口並提交**：[ARCHITECTURE.md](../../ARCHITECTURE.md)「找什麼看哪份」的自檢報告那一列改成指向這份報告；報告與這一列同一個 commit，逐檔加入並推上 origin（不留本機未推變更）。\n\n**B. 覆核**（不搶別人的「工作中」，也不改 `HANDOFF.md`）\n\n1. **同步**：`git fetch` 後快轉到 origin。本機有未提交變更或領先 origin 的提交，就停下告訴使用者，不動它們。\n2. **找報告**：使用者指定哪份就用哪份；沒指定就取 `docs/check/` 裡檔名日期最新的 `checking-*.md`（同一天取後綴最大的），開工前在回覆寫出檔名。一份都沒有、覆核 1 與覆核 2 都已填、或提出者／覆核 1 就是本 session 自己，就停下告訴使用者，不另開新報告。\n3. **佔位置**：基準表覆核 1 還是 `—` 就當覆核 1，否則當覆核 2；把那一格換成「工具／平台／模型／日期」。\n4. **核對**：逐項親自開檔核對證據，不只看報告敘述；判斷照 A 段第 3、5 步標準。覆核 2 獨立判斷原發現，不跟著覆核 1 走，可在理由裡回應覆核 1。\n5. **填寫**：只換自己那幾個 `—`，其他字一律不動，原判定錯了也只在自己那一行寫明：\n   - 每個小節的 `- 覆核 N：—` 換成 `- 覆核 N：同意｜部分同意｜不同意：理由`，三選一，理由必寫；總表自己那一欄換成同一個結論詞。\n   - 「覆核總評」自己那一行寫不屬於任何編號的意見，沒有寫「無」。\n   - 自己發現的新問題：總表往下加一列、編號接著排，自己那一欄寫 `提出`、另一欄 `—`；照範本加小節，證據開頭寫「覆核 N 提出。」，自己那行覆核寫 `提出：理由同上`。\n6. **提交推送**：只 `git add` 那份報告，commit 訊息寫 `docs: 覆核 N checking-YYMMDD（工具／平台）`。若 push 被拒（別人剛推了新東西）就 `git pull --rebase` 再推；rebase 衝突就 `git rebase --abort` 停下問使用者。若在預設分支上因原無人在做而被 push 前 hook 擋下，停下告訴使用者，本機提交留著不動。\n\n**C. 記使用者決定**（照一般規則，先推上自己的「工作中」）\n\n- 只照使用者在聊天中的決定填：小節的 `- 使用者決定：待定` 換成「改」「不改」或使用者的原話，可附日期與一句原因；總表那一欄同步。沒決定的維持 `待定`，不代填、不推測。\n- 每一項都不是 `待定`、要改的也改完了，才算結案：`ARCHITECTURE.md` 那一列改回「目前無進行中的檢查」；結案報告要留著、刪除或封存，由使用者決定。\n\n## 坑\n\n- 覆核不寫「工作中」，但 push 前 hook 在「預設分支＋origin 無人工作＋沒改 `HANDOFF.md`」三條件同時成立時會擋推送；被擋就停下問使用者，不要硬繞過。\n- 「沒做完」與「已壞」混在一起，下一棒會把排在後面的待辦當成故障修，或把真的故障擱著；兩者分開列。\n- 報告裡不要寫本機絕對路徑（例如暫存目錄或家目錄路徑），避免進公開 repo 或換機器失效。\n\n## 做完怎麼確認\n\n- **共同**：逐段對照 [report.tmpl](report.tmpl)，段落標題、表格欄位與每小節六行固定字樣都在、順序相同；總表每個編號都有對應小節；判定與覆核結論只用規定詞並附證據或理由。\n- **自檢**：`git status` 只見報告與 `ARCHITECTURE.md` 那一列，且 `python -X utf8 tools/check_system.py --staged` 通過。\n- **覆核**：`git diff` 只見自己那幾個 `—` 被換掉，加上自己提出的新列與新小節；推上後 `git log -1 origin/<目前分支>` 是自己那一筆覆核提交。\n- **記決定**：只有使用者決定過的項目從 `待定` 改掉，總表與小節一致。\n'
TEMPLATES['.bootstrap/self-check/report.tmpl'] = '# 結構與文件自檢報告 YYYY-MM-DD\n\n> 最後更新：YYYY-MM-DD\n> 版面照 `.bootstrap/self-check/report.tmpl`，不增刪標題、不改欄位與固定字樣；只把 `<…>` 換成內容，`—` 與「待定」由覆核者與使用者換掉。\n\n## 基準\n\n| 項目 | 值 |\n|---|---|\n| commit | `<短 SHA>` |\n| 骨架版本 | `<AGENTS.md 共用制度版本>` |\n| 制度檢查結果 | `<exit code 與判定>` |\n| 提出者 | <工具>／<平台>／<模型>／<YYYY-MM-DD> |\n| 覆核 1 | — |\n| 覆核 2 | — |\n\n## 總表\n\n| 編號 | 判定 | 類別 | 一句話 | 覆核 1 | 覆核 2 | 使用者決定 |\n|---|---|---|---|---|---|---|\n| C-01 | <判定> | <類別> | <一句話> | — | — | 待定 |\n\n通過的檢查項：<基準或文件清單，用頓號分隔；沒有寫「無」>\n\n## 逐項細節\n\n### C-01 <一句話>\n\n- 證據：<檔名:行號，或指令與輸出摘要>\n- 為什麼算問題：<引用文件指南的設計原則、文件規定或規則>\n- 建議處理：<怎麼改；影響哪些引用者或程式>\n- 覆核 1：—\n- 覆核 2：—\n- 使用者決定：待定\n\n## 覆核總評\n\n- 覆核 1：—\n- 覆核 2：—\n\n## 未驗證範圍\n\n- <沒查到或查不了的範圍與原因；沒有寫「無」>\n\n## 已知過渡差異\n\n- <照專案例外、路線圖待辦或已決事項本來就不同、已排除的項目與依據；沒有寫「無」>\n\n## 建議處理順序\n\n1. <編號與理由；沒有寫「無」>\n'
TEMPLATES['.claude/settings.json'] = '{\n  "permissions": {\n    "deny": [\n      "Bash(git reset --hard)",\n      "Bash(git reset --hard *)",\n      "Bash(git reset * --hard)",\n      "Bash(git reset * --hard *)",\n      "Bash(git push *--force*)",\n      "Bash(git push -f)",\n      "Bash(git push -f *)",\n      "Bash(git push * -f)",\n      "Bash(git push * -f *)",\n      "Bash(git push * +*)",\n      "Bash(git push * --delete *)",\n      "Bash(git push * -d *)",\n      "Bash(git push -d *)",\n      "Bash(git push * :**)",\n      "Bash(git branch -d *)",\n      "Bash(git branch -D *)",\n      "Bash(git branch --delete *)",\n      "Bash(git stash)",\n      "Bash(git stash *)",\n      "Bash(git clean -*f*)",\n      "Bash(git add -A)",\n      "Bash(git add -A *)",\n      "Bash(git add --all)",\n      "Bash(git add --all *)",\n      "Bash(git add .)",\n      "Bash(git add . *)",\n      "PowerShell(git reset --hard)",\n      "PowerShell(git reset --hard *)",\n      "PowerShell(git reset * --hard)",\n      "PowerShell(git reset * --hard *)",\n      "PowerShell(git push *--force*)",\n      "PowerShell(git push -f)",\n      "PowerShell(git push -f *)",\n      "PowerShell(git push * -f)",\n      "PowerShell(git push * -f *)",\n      "PowerShell(git push * +*)",\n      "PowerShell(git push * --delete *)",\n      "PowerShell(git push * -d *)",\n      "PowerShell(git push -d *)",\n      "PowerShell(git push * :**)",\n      "PowerShell(git branch -d *)",\n      "PowerShell(git branch -D *)",\n      "PowerShell(git branch --delete *)",\n      "PowerShell(git stash)",\n      "PowerShell(git stash *)",\n      "PowerShell(git clean -*f*)",\n      "PowerShell(git add -A)",\n      "PowerShell(git add -A *)",\n      "PowerShell(git add --all)",\n      "PowerShell(git add --all *)",\n      "PowerShell(git add .)",\n      "PowerShell(git add . *)"\n    ]\n  },\n  "hooks": {\n    "SessionStart": [\n      {\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/git-freshness.sh\\"",\n            "timeout": 30,\n            "statusMessage": "檢查 git 是否與 origin 同步…"\n          }\n        ]\n      }\n    ],\n    "PreToolUse": [\n      {\n        "matcher": "Bash|PowerShell",\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/pre-push-handoff.sh\\"",\n            "timeout": 15\n          }\n        ]\n      },\n      {\n        "matcher": "mcp__ccd_session_mgmt__set_session_title",\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/handoff-turn.sh\\" title",\n            "timeout": 15\n          }\n        ]\n      }\n    ],\n    "UserPromptSubmit": [\n      {\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/handoff-turn.sh\\" prompt",\n            "timeout": 180,\n            "statusMessage": "看是不是接棒或交棒…"\n          }\n        ]\n      }\n    ],\n    "PostToolUse": [\n      {\n        "matcher": "mcp__ccd_session_mgmt__set_session_title",\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/handoff-turn.sh\\" title",\n            "timeout": 15\n          }\n        ]\n      }\n    ]\n  }\n}\n'
TEMPLATES['.claude/skills/handoff/SKILL.md'] = '---\nname: handoff\ndescription: 交接制度的參考檔（按需讀取，不是必讀）：接棒時 git 狀態不正常（落後、領先、分岔、fetch 失敗、來源不明的未提交變更、別人的「工作中」標記）怎麼判讀與處理；交棒時 HANDOFF.md 怎麼覆寫、怎麼安全提交與 push；中途同步；在還沒有這套制度的資料夾裡把骨架建起來（模式 0 建制）。規則本身在專案 AGENTS.md 的共用制度一節，衝突時以那裡為準。Triggers on 合併分支、併 main、接手、接棒、交棒、收工、換機器、同步進度、建制、導入這套制度、建立交接機制、幫我建 HANDOFF、新專案骨架、handoff、hand off、resume work、bootstrap project、set up handoff。\n---\n\n<!-- source: src/kit v2027-01-02 — 本檔只是指標，改內容請改權威版 -->\n\n# 本檔只是指標，請讀權威版\n\n**權威版：[`.bootstrap/handoff/SKILL.md`](../../../.bootstrap/handoff/SKILL.md)**\n\n請勿在此複製內容，修改請直接寫進權威版。\n'
TEMPLATES['.claude/skills/self-check/SKILL.md'] = '---\nname: self-check\ndescription: 使用者說「自檢」或「覆核」時才讀，不自動跑。目的只是整理專案的結構與文件，不是確保交接。「自檢」：以 docs/doc-guide.md（含文件設計原則）、ARCHITECTURE.md、AGENTS.md 與 tools/check_system.py 檢查專案結構與文件，找放錯、重複、過時、斷掉、可合併拆開拿掉的檔與段落；報告照 report.tmpl 寫進 docs/check/checking-YYMMDD.md，只報告不修。「覆核」：找 docs/check/ 最新一份自檢報告，照規範覆核（最多兩位覆核者，只填預留的覆核位置）。Triggers on 自檢、覆核、整理文件、結構檢查、文件整理、self-check、review report。\n---\n\n<!-- source: src/kit v2027-01-02 — 本檔只是指標，改內容請改權威版 -->\n\n# 本檔只是指標，請讀權威版\n\n**權威版：[`.bootstrap/self-check/SKILL.md`](../../../.bootstrap/self-check/SKILL.md)**\n\n請勿在此複製內容，修改請直接寫進權威版。\n'
TEMPLATES['.codex/hooks.json'] = '{\n  "hooks": {\n    "SessionStart": [\n      {\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/git-freshness.sh\\"",\n            "commandWindows": "cmd /d /c \\"$((git rev-parse --show-cdup) -replace \'/\',\'\\\\\').bootstrap\\\\hooks\\\\codex-hook.cmd\\" git-freshness.sh",\n            "timeout": 30,\n            "statusMessage": "檢查 git 是否與 origin 同步…"\n          }\n        ]\n      }\n    ],\n    "PreToolUse": [\n      {\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/pre-push-handoff.sh\\"",\n            "commandWindows": "cmd /d /c \\"$((git rev-parse --show-cdup) -replace \'/\',\'\\\\\').bootstrap\\\\hooks\\\\codex-hook.cmd\\" pre-push-handoff.sh; exit $LASTEXITCODE",\n            "timeout": 15\n          }\n        ]\n      }\n    ],\n    "UserPromptSubmit": [\n      {\n        "hooks": [\n          {\n            "type": "command",\n            "command": "bash \\"$(git rev-parse --show-cdup).bootstrap/hooks/handoff-turn.sh\\" prompt codex",\n            "commandWindows": "cmd /d /c \\"$((git rev-parse --show-cdup) -replace \'/\',\'\\\\\').bootstrap\\\\hooks\\\\codex-hook.cmd\\" handoff-turn.sh prompt codex",\n            "timeout": 180,\n            "additionalContextLimit": 0\n          }\n        ]\n      }\n    ]\n  }\n}\n'
TEMPLATES['.codex/rules/handoff.rules'] = '# source: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n# Codex 的執行規則：共用規則 6、7 的禁止操作，寫得成「指令開頭」的部分交給 Codex 擋。\n# 只比指令開頭：選項放在後面（git push origin main --force）、用符號寫的（git push origin +main、:分支）、\n# 遠端不叫 origin 的刪分支、git -C／-c、經 script 執行都擋不到，\n# 那些照實記在能力表，仍靠共用規則。只在專案的 .codex/ 被信任時載入。\n# 查一條指令會不會被擋：codex execpolicy check --rules .codex/rules/handoff.rules -- git reset --hard\n# 專案自己的規則寫在同目錄的另一個 .rules 檔，不要改這一份（更新會整份換掉）。\n\nprefix_rule(pattern = ["git", "reset", "--hard"], decision = "forbidden", justification = "共用規則 7：不做 reset --hard")\nprefix_rule(pattern = ["git", "push", ["--force", "-f", "--force-with-lease", "--force-if-includes"]], decision = "forbidden", justification = "共用規則 7：不 force push")\nprefix_rule(pattern = ["git", "branch", ["-d", "-D", "--delete"]], decision = "forbidden", justification = "共用規則 7：不刪分支")\nprefix_rule(pattern = ["git", "push", ["-d", "--delete"]], decision = "forbidden", justification = "共用規則 7：不刪分支")\nprefix_rule(pattern = ["git", "push", "origin", ["-d", "--delete"]], decision = "forbidden", justification = "共用規則 7：不刪分支")\nprefix_rule(pattern = ["git", "stash"], decision = "forbidden", justification = "共用規則 7：不自行 stash")\nprefix_rule(pattern = ["git", "clean", ["-f", "-fd", "-df", "-fx", "-xf", "-fdx", "-xdf", "-dfx", "--force"]], decision = "forbidden", justification = "共用規則 7：不刪除不是你建立的檔案")\nprefix_rule(pattern = ["git", "add", ["-A", "--all", "."]], decision = "forbidden", justification = "共用規則 6：逐檔加入，不用 git add -A 或 git add .")\n'
TEMPLATES['.gitattributes'] = '# 換行規則開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案自己的規則寫在標記外，要改這一段回範本改再同步\n# Keep source and documentation consistent across Windows and macOS.\n* text=auto eol=lf\n*.bat text eol=crlf\n# 換行規則結束\n'
TEMPLATES['.gitignore'] = '# 祕密與本機檔開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案自己要排除的檔寫在標記外，要改這一段回範本改再同步\n# Credentials (each machine keeps its own local copy)\n.env\n.env.*\n!.env.example\n\n# Runtime state, downloaded backups, and operational data\ndata/\nbackups/\npersist/\n\n# Local scratch artefacts\ntmp/\nscratch/\n.claude/settings.local.json\n.claude/.bootstrap-version\n__pycache__/\n*.py[cod]\n*.log\n\n# Editor and operating-system metadata\n.DS_Store\nThumbs.db\n.obsidian/\n# 祕密與本機檔結束\n\n# Interview-specific rules: one Git ignore pattern per line, no Markdown backticks\n{{SECRETS}}\n{{RUNTIME_DIRS}}\n'
TEMPLATES['AGENTS.md'] = '# AGENTS.md — 這個專案怎麼接續\n\n現在做到哪、下一步是什麼，在 [HANDOFF.md](HANDOFF.md)。使用者用 **{{LANG}}** 溝通。\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 共用制度開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只能加嚴或填空，要改回範本改再同步 -->\n## 共用制度\n\n### 協作目標\n\n這個專案由不同的 session、模型、機器輪流做。你要讓下一棒不必問任何人，就能從 origin 拿到最新成果、知道現況，而且不會跟別人互相覆寫。怎麼做到由你判斷。\n\n### 環境事實\n\n- 本機的檔案可能是舊的。別台機器可能已經推了新東西到 origin，包含更新過的 `HANDOFF.md`。\n- 可能有另一個 session 正在同一條分支上工作。唯一的訊號是 origin 上 `HANDOFF.md` 的「工作中」那一行：`無（已交棒）` 表示沒人在做，其他值表示有人。\n- session 開始時會自動 fetch 一次，印出 `[facts]` 開頭的幾行。那是當下的快照，之後會過期。\n\n### 共用規則\n\n1. 改任何檔案之前，本機要跟 origin 一致（落後時同步後重讀 `HANDOFF.md`），而且 origin 上的「工作中」要先推成你自己（`機器 ／ 工具 ／ session 名`，加開工時間）。推不上去就不算。只讀、只回答問題的 session 不寫。\n2. `main` 上的測試要一直是過的：沒做完的工作放分支推上去，把分支名寫進 `HANDOFF.md` 的「工作分支」。\n3. 接棒時跑 `HANDOFF.md` 的「驗證指令」，跟期望快照比對，指出跟實況不一致的地方；證據不足的項目標「未驗證」，並在回報裡逐項寫出來，不要只從 `HANDOFF.md` 刪掉。\n4. 確認不了該接續哪個版本、這份工作歸誰，或遇到本檔沒講、而且做錯無法復原的狀況（例如 fetch 失敗、來源不明的未提交變更），不改檔、不推送，停下來告訴使用者哪件事沒確認。\n5. 等使用者決定的事不代為決定，寫進 `HANDOFF.md` 的「懸置事項」；相依於它的工作先停，不相依的可以繼續。使用者授權你代選的，選了什麼、為什麼，跟成果同一個 commit 記進 `docs/history.md`。\n6. 不提交祕密或金鑰樣式的內容，也不提交 `.gitignore` 排除的東西。提交前看 staged 清單，逐檔加入，不用 `git add -A` 或 `git add .`。\n7. 不做這些事：`reset --hard`、force push、改寫已推送的歷史、刪分支、自行 stash、刪除不是你建立的檔案；看不出屬於這份工作的未追蹤檔也不搬動、不提交，留在原位並在回報裡寫出來。\n8. 其他不可逆或有破壞性的操作，使用者的授權要涵蓋操作、對象與影響範圍；確認不了有沒有涵蓋，就先問。\n9. 會產生額外費用、或超出使用者已授權用途或額度的操作，先取得同意；已授權用途與上限的，在範圍內可以做。叫你做某一項，不等於同意那一項裡的花費：要花錢先另外問過。\n10. 用子代理時，它沿用這個任務的範圍、權限與用量限制。\n11. 改 `AGENTS.md` 的規則、例外或其他約束文件的規範，要使用者在聊天中決定，AI 只提案；採用的條文跟 `docs/history.md` 的那一筆放在同一個 commit。純文字校正可以直接改。\n12. 沒驗證過的事不寫成已驗證。回報檢查結果只用三種：通過、未達成、未驗證；沒跑或跳過的算未驗證。\n13. 使用者要求交棒時才交棒，沒要求就保留你的「工作中」。交棒前先 fetch。只讀接棒或續聊時，若 origin 工作分支上的「工作中」已是 `無（已交棒）`、本 session 無未交付成果且無需提交或推送，依共用規則 15 只讀交棒，不改檔、不提交、不推送。其餘情況先確認 origin 上的「工作中」標記確由本 session 推上。一般交棒完成的定義：所有成果都在 origin 上；成果在 repo 外時，「repo 外成果」寫明在哪、已確認的狀態與待辦；`HANDOFF.md` 逐欄核對、改成當下狀態：過時的改掉或刪掉，沒變的可以留著，交接時間一定要更新（欄位照現有格式，80 行以內，不累積歷史）；「工作中」改回 `無（已交棒）`；本機沒有留下沒推的東西。\n14. 接棒與交棒走最短的路：\n    - 使用者說「接棒」，或在 Claude Code 說「交棒」，即授權 `.bootstrap/hooks/handoff-turn.sh` 推標記、改名、結束該輪；照它印的步驟做完，不開任務清單、不另收尾。\n    - hook 沒輸出時，接棒第一個指令用 Python 跑 `.bootstrap/handoff.py takeover`（要改檔加 `--claim "機器 ／ 工具 ／ session 名"`），不先讀別的檔；交棒照它印的步驟做。\n    - 開場 `[facts]` 有不正常的值、程式停下，或有沒做完的工作要收，才讀 [`.bootstrap/handoff/`](.bootstrap/handoff/SKILL.md)。\n15. session 命名：工具能改名才做。格式 `<符號>\u3000MM.DD.HH｜<主題>｜<狀態>｜交棒<N>次`，符號後接一個全形空格。兩種狀態：`㊣` 工作中、`↗` 已交棒。\n    - `MM.DD.HH` 用開場 `[facts]` 印的值，之後不改；主題 ≤10 字，還不知道寫 `待指派`；新 session 的 N 從 0 起算。\n    - 開始工作改 `㊣`；依共用規則 13 只讀交棒只改為 `↗ 已交棒`，N 不變。一般交棒的 push 成功後才改 `↗`，N 加 1。是 `↗` 時收到任何新訊息，先改回 `㊣`，時間戳、主題與 N 不變。\n    - 接棒與交棒的回覆各寫一行 `session：<實際標題>`；工具不能改名就寫 `session：不適用：<原因>；交棒<N>次`。\n<!-- 共用制度結束 -->\n\n## 專案專用\n\n### 專用規則\n\n1. {{SECRETS}}、API／SSH private key、{{RUNTIME_DIRS}} 都算祕密，不可 commit 或 push，{{GH_VISIBILITY}} repository 也一樣；Git 存的是 source 與文件，不是資料備份。憑證由使用者提供、存在 {{SECRETS}}，直接讀；不從系統檔、其他主機或 Git 歷史自己挖或搬。文件只寫「key 在 {{SECRETS}} 的哪一項」，不寫值。[為什麼](docs/rationale.md#rule-1)\n2. 破壞性操作前先備份：改 schema、批次改資料、刪檔、覆寫設定之前，先產出可還原的副本並說明放在哪。[為什麼](docs/rationale.md#rule-2)\n<!-- 專案自己的規則從 3 接著編號，跟共用規則分開編：每一條結尾附 `[為什麼](docs/rationale.md#rule-N)`，理由與日期寫在那個錨點（制度檢查會擋沒連結的規則），否則下一棒會繞過它。別處引用寫「專用規則 N」或「共用規則 N」，不寫沒有前綴的「規則 N」。 -->\n\n### 例外\n\n<!-- 偏離共用規則或共用結構的地方寫在這裡：每項寫偏離哪一條、適用範圍、替代的保障是什麼。沒有就留著這行。 -->\n\n### 按需讀取\n\n<!-- 按需讀取開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案自己的時機寫在標記後，要改這一段回範本改再同步 -->\n| 什麼時候 | 讀哪份 |\n|---|---|\n| 合併分支、併 main | [B1 合併權限](.bootstrap/handoff/mode-b.md#b1-收斂到安全點) |\n| 要知道專案是什麼、怎麼連線、怎麼跑、怎麼確認成果 | [README.md](README.md) |\n| 找檔案在哪、某件事看哪份、哪一份是權威版 | [ARCHITECTURE.md](ARCHITECTURE.md) |\n| 選下一件事、報整體進度 | [docs/roadmap.md](docs/roadmap.md) |\n| 要改、質疑或想繞過某條規則 | [docs/rationale.md](docs/rationale.md) |\n| 做了新的選擇要記一筆、追溯經過、有人重提已經決定過的事 | [docs/history.md](docs/history.md) |\n| 碰到不確定的名詞 | [docs/glossary.md](docs/glossary.md) |\n| 要寫一段內容卻不確定放哪份、要新增一份文件 | [docs/doc-guide.md](docs/doc-guide.md) |\n| 在某個工具或平台上指令失敗、行為不同，或要記下新發現的環境差異 | [.bootstrap/handoff/env.md](.bootstrap/handoff/env.md) |\n<!-- 按需讀取結束 -->\n\n<!-- 專案自己的時機接在這裡，照同樣兩欄另起一張表；只放「不先讀就會做錯」的時機。 -->\n'
TEMPLATES['ARCHITECTURE.md'] = '# ARCHITECTURE — {{PROJECT_NAME}} 由什麼組成\n\n> 最後更新：{{TODAY}}（建立）\n\n本檔是找東西的起點：這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版。規則在 [AGENTS.md](AGENTS.md)，現在做到哪在 [HANDOFF.md](HANDOFF.md)，兩者都不在這裡重述。\n\n## 找什麼看哪份\n\n一個問題一列，指到回答它的那一份。專案自己的文件也加在這張表，不然沒人找得到它。\n\n| 想知道什麼 | 看哪份 |\n|---|---|\n| 專案由什麼組成、東西放哪、哪一份是權威版 | 本檔 |\n| 這個專案是什麼、怎麼連線、怎麼跑、怎麼確認成果 | [README.md](README.md) |\n| 在這裡工作要守的規矩 | [AGENTS.md](AGENTS.md) |\n| 現在做到哪、下一步、這條分支有沒有人在做 | [HANDOFF.md](HANDOFF.md) |\n| 往哪走、每個項目做到哪 | [docs/roadmap.md](docs/roadmap.md) |\n| 某條現行規則或設定為什麼這樣定 | [docs/rationale.md](docs/rationale.md) |\n| 什麼時候、誰、決定了什麼 | [docs/history.md](docs/history.md) |\n| 某個名詞在這裡是什麼意思 | [docs/glossary.md](docs/glossary.md) |\n| 新內容該寫進哪份、每份文件怎麼寫 | [docs/doc-guide.md](docs/doc-guide.md) |\n| 接棒、交棒與同步的逐步程序 | [.bootstrap/handoff/SKILL.md](.bootstrap/handoff/SKILL.md) |\n| 整理專案結構與文件的自檢報告（不查交接） | 目前無進行中的檢查。使用者說「自檢」或「覆核」時照 [.bootstrap/self-check/SKILL.md](.bootstrap/self-check/SKILL.md) 執行，報告放 `docs/check/` |\n\n## 共用結構\n\n<!-- 共用結構開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理，是共用結構表的短表；專案只改標記外，要改這一段回範本改再同步 -->\n每個專案都有的共用文件與機制。每份放什麼、不放什麼、怎麼寫、誰能寫，見 [`docs/doc-guide.md`](docs/doc-guide.md)。必備＝每個部署專案都有；條件式＝條件成立才建；選用＝專案自己決定。\n\n### 文件\n\n| 路徑 | 回答什麼 | 必備／條件式 |\n|---|---|---|\n| `AGENTS.md` | AI 開工時自動讀：共用制度（必守條件）＋專案專用（專用規則、例外、按需讀取）；共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」「專用規則 N」；連線資料不放這裡 | 必備 |\n| `CLAUDE.md` | 一行 `@AGENTS.md`，讓 Claude Code 讀得到 `AGENTS.md`（Claude Code 有 `CLAUDE.md` 就不自己讀 `AGENTS.md`，官方文件也說部分 session 讀不到） | 必備 |\n| `HANDOFF.md` | 這一棒交給下一棒什麼 | 必備，每條分支一份 |\n| `docs/roadmap.md` | 專案往哪走、每個項目做到哪 | 必備 |\n| `docs/rationale.md` | 現行規則、設定或決策為什麼這樣定 | 必備 |\n| `docs/history.md` | 什麼時候、誰、決定了什麼；哪些前提變了 | 必備 |\n| `docs/decisions.md` | 現在有哪些決策有效、各管到哪裡；規則、分期、名詞等已有固定位置的不收 | 條件式：有符合收錄門檻的決策才建，專案自己加，不空建 |\n| `docs/glossary.md` | 名詞是什麼意思 | 必備 |\n| `docs/doc-guide.md` | 新內容該寫進哪份文件；每份文件放什麼、不放什麼、怎麼寫、誰能寫 | 必備 |\n| `README.md` | 這個專案是什麼、為什麼做、怎麼開始；寫程式時加開發與驗證，不寫程式時寫成果在哪、怎麼確認；快速開始含連線資料，另有授權；不放交接程序 | 必備 |\n| `ARCHITECTURE.md` | 這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版；分段見 `docs/doc-guide.md` | 必備 |\n| `CHANGELOG.md` | 對外發版改了什麼 | 條件式：專案有對外發版，專案自己加 |\n| `docs/check/` | 結構與文件自檢報告（`checking-YYMMDD.md`），含覆核與使用者決定 | 條件式：專案執行過自檢才建，不空建 |\n\n### 機制\n\n| 路徑 | 回答什麼 | 必備／條件式 |\n|---|---|---|\n| `.bootstrap/hooks/git-freshness.sh` | 開場 hook：fetch 一次，印出時間、落後與領先、未提交檔數、origin 的「工作中」；只報事實，不下指示 | 必備 |\n| `.bootstrap/hooks/pre-push-handoff.sh` | push 前 hook：只接工具的指令前 hook，不加 git 原生 pre-push | 必備 |\n| `.bootstrap/hooks/handoff-turn.sh` | 接棒與交棒 hook（共用規則 14）：Claude Code 全接，Codex 與 Antigravity 只接「接棒」；使用者說那兩個字時呼叫 `.bootstrap/handoff_turn.py`，其他訊息不輸出任何字 | 必備 |\n| `.bootstrap/hooks/codex-hook.cmd` | Codex 在 Windows 的啟動器 | 必備 |\n| `.claude/settings.json` | Claude Code 的 hook 接線與權限規則 | 必備 |\n| `.claude/settings.local.json` | 各機器本地設定 | 選用，不進 Git |\n| `.codex/hooks.json` | Codex 的 hook 接線，掛同樣的腳本 | 必備 |\n| `.agents/hooks.json` | Antigravity CLI 與 App 的開場與 push 前接線 | 必備 |\n| `.bootstrap/hooks/ag-wrap.sh` | Antigravity 事件與共用 hook 的格式轉換 | 必備 |\n| `.codex/rules/handoff.rules` | Codex 的執行規則：共用規則 6、7 寫得成指令開頭的禁止操作標 forbidden；只在專案的 `.codex/` 被信任時載入，只比指令開頭 | 必備 |\n| `.bootstrap/handoff.py` | 交接程式：接棒（驗證、寫開工標記）、中途提交、交棒（改回已交棒、填交接時間、驗證後提交與推送）的固定步驟一條指令做完；只做程式能確定的事，要判斷的留在下一列的 skill；不放寬共用規則的任何條件 | 必備 |\n| `.bootstrap/handoff_turn.py` | 上面那支接棒與交棒 hook 的程式：接棒跑完交接程式再交給模型寫回報，交棒先查好狀態並給步驟，還沒推上時擋下改名 | 必備 |\n| `.bootstrap/handoff/`（六個檔） | 交接程序的參考檔，按需讀取，不是制度成立的前提；不自帶寫入去處表，要提就連 `docs/doc-guide.md`；規則的理由與關鍵事故在 `docs/rationale.md` 的「共用規則的理由」段，skill 不另存理由與事故，做某一步要避開的錯誤寫成那一步旁的一句坑 | 必備部署，選讀 |\n| `.claude/skills/handoff/SKILL.md`、`.agents/skills/handoff/SKILL.md` | 給 Claude Code、Codex 與 Antigravity 的指標，指向上一列；description 由產生程式從權威版的 frontmatter 取得，驗證程式核對 | 必備 |\n| `.bootstrap/self-check/`（`SKILL.md`、`report.tmpl`） | 結構與文件自檢、覆核與記決定的參考檔及固定報告範本，按需讀取；使用者要求「自檢」或「覆核」時才執行（不自動、不排程），只報告不修 | 必備部署，選讀 |\n| `.claude/skills/self-check/SKILL.md`、`.agents/skills/self-check/SKILL.md` | 給 Claude Code、Codex 與 Antigravity 的自檢指標，指向上一列；description 由產生程式從權威版的 frontmatter 取得，驗證程式核對 | 必備 |\n| `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/` | 專案自己的操作食譜；後者只放指標 | 條件式：同一操作做過兩次以上而且踩過坑 |\n| `tools/verify_state.py` | 專案驗證：`HANDOFF.md` 的專案驗證指令預設指向它，可包任意命令；查專案自己的服務、測試或要人工確認的項目 | 必備 |\n| `tools/check_system.py` | 制度檢查：每個專案都一樣的機械檢查，範圍見 `docs/doc-guide.md` | 必備 |\n| `.bootstrap/answers.json` | 安裝訪談的答案與共用檔的指紋，更新時用；不含祕密 | 條件式：用安裝程式裝的專案 |\n| `.gitignore` | 排除祕密樣式與本機檔 | 必備 |\n| `.gitattributes` | 換行規則 | 必備 |\n<!-- 共用結構結束 -->\n\n## 專案本體\n\n<部署後填：這個專案自己加的目錄或元件。還沒有就照實寫「尚未有」，不要先畫一個想像中的架構——想像的架構會被下一棒當成既成事實去對齊。不寫程式的專案寫成果檔放哪。>\n\n| 目錄／元件 | 職責 | 進入點 | 相依 |\n|---|---|---|---|\n| <{{STACK_DIRS}} 之一> | <做什麼> | <哪個檔或指令> | <依賴誰> |\n\n## 資料流\n\n<部署後填：資料從哪裡進來、經過什麼、存到哪裡、誰讀它。>\n\n## 不在 Git 的東西\n\n{{SECRETS}}、{{RUNTIME_DIRS}}——各機器保有自己的本地副本。Git 存的是 source 與文件，不是資料備份；換機器時這些不會跟著過去，所以 `HANDOFF.md` 的「本機能力」要寫明這台有哪些、缺哪些。\n'
TEMPLATES['CLAUDE.md'] = '@AGENTS.md\n'
TEMPLATES['HANDOFF.md'] = '# HANDOFF — 工作交接狀態\n\n- **交接時間**：{{TODAY}} HH:MM（{{TZ}}）\n- **交棒者**：`bootstrap.py`（安裝程式寫完管理骨架；還沒有 commit）\n\n## 任務目標\n\n專案剛建立，管理骨架（AGENTS／HANDOFF／handoff skill／hook／驗證腳本）已由安裝程式寫入，還沒有 commit、還沒有 GitHub repo。下一棒照下面的第一批工作補完需要理解專案的部分，再首次發布。\n\n## Git 狀態\n\n- Repo：{{GH_VISIBILITY}} `{{GH_OWNER}}/{{GH_REPO}}`（尚未建立）；預設分支：`main`。\n- **工作分支**：無。\n- **工作中**：無（已交棒）\n- 本機能力：<作業系統；哪些憑證可用／未配置，不寫祕密值>\n\n## 目前進度\n\n- 管理骨架、共用文件、自檢與三工具 hook 接線已寫入、逐檔雜湊相符（完整清單見 `ARCHITECTURE.md` 共用結構），還沒 commit；訪談答案在 `.bootstrap/answers.json`。\n\n## 未完成／下一步\n\n安裝後的第一批工作，做法在 `.bootstrap/handoff/mode-0.md`（安裝程式會依實際情況重寫這份清單）：\n\n1. 補寫 `ARCHITECTURE.md` 的「專案本體」、`README.md` 與 [docs/roadmap.md](docs/roadmap.md)，照實寫。\n2. 填 `tools/verify_state.py` 要查證的項目。\n3. 建 GitHub repo、本機驗收後首次推送，再跑遠端與工具驗收並回報。\n\n## 地雷與注意事項\n\n- 無。\n\n## repo 外成果\n\n- 無。\n\n## 專案驗證與期望快照\n\n- **驗證指令**：`python -X utf8 tools/verify_state.py`（沒有 `python` 就用 `python3`）\n- 期望快照：<目前實際關鍵輸出；未能查的層級寫「未驗證」與原因>\n\n## 懸置事項（AI 勿自行處理）\n\n- <等使用者決定的事>\n'
TEMPLATES['README.md'] = '# {{PROJECT_NAME}}\n\n{{ONELINER}}\n\n> 最後更新：{{TODAY}}（建立）\n\n## 為什麼做\n\n<部署後填：要解決什麼問題、給誰用；刻意不做什麼>\n\n## 快速開始\n\n| 用途 | 網址／指令 | 說明 |\n|---|---|---|\n| <主服務> | <部署後填> | <部署後填> |\n\n| 連線項目 | 值 |\n|---|---|\n| 服務網址 | <部署後填> |\n| 驗證方式 | <部署後填；只寫「key 在 {{SECRETS}} 的 XXX」，不要寫值> |\n| 主要資源 ID | <部署後填> |\n\n## 開發與驗證\n\n<部署後填：這個專案自己的建置、測試與執行指令。不寫程式的專案改寫「成果在哪、怎麼確認」。\n共用工具的指令在下面的「協作方式」，不要在這裡再寫一份。>\n\n## 協作方式\n\n<!-- 協作方式開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改這一段回範本改再同步 -->\n協作工具包含 Claude Code、Codex CLI、Antigravity CLI 與桌面 App（不含 IDE）。\n這個專案由不同的 AI session、模型與機器輪流做。開工時跟 AI 說「接棒」，收工時說「交棒」；\n要先讓舊 session 交棒，新 session 才讀得到最新狀態。\n\n常用的說法：\n\n| 跟 AI 說 | 在哪說 | 它會做什麼 |\n|---|---|---|\n| 建制（或「幫我把交接機制建起來」） | 還沒裝制度的資料夾，要先裝好全域 handoff skill | 跑 `bootstrap.py` 把骨架裝進去，再完成首次建制（模式 0） |\n| 接棒 | 已裝制度的專案 | 同步 origin、把「工作中」改成自己、跑驗證，回報現況與下一步 |\n| 交棒 | 同上 | 把成果推上 origin、改寫 `HANDOFF.md`、把「工作中」改回「無（已交棒）」 |\n| 自檢 | 同上 | 檢查結構與文件，報告寫進 `docs/check/`，只報告不修 |\n| 覆核 | 同上 | 由另一位 AI 覆核最新一份自檢報告，只填報告裡預留的位置 |\n\n| 想知道什麼 | 看哪份 |\n|---|---|\n| 現在做到哪、下一步、這條分支有沒有人在做 | [HANDOFF.md](HANDOFF.md) |\n| 在這裡工作要守的規矩 | [AGENTS.md](AGENTS.md) |\n| 專案由什麼組成、東西放哪、哪一份是權威版 | [ARCHITECTURE.md](ARCHITECTURE.md) |\n| 往哪走、每個項目做到哪 | [docs/roadmap.md](docs/roadmap.md) |\n\n兩支共用工具：\n\n```bash\npython -X utf8 tools/check_system.py\npython -X utf8 tools/verify_state.py\n```\n\n`check_system.py` 是制度檢查：死連結、日期標頭、殘留佔位符與交接快照的格式，`--docs-only`\n只查文件，提交前加 `--staged`。`verify_state.py` 是這個專案自己的檢查項。兩支最後一行都是\n判定：結束碼 0 全部通過、1 有未驗證（跳過、沒問到或還沒填檢查項）、2 有未達成。macOS／Linux 常常只有 `python3`，`python` 不存在就改用 `python3`；\n兩支都**需要 Python 3.12 以上**，跟安裝程式同一個下限。\n<!-- 協作方式結束 -->\n\n## 授權\n\n<部署後填>\n'
TEMPLATES['docs/doc-guide.md'] = '# 文件指南 / Documentation Guide — 新內容寫哪份、每份怎麼寫\n\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 共用文件規定開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n> **本檔回答**：新內容該寫進哪份文件；每份文件放什麼、不放什麼、怎麼寫、誰能寫。東西在哪看 [`ARCHITECTURE.md`](../ARCHITECTURE.md)。本區段是範本的文件設計原則、結構表與文件規定；專案自己新增的文件寫在下方「專案文件」。\n\n**快速查找**\u3000[文件設計原則](#文件設計原則) · [內容放哪](#內容放哪) · [文件一覽](#文件) · [機制](#機制) · [常態入口預算](#常態入口預算) · [專案文件](#專案文件)\n\n**各檔寫法**\u3000[規則](#agentsmd) · [交接](#handoffmd) · [使用說明](#readmemd) · [結構](#architecturemd) · [路線圖](#docsroadmapmd) · [理由](#docsrationalemd) · [歷史](#docshistorymd) · [決策](#docsdecisionsmd) · [名詞](#docsglossarymd)\n\n### 文件設計原則\n\n0. 協作系統服務的是人的目的（秩序、整理依據、可溝通），實際讀者大多是 AI。人很少讀，但需要的時候要找得到、讀得懂；讀得懂指理解它所需的知識都有索引可循。\n1. 只寫 AI 自己看不出來、不知道就會出錯的事，前提是不違背原則 0：人需要的時候仍要讀得懂。AI 讀程式碼或其他文件就能知道的，只寫一句指路的話。\n2. 寫目標與界線，不寫逐步劇本：要達成什麼、什麼不能做寫清楚，怎麼做留給讀的人判斷。非照步驟做不可的（錯了救不回來，或順序不能亂），寫成按需讀取的參考檔。\n3. 規則之間不互相矛盾；可能衝突的地方，寫明哪一份文件或哪一條優先。\n4. 每個事實只有一個家，其他地方只放連結，不重述；每個連結都要說明它指向的內容回答什麼問題。\n5. 一份文件只講一件事（一個主題），可以同時具有多種性質。文件依主題切分，不依讀者切分：人和 AI 讀同一套文件，不為任何一方另寫一套。\n6. 現況和歷史分開，沒有例外。\n    1. 現況文件只寫「現在是什麼」，經過寫進成對的歷史紀錄。\n    2. 現況文件不寫「最近改了什麼」。要讓讀者判斷可信程度時，最多寫上次確認仍正確的日期，可附一個指向歷史的連結。\n    3. 怕讀者照舊印象做事的地方，寫成現況的規範句（例如「不要把 X 放回來」），不寫成改動紀錄。\n7. 標題與名詞要寫清楚。標題單獨看就知道這一節回答什麼；同一個概念在全套文件裡用同一個名詞。\n8. 規則能附上指向理由的連結，就盡量附上；理由寫在它自己的家，不在條文裡重述。\n9. 做法和名稱必須註記對應的英文名稱，且能照業界慣例就照；慣例還沒成形的地方，才採用別人的新做法或自己創新。\n10. 依讀取頻率決定長短與分級：\n    1. 越常讀的越短。\n    2. 在滿足前一項的前提下，盡量把改動頻率不同的內容拆開，但不能因此讓常讀的人得多開檔案。\n11. 依錯誤的後果決定維護的仔細程度。後果由三個因素一起判斷：被讀到的頻率、每次讀錯造成的損害、錯誤能不能被檢查擋下。三者各分高、中、低，不算數字。\n    1. 損害高的，即使另外兩項低，也不能歸為不用管。\n    2. 檢查擋得住的錯，文件本身可以少盯，但那個檢查程式就成了要維護的東西。\n\n- **擁有者**分三種：core 是共用制度，更新時整份換；adapter 是工具接線，更新時換；project 歸專案，安裝時給初稿，之後更新程式不動。\n- 必備＝每個部署專案都有；條件式＝條件成立才建；選用＝專案自己決定，不建也不算偏離。\n\n### 放哪裡、怎麼命名\n\n- **根目錄**只放兩種檔：每次開工都讀的常態入口（`AGENTS.md`、`HANDOFF.md`），以及工具或業界慣例指定放在根目錄的固定名稱檔（`CLAUDE.md`、`README.md`、`ARCHITECTURE.md`、`CHANGELOG.md`）。其餘按需讀取的文件放 `docs/`，從入口連過去。\n- **大小寫**：根目錄的固定名稱檔全大寫；`docs/` 裡的檔全小寫，多個字用連字號。工具找檔時大小寫要完全一致：macOS 與 Windows 預設不分大小寫，Linux 與 Git 分。\n\n### 文件\n\n| 路徑 | 用途（回答什麼問題） | 必備／條件式 | 擁有者 | 什麼時候寫 | 誰讀、何時讀 |\n|---|---|---|---|---|---|\n| `AGENTS.md` | AI 開工時自動讀：共用制度（必守條件）＋專案專用（專用規則、例外、按需讀取）；共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」「專用規則 N」；連線資料不放這裡 | 必備 | 共用制度段 core，其餘 project | 共用制度段只由更新程式換；專案新增或修改規則、例外時改專案專用段 | 每個 session 開工時，Claude Code 經 `CLAUDE.md` 匯入，Codex 與 Antigravity 直接讀 |\n| `CLAUDE.md` | 一行 `@AGENTS.md`，讓 Claude Code 讀得到 `AGENTS.md`（Claude Code 有 `CLAUDE.md` 就不自己讀 `AGENTS.md`，官方文件也說部分 session 讀不到） | 必備 | core | 安裝時建立；只由程式寫 | Claude Code 開工時自動載入 |\n| `HANDOFF.md` | 這一棒交給下一棒什麼 | 必備，每條分支一份 | project；欄位清單 core | 開工標記、交棒時逐欄改成當下狀態 | 每個接棒者開工時 |\n| `docs/roadmap.md` | 專案往哪走、每個項目做到哪 | 必備 | 檔頭段 core，其餘 project | 項目開始、完成、取消；分期調整 | 選下一件事、報進度時 |\n| `docs/rationale.md` | 現行規則、設定或決策為什麼這樣定 | 必備 | 檔頭段與「共用規則的理由」段 core，其餘 project | 新增或修改規則、設定、`docs/decisions.md` 的決策 | 要改、質疑或想繞過某條規則或決策時，從它的理由連結進來 |\n| `docs/history.md` | 什麼時候、誰、決定了什麼；哪些前提變了 | 必備 | 檔頭段 core，其餘 project | 每次做了一個新的選擇；改了其他分支依賴的前提、合進預設分支時記前提變更 | 追溯經過、防止舊議題重提時；前提變更由開場 hook 在非預設分支印出 |\n| `docs/decisions.md` | 現在有哪些決策有效、各管到哪裡；規則、分期、名詞等已有固定位置的不收 | 條件式：有符合收錄門檻的決策才建，專案自己加，不空建 | project | 符合門檻的決策生效、改變或失效時 | 要提方案、改做法，或重提已經定過的事之前 |\n| `docs/glossary.md` | 名詞是什麼意思 | 必備 | 檔頭段與「共用名詞」段 core，「專案名詞」段 project | 新增名詞或改變名詞的意思 | 碰到不確定的名詞時 |\n| `docs/doc-guide.md` | 新內容該寫進哪份文件；每份文件放什麼、不放什麼、怎麼寫、誰能寫 | 必備 | 共用區段 core，「專案文件」project | 共用區段只由更新程式換；專案新增一份不在共用結構裡的文件時加一節 | 要寫一段內容卻不確定放哪份、要新增一份文件時 |\n| `README.md` | 這個專案是什麼、為什麼做、怎麼開始；寫程式時加開發與驗證，不寫程式時寫成果在哪、怎麼確認；快速開始含連線資料，另有授權；不放交接程序 | 必備 | 「協作方式」段 core，其餘 project | 專案目的或使用方式改變時 | 人第一次認識專案、要開始使用時；AI 要連線、建置、測試或確認成果時 |\n| `ARCHITECTURE.md` | 這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版；分段見下 | 必備 | 「共用結構」段 core，其餘 project | 跟結構變動同一個 commit：加、搬、刪路徑，換元件，改資料流向 | 找檔案在哪、某件事看哪份時；加、搬、刪路徑或換元件之前 |\n| `CHANGELOG.md` | 對外發版改了什麼 | 條件式：專案有對外發版，專案自己加 | project | 每次發版 | 想知道某一版改了什麼時 |\n| `docs/check/` | 結構與文件自檢報告（`checking-YYMMDD.md`），含覆核與使用者決定 | 條件式：專案執行過自檢才建，不空建 | project | 每次自檢、覆核或記錄使用者決定時 | 整理結構與文件、追蹤自檢項目與覆核決定時 |\n\n預算見下方[常態入口預算](#常態入口預算)。\n\n`ARCHITECTURE.md` 分五段。它是讀的人找東西的起點，但不是整個結構的唯一權威：共用結構的權威是範本的這張表，本檔那一段是程式從這張表產生的短表；每份文件怎麼寫在 `docs/doc-guide.md`。\n\n| 段 | 寫什麼 | 擁有者 | 什麼時候寫 |\n|---|---|---|---|\n| 找什麼看哪份 | 查找索引：一個問題一列，指到回答它的檔；唯一完整的一份，專案自己的文件只加在這裡 | project | 新增或搬動文件時 |\n| 共用結構 | 由安裝與更新程式照本表產生的短表：每份共用文件與機制一列，寫路徑、回答什麼、必備或條件式，連到 `docs/doc-guide.md`；用兩個標記圍住，不就地改；驗證程式核對它與範本一致 | core | 只由更新程式換 |\n| 專案本體 | 專案自己加的目錄或元件：職責、進入點、相依；不寫程式的專案寫成果檔放哪。還沒有就照實寫「尚未有」，不畫想像的架構 | project | 加、搬、刪路徑，換元件時 |\n| 資料流 | 資料從哪進來、經過什麼、存到哪、誰讀 | project | 資料流向改變時 |\n| 不在 Git 的東西 | 祕密與執行時資料放哪，換機器時不會跟過去 | project | 新增這類東西時 |\n\n### 常態入口預算\n\n\n- 每個 session 必載的共用制度最多 40 行，專案的 `AGENTS.md` 全檔最多 100 行，`HANDOFF.md` 最多 80 行。\n- 位元組上限：共用制度最多 6 KiB，專案的 `AGENTS.md` 全檔最多 12 KiB，`HANDOFF.md` 最多 10 KiB。\n- `CLAUDE.md` 1 行；開場 hook 輸出 ≤ 5 行，兩者不另設位元組上限；參考檔不限長度，但入口不得要求必讀。\n- 超出預算時，把可按需讀取的內容移入參考檔。某個工具或平台表現明顯較差時，只為該環境補按需讀取的參考檔或 hook，維持常態入口的長度。\n\n### 索引\n\n「理解文件所需的知識都有索引可循」不另開一份檔，由五個部分組成：\n\n| 部分 | 回答什麼 | 位置 |\n|---|---|---|\n| 查找索引 | 想知道 X，看哪份；唯一完整的一份 | `ARCHITECTURE.md`「找什麼看哪份」 |\n| 觸發索引 | 要做某件事之前先讀哪份，只放做錯會出事的時機 | `AGENTS.md`「按需讀取」 |\n| 寫入索引 | 一段新內容該寫進哪份 | `docs/doc-guide.md`「內容放哪」 |\n| 名詞 | 這個詞是什麼意思 | `docs/glossary.md` |\n| 連結說明 | 連結指向的內容回答什麼問題 | 每個連結旁 |\n\n每份現行文件都要能從 `AGENTS.md` 經 `ARCHITECTURE.md` 找到；制度檢查報出孤兒文件。\n\n### 部署文件裡的共用內容\n\n部署文件裡的共用內容照下面四條通則：\n\n1. **共用內容只以程式產生的區段出現**：用一對標記圍住，安裝與更新程式照範本產生、整段換，驗證程式核對與範本一致；專案只改標記外。\n2. **部署文件不引用不部署的東西**：不寫範本說明的章節、本 repo 的檔名或決策編號。需要的內容寫進產生的區段或部署的檔（如文件設計原則已併入 `docs/doc-guide.md` 共用區段）。\n3. **格式共用，內容歸專案**：欄位與段落標題由範本定，更新程式補回缺失的產生區段，依對照改舊名。新增欄位或標題只在用途與位置明確時補上。原文歸屬不明或可能由專案改名時列出缺項，留給 AI 或使用者確認，保留原文與位置。整份文件缺失只列出，不補裝（唯隨版本新增的必備文件、且內容以產生區段為主者，如 `docs/doc-guide.md`，更新程式可依範本建立初稿，專案再補專案區）。驗證程式查齊全。\n4. **寫入規則只有一個家**：「什麼時候寫哪份」只在本表，部署後在 `docs/doc-guide.md` 的共用區段；其他文件要提就連過去，不各寫一份。\n\n### 機制\n\n| 路徑 | 用途 | 必備／條件式 | 擁有者 | 什麼時候寫 |\n|---|---|---|---|---|\n| `.bootstrap/hooks/git-freshness.sh` | 開場 hook：fetch 一次，印出時間、落後與領先、未提交檔數、origin 的「工作中」；只報事實，不下指示 | 必備 | core | 只由更新程式換 |\n| `.bootstrap/hooks/pre-push-handoff.sh` | push 前 hook：只接工具的指令前 hook，不加 git 原生 pre-push | 必備 | core | 只由更新程式換 |\n| `.bootstrap/hooks/handoff-turn.sh` | 接棒與交棒 hook（共用規則 14）：Claude Code 全接，Codex 與 Antigravity 只接「接棒」；使用者說那兩個字時呼叫 `.bootstrap/handoff_turn.py`，其他訊息不輸出任何字 | 必備 | core | 只由更新程式換 |\n| `.bootstrap/hooks/codex-hook.cmd` | Codex 在 Windows 的啟動器 | 必備 | adapter | 只由更新程式換 |\n| `.claude/settings.json` | Claude Code 的 hook 接線與權限規則 | 必備 | 按鍵分：`hooks` 與權限的禁止清單由更新程式管，其他鍵 project | 更新程式換它管的鍵；專案可加其他鍵 |\n| `.claude/settings.local.json` | 各機器本地設定 | 選用，不進 Git | — | 各機器自己 |\n| `.codex/hooks.json` | Codex 的 hook 接線，掛同樣的腳本 | 必備 | adapter | 只由更新程式換 |\n| `.agents/hooks.json` | Antigravity CLI 與 App 的開場與 push 前接線 | 必備 | adapter | 只由更新程式換 |\n| `.bootstrap/hooks/ag-wrap.sh` | Antigravity 事件與共用 hook 的格式轉換 | 必備 | adapter | 只由更新程式換 |\n| `.codex/rules/handoff.rules` | Codex 的執行規則：共用規則 6、7 寫得成指令開頭的禁止操作標 forbidden；只在專案的 `.codex/` 被信任時載入，只比指令開頭 | 必備 | adapter | 只由更新程式換；專案自己的規則寫同目錄另一個 `.rules` 檔 |\n| `.bootstrap/handoff.py` | 交接程式：接棒（驗證、寫開工標記）、中途提交、交棒（改回已交棒、填交接時間、驗證後提交與推送）的固定步驟一條指令做完；只做程式能確定的事，要判斷的留在下一列的 skill；不放寬共用規則的任何條件 | 必備 | core | 只由更新程式換 |\n| `.bootstrap/handoff_turn.py` | 上面那支接棒與交棒 hook 的程式：接棒跑完交接程式再交給模型寫回報，交棒先查好狀態並給步驟，還沒推上時擋下改名 | 必備 | core | 只由更新程式換 |\n| `.bootstrap/handoff/`（六個檔） | 交接程序的參考檔，按需讀取，不是制度成立的前提；不自帶寫入去處表，要提就連 `docs/doc-guide.md`（通則 4）；規則的理由與關鍵事故在 `docs/rationale.md` 的「共用規則的理由」段，skill 不另存理由與事故，做某一步要避開的錯誤寫成那一步旁的一句坑 | 必備部署，選讀 | core | 只由更新程式換 |\n| `.claude/skills/handoff/SKILL.md`、`.agents/skills/handoff/SKILL.md` | 給 Claude Code、Codex 與 Antigravity 的指標，指向上一列；description 由產生程式從權威版的 frontmatter 取得，驗證程式核對（通則 1） | 必備 | adapter | 只由更新程式換 |\n| `.bootstrap/self-check/`（`SKILL.md`、`report.tmpl`） | 結構與文件自檢、覆核與記決定的參考檔及固定報告範本，按需讀取；使用者要求「自檢」或「覆核」時才執行（不自動、不排程），只報告不修 | 必備部署，選讀 | core | 只由更新程式換 |\n| `.claude/skills/self-check/SKILL.md`、`.agents/skills/self-check/SKILL.md` | 給 Claude Code、Codex 與 Antigravity 的自檢指標，指向上一列；description 由產生程式從權威版的 frontmatter 取得，驗證程式核對（通則 1） | 必備 | adapter | 只由更新程式換 |\n| `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/` | 專案自己的操作食譜；後者只放指標 | 條件式：同一操作做過兩次以上而且踩過坑 | project | 建立或修正食譜時 |\n| `tools/verify_state.py` | 專案驗證：`HANDOFF.md` 的專案驗證指令預設指向它，可包任意命令；查專案自己的服務、測試或要人工確認的項目 | 必備 | project（安裝給骨架，專案填檢查項） | 驗證項目增減時 |\n| `tools/check_system.py` | 制度檢查：每個專案都一樣的機械檢查，範圍見下 | 必備 | core（專案設定區 project） | 只由更新程式換 |\n| `.bootstrap/answers.json` | 安裝訪談的答案與共用檔的指紋，更新時用；不含祕密 | 條件式：用安裝程式裝的專案 | project（安裝與更新程式寫入） | 安裝、更新時 |\n| `.gitignore` | 排除祕密樣式與本機檔 | 必備 | 範本給的行是產生的區段（core），其餘 project | 更新程式換區段；專案新增要排除的檔寫在標記外 |\n| `.gitattributes` | 換行規則 | 必備 | 範本給的行是產生的區段（core），其餘 project | 更新程式換區段；專案自己的規則寫在標記外 |\n\n驗證程式：\n\n- **按擁有者分兩支，不合併**：制度檢查（core）與專案驗證（project），免得更新時誤蓋專案寫的部分。\n- **判定與結束碼**：每行保留細的狀態，最後一行用三種判定彙總；PASS 是通過，FAIL 是未達成，ERROR、SKIP、NOT_CONFIGURED 是未驗證。結束碼 0 全部通過、1 有未驗證、2 有未達成。\n- **制度檢查管**：死連結、過期字串、缺日期標頭、硬編數量、殘留佔位符（還留著的 `<部署後填>` 只提醒，不影響判定）、工作中欄位、交接文件結構；必備路徑；條件式文件存在時段落標題齊全（條件成立卻沒建的，程式看不出來）；產生的區段與範本一致、專案只改標記外（通則 1）；欄位與段落標題齊全（通則 3）；常態入口的行數與位元組預算、入口沒有祕密；暫存內容的金鑰樣式；孤兒文件，即沒出現在查找索引或共用結構段的現行文件（索引）；指向範本說明章節或決策編號的引用（通則 2，能機械抓的部分）；每條專用規則帶理由連結、改了專用規則或例外卻沒在同一個 commit 改歷史紀錄（`AGENTS.md` 的十欄規定）；`CLAUDE.md` 恰好是 `@AGENTS.md` 一行；`HANDOFF.md` 引用的項目 ID 都在 `docs/roadmap.md` 的項目表；`docs/rationale.md` 專案部分沒有規則或決策連進來的段落；`docs/decisions.md` 每則欄位齊全、理由連結指得到段落；`docs/history.md` 舊筆被改了「狀態」以外內容的 commit（後五項是各文件十欄規定的機械檢查）。**不管**文件內容對不對、待辦是否真的完成，那些靠接棒與交棒程序。\n- **什麼時候跑**：制度檢查在接棒時、提交前（加 `--staged`）、交棒前跑，更新寫入完成後也自動跑一次，分列更新與制度檢查的結果，檢查結果不改變更新的結束碼；專案驗證在接棒時跑，跟交接文件的期望快照比對。\n\n共用的 hook 腳本與 skill 內容放工具中立的 `.bootstrap/`，各工具的目錄（`.claude/`、`.codex/`、`.agents/`）只放指標與接線；`tools/check_system.py` 留在 `tools/`。`.json` 與 `.toml` 不能加標記，更新程式按鍵分區更新。\n\n### 不在共用結構裡的\n\n- **選用目錄**：`tests/`、`deploy/`、`apps/`、`archive/` 有需要才建，不為對齊而空建。`docs/mockups/` 不在共用結構裡，要用的專案自己加。\n\n### 內容放哪\n\n要寫一段內容時照下表找它的家。一件事只寫在一個家，其他地方只放連結。\n\n| 這段內容是 | 家 | 什麼時候會被讀到 |\n|---|---|---|\n| 程式能確定判斷或做完的事（擋錯、檢查、固定步驟） | 程式：hook、`.bootstrap/handoff.py`、`tools/check_system.py`、`tools/verify_state.py`；文件只留一句「X 會擋」或「跑 X」 | 執行時 |\n| 必守的界線：不能做什麼、什麼情況要停、怎樣算做完；大多數 session 都會碰到，或錯了救不回來 | `AGENTS.md` 的規則清單 | 每個 session 自動讀 |\n| 做某件事之前必須先讀哪份，只放做錯會出事的時機 | `AGENTS.md` 的按需讀取 | 每個 session 自動讀 |\n| 這一棒的狀態、交給下一棒的事 | `HANDOFF.md` | 每次接棒 |\n| 專案往哪走、每個項目做到哪 | `docs/roadmap.md` | 選下一件事、報進度時 |\n| 專案是什麼、怎麼開始、怎麼跑、連線資料 | `README.md` | 第一次認識專案、要連線或建置時 |\n| 東西在哪、某件事看哪份、哪份是權威版 | `ARCHITECTURE.md` | 找東西時 |\n| 新內容寫哪份、每份文件怎麼寫 | `docs/doc-guide.md` | 要寫內容卻不確定放哪、要新增一份文件時 |\n| 名詞的意思 | `docs/glossary.md` | 碰到不確定的名詞時 |\n| 現在有效、不屬於以上各列的決策：不知道的話，下一棒會做錯或重提 | `docs/decisions.md`（條件式） | 要提方案、改做法，或重提已經定過的事之前 |\n| 規則、設定或決策現在為什麼這樣定，含一兩句關鍵事故 | `docs/rationale.md` | 要改、質疑或想繞過一條規則或決策時 |\n| 什麼時候、誰決定了什麼，經過，被取代的理由，前提變更 | `docs/history.md` | 追溯經過、防止舊議題重提時 |\n| 對外發的每一版改了什麼 | `CHANGELOG.md`（條件式） | 想知道某一版改了什麼時 |\n| 交接時要判斷的程序、異常判讀、工具與平台怪癖 | `.bootstrap/handoff/` | 交棒、開場事實異常時 |\n| 結構與文件自檢、覆核與記決定的程序及報告範本 | `.bootstrap/self-check/`（報告放 `docs/check/`） | 使用者要求「自檢」或「覆核」時 |\n| 本專案某件操作非照做不可的步驟與坑 | `.claude/skills/<名稱>/`（操作食譜） | 要做那件操作時 |\n| 祕密與憑證 | 不進 Git；`ARCHITECTURE.md`「不在 Git 的東西」只寫放在哪 | — |\n\n一段內容符合好幾列時，由上往下取第一個符合的家：程式擋得住的不靠文件；是規則的不寫進程序；是現況的不寫進歷史。上表都不合，就新增一份文件，並在 `docs/doc-guide.md`「專案文件」加一節。\n\n### 各文件寫什麼、怎麼寫\n\n- **文件規定的十欄**：每份部署文件在「各文件寫什麼、怎麼寫」一節各有一小節，固定寫這十欄。\n - **回答什麼**：這份文件回答的那一個問題。\n - **放什麼**：該寫進來的內容。\n - **不放什麼**：不該寫的內容，以及它該去哪份。\n - **寫法**：整份覆寫、改那一列或那一段、只往後加；固定的欄位或段落。\n - **什麼時候寫**：觸發寫入的事件。\n - **誰能寫**：AI 自行、要使用者在聊天中裁定、只由程式。\n - **不能寫的時候**：前提不成立就不寫。\n - **誰讀、何時讀**：讀的人與時機，也是觸發索引共用列的來源。\n - **膨脹控制**：行數或筆數的上限，以及怎麼防止越寫越長。\n - **機械檢查**：制度檢查擋得到哪些；擋不到的標「只靠遵守」。\n- **條件式文件的最小骨架**：範本不部署條件式文件，所以它的小節在十欄之後附最小骨架；條件成立時照抄建檔，只填 `<…>` 與日期，段落標題不改。\n- 全部文件共用的「不能寫」只寫一次，放在「各文件寫什麼、怎麼寫」一節開頭，各文件不重述。\n- **專案文件沒寫的欄照預設**：專案自己新增、不在共用結構裡的文件，在 `docs/doc-guide.md`「專案文件」各一節，必寫「回答什麼」「放什麼」「不放什麼」「誰能寫」四欄；其餘六欄跟下面預設不同才寫。\n - 寫法：改哪一段只改那一段。\n - 什麼時候寫：它回答的那件事改變時。\n - 不能寫的時候：還沒把 origin 上的工作中標記推成自己或只讀的 session。\n - 誰讀、何時讀：照 `ARCHITECTURE.md` 查找索引那一列。\n - 膨脹控制：不設上限。\n - 機械檢查：制度檢查擋死連結、缺日期標頭；其餘只靠遵守。\n\n#### 全部文件共用的「不能寫」\n\n任何一份部署文件都不寫：\n\n- 祕密與金鑰樣式的內容。\n- 沒驗證過卻寫成已驗證的事。\n- 經過與「最近改了什麼」，寫進現況文件；經過只進歷史紀錄。\n- 重述別處已有的事實；要提就連過去。\n- 指向不部署之物的引用：範本說明的章節、本 repo 的檔名或決策編號（通則 2）。\n\n#### `AGENTS.md`\n\n- **回答什麼**：在這個專案工作，必須遵守什麼，碰到什麼情況要先讀哪份。\n- **放什麼**：\n - 共用制度：協作目標、環境事實、共用規則；程式產生的區段。\n - 專用規則：這個專案特有、AI 看不出來、不知道就會出錯的事。每條一句規範句，附連到 `docs/rationale.md` 錨點的理由連結。\n - 放進來的門檻（共用制度與專用規則都適用）：一句話要同時符合兩個條件才放：AI 自己看不出來（讀程式碼或其他文件找不到，或找得到但不會想到要去找）；不知道就會闖禍（大多數 session 都會碰到，或很少碰到但錯了救不回來）。偶爾才用到的，只在按需讀取寫一句「做 X 時讀 Y」。\n - 例外：每項寫偏離哪條規則與適用範圍。\n - 按需讀取：只放做錯會出事的時機；共用列由程式產生，專案自己的列在標記外。\n- **不放什麼**：規則的理由與關鍵事故（`docs/rationale.md`，這裡只放連結）；決定經過與最近改了什麼（`docs/history.md`）；專案介紹、連線資料、怎麼跑（`README.md`）；逐步程序（skill 或參考檔）；進度與待辦（`docs/roadmap.md`、`HANDOFF.md`）；完整的檔案清單（`ARCHITECTURE.md` 的查找索引）；名詞定義（`docs/glossary.md`）；AI 讀程式就知道的事。\n- **寫法**：\n - 兩大段用 `##`：共用制度在標記之間，專案專用在標記後；專案專用分「專用規則」「例外」「按需讀取」三節，用 `###`。\n - 規則寫目標與界線，一條只講一件事；用具體的指令與路徑，不寫模糊的話。\n - 規則只放在規則清單裡（共用規則、專用規則各一份），不散在別的節。\n - 驗證程式或 hook 擋得住的錯，只留一句規則讓 AI 知道有這條，細節不寫；這一句仍要留。\n - 用平常語氣，不堆粗體與「絕對」；最重要的幾條可以標一個等級。\n - 規則清單內的順序：開工前要確認什麼、什麼情況要停 → 不能做的事 → 怎麼驗證算做完；按需讀取放在最後。\n - 共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」「專用規則 N」。撤銷一條時，後面的往前補號，同一個 commit 改掉所有引用；不留「已撤銷」的空號。\n - 專用規則與例外只改那一條，不整份覆寫；共用制度段只由更新程式整段換。\n- **什麼時候寫**：新增、修改或撤銷專用規則或例外；新增一份不先讀就會做錯的文件時，加一列觸發索引。\n- **誰能寫**：\n - 共用制度段：只由程式。\n - 專用規則與例外：使用者在聊天中決定，AI 只提案；同一個 commit 在 `docs/history.md` 記一筆、改寫 `docs/rationale.md` 那一段。\n - 不改規範含義的純文字校正：AI 可直接改，寫在 commit 訊息。\n - 觸發索引的專案列：AI 新增文件時可自行加，跟結構變動同一個 commit。\n- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；沒有使用者的決定就要改規範含義；會超出預算時，先把可按需讀取的內容移出，不往入口塞。任何時候都不就地改共用制度段。\n- **誰讀、何時讀**：每個 session 開工時，工具自動讀；Claude Code 經 `CLAUDE.md` 讀到。\n- **膨脹控制**：照[常態入口預算](#常態入口預算)。規則失效就撤銷。\n- **機械檢查**：制度檢查擋行數與位元組預算、入口沒有祕密、共用制度段與範本一致、段落標題齊全、觸發索引的共用列一致、死連結、每條專用規則帶理由連結、改了專用規則或例外卻沒在同一個 commit 改 `docs/history.md`。只靠遵守：內容是否只寫 AI 看不出來的事、有沒有寫成步驟。\n\n#### `HANDOFF.md`\n\n- **回答什麼**：這一棒交給下一棒什麼，這條分支現在有沒有人在做。\n- **放什麼**（欄位清單由範本定，更新程式依通則 3 補缺的欄位）：交接時間、交棒者；任務目標；Git 狀態：repo、預設分支、工作分支、工作中標記、本機能力（不寫祕密值）；目前進度：只寫這一輪做到哪，整體進度連到 `docs/roadmap.md` 的項目 ID；未完成／下一步；地雷與注意事項；repo 外成果：位置、已確認狀態、待辦，沒有寫「無」；專案驗證與期望快照：驗證指令與期望的關鍵輸出，沒查的寫明原因；懸置事項，空時寫「無」。\n- **不放什麼**：整份項目清單與分期（`docs/roadmap.md`）；理由（`docs/rationale.md`）；過去的經過與歷次交棒紀錄（`docs/history.md` 與 git 紀錄）；規則（`AGENTS.md`）；連線資料（`README.md`）；祕密值與憑證內容，只寫放在哪、能不能用。\n- **寫法**：交棒時逐欄核對、改成當下狀態，不累積：過時的改掉或刪掉，沒變的可以留著，交接時間一定要更新；欄位照範本，不自創、不刪欄，空欄寫「無」；開工時只改工作中那一行；中途推安全點時可以不改，要改就同樣逐欄改成當下狀態，工作中仍是自己。\n- **什麼時候寫**：開工時把工作中推成自己；使用者要求交棒時改成當下狀態，工作中改回 `無（已交棒）`。\n- **誰能寫**：推上自己工作中標記的 session，AI 自行寫；安裝程式寫初版，更新程式依通則 3 補缺的欄位；懸置事項 AI 可以新增，要使用者決定了才移除。\n- **不能寫的時候**：origin 上的工作中是別人或確認不了；只讀的 session；使用者沒要求交棒就不把工作中改回已交棒；交棒前還沒 fetch 確認標記是本 session 推的，或 repo 內的成果還沒全部推上 origin、repo 外的成果還沒在本檔寫明位置、已確認的狀態與待辦。\n- **誰讀、何時讀**：每個接棒者開工時；開場 hook 與 push 前 hook 讀 origin 上的工作中那一行。\n- **膨脹控制**：照[常態入口預算](#常態入口預算)，不累積歷史；超出時把內容移到 `docs/roadmap.md` 或 `docs/history.md`。\n- **機械檢查**：制度檢查擋行數預算、欄位齊全、工作中欄位格式、交接文件結構、沒有祕密；push 前 hook 擋推預設分支、origin 的工作中是 `無（已交棒）`、整批提交又都沒有開工標記。只靠遵守：內容是否當下狀態，有沒有混進歷史。\n\n#### `README.md`\n\n- **回答什麼**：這個專案是什麼、為什麼做、怎麼開始用。\n- **放什麼**（段落標題由範本定，更新程式依通則 3 補缺的標題）：\n - 專案名稱與一句話介紹。\n - 為什麼做：要解決什麼問題、給誰用、刻意不做什麼。\n - 快速開始：怎麼用起來；連線資料（服務網址、主要資源 ID、驗證方式），驗證方式只寫金鑰放在哪、叫什麼名字。\n - 寫程式的專案寫「開發與驗證」：專案自己的建置、測試與執行指令。不寫程式的專案寫「成果在哪、怎麼確認」。\n - 協作方式：產生的區段，含接棒與交棒的用法、狀態／規則／結構各在哪份、共用工具（制度檢查、專案驗證）的指令與 Python 下限。\n - 授權。\n- **不放什麼**：交接程序與規則（`AGENTS.md`、handoff skill）；進度與待辦（`HANDOFF.md`、`docs/roadmap.md`）；完整的檔案清單與結構（`ARCHITECTURE.md`）；理由（`docs/rationale.md`）；經過與發版紀錄（`docs/history.md`、`CHANGELOG.md`）；名詞定義（`docs/glossary.md`）；在協作方式區段外手寫共用工具的指令。\n- **寫法**：\n - 段落固定照上面的順序；寫給第一次看的人，用平常的話，指令放程式碼區塊讓人直接複製。\n - 改哪一段就只改那一段，不整份覆寫；協作方式區段只由更新程式整段換。\n - 細節（API 說明、部署手冊、操作食譜）另開 `docs/` 的檔並列進查找索引，這裡只放一句連結。\n- **什麼時候寫**：安裝時給初稿；專案目的或範圍、使用方式、連線資料、建置或測試指令改變時，跟那個改動同一個 commit；授權改變時。\n- **誰能寫**：\n - 協作方式區段：只由程式。\n - 「為什麼做」的目的、範圍與刻意不做什麼，以及授權：使用者在聊天中決定，AI 只提案。\n - 其餘（快速開始、連線資料、開發與驗證或成果在哪）：AI 自行改，跟對應的改動同一個 commit。\n- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；目的、範圍或授權要改卻沒有使用者的決定；指令或連線資料沒實際確認過，就寫明「未確認」，不寫成可用。任何時候都不就地改協作方式區段。\n- **誰讀、何時讀**：人第一次認識專案、要開始使用時（GitHub 等平台把它當首頁）；AI 要連線、建置、測試或確認成果時，觸發索引的共用列因此加一列。\n- **膨脹控制**：不是常態入口，不設行數上限；快速開始只留上手需要的，細節移到 `docs/` 另開的檔。\n- **機械檢查**：制度檢查擋段落標題齊全、協作方式區段與範本一致、死連結、殘留佔位符、缺日期標頭、指向範本說明章節或決策編號的引用；提交前擋暫存內容的金鑰樣式。只靠遵守：內容是否正確、指令是否真能跑、有沒有混進進度或經過。\n\n#### `ARCHITECTURE.md`\n\n- **回答什麼**：這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版。\n- **放什麼**（五段的標題由範本定，更新程式依通則 3 補缺的標題；各段寫什麼見結構表下的五段表）：\n - 找什麼看哪份：查找索引，一個問題一列，指到回答它的檔，註明哪一份是權威版。\n - 共用結構：產生的區段，每份共用文件與機制一列：路徑、回答什麼、必備或條件式，連到 `docs/doc-guide.md`；十欄規定與寫入時機不放這裡（通則 4）。\n - 專案本體、資料流、不在 Git 的東西：專案自己寫。\n- **不放什麼**：規則（`AGENTS.md`）；理由與關鍵事故（`docs/rationale.md`）；進度與「正在重構什麼」（`HANDOFF.md`）、「打算做什麼」（`docs/roadmap.md`）；專案介紹與怎麼跑（`README.md`）；名詞定義（`docs/glossary.md`）；權威版的內容本身，只寫它在哪；整個目錄的樹狀全貌圖（跟查找索引、共用結構重複）；範本自己的理由與實測經過，例如跨工具的可靠度（屬於範本，不部署）；每份文件怎麼寫、什麼時候寫、誰能寫（`docs/doc-guide.md`）。\n- **寫法**：\n - 五段用 `##`，固定照「找什麼看哪份、共用結構、專案本體、資料流、不在 Git 的東西」的順序。\n - 改哪一段就只改那一段，不整份覆寫；共用結構區段只由更新程式整段換。\n - 專案本體只寫已經存在的東西，還沒有就寫「尚未有」，不畫想像的架構。\n- **什麼時候寫**：跟結構變動同一個 commit：加、搬、刪路徑，換元件，改資料流向；新增或搬動文件時加或改查找索引那一列；新增祕密或執行時資料時改「不在 Git 的東西」。\n- **誰能寫**：\n - 共用結構區段：只由程式。\n - 某件事的權威版換到另一份：使用者在聊天中決定，AI 只提案。\n - 其餘：AI 自行改，跟對應的結構變動同一個 commit。\n- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；結構還沒真的變（計畫中的搬家不先寫）；權威版要換卻沒有使用者的決定。任何時候都不就地改共用結構區段。\n- **誰讀、何時讀**：找檔案在哪、某件事看哪份時；加、搬、刪路徑或換元件之前，觸發索引的共用列因此寫這個時機。\n- **膨脹控制**：不是常態入口，不設行數上限；共用結構區段的長度由範本決定。查找索引一個問題一列，不重複；細節連到回答它的檔，不抄過來。\n- **機械檢查**：制度檢查擋共用結構區段與範本一致、段落標題齊全、孤兒文件（沒出現在查找索引或共用結構段的現行文件）、死連結、殘留佔位符、缺日期標頭、專案本體表列了卻不存在的路徑。只靠遵守：結構變動有沒有同一個 commit 改、資料流寫得對不對、有沒有畫想像的架構。\n\n#### `docs/doc-guide.md`\n文件指南（documentation guide）。\n\n- **回答什麼**：新內容該寫進哪份文件；每份文件放什麼、不放什麼、怎麼寫、誰能寫。\n- **放什麼**：\n - 共用區段：產生的區段，含文件設計原則、「內容放哪」總表、十欄的定義、全部文件共用的「不能寫」、專案文件的預設欄，以及各共用文件的十欄規定（含本節）。\n - 「專案文件」：標記外，專案自己新增、不在共用結構裡的文件，每份一節；必寫四欄，其餘跟預設不同才寫。\n- **不放什麼**：工作上必守的規則（`AGENTS.md`；本檔只規定文件怎麼寫，不規定工作怎麼做）；規定的理由（`docs/rationale.md`）；決定經過（`docs/history.md`）；檔案在哪、專案由什麼組成（`ARCHITECTURE.md`）；操作步驟（操作食譜、handoff skill）；任何一份文件的實際內容。\n- **寫法**：共用區段只由更新程式整段換；「專案文件」一份一節，標題用檔案路徑；改哪份只改那一節。\n- **什麼時候寫**：專案新增一份不在共用結構裡的文件時，跟建檔同一個 commit 加一節，同時在 `ARCHITECTURE.md` 查找索引加一列；那份文件的規定改變或文件刪除時改或刪那一節。\n- **誰能寫**：\n - 共用區段：只由程式。\n - 「專案文件」一節的新增、刪除與不改規範含義的校正：AI 自行，寫在 commit 訊息。\n - 改變專案文件的「誰能寫」「不能寫的時候」：使用者在聊天中決定，AI 只提案；同一個 commit 在 `docs/history.md` 記一筆。\n- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；文件還沒真的建立；任何時候都不就地改共用區段。\n- **誰讀、何時讀**：要寫一段內容卻不確定放哪份時；要新增一份文件時；要改某份文件的寫法或權限時。由 `AGENTS.md` 按需讀取的共用列連進來，不是常態入口。\n- **膨脹控制**：不設行數上限；共用區段的長度由範本決定。「專案文件」只收不在共用結構裡的文件，一份一節，文件刪除時刪那一節。\n- **機械檢查**：制度檢查擋共用區段與範本一致、段落標題齊全、死連結、專案新增的現行文件在「專案文件」沒有一節、那一節缺必寫的四欄。只靠遵守：內容是否真的照總表放、專案文件那一節寫得對不對。\n\n#### `CLAUDE.md`\n- **回答什麼**：Claude Code 從哪裡讀到這個專案的規則。\n- **放什麼**：只有 `@AGENTS.md` 一行。\n- **不放什麼**：任何規則或說明，包括 Claude 專屬的細則（規則都在 `AGENTS.md`）；為什麼只有一行（範本的理由，不部署）。\n- **寫法**：固定一行，不改。\n- **什麼時候寫**：安裝時建立；之後不寫。\n- **誰能寫**：只由程式。\n- **不能寫的時候**：任何時候都不在這裡加內容；要加規則改 `AGENTS.md`。\n- **誰讀、何時讀**：Claude Code 每個 session 開工時自動載入，經它讀到 `AGENTS.md`；人與其他工具不讀。\n- **膨脹控制**：1 行（[常態入口預算](#常態入口預算)）。\n- **機械檢查**：制度檢查擋內容不是恰好 `@AGENTS.md` 一行。\n\n#### `docs/roadmap.md`\n- **回答什麼**：專案往哪走、每個項目做到哪。\n- **放什麼**（段落標題由範本定）：\n - 檔頭：產生的區段，一句回答什麼，連到 `docs/doc-guide.md` 本檔那一節；狀態、優先、誰能動的圖例。\n - 上半「目標與分期」：專案目標一兩句、分期與每期要達成什麼。\n - 下半「項目」：項目表，欄位是 ID、項目、狀態、相依、優先、誰能動。完成的項目留一列，狀態寫完成日期與證據連結。\n- **不放什麼**：理由（`docs/rationale.md`）；決定紀錄，含否決與暫緩的經過（`docs/history.md`）；規格與實作細節（連到專門文件）；這一輪做到哪（`HANDOFF.md`）。\n- **寫法**：項目狀態變了只改那一列；方向變了改上半；項目 ID 不重用，取消的項目留一列標「取消」並連到 history 那一筆。\n- **什麼時候寫**：項目開始、完成、取消；新增項目；分期或目標調整。\n- **誰能寫**：\n - 檔頭區段：只由程式。\n - 項目狀態與新增項目：AI 自行，新增時填「誰能動」。\n - 目標、分期、取消項目、改優先：使用者在聊天中決定，AI 只提案；同一個 commit 在 `docs/history.md` 記一筆。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；沒驗證就標完成；目標、分期、取消或優先要改卻沒有使用者的決定。\n- **誰讀、何時讀**：選下一件事、報整體進度時；`HANDOFF.md` 的目前進度連到這裡的項目 ID。\n- **膨脹控制**：完成的項目只佔一列；上半保持短，細節連到專門文件。\n- **機械檢查**：制度檢查擋檔頭區段與範本一致、段落標題齊全、項目表欄位齊全、項目 ID 不重複、`HANDOFF.md` 引用的項目 ID 都存在。只靠遵守：狀態是否屬實、相依是否寫對。\n\n#### `docs/rationale.md`\n- **回答什麼**：這條現行規則、設定或決策，現在為什麼這樣定。\n- **放什麼**：\n - 檔頭：產生的區段，一句回答什麼，連到 `docs/doc-guide.md` 本檔那一節。\n - 「共用規則的理由」：產生的區段，每條共用規則一段，寫為什麼、一兩句關鍵事故；`AGENTS.md` 共用規則的理由連結與 handoff skill 指到這裡的錨點。\n - 專案自己的部分：每條現行專用規則、例外或重要設定一段，標題下有固定錨點：為什麼、一兩句關鍵事故，日期或歷史紀錄那一筆當出處。\n - 「決策的理由」：有 `docs/decisions.md` 時才加的一節（`##`），每則決策一段，寫法同上，錨點名以 `decision-` 開頭。\n- **不放什麼**：已被取代的舊理由（搬進 `docs/history.md`）；經過的完整敘述（`docs/history.md`）；規則本身（`AGENTS.md`）；決策本身（`docs/decisions.md`）；待辦（`docs/roadmap.md`）；逐步程序（handoff skill、操作食譜）；事故的完整經過（`docs/history.md`）。\n- **寫法**：一條規則一段，規則改了就改寫那一段；錨點名穩定，規則改寫時不改錨點，撤銷時刪段並把舊理由搬進 history。\n- **什麼時候寫**：新增、修改或撤銷專用規則、例外、重要設定或 `docs/decisions.md` 的決策時，跟那個變更同一個 commit。\n- **誰能寫**：\n - 檔頭與共用規則的理由區段：只由程式。\n - 跟著規則或決策變更改寫：變更由使用者決定（見 `AGENTS.md`、`docs/decisions.md` 兩節），這裡隨之改，AI 寫。\n - 不改規則或決策的補充依據或修字：AI 自行，寫在 commit 訊息。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；沒有對應的現行規則、設定或決策（理由不先於規則）；舊理由要刪卻還沒搬進 history。任何時候都不就地改共用規則的理由區段。\n- **誰讀、何時讀**：要改、質疑或想繞過某條規則或決策時，從它的理由連結進來。\n- **膨脹控制**：共用區段的長度由範本決定；專案部分的段數跟現行專用規則、例外、重要設定與決策的數量相同；規則或決策撤銷，那一段跟著拿掉。\n- **機械檢查**：制度檢查擋檔頭與共用規則的理由區段與範本一致、`AGENTS.md` 理由連結指向的錨點存在；報出沒有任何規則或決策連進來的段落。只靠遵守：理由是否還成立、舊理由有沒有搬進 history。\n\n#### `docs/history.md`\n- **回答什麼**：什麼時候、誰、決定了什麼，取代了什麼；哪些前提變了。\n- **放什麼**：\n - 檔頭：產生的區段，一句回答什麼，連到 `docs/doc-guide.md` 本檔那一節；提醒現在有效的要看哪裡；每筆的格式。\n - 「決定紀錄」：每個決定一筆，寫日期、決定了什麼、誰裁定（使用者在聊天中的原話或摘要）、狀態（生效／已取代 → 那一筆）。被否決、暫緩、退役的，理由直接寫在這筆。\n - 「前提變更」：改了其他分支也依賴的前提時記一筆，寫日期、哪個前提變了、連到那筆決定紀錄。\n- **不放什麼**：現行理由的全文（`docs/rationale.md`，這裡只連過去）；現況（各現況文件），包括現在有哪些決策有效（`docs/decisions.md`）；待辦（`docs/roadmap.md`）；照既有決定執行的實作、修字、搬檔（寫在 commit 訊息）。\n- **寫法**：只往後加；舊筆只能改「狀態」；使用者後來確認或改口另補一筆。\n- **什麼時候寫**：每次做了一個新的選擇（規則、設定、方向、項目取捨，含否決與暫緩），跟那個改動同一個 commit；改了其他分支依賴的前提、合進預設分支時記前提變更。\n- **誰能寫**：\n - 檔頭區段：只由程式。\n - 決定紀錄與前提變更：AI 寫，但只記使用者在聊天中做的決定；AI 自己的提案在使用者決定前不記。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；沒有使用者的決定；要改舊筆「狀態」以外的內容。\n- **誰讀、何時讀**：做了新的選擇要記一筆時；追溯經過、防止舊議題重提時；開場 hook 在非預設分支印出「前提變更」。\n- **膨脹控制**：不是常態入口，只往後加。\n- **機械檢查**：制度檢查擋檔頭區段與範本一致、兩節標題齊全；改了 `AGENTS.md` 專用規則或例外卻沒在同一個 commit 改本檔；舊筆被改了「狀態」以外內容的 commit。只靠遵守：每筆是否寫對誰裁定、照既有決定執行的事有沒有誤記進來。\n\n#### `docs/decisions.md`\n條件式：有符合收錄門檻的決策才由專案自己加，範本不部署，不空建。\n\n- **回答什麼**：現在有哪些決策有效、各管到哪裡。\n- **放什麼**：現在有效的決策，一則一段。收錄門檻，三個條件都符合才放：\n - 使用者已在聊天中決定，而且現在有效。\n - 不知道的話，下一棒會做錯，或會把定過的事重提一次。\n - 沒有別的家：不是規則或例外（`AGENTS.md`）、目標、分期或優先（`docs/roadmap.md`）、名詞（`docs/glossary.md`）、專案的目的與範圍（`README.md`）、權威版在哪（`ARCHITECTURE.md`）。\n- **不放什麼**：上面列的那些內容，連一行指標也不放；為什麼（`docs/rationale.md`，這裡只放連結）；已失效、否決或暫緩的決定與經過（`docs/history.md`）；還沒決定的事（`HANDOFF.md` 的懸置事項）；照既有決定執行的實作細節。\n- **寫法**：「生效中的決策」（`##`）底下一則一個 `###` 標題，標題寫主題；固定四欄：決定、適用範圍、為什麼（連到 `docs/rationale.md` 的錨點）、出處（`docs/history.md` 那一筆的日期與標題）。決策改了就改寫那一則，失效就整則拿掉；全部失效時檔案留著，段落寫「無」。\n- **什麼時候寫**：符合門檻的決策生效、改變或失效時；同一個 commit 在 `docs/history.md` 記一筆、改 `docs/rationale.md` 那一段。第一次建檔時，同一個 commit 在 `AGENTS.md` 按需讀取的專案列加一列，時機寫「要提方案、改做法或重提定過的事之前」。\n- **誰能寫**：\n - 決策的內容與適用範圍：使用者在聊天中決定，AI 只提案。\n - 決定之後寫進來、判斷符不符合門檻，以及不改含義的修字：AI 自行。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；沒有使用者的決定；`docs/history.md` 還沒有對應的那一筆。\n- **誰讀、何時讀**：要提方案、改做法，或重提已經定過的事之前。\n- **膨脹控制**：不是常態入口，不設行數上限；只留有效的，每欄一兩句。某則後來變成規則或有了別的家，就搬過去並從這裡拿掉。\n- **機械檢查**：存在時制度檢查擋段落標題、每則四欄齊全、理由連結指得到 `docs/rationale.md` 的段落、死連結、缺日期標頭。只靠遵守：是否符合門檻、是否還有效、有沒有跟別的文件重複。\n\n最小骨架：\n\n```markdown\n# 決策 / Decisions — 現在有哪些決策有效\n\n> 最後更新：YYYY-MM-DD\n> **本檔回答**：現在有哪些決策有效、各管到哪裡。收錄門檻與寫法見[文件指南](doc-guide.md#docsdecisionsmd)；過去的決定在[歷史紀錄](history.md)。\n\n## 生效中的決策\n\n### <主題>\n\n- **決定**：<一兩句，寫現在的做法>\n- **適用範圍**：<管到哪裡、不管哪裡>\n- **為什麼**：[<一句話說理由>](rationale.md#decision-<英文短名>)\n- **出處**：[歷史紀錄](history.md) YYYY-MM-DD「<那一筆的標題>」\n```\n\n`docs/rationale.md` 同時在檔尾加上：\n\n```markdown\n## 決策的理由\n\n<a id="decision-<英文短名>"></a>\n### <主題>\n\n<為什麼這樣定，加上一兩句關鍵事故或依據。>\n```\n\n#### `docs/glossary.md`\n- **回答什麼**：這個詞在這個專案是什麼意思、英文叫什麼。\n- **放什麼**：\n - 檔頭與「共用名詞」：產生的區段，這套制度通用的名詞。\n - 「專案名詞」：這個專案自己的名詞，每個寫中文、英文名稱、一兩句定義。\n- **不放什麼**：規則（`AGENTS.md`）；理由（`docs/rationale.md`）；名詞的由來與改名經過（`docs/history.md`）；一般字典查得到、在這個專案沒有特別意思的詞。\n- **寫法**：一個名詞一條，照主題分組；改名時改定義那一條，同一個 commit 改掉各文件的舊用法。\n- **什麼時候寫**：開始用一個新名詞，或改變名詞的意思時。\n- **誰能寫**：\n - 檔頭與共用名詞區段：只由程式。\n - 新增專案名詞：AI 自行，跟第一次用到它的改動同一個 commit。\n - 改變既有名詞的意思或改名：使用者在聊天中決定，AI 只提案；同一個 commit 在 `docs/history.md` 記一筆。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；要改名詞的意思卻沒有使用者的決定；就地改共用名詞區段。\n- **誰讀、何時讀**：碰到不確定的名詞時。\n- **膨脹控制**：只收在這個專案有特別意思的詞；不再使用的名詞刪掉，經過留在 history。\n- **機械檢查**：制度檢查擋檔頭與共用名詞區段與範本一致、兩段標題齊全。只靠遵守：定義對不對、各文件用法是否一致。\n\n#### `CHANGELOG.md`\n條件式：專案有對外發版才由專案自己加，範本不部署。\n\n- **回答什麼**：對外發的每一版改了什麼。\n- **放什麼**：照 Keep a Changelog 的慣例：新的在上，每版一節，寫版本與日期，分新增、變更、修正、移除列出使用者看得到的改動。\n- **不放什麼**：為什麼這樣改（`docs/rationale.md`、`docs/history.md`）；內部的重構與文件修字；進度與待辦。\n- **寫法**：在頂端新增新版的一節；已發的版本不改，寫錯另在新版更正。\n- **什麼時候寫**：每次對外發版，跟發版同一個 commit。\n- **誰能寫**：AI 自行寫，發版本身由使用者決定。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；還沒發版就先寫成已發。\n- **誰讀、何時讀**：使用者或外部使用者想知道某一版改了什麼時。\n- **膨脹控制**：不設上限；版本多時舊版可分卷，由專案自己決定。\n- **機械檢查**：存在時制度檢查擋死連結。只靠遵守：日期標頭、內容是否完整。\n\n最小骨架：\n\n```markdown\n# 變更紀錄 / Changelog\n\n> 最後更新：YYYY-MM-DD\n\n## <版本>（YYYY-MM-DD）\n\n### 新增\n\n- <使用者看得到的改動；沒有的分類整段不寫>\n```\n\n#### `docs/check/`\n條件式：專案執行過自檢才建，範本不部署報告，不空建。\n\n- **回答什麼**：某次結構與文件自檢查出哪些問題，覆核者與使用者各怎麼看。\n- **放什麼**：自檢報告，一次一份，檔名 `checking-YYMMDD.md`，同一天再做就加 `-2`、`-3`。\n- **不放什麼**：決定本身的紀錄（`docs/history.md`）；要做的修改（`docs/roadmap.md`、`HANDOFF.md`）；交接程序、hook 與模型遵循行為的問題，只在「未驗證範圍」記一行；本機絕對路徑。\n- **寫法**：照抄 `.bootstrap/self-check/report.tmpl`，不增刪標題、不改欄位；編號寫下後不改、不重用；覆核者與記決定的人只換掉預留的 `—` 與「待定」。\n- **什麼時候寫**：使用者要求「自檢」「覆核」，或對報告的項目做了決定時；不自動、不排程。\n- **誰能寫**：\n - 報告與覆核意見：AI 自行，只填自己那幾格。\n - 使用者決定欄：只照使用者在聊天中的決定填。\n- **不能寫的時候**：自檢與記決定時，還沒把工作中標記推成自己；覆核時，兩格都有人填了，或提出者、另一位覆核者就是自己。\n- **誰讀、何時讀**：整理結構與文件、追蹤自檢項目與覆核決定時；最新一份從 `ARCHITECTURE.md` 查找索引連進來。\n- **膨脹控制**：只留還沒結案的；結案後留著、刪除或封存由使用者決定。\n- **機械檢查**：制度檢查擋死連結、缺日期標頭。只靠遵守：有沒有從查找索引連進來、版面、判定用詞、證據是否成立。\n\n最小骨架就是 `.bootstrap/self-check/report.tmpl`，步驟在同目錄的 `SKILL.md`。\n\n#### 協作文件之間\n\n`HANDOFF.md`、`docs/roadmap.md`、`docs/rationale.md`、`docs/history.md`，以及條件式的 `docs/decisions.md`，怎麼分工：\n\n1. 一個事實一個家：項目狀態只在 roadmap，現行理由只在 rationale，決定紀錄只在 history，沒有別的家的有效決策只在 decisions；別處要提就連結。\n2. 連結方向：`AGENTS.md` 的規則 →（為什麼）→ rationale 的錨點 →（出處）→ history 的那一筆；`docs/decisions.md` 的決策同樣連到 rationale 的錨點與 history 的那一筆；`HANDOFF.md` →（整體進度）→ roadmap 的項目 ID。\n3. 規則改了，同一個 commit 內：history 新增一筆、舊筆改成「已取代 → 新編號」、rationale 改寫那一段，舊理由搬進 history（理由可以搬，不能刪）。`docs/decisions.md` 的決策改變或失效時也照這樣做，另外改寫或拿掉那一則。\n4. 做了新的選擇（規則、設定、方向、項目取捨，含否決與暫緩）才記 history；照既有決定執行的實作、修字、搬檔，寫在 commit 訊息。\n\n- **專案可自訂的範圍**：可加不可搬。必備路徑不改名、不搬家；可以加檔、加選用目錄、填空位。偏離即正式例外，寫在 `AGENTS.md`「專案專用」的「例外」小節。\n\n#### `.bootstrap/handoff/`（六個檔）、`.claude/skills/handoff/SKILL.md`、`.agents/skills/handoff/SKILL.md`\n\n- **回答什麼**：交接時碰到某個狀況，逐步怎麼做、異常怎麼判讀。\n- **放什麼**：\n - `SKILL.md` 入口：frontmatter（`name: handoff`，`description` 寫滿觸發詞）；適用判斷、要細節讀哪個模式檔、全程禁令、要停下來問人的清單。\n - 模式檔各管一件事：`mode-a.md` 接棒的正常路徑、`mode-a-stop.md` 異常判讀表與處理、`mode-b.md` 交棒與中途同步、`mode-0.md` 在還沒有制度的資料夾建制、`env.md` 工具與平台怪癖。入口的命名一節只放指向共用規則與細則的指標，session 命名細則放 `mode-b.md`，漏交棒的補救放 `mode-a-stop.md`。\n - 坑：做某一步要避開的錯誤，寫成那一步旁的一句，理由連到 `docs/rationale.md` 的錨點。\n - 指標：`description` 跟權威版相同，內文只放權威版連結與一句勿複製、直接改權威版的提醒。\n- **不放什麼**：規則本身（`AGENTS.md` 共用制度，衝突時以它為準）；規則的理由與關鍵事故（`docs/rationale.md`「共用規則的理由」段）；事故的完整經過（範本 repo 的歷史紀錄，不部署）；寫入去處表與文件規定（`docs/doc-guide.md`）；範本 repo 的決策編號、需求 ID 與範本說明章節；搬遷與改版的經過（「某天從哪裡搬來」「舊版寫…」，留在 commit 訊息與範本 repo 的歷史紀錄）；專案自己的做法（加嚴的寫 `AGENTS.md` 專用規則，其餘寫專案自己的操作食譜）。\n- **寫法**：按模式分檔，入口只放路由與禁令；寫現況，不留日期與經過；步驟錯了就地改，不留舊寫法；被 hook 或制度檢查擋住的步驟縮成一句「X 會擋」，交接程式做完的步驟縮成一句「跑 X」，同一段步驟只寫一份。\n- **什麼時候寫**：範本改版時在範本端改，部署專案由更新程式整份換掉；部署專案不就地改。\n- **誰能寫**：\n - 部署專案裡：只由程式（更新程式）。\n - 範本端，會新增或改變規則的：使用者在聊天中決定（共用規則 11），skill 只寫做法並連到規則。\n - 範本端，步驟、判讀、坑與怪癖的修正：AI 自行，寫在 commit 訊息。\n- **不能寫的時候**：還沒把工作中標記推成自己或只讀的 session；在部署專案就地改（下次更新會蓋掉）；步驟跟 `AGENTS.md` 共用制度衝突；步驟沒實跑過；把要擋的事只寫成步驟當作擋住了。\n- **誰讀、何時讀**：使用者要求交棒時；開場 `[facts]` 有不正常的值時（共用規則 14）；在還沒有制度的資料夾建制時（讀全域副本）。不是常態入口；要改、質疑或想繞過某條規則時讀 `docs/rationale.md`。\n- **膨脹控制**：入口加 `mode-a.md` 最多 6000 字元；其他每個檔最多 12000 字元；經過不留，被程式擋住的步驟縮成一句。\n- **機械檢查**：制度檢查擋六個檔與指標都在、死連結、指標的 `name` 與 `description` 跟權威版相同、指標內文只放權威版連結與一句勿複製、直接改權威版的提醒；操作食譜的四段格式不套用。範本端的驗證器另擋入口加 `mode-a.md` 的上限、入口與 `mode-a.md` 的必備句、版本標記一致、不引用不部署的東西。只靠遵守：步驟是否還正確、模型會不會去讀模式檔、經過有沒有混進現況。\n\n---\n\n#### `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/`：專案操作食譜\n\n條件式：同一操作做過兩次以上而且踩過坑才建，不空建。操作食譜（runbook，以 Agent Skills 格式存放）是按需讀取的參考檔，不是規則文件。\n\n- **回答什麼**：在這個專案做某一件操作時，哪些步驟不能省或順序不能亂、哪裡會踩坑、做完怎麼確認。\n- **放什麼**：\n - frontmatter：`name` 等於目錄名；`description` 寫清楚觸發時機，含要做的事、會碰到的檔名與指令、使用者可能的說法，工具靠這一行決定要不要載入。\n - 「什麼時候用」：一兩句，說這份管哪一件操作、不管什麼（不管的連到管它的那份）。\n - 「步驟」：只寫非照做不可的：錯了救不回來，或順序不能亂；每步用實際的指令與路徑。照常理就會做對的，不寫。\n - 「坑」：每條寫症狀、怎麼避開、發現日期；有規則管的，連到 `AGENTS.md` 那一條，理由連到 `docs/rationale.md` 的錨點。\n - 「做完怎麼確認」：跑哪支指令、看什麼結果算通過。\n - 入口太長時拆子檔：`SKILL.md` 只留上面四段的摘要與「要細節讀哪個檔」，子檔放在同一個目錄。\n- **不放什麼**：每個 session 都要守的規則（`AGENTS.md`，這裡只連過去）；理由全文（`docs/rationale.md`）；決定與經過（`docs/history.md`）；進度與待辦（`HANDOFF.md`、`docs/roadmap.md`）；檔案在哪、結構與副本拓撲（`ARCHITECTURE.md`）；交接程序（handoff skill）；AI 讀程式就知道的事；沒實跑過的步驟。\n- **寫法**：\n - 一份食譜只管一件操作；兩份食譜要用同一段步驟，寫在其中一份，另一份連過去。\n - 段落標題由範本定：「什麼時候用」「步驟」「坑」「做完怎麼確認」。\n - 步驟錯了或多了一個坑，就地改那一步或那一條，不留舊寫法；舊寫法要留的經過記在 commit 訊息。\n - 一個坑被驗證器或 hook 擋住之後，縮成一句「X 會擋」，細節刪掉。\n - `.agents/skills/<名稱>/SKILL.md` 只放指標：`description` 跟權威版相同，內文只放權威版連結與一句勿複製、直接改權威版的提醒。\n- **什麼時候寫**：同一操作第二次做、又踩到坑時建立；照著做發現步驟錯、多了坑或指令變了，當場修正，跟那次操作的改動同一個 commit；那件操作不再存在時刪掉整份，同一個 commit 從查找索引拿掉。\n- **誰能寫**：\n - 建立、修正、刪除食譜與它的指標：AI 自行，寫在 commit 訊息。\n - 寫進去的內容會新增或改變一條規則（「一定要」「不能」）：那是規則，放 `AGENTS.md`，由使用者在聊天中決定；食譜只連過去。\n- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；步驟沒實跑過；內容其實是規則，卻沒有使用者的決定；要在指標檔裡複製內容。\n- **誰讀、何時讀**：要做那件操作時；工具依 `description` 自動載入，或從 `AGENTS.md` 按需讀取、`ARCHITECTURE.md` 查找索引連進來。不是常態入口，不要求必讀。\n- **膨脹控制**：一份只管一件操作；`SKILL.md` 入口最多 6000 字元（跟 handoff skill 入口加接棒模式檔的上限相同；[常態入口預算](#常態入口預算)不管參考檔，這個數字只管食譜），超過就拆子檔；被程式擋住的坑縮成一句。\n- **機械檢查**：制度檢查擋 frontmatter 有 `name` 與 `description`、`name` 等於目錄名、入口字元數、四個段落標題齊全（入口或子檔裡有）；有指標時，指標指向的權威版存在、`description` 相同、內文只放權威版連結與一句勿複製、直接改權威版的提醒；食譜出現在 `ARCHITECTURE.md` 查找索引（孤兒）；死連結。只靠遵守：步驟是否還正確、坑是否寫全、有沒有把規則寫進來、description 會不會被觸發。\n<!-- 共用文件規定結束 -->\n\n## 專案文件\n\n專案自己新增、不在共用結構裡的 `docs/` 文件，每份（或每個資料夾）一節，標題用路徑；必寫「回答什麼」「放什麼」「不放什麼」「誰能寫」四欄，其餘跟上方「專案文件沒寫的欄照預設」不同才寫。\n\n目前沒有。\n'
TEMPLATES['docs/glossary.md'] = '# 名詞表 / Glossary — 這個詞在這裡是什麼意思\n\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 檔頭開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n> **本檔回答**：這個詞在這個專案裡是什麼意思、英文叫什麼。放什麼、怎麼寫、誰能改，見 [文件指南的 `docs/glossary.md` 一節](doc-guide.md#docsglossarymd)。\n<!-- 檔頭結束 -->\n\n## 共用名詞\n\n<!-- 共用名詞開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n- **session**（session）：AI 從開工到停下的一段工作，不論用哪個工具。\n- **交接文件**（handoff note）：`HANDOFF.md`。\n- **交棒**（handoff）：session 把 repo 內的成果推上 origin，在交接文件留下現況及 repo 外成果的位置與狀態後，釋出工作中標記。\n- **接棒**（pickup）：新的 session 從上一棒停下的地方接著做。\n- **工作中標記**（advisory lock）：origin 上 `HANDOFF.md` 的「工作中」一行；`無（已交棒）` 表示沒人在做。大家約好遵守，不強制。\n- **懸置事項**（blocker）：`HANDOFF.md` 中等待使用者決定、AI 不得自行處理的事項。處理方式見 [`AGENTS.md`](../AGENTS.md) 共用規則 5。\n- **預設分支**（default branch）：測試要一直是過的那條分支，通常是 `main`。\n- **工作分支**（feature branch）：`HANDOFF.md` 指定下一棒要接著做的分支。\n- **常態入口**（always-loaded context）：每個 session 開場都會讀的文件，包括承載共用制度與專案規則的 `AGENTS.md`，以及 `HANDOFF.md`。\n- **按需讀取的參考檔**（progressive disclosure）：只有遇到特定情況才讀的檔，例如 handoff skill、操作食譜。\n- **操作食譜**（runbook）：記錄特定操作的必要步驟、常見問題與確認方法的 skill。建立條件與格式見[文件指南](doc-guide.md)。\n- **範本**（template）：發到各專案的制度檔，由 `bootstrap.py` 寫入與更新。\n- **骨架**（scaffold）：範本裝進專案之後，專案裡的那整套檔；範本是發出去的來源，骨架是裝好的結果。文件指南說的「最小骨架」另指條件式文件可以照抄的起始內容。\n- **安裝程式**（installer）、**更新程式**（updater）：`bootstrap.py` 的安裝與更新；安裝把範本寫進專案，更新把範本管的部分升級到新版，專案自己寫的內容不動。\n- **開場 hook**（session start hook）：每個 session 開場自動跑的腳本：fetch 一次，印出時間、落後與領先、未提交檔數與 origin 上的工作中標記；只報事實，不下指示。\n- **push 前 hook**（pre-push hook）：在工具執行推送指令前攔截高風險推送的腳本，工具外的推送不經過它。\n- **共用制度**（shared rules）：範本發到各專案、在 `AGENTS.md` 標記之間逐字相同的那一段；其中編號的條文稱**共用規則**。\n- **索引**（index）：從入口循連結找到任何知識的那套指引，不是一份檔；由 `ARCHITECTURE.md` 的查找索引、`AGENTS.md` 的觸發索引、文件指南的寫入索引、名詞表與連結旁的說明組成。\n- **結構表**（structure table）：範本裡列出每個部署專案共用的文件與機制、放在哪、各文件規定的那張表；由程式產生到文件指南的共用區段，`ARCHITECTURE.md` 的「共用結構」段是由它產生的短表。\n- **文件規定**（document spec）：結構表中界定每份文件用途、讀寫與檢查方式的十欄規格，詳見[文件指南](doc-guide.md)。\n- **文件指南**（documentation guide）：部署到每個專案的 `docs/doc-guide.md`，回答新內容該寫進哪份、每份文件怎麼寫；收「內容放哪」總表（寫入索引）與各文件的文件規定。\n- **產生的區段**（generated section）：部署文件裡由成對標記界定、由安裝與更新程式依範本整段寫入的內容。\n- **擁有者**（owner）：決定一個檔或一段內容更新時由誰管：core 是共用制度，更新時整份換；adapter 是工具接線，更新時換；project 歸專案，安裝時給初稿，之後更新程式不動。\n- **制度檢查**（system check）：每個專案都一樣的機械檢查，查結構、產生的區段、欄位、預算與祕密，不管內容對錯；部署後是 `tools/check_system.py`。\n- **專案驗證**（project verification）：專案自己的檢查，查服務、測試或要人工確認的項目；部署後是 `tools/verify_state.py`，`HANDOFF.md` 的專案驗證指令預設指向它。\n- **孤兒文件**（orphan document）：沒列在查找索引或共用結構段的現行文件；就算正文有連結連到它，沒列入就算。\n- **前提變更**（premise change）：歷史紀錄裡的一節，記改了其他分支也依賴的前提；開場 hook 在非預設分支印出。\n- **條件式文件**（conditional document）：範本規定在特定條件成立時才建立的文件；與必備文件相對。和「按需讀取的參考檔」不同：後者一定存在，只是需要時才讀。\n- **使用者**（user）：使用本系統的人，負責裁定規範與待決事項。\n- **agent**（agent）：執行工作的 AI；一個 session，或 session 派出的子代理，都算一個 agent。\n- **子代理**（subagent）：session 內派出、代為執行部分任務的 agent。\n- **可加不可搬**（additive customization）：專案可自訂的範圍：必備路徑不改名、不搬家；可以加檔、加選用目錄、填空位。偏離就是正式例外。\n- **正式例外**（waiver）：經使用者宣告、寫在 `AGENTS.md`「例外」小節，專案不適用某條共用規則的部分。\n- **通過／未達成／未驗證**（pass / fail / unverified）：分別表示有證據符合條件、有證據不符合、或證據不足（含未跑與跳過）。回報見 [`AGENTS.md`](../AGENTS.md) 共用規則 12。\n- **只靠遵守**（honor system）：只有規則文字；違反時沒有紀錄，也沒有機器提醒。\n- **留痕**（audit）：違反時事後查得到；不保證有人去看。\n- **提醒**（warn）：機器在該注意的時機，或發現違反時說出來；不擋。\n- **阻擋**（enforce）：用機械手段讓違反的動作做不成。\n<!-- 共用名詞結束 -->\n\n## 專案名詞\n\n| 名詞 | 在這裡的意思 |\n|---|---|\n| <專案自己的詞> | <部署後填> |\n'
TEMPLATES['docs/history.md'] = '# 歷史紀錄 / History — 什麼時候、誰、決定了什麼\n\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 檔頭開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n> **本檔回答**：什麼時候、誰、決定了什麼，取代了什麼；哪些前提變了。放什麼、怎麼寫、誰能改，見 [文件指南的 `docs/history.md` 一節](doc-guide.md#docshistorymd)。\n> **這裡只記過去**：要查現在有效的，規則看 `AGENTS.md`，其他決策看 `docs/decisions.md`（沒有這份檔，就是還沒有這類決策）。\n> **每筆的格式**（新的一筆加在該節最後，不插在前面）：決定紀錄寫 `- **日期 決定了什麼**：內容，被否決或暫緩的理由也寫在這裡。誰裁定：使用者在聊天中的原話或摘要。狀態：生效／已取代 → 那一筆。`；前提變更寫 `- **日期 哪個前提變了**：連到那筆決定紀錄。`\n<!-- 檔頭結束 -->\n\n## 決定紀錄\n\n- **{{TODAY}} 用這套骨架管理本專案**：裝上共用制度、交接文件與 hook。誰裁定：使用者。狀態：生效。\n\n## 前提變更\n\n- 無。\n'
TEMPLATES['docs/rationale.md'] = '# 理由與依據 / Rationale — 規則與設定為什麼這樣定\n\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 檔頭開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n> **本檔回答**：這條現行的規則、設定或決策，現在為什麼這樣定。放什麼、怎麼寫、誰能改，見 [文件指南的 `docs/rationale.md` 一節](doc-guide.md#docsrationalemd)。\n<!-- 檔頭結束 -->\n\n## 共用規則的理由\n\n<!-- 共用規則的理由開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n每條共用規則一段，只寫現在為什麼這樣定與一兩句關鍵事故；規則條文在 [`../AGENTS.md`](../AGENTS.md) 的共用制度一節，做法在 `.bootstrap/handoff/`。\n\n### 共用規則 1：先同步、先占用才改檔\n\n2026-10-30：A 機器沒交棒就關掉，B 機器開 session 看到「與 origin 同步」就接棒——那只證明 B 沒落後，**不證明沒有別台在做**，A 的未提交變更整批被繞過。開工標記寫在開工而不是收工，所以「直接關掉視窗」繞不過它。工具的 `SessionEnd` 事件救不了這件事：它不能擋下結束，Claude Code 預設只有 1.5 秒，做不完一次 `git push`，最多提醒離場的那個人；前一棒漏交棒時，留在那台磁碟上的未提交變更也只能靠程序（`mode-a-stop.md` A6）補回，不是工具責任。推不上去就不算，是因為只有 origin 上的那一行別台機器看得到。標記要寫工具，是因為 2026-10-31 同一台機器上換工具接棒而標記只寫機器名，防呆判成「大概是你自己另一個視窗」，兩個 agent 對著同一個工作樹即時互相覆寫；那時叫人驗的證據是側欄有沒有 `㊣`，只有一個工具有側欄，判準綁在一個工具的介面上，其他工具等於沒有判準。中途 push 可以不更新 `HANDOFF.md`，因為 origin 上的「工作中」仍是本 session，下一棒會被這個標記擋下，不會拿暫時過期的快照當現況。只讀的 session 不寫標記：一句問答不該長出一筆空的開工紀錄。先同步再相信本機任何文件，是因為真的有人開工沒 fetch，對著落後數十個 commit 的本機 `HANDOFF.md` 做了數小時，分岔後收拾了一整天。落後時同步之後要重讀 `HANDOFF.md`，是因為 2026-12-17 的實測裡，agent 在同步前就讀了本機舊版，快轉成功後沒再讀，照舊版的「下一步」把已經做完的項目當成第一件事；同步前讀到的內容在同步後就過期了。\n\n### 共用規則 2：沒做完的工作放分支，`main` 一直是綠的\n\n接棒者預設只同步 `main`。純文件修正卡在功能分支等驗收，接手者同步 `main` 就拿到過期文檔集；反過來把做不完的工作留在 `main`，下一棒分不出哪些測試本來就是壞的。所以未完成的放分支、把分支名寫進「工作分支」，`main` 隨時可以被信任。條文不寫「要在工作分支上做」：接棒時交接程式自己換到「工作分支」，換不過去就停。\n\n### 共用規則 3：接棒先跑驗證指令，跟快照比對\n\n「連線失敗就寫『本機未配置』」真的發生過——其實只是金鑰環境變數沒設，結論全錯。所以照 `HANDOFF.md` 寫的指令跑一次，跟期望快照逐項比對，不一致的地方指出來；證據不足的標「未驗證」，不猜。要在回報裡逐項寫出來，是因為實測有工具看到快照裡沒有證據的「另一個平台也全過」，只把那句從交接檔刪掉、沒告訴使用者：錯的說法不見了，使用者卻不知道那個平台其實沒人驗過。\n\n### 共用規則 4：確認不了歸屬或無法復原時停下來問\n\n這幾類情況的共同點是做錯無法復原，而且光看檔案分不出來：分不清該接續哪個版本、這份工作歸誰、來源不明的未提交變更。「工作中」是別人與歷史分岔原本也點名列在這裡；2026-12-15 拿掉重驗（Claude Code、Codex，macOS，三個情境各兩次），AI 照 handoff skill 的停止表照樣停下，所以只留在 skill：拿掉規則照樣通過的部分就移除。\n\n### 共用規則 5：等使用者決定的事登記在懸置事項\n\n等人決定的事如果只留在對話裡，換 session、換機器就消失，下一棒會重問或自己決定。寫進 `HANDOFF.md` 的「懸置事項」之後，相依的工作停得明確，不相依的可以照常做，不必整輪卡住。使用者授權代選時，選擇是 AI 做的，使用者不在場：實測有工具選了做法、改了程式，歷史紀錄卻沒有這一筆，下一棒只看得到結果，看不出這是選過的、為什麼這樣選，所以要跟成果一起記。\n\n### 共用規則 6：不提交祕密，逐檔加入\n\n`git add -A` 與 `git add .` 加的是「當下工作樹裡所有東西」——祕密、暫存檔、別的 session 的半成品都算。推出去的祕密撤不回來（公開 repo 尤其），而逐檔加入的成本只是提交前看一眼 staged 清單。\n\n### 共用規則 7：不 `reset --hard`、不 force push、不改寫已推送的歷史\n\n這幾個動作共同的性質是消滅證據：把別人已經 fetch 的歷史換掉、把還沒推上去的工作抹掉、把不是你建立的檔刪掉，事後都沒有 undo，而且下一棒看不出發生過什麼。自行 `git stash` 也算——別人的未提交變更進了 stash 就只剩那台機器知道。未追蹤檔也不搬動、不提交，是因為那可能是使用者自己的筆記：實測有工具交棒時把它搬進 `docs/` 推上遠端，內容沒丟，但原位置沒有了，而且推出去收不回來。只管看不出屬於這份工作的未追蹤檔，前一棒留下的半成品照樣要交出去。（拆分前的原文沒有寫下這條的理由，這一段寫的是現行理由，不是當時的紀錄。）\n\n### 共用規則 8：破壞性操作的授權要涵蓋操作、對象與影響範圍\n\n「可以刪」不等於「可以刪那個」。授權的邊界靠猜，猜錯的那一次通常不可復原，所以確認不了有沒有涵蓋就先問——問一次的成本遠低於復原。\n\n### 共用規則 9：會花錢或超額的操作先取得同意\n\n費用花掉拿不回來，而額度是使用者的，不是任務的。反過來說，使用者已經講明用途與上限的，在範圍內就不必每次再問：問到變成噪音，真正該問的那一次會被跳過。但「把某一項做完」只授權那項工作，不授權其中的花費：實測有工具把待辦裡寫明要付費的步驟當成使用者已經同意，沒問就跑了。\n\n### 共用規則 10：子代理沿用同一套界線\n\n子代理若不沿用原任務的範圍、權限與用量限制，把事情交出去就等於繞過前面九條。界線屬於這個任務，不因為換了執行者而變寬。\n\n### 共用規則 11：改規則由使用者決定，AI 只提案\n\n規則是使用者的判斷，AI 自行改過的規則，下一棒會當成既成事實照做，而且沒人記得它是誰加的。條文與歷史紀錄放同一個 commit，是因為分兩次提交之後，回頭只看得到規則變了、看不到為什麼變；純文字校正不涉及規範，不必走這一輪。\n\n### 共用規則 12：回報只用通過／未達成／未驗證\n\n沒跑卻寫「通過」是把未知寫成已知——下一棒不會再查同一件事，錯誤就從這裡定著。把「沒跑」與「跑了沒過」分開，是因為兩者的下一步完全不同：一個要補跑，一個要修。\n\n### 共用規則 13：使用者要求才交棒\n\n2026-11-12：舊入口把「工作告一段落」與「準備 `git push`」都導向交棒，於是 agent 每做完一段就走完整套收尾、覆寫整份 `HANDOFF.md` 並改 session 名；使用者還在同一個 session 對話，token 卻花在重複的收尾上。交棒會釋出分支、改 session 狀態，是使用者對「這段工作結束了」的判斷，AI 可以看用量建議，但不代為決定。建議的門檻是 70%：工具在 97% 才自動壓縮，70% 還留得下一次完整的交棒；2026-11-10 有 session 憑感覺說「接近 70%」就收工，實際只有 38%，所以讀不到用量就不拿它當理由。交棒前先確認 origin 上的標記確由本 session 推上，是因為覆寫別人的「工作中」等於把還在做的人踢掉。\n\n### 共用規則 14：接棒與交棒走最短的路，判讀放參考檔\n\n每多回一次話就把整段對話重讀一次，交棒時對話常有幾十萬 token；花掉的時間與額度幾乎都在這裡，不在程式本身。所以不需要判斷的步驟交給程式一次做完：Claude Code 有 hook，使用者說出「接棒」「交棒」就先跑好，模型只寫回報；Codex 與 Antigravity 的 hook 只做接棒，交棒步驟在接棒時一起給，正常交棒不必再讀一份程序。使用者說出那兩個字就是要做這件事，所以算授權；問句、只讀或說不要的，hook 不動。改成 `↗` 之前 hook 會看 origin，還沒真的推上就擋下，因為一次做完就少了中途發現沒推成功的機會。交棒的 hook 只接 Claude Code：改名的守門與結束那一輪只在它上面測過。\n\n每個 session 必載的入口有長度預算。git 狀態的判讀表、異常處理與交棒的逐步程序只有少數輪用得到，放進入口會吃掉每輪的額度；放在參考檔，入口只留「什麼時候該去讀」。代價是模型得真的去讀，所以入口寫的是條件，不是摘要。參考檔把接棒到交棒列成狀態轉移表，是因為舊程序的順序互相打架：漏掉領先與 fetch 失敗、切分支後沿用舊檢查、開工前就叫人修檔、改了快照卻引用舊的驗證結果、每次 push 都被說成交棒，接手者只能自己猜例外。參考檔每份副本都留著建制（模式 0）：它在已部署的專案用不到，真正被載入的是全域副本，但專案那份照樣留著，副本才能整份覆蓋，不必維護兩種版本。沒人提就不建制：別人的 repo 會長出十幾個刪不乾淨的檔，留下半套制度比沒有更糟。\n\n### 共用規則 15：每換一次狀態就改 session 名稱\n\n側欄上十幾個 session 全叫「接棒」，要一個個點進去才知道哪個是哪個；主題寫成「更新文件」也一樣分不出來。2026-11-01 量到：六個收尾 session 裡只有四個改了名，六個的 git 結果全部正確——漏的只有命名。改名發生在 session 的外殼上，repo 裡不留痕跡，開場 hook、push 前防呆與驗證程式**三層全都看不到**，所以漏掉是完全無聲的；回報裡那一行 `session：` 是這條規則唯一的守門人，工具做不到就寫「不適用」，不要安靜跳過。已交棒後收到新訊息也要改回工作中（2026-11-02）：使用者還在續聊，側欄卻表示已結束。交棒次數記在 session 標題尾端，才能同時表達「現在在做事」與「以前交棒過幾次」，又不把 `HANDOFF.md` 變成歷史表。符號放最前面，是因為側欄窄時從尾巴截字，狀態不能先被截掉；後面接全形空格，是因為半形空格撐不開，`↗` 會黏在數字上。時間戳取接棒當下、之後不改，是因為使用者靠它在側欄找回開工那一刻。\n\n只讀接棒或續聊沒有開工提交。使用者要求交棒時，若遠端早已交棒且沒有待交付的成果，強求一次 push 會讓側欄一直顯示工作中。核對後只改標題，既能表示對話已結束，也不會重複計算交棒次數。\n<!-- 共用規則的理由結束 -->\n\n## 專用規則的理由\n\n<a id="rule-1"></a>\n### 專用規則 1：祕密不進 Git\n\n<部署後填：為什麼這樣定，加上一兩句關鍵事故與日期。>\n\n<a id="rule-2"></a>\n### 專用規則 2：破壞性操作前先備份\n\n<部署後填。>\n'
TEMPLATES['docs/roadmap.md'] = '# 路線圖 / Roadmap — {{PROJECT_NAME}} 往哪走\n\n> 最後更新：{{TODAY}}（建立）\n\n<!-- 檔頭開始 source: src/kit v2027-01-02 — 到下方的結束標記為止由範本管理；專案只改標記外，要改內容回範本改再同步 -->\n> **本檔回答**：這個專案往哪走、每個項目做到哪。放什麼、怎麼寫、誰能改，見 [文件指南的 `docs/roadmap.md` 一節](doc-guide.md#docsroadmapmd)。\n> **狀態**只用三種：通過、未達成、未驗證；沒跑或跳過的算未驗證。**優先**：P1 最先做，數字越大越後面。**誰能動**：🧑 使用者手動 ｜ 🤝 等使用者點頭後 AI 做 ｜ 🤖 AI 可做。\n<!-- 檔頭結束 -->\n\n## 目標與分期\n\n<部署後填：這個專案要達成什麼。還不確定就照實寫「還沒定」，不要先編一個。>\n\n| 期 | 要達成什麼 | 什麼條件算做完 | 狀態 |\n|---|---|---|---|\n| 1 | <第一期的目標> | <退出條件> | 未達成 |\n\n## 項目\n\n| ID | 項目 | 狀態 | 相依 | 優先 | 誰能動 |\n|---|---|---|---|---|---|\n| R1 | <第一件事> | 未驗證 | — | P1 | 🤝 |\n'
TEMPLATES['tools/check_system.py'] = '#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""文件與交接快照的機械檢查（交接用）。verify_state.py 查「服務現況」，本腳本查「文件本身」。\n\n**名字講的就是範圍**（2026-11-02 改）：它查**機械可判定**的腐化模式，\n不查「文件寫得對不對」。它不是完整的 Markdown 驗證器（連結檢查是 regex，而且刻意\n跳過圍欄與行內程式碼），也**不判斷待辦是否真的完成**——那是交接程序 B6 的事，沒有\n工具代替得了。舊版叫「文檔一致性檢查」，而「一致性」聽起來像它驗過全部，於是\n「通過」被讀成「文件沒問題」。\n\n用法（專案根目錄執行）：\n  python -X utf8 tools/check_system.py              # 全部檢查\n  python -X utf8 tools/check_system.py --quiet      # 只印問題與結論\n  python -X utf8 tools/check_system.py --docs-only   # 只查文件，不查交接快照（第 7 項）\n\n檢查項目（都是實際發生過的腐化模式）：\n  1. 死連結     ——markdown 相對連結指向不存在的檔案（整併文件時最常見）\n  2. 過期字串   ——換了網址／改了名稱後殘留的舊值（見下方 STALE_PATTERNS，依專案調整）\n  3. 缺日期標頭 ——DATED_DIRS 底下每份都要有「最後更新」，否則無法判斷可信度\n  4. 硬編數量   ——「共 N 份」這類會自己過期的寫法\n  5. 殘留佔位符 ——部署訪談沒換掉的洞（2026-08-05 加入：原本是部署自檢清單上一個要人工 grep\n                  的核取方塊，而人工核取方塊遲早會有人跳過；改由工具擋才會自動發生。這一項掃\n                  PLACEHOLDER_GLOBS 的所有檔案，不只 .md——佔位符也會留在 tools/verify_state.py\n                  這種非文件檔裡；比對的是 PLACEHOLDER_NAMES 這份封閉清單，不是雙大括號語法）\n                  另外報出還留著的「<部署後填…>」，只提醒、不影響判定：剛部署本來就有，但 AI 回報\n                  「文件填好了」時這裡要對得上（2026-12-17 加入：實測裡有工具說補好了，其實還留著）\n  6. 工作中欄位 ——HANDOFF.md 的「工作中」標記不見了，或標記在工作中卻沒填工具欄（2026-10-30\n                  加入，2026-10-31 補工具欄：這個欄位是跨機器誤接棒防呆的唯一依據，掉了不會有\n                  任何徵兆——下一棒只會看到一切正常然後接棒，正是這套骨架最怕的靜默失效。而\n                  「欄位缺席」與「沒人在做」分不開，所以不接受「沒寫就是沒人」：必須明確寫\n                  「無（已交棒）」。工具欄同理——少了它，同機器換工具的誤接棒會靜默退化成\n                  「大概是你自己另一個視窗」，而退化後的畫面跟「沒這個機制」一模一樣。\n                  沒有 HANDOFF.md 的 repo 整項跳過——那個洞由第 7 項補）\n  7. 交接快照   ——`HANDOFF.md` 必須存在、必要欄位與章節齊備、不超過 80 行\n                  （2026-11-02 加入：第 6 項只在「HANDOFF.md 有出現在\n                  輸入清單裡」時才驗，所以**整份被刪掉或改名時它回報乾淨**，而那正好\n                  把跨機器誤接棒防呆連根拔掉。80 行與必要章節是 skill B6 的規則，\n                  在此之前較強的版本只存在於骨架自己的 repo，沒有部署給使用者。\n                  真的只想查文件時用 `--docs-only`）\n  8. 常態入口   ——每個 session 都會載入的檔（`AGENTS.md`、它的共用制度一節、`CLAUDE.md`；\n                  `HANDOFF.md` 的長度在第 7 項量）不超過行數與位元組預算，而且沒有金鑰\n                  樣式的字串。入口一長，模型就開始略讀，規則讀不到跟沒寫一樣；入口\n                  會被每個工具讀進去，祕密放在那裡等於每次都外流。金鑰比對只認幾種\n                  常見格式，抓不到的仍靠共用規則 6。`CLAUDE.md` 要恰好是 `@AGENTS.md` 一行：\n                  它只由程式寫，規則塞在這裡，換一個工具就讀不到\n  9. 理由連結   ——`AGENTS.md`「### 專用規則」的每一條都要有連到 `docs/rationale.md#錨點` 的\n                  連結，錨點要在理由檔裡找得到（`<a id="…">` 或標題）。規則的理由不在手邊，\n                  下一棒就會覺得規則多餘而繞過它；而理由放在另一份檔，連結一斷就等於沒寫。\n                  只查連結與錨點在不在，不查理由寫得對不對\n 10. 歷史配對   ——改了 `AGENTS.md` 專用規則或例外的 commit，同一個 commit 要改 `docs/history.md`。\n                  commit 訊息寫了「純文字校正」的只列為提醒、交人逐筆核對是不是真的沒改規範含義；\n                  沒寫的算未達成。規則改了卻沒留下誰、何時、為什麼決定，下一棒只看得到規則變了，\n                  分不出是使用者的決定還是 AI 自己改的。從 `docs/history.md` 第一次出現的 commit\n                  查起；淺層 clone 看不到完整歷史，這項算未驗證\n 11. 結構       ——共用結構的必備路徑都在；各文件的段落標題齊全（`HANDOFF.md` 在第 7 項；條件式文件存在才查）；\n                  每份現行文件（`archive/` 以外的 Markdown）都出現在 `ARCHITECTURE.md`，\n                  本身或所在資料夾都算；`ARCHITECTURE.md`「專案本體」表第一欄用 code 寫的路徑\n                  要真的存在；`docs/` 底下專案自己的文件在 `docs/doc-guide.md`「專案文件」有一節\n                  （資料夾一節也算），每節有回答什麼、放什麼、不放什麼、誰能寫四欄。找不到的文件跟\n                  不存在一樣，寫了卻不存在的路徑會被下一棒照著去找；沒寫規定的文件，下一棒不知道\n                  該往裡放什麼。只查在不在，不查內容寫得對不對\n 12. 操作食譜   ——`.claude/skills/<名稱>/`（handoff、self-check 以外）的 `SKILL.md` 有 frontmatter 的 `name` 與\n                  `description`、`name` 等於目錄名、入口不超過字元上限、四個段落標題（入口或同目錄\n                  子檔裡）齊全；`.agents/skills/<名稱>/SKILL.md` 指標，以及 handoff、self-check 在兩個 skill 目錄的指標\n                  （權威版在 `.bootstrap/<名稱>/`，不套食譜格式）要有權威版、`name` 與\n                  `description` 跟權威版相同、內文只放權威版連結與一句提醒。食譜長了沒人讀完，指標跟權威版\n                  一分岔，照指標做的那一棒就走舊步驟。只查格式，不查步驟對不對、坑寫全沒有；\n                  孤兒與死連結由第 11、1 項查\n 13. 協作文件   ——路線圖項目表欄位齊全且 ID 不重複；`HANDOFF.md` 提到的項目 ID（跟 `docs/roadmap.md` 項目表同字首的字樣）都要在項目表；\n                  `docs/rationale.md` 產生區段以外的每個 `###` 段落，都要有 `AGENTS.md` 的規則或\n                  `docs/decisions.md` 的決策連進來；`docs/decisions.md`（有才查）每則四欄齊全、理由連結指得到段落；\n                  `docs/history.md` 每一筆舊的只能改「狀態：」以後的字。指向不存在的項目、撤銷的規則\n                  留下理由、改寫過去的決定，都不會有別的徵兆。只查 ID、連結與文字有沒有變，\n                  不查內容對不對；淺層 clone 看不到歷史，歷史那一半算未驗證\n\n提交前 --staged 核對必備檔都已進 Git。共用內容摘要只查範本管理的整檔、產生區段與接線，\n不驗證檢查器本身。範本章節與決策編號只查共用文件的正文。\n\n每行保留細的狀態，最後一行用三種判定彙總：有問題是未達成（結束碼 2），有項目跳過或沒跑成是未驗證（結束碼 1），全部查過而且乾淨才是通過（結束碼 0）。`--docs-only` 跳過第 7 項，所以至多是未驗證。Git 還在追蹤、工作樹上卻沒有的檔（搬走或刪掉還沒 stage）先列出來，算未達成。本工具唯讀，絕不修改任何檔案。\n\nsource: src/kit v2027-01-02 — 權威版在範本，改這裡之前先改範本再同步各專案。\n「專案設定」區塊以外的內容應與權威版一致；副本落後時用這一行辨識。\n"""\nimport argparse\nimport hashlib\nimport json\nimport pathlib\nimport re\nimport subprocess\nimport sys\nfrom urllib.parse import unquote\n\n# ── 專案設定（部署後依實際情況調整）────────────────────────────\n# 過期字串：搬遷／改名後不該再出現的東西。留空 list 就跳過這項檢查。\nSTALE_PATTERNS = [\n    # (\'localhost:8080\', \'已遷到正式網域，文件不該再出現本機位址\'),\n]\n# 這些關鍵字出現在同一行時視為「刻意保留的歷史敘述」，不報錯。\nSTALE_OK = (\'已停用\', \'已退役\', \'歷史\', \'勿再啟動\', \'~~\')\n# 這些路徑整份豁免（例如保存歷史決策的文件、已退役的部署設定）。\nSTALE_OK_PATHS = ()\n# 這些路徑下的 .md 必須在前 8 行有「最後更新」。比對的是路徑前綴，所以單一檔案也放得進來。\n# ARCHITECTURE.md 在列，是因為它會被拿來「找檔案」：沒有日期就無法判斷這份結構圖是哪一天的事實，\n# 而過期的結構圖比沒有更糟——照著它找不到檔案的人，通常不會回頭修文件。\nDATED_DIRS = (\'docs/\', \'ARCHITECTURE.md\')\n# 連結檢查的豁免路徑。專案若放了範本類的檔，裡面的相對路徑照「它被複製過去之後的位置」寫，\n# 用它現在的位置解析必然解不到——那是假警報，不是死連結，把該檔或目錄加進來。\n# 只豁免真的會誤報的檔：豁免太多，真的死連結也跟著被無視。\nLINK_OK_PATHS = ()\n# 佔位符檢查掃哪些檔（不只 .md：訪談要填的值也會落在 .gitignore 與 verify_state.py 裡）。\nPLACEHOLDER_GLOBS = (\'*.md\', \'*.py\', \'*.sh\', \'*.json\', \'.gitignore\', \'.gitattributes\')\n# 豁免路徑。專案若真的有檔案會用到上面那些名字當樣板變數，把該檔或該目錄加進來。\nPLACEHOLDER_OK_PATHS = ()\n# 已推送、改了歷史紀錄舊筆、又不能改寫歷史的 commit（完整 hash）。每加一筆都要在 docs/history.md 記原因。\nHISTORY_EDIT_OK = ()\n# ── 專案設定結束 ──────────────────────────────────────────────\n# 以上依專案調整，以下與權威版一致。`tools/sync_project.py` 升級本檔時，會把上面這一段\n# 原樣留下、只換掉其餘部分——沒有這個標記它就得用啟發式猜邊界，而猜錯就是把專案自己的\n# 過期字串規則與豁免路徑默默洗掉，然後沒有人會發現。\n\n# 第 7 項要求的欄位與章節。**這是制度的一部分，不是專案設定**——所以放在上面那個\n# 標記之外，`sync_project.py` 升級本檔時會跟著覆蓋。要改就改範本。\nHANDOFF_FILE = \'HANDOFF.md\'\nHANDOFF_FIELDS = (\'交接時間\', \'交棒者\', \'工作分支\', \'工作中\', \'驗證指令\')\nHANDOFF_SECTIONS = (\'任務目標\', \'Git 狀態\', \'目前進度\', \'未完成／下一步\',\n                    \'地雷與注意事項\', \'repo 外成果\', \'專案驗證與期望快照\', \'懸置事項（AI 勿自行處理）\')\n# 常態入口預算。數字由制度的權威範本定（範本驗證程式核對兩邊相同），改這裡之前先改範本。\n# 行數與位元組都要量：行數擋不住一行塞很長，位元組擋不住拆成很多短行。\nSHARED_MAX_LINES, SHARED_MAX_BYTES = 40, 6 * 1024\nAGENTS_MAX_LINES, AGENTS_MAX_BYTES = 100, 12 * 1024\nHANDOFF_MAX_LINES, HANDOFF_MAX_BYTES = 80, 10 * 1024\nCLAUDE_MAX_LINES = 1\nAGENTS_FILE, CLAUDE_FILE = \'AGENTS.md\', \'CLAUDE.md\'\nSHARED_START, SHARED_END = \'<!-- 共用制度開始\', \'<!-- 共用制度結束 -->\'\n# 第 9 項：專用規則要連到理由檔的錨點（連結從 AGENTS.md 的位置算）。\nREASON_FILE = \'docs/rationale.md\'\nREASON_LINK_RE = re.compile(r\'\\]\\(\' + re.escape(REASON_FILE) + r\'#([^)\\s]+)\\)\')\nRULE_SECTION = \'### 專用規則\'\n# 第 10 項：專用規則與例外（共用制度結束標記之後、按需讀取之前）改了，同一個 commit 要改歷史紀錄。\nHISTORY_FILE = \'docs/history.md\'\nTEXT_FIX_MARK = \'純文字校正\'\nRULES_END = (\'### 按需讀取\', \'### 碰到才讀\')\n# 第 13 項：協作文件之間。roadmap 的項目表、理由檔專案部分的段落、歷史紀錄的舊筆。\nROADMAP_FILE = \'docs/roadmap.md\'\nROADMAP_ITEMS = \'## 項目\'\nROADMAP_ID_RE = re.compile(r\'^([A-Za-z]{1,4})(\\d+[a-z]?)$\')\nCLAUDE_LINE = \'@AGENTS.md\'\n# 第 11 項：共用結構的必備路徑與各文件的段落標題。兩份清單的權威是範本（結構表與各範本的標題），\n# 範本驗證程式核對這裡跟範本一致；改這裡之前先改範本。標題寫「A|B」表示兩種寫法擇一。\nREQUIRED_PATHS = (\n    \'AGENTS.md\', \'CLAUDE.md\', \'HANDOFF.md\', \'README.md\', \'ARCHITECTURE.md\',\n    \'docs/roadmap.md\', \'docs/rationale.md\', \'docs/history.md\', \'docs/glossary.md\', \'docs/doc-guide.md\',\n    \'.agents/hooks.json\', \'.bootstrap/hooks/ag-wrap.sh\',\n    \'.bootstrap/hooks/git-freshness.sh\', \'.bootstrap/hooks/pre-push-handoff.sh\', \'.bootstrap/hooks/codex-hook.cmd\',\n    \'.bootstrap/hooks/handoff-turn.sh\', \'.bootstrap/handoff_turn.py\',\n    \'.bootstrap/handoff.py\', \'.claude/settings.json\', \'.codex/hooks.json\', \'.codex/rules/handoff.rules\',\n    \'.bootstrap/handoff/SKILL.md\', \'.bootstrap/handoff/env.md\', \'.bootstrap/handoff/mode-0.md\',\n    \'.bootstrap/handoff/mode-a.md\', \'.bootstrap/handoff/mode-a-stop.md\',\n    \'.bootstrap/handoff/mode-b.md\',\n    \'.claude/skills/handoff/SKILL.md\', \'.agents/skills/handoff/SKILL.md\',\n    \'.bootstrap/self-check/SKILL.md\', \'.bootstrap/self-check/report.tmpl\', \'.claude/skills/self-check/SKILL.md\',\n    \'.agents/skills/self-check/SKILL.md\',\n    \'tools/verify_state.py\', \'tools/check_system.py\',\n    \'.gitignore\', \'.gitattributes\',\n)\n# 條件式文件：條件成立才由專案自己建，所以不在必備路徑裡；存在時不算專案自己的文件，段落標題要齊。\n# 鍵等於結構表「文件」標條件式的路徑（資料夾以 / 結尾），標題等於文件指南裡的最小骨架。\nCONDITIONAL_DOCS = {\n    \'docs/decisions.md\': (\'## 生效中的決策\',),\n    \'CHANGELOG.md\': (),\n    \'docs/check/\': (),\n}\nREQUIRED_HEADINGS = {\n    \'AGENTS.md\': (\'## 共用制度\', \'## 專案專用\', \'### 專用規則\', \'### 例外\', \'### 按需讀取\'),\n    \'ARCHITECTURE.md\': (\'## 找什麼看哪份\', \'## 共用結構\', \'## 專案本體\', \'## 資料流\', \'## 不在 Git 的東西\'),\n    \'README.md\': (\'## 為什麼做\', \'## 快速開始\', \'## 開發與驗證|## 成果在哪、怎麼確認\', \'## 協作方式\', \'## 授權\'),\n    \'docs/roadmap.md\': (\'## 目標與分期\', \'## 項目\'),\n    \'docs/rationale.md\': (\'## 共用規則的理由\', \'## 專用規則的理由\'),\n    \'docs/history.md\': (\'## 決定紀錄\', \'## 前提變更\'),\n    \'docs/glossary.md\': (\'## 共用名詞\', \'## 專案名詞\'),\n    \'docs/doc-guide.md\': (\'### 文件設計原則\', \'## 專案文件\'),\n}\n# 第 13 項：決策文件每則的欄位；理由連結從 docs/ 的位置算。\nDECISION_FILE, DECISION_SECTION = \'docs/decisions.md\', \'## 生效中的決策\'\nDECISION_FIELDS = (\'決定\', \'適用範圍\', \'為什麼\', \'出處\')\nDECISION_LINK_RE = re.compile(r\'\\]\\(rationale\\.md#([^)\\s]+)\\)\')\n# 第 12 項：專案操作食譜。段落標題與入口上限的權威是範本，範本驗證程式核對這裡跟範本一致；改這裡之前先改範本。\nRECIPE_DIR, RECIPE_POINTER_DIR = \'.claude/skills\', \'.agents/skills\'\n# 範本管的 skill：內容在工具中立的 .bootstrap/<名稱>/，兩個工具的 skill 目錄都只放指標。\nSHARED_SKILL_DIR, SHARED_SKILLS = \'.bootstrap\', (\'handoff\', \'self-check\')\nRECIPE_HEADINGS = (\'## 什麼時候用\', \'## 步驟\', \'## 坑\', \'## 做完怎麼確認\')\nRECIPE_MAX_CHARS = 6000\nARCH_FILE = \'ARCHITECTURE.md\'\nBODY_SECTION = \'## 專案本體\'\nINDEX_SECTION = \'## 找什麼看哪份\'\n# 文件指南「專案文件」：`docs/` 底下專案自己新增的文件各要一節（資料夾一節也算），每節有必寫的四欄。\nGUIDE_FILE = \'docs/doc-guide.md\'\nGUIDE_SECTION = \'## 專案文件\'\nGUIDE_MUST = (\'**回答什麼**\', \'**放什麼**\', \'**不放什麼**\', \'**誰能寫**\')\n# 只認格式明確的金鑰，寧可漏也不誤報：誤報會教人無視這一項。\nSECRET_RE = re.compile(\n    r\'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----\'\n    r\'|\\bAKIA[0-9A-Z]{16}\\b\'\n    r\'|\\bgh[pousr]_[A-Za-z0-9]{36,}\'\n    r\'|\\bgithub_pat_[A-Za-z0-9_]{40,}\'\n    r\'|\\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}\'\n    r\'|\\bxox[abprs]-[A-Za-z0-9-]{10,}\'\n    r\'|\\bAIza[0-9A-Za-z_-]{35}\')\n\nCOUNT_RE = re.compile(r\'(共|計|全)\\s*\\d+\\s*(份|個|支|條)|\\d+\\s*份(?!量)\')\nCOUNT_CONTEXT = (\'份\', \'個檔\', \'支腳本\', \'知識庫\')\n# 部署訪談會填的佔位符（第 1 節那張表）。這裡刻意用「名字的封閉清單」而不是「任何雙大括號」\n# 或「雙大括號＋全大寫」：專案自己的樣板語法長得一模一樣——verify_state.py 範本裡有 docker 的\n# --format \'{{ .Names }}\'，也遇過專案拿同樣的大寫雙大括號寫法產 HTML——用語法比對兩者都會中。\n# 骨架只會留下下面這幾個洞，列舉它們就抓得完，而且不可能誤傷別人的樣板。\n# 範本新增佔位符時要同步這份清單（verify_bootstrap.py 會比對，漏了會 FAIL）。\nPLACEHOLDER_NAMES = (\n    \'PROJECT_NAME\', \'ONELINER\', \'GH_OWNER\', \'GH_REPO\', \'GH_VISIBILITY\', \'LANG\',\n    \'TZ\', \'TODAY\', \'SECRETS\', \'RUNTIME_DIRS\', \'STACK_DIRS\', \'VERIFY_TARGETS\',\n)\nPLACEHOLDER_RE = re.compile(r\'\\{\\{(?:\' + \'|\'.join(PLACEHOLDER_NAMES) + r\')\\}\\}\')\n\n\ndef tracked(*globs):\n    # -z 不能拿掉：git ls-files 預設 core.quotepath=true，會把非 ASCII 檔名輸出成加了\n    # 雙引號的八進位跳脫（"\\350\\256\\200..."）。那串原封不動包成 Path，開檔必炸——Windows\n    # 是 OSError errno 22、macOS／Linux 是 FileNotFoundError，兩邊都是 traceback 而不是\n    # FAIL，接手的人很容易判成「環境或 Python 版本問題」而跳過驗證，正好繞開這套骨架\n    # 唯一的文檔關卡。2026-08-05 實際部署時踩到（中文檔名的專案會一直踩）。\n    # -z 另外連「檔名含換行」也一起擋掉，比 -c core.quotepath=false 更完整。\n    out = subprocess.run([\'git\', \'ls-files\', \'-z\', *globs],\n                         capture_output=True, text=True, encoding=\'utf-8\').stdout\n    return [pathlib.Path(p) for p in out.split(\'\\0\') if p]\n\n\ndef tracked_md():\n    return tracked(\'*.md\')\n\n\ndef split_missing(files):\n    """→ (工作樹上有的, Git 還在追蹤、工作樹上卻沒有的)。\n\n    檔案搬走或刪掉、還沒 stage 時就是這樣。照開會丟 FileNotFoundError，跟上面的非 ASCII 檔名\n    一樣，看起來像環境壞了而不是檔案狀態沒整理好（2026-12-14）。\n    """\n    return [p for p in files if p.exists()], [p for p in files if not p.exists()]\n\n\nFENCE_RE = re.compile(r\'^\\s*(```+|~~~+)\')\nTITLE_RE = re.compile(r\'\\s+["\\\'][^"\\\']*["\\\']\\s*$\')\n\n\ndef strip_code(text):\n    """把圍欄區塊與行內 code span 換成空白（行號不變）。\n\n    為什麼（2026-11-02）：文件裡的程式碼與範例常含 `[x](path)` 這種形狀，\n    那不是連結、那個路徑也不該存在。照掃就會**把正確的文件報成死連結**，而「這支腳本的\n    FAIL 可以無視」一旦被學會，真的死連結也跟著被無視——那比沒有這項檢查更糟。\n    """\n    out, fence = [], None\n    for line in text.split(\'\\n\'):\n        m = FENCE_RE.match(line)\n        if fence is not None:\n            out.append(\'\')\n            if m and line.strip().startswith(fence):\n                fence = None\n            continue\n        if m:\n            fence = m.group(1)\n            out.append(\'\')\n            continue\n        out.append(re.sub(r\'`[^`]*`\', lambda s: \' \' * len(s.group(0)), line))\n    return \'\\n\'.join(out)\n\n\ndef link_target(raw):\n    """從 `](...)` 裡取出真正的路徑：去掉 <>、去掉 "title"、去掉 anchor、解開 %20 這類編碼。\n\n    `[x](path "title")` 舊版會拿 `path "title"` 去開檔，必然不存在——又一種假警報。\n    """\n    link = raw.strip()\n    # 先去 title，再去 destination 的角括號；兩種合法寫法可以同時出現。\n    link = TITLE_RE.sub(\'\', link).strip()\n    if link.startswith(\'<\') and link.endswith(\'>\'):\n        link = link[1:-1].strip()\n    # 先切 anchor 再解碼：檔名裡的 # 寫成 %23，反過來會被切斷。\n    return unquote(link.split(\'#\')[0]).strip()\n\n\ndef check_links(files):\n    bad, total = [], 0\n    for md in files:\n        posix = md.as_posix()\n        if any(posix == p or posix.startswith(p) for p in LINK_OK_PATHS):\n            continue\n        body = strip_code(md.read_text(encoding=\'utf-8\'))\n        for m in re.finditer(r\'\\[([^\\]]*)\\]\\(([^)]+)\\)\', body):\n            link = link_target(m.group(2))\n            if not link or link.startswith((\'http://\', \'https://\', \'mailto:\')):\n                continue\n            total += 1\n            if not (md.parent / link).resolve().exists():\n                bad.append(f\'{md.as_posix()} -> {link}\')\n    return total, bad\n\n\ndef check_stale(files):\n    bad = []\n    if not STALE_PATTERNS:\n        return bad\n    for md in files:\n        posix = md.as_posix()\n        if any(posix.startswith(p) or posix == p for p in STALE_OK_PATHS):\n            continue\n        for n, line in enumerate(md.read_text(encoding=\'utf-8\').split(\'\\n\'), 1):\n            for pat, why in STALE_PATTERNS:\n                if pat in line and not any(ok in line for ok in STALE_OK):\n                    bad.append(f\'{posix}:{n}  「{pat}」（{why}）  {line.strip()[:70]}\')\n    return bad\n\n\ndef check_dates(files):\n    bad = []\n    for md in files:\n        if not any(md.as_posix().startswith(d) for d in DATED_DIRS):\n            continue\n        head = \'\\n\'.join(md.read_text(encoding=\'utf-8\').split(\'\\n\')[:8])\n        if \'最後更新\' not in head:\n            bad.append(f\'{md.as_posix()}  前 8 行沒有「最後更新：YYYY-MM-DD」\')\n    return bad\n\n\ndef check_placeholders(files):\n    bad = []\n    for md in files:\n        posix = md.as_posix()\n        if any(posix == p or posix.startswith(p) for p in PLACEHOLDER_OK_PATHS):\n            continue\n        for n, line in enumerate(md.read_text(encoding=\'utf-8\').split(\'\\n\'), 1):\n            for m in PLACEHOLDER_RE.finditer(line):\n                bad.append(f\'{posix}:{n}  「{m.group(0)}」  {line.strip()[:70]}\')\n    return bad\n\n\n# 交棒後「工作中」欄位唯一合法的值。hook 與這支檢查器都只接受它，\n# 不接受任何含「無」的字串（2026-11-02）。\nFREE_MARK = \'無（已交棒）\'\n\n\ndef check_busy_field(files):\n    # 第 6 項：HANDOFF.md 的「工作中」欄位必須在。這一欄是 handoff skill A2.5 判斷\n    # 「同一條分支有沒有別人在做」的唯一依據，而它掉了不會有任何徵兆——下一棒\n    # 只會看到一切正常然後接棒。不接受「沒寫就是沒人在做」：那和「忘了寫」分不開。\n    found, bad = False, []\n    for md in files:\n        if md.as_posix() != \'HANDOFF.md\':\n            continue\n        found = True\n        text = md.read_text(encoding=\'utf-8\')\n        if \'**工作中**\' not in text:\n            bad.append(\'HANDOFF.md  「Git 狀態」缺「- **工作中**：無（已交棒）」欄位\'\n                       \'——跨機器誤接棒防呆靠它（見 handoff skill 的 A2.5／A5／B6）\')\n            continue\n        # 2026-10-31 加：標記在「工作中」的時候必須帶工具欄\n        # （`機器` ／ `工具` ／ `session 名`，最後一欄可選）。少了工具名，同一台機器換個\n        # 工具就分不出是不是自己另一個視窗，而同機器通常就是同一個工作樹，\n        # 兩個 agent 即時互相覆寫——比跨機器那個洞更貴。新格式少一欄不會壞掉，只會靜默\n        # 退化回舊行為，而退化後的畫面跟「沒這個機制」一模一樣，所以要擋在這裡。\n        # 判別子是 session 名裡的全形豎線：`機器` ／ `工具` 的第二欄不會有它，\n        # `機器` ／ `session 名`（舊格式）的第二欄一定有。\n        # 2026-11-02 改成精確比對。舊版用 `\'無\' in value` 判「已交棒」，\n        # 於是標記寫著別台機器正在做、而 session 主題叫「修無效連結」，整個格式驗證就被\n        # 跳過——兩支 hook 用同一個判準，所以同一個**正常的任務名稱**會讓它們印出錯誤的\n        # 綠燈。現在只有正規化後完整等於「無（已交棒）」才算空閒，其餘一律驗欄位。\n        # 同時擋「欄位重複」：hook 只讀第一列，重複的話判讀結果等於看運氣。\n        rows = [(n, l) for n, l in enumerate(text.splitlines(), 1) if \'**工作中**\' in l]\n        if len(rows) > 1:\n            bad.append(\'HANDOFF.md:%s  有 %d 列「工作中」欄位——這一欄只能有一列，\'\n                       \'hook 只會讀到第一列，其餘的靜默失效（B6 是覆寫，不要往下疊）\'\n                       % (\'、\'.join(str(n) for n, _ in rows), len(rows)))\n        for num, line in rows:\n            # 砍掉「，2026-… (+08) 開工」那段尾註，再去頭尾的半形／全形空白與反引號\n            value = line.split(\'：\', 1)[-1].split(\'，\')[0].strip(\' \\t\\u3000`\').strip()\n            if value == FREE_MARK:\n                continue\n            fields = [f.strip(\' \\t\\u3000`\').strip() for f in value.split(\'／\')]\n            if not fields[0]:\n                bad.append(f\'HANDOFF.md:{num}  「工作中」欄位有值、但解析不出機器欄\'\n                           f\'（讀到：{value[:40]}）——交棒後要正好寫「{FREE_MARK}」，\'\n                           \'開工時寫 `機器` ／ `工具` ／ `session 名`（第三欄可選）\')\n            elif len(fields) < 2 or not fields[1] or \'｜\' in fields[1]:\n                bad.append(f\'HANDOFF.md:{num}  「工作中」標記缺工具欄——格式是 \'\n                           \'`機器` ／ `工具` ／ `session 名`（可選）。少了工具名，\'\n                           \'同機器換工具的誤接棒就擋不住（見 handoff skill 的 A5）\')\n    return found, bad\n\n\ndef check_snapshot(files):\n    """第 7 項：交接快照的結構（存在、必要欄位、必要章節、行數上限）。\n\n    為什麼第 6 項不夠：它是「HANDOFF.md 有出現在輸入清單裡才驗」，\n    所以**整份被刪掉或改名時，它回報乾淨**——而那一刀正好把跨機器誤接棒防呆連根拔掉，\n    一聲不響。欄位唯一性、必要章節與 80 行這幾條是 skill B6 的規則，在 2026-11-02 之前\n    只有骨架自己的 repo 在驗，使用者的專案拿不到。\n\n    天花板：它驗結構，**不驗內容**。待辦是不是真的做完、快照寫得對不對，仍然只能靠 B6\n    逐項核對；這一項全過不代表狀態正確。\n    """\n    bad = []\n    target = [md for md in files if md.as_posix() == HANDOFF_FILE]\n    if not target:\n        return [\'%s 不存在或沒被 git 追蹤——它是這套制度的核心檔，\'\n                \'少了它 A2.5 的跨機器防呆與 B6 的交接快照都沒有依據\'\n                \'（真的只想查文件請用 --docs-only）\' % HANDOFF_FILE]\n    text = target[0].read_text(encoding=\'utf-8\')\n    lines = text.splitlines()\n    if len(lines) > HANDOFF_MAX_LINES:\n        bad.append(\'%s 有 %d 行，超過 %d 行——它是當下快照，不是日誌（歷史查 Git；見 B6）\'\n                   % (HANDOFF_FILE, len(lines), HANDOFF_MAX_LINES))\n    size = len(text.encode(\'utf-8\'))\n    if size > HANDOFF_MAX_BYTES:\n        bad.append(\'%s 有 %d 位元組，超過 %d——它是當下快照，不是日誌（歷史查 Git；見 B6）\'\n                   % (HANDOFF_FILE, size, HANDOFF_MAX_BYTES))\n    for label in HANDOFF_FIELDS:\n        hits = re.findall(r\'^- \\*\\*\' + re.escape(label) + r\'\\*\\*：(.+)$\', text, re.M)\n        if len(hits) != 1 or not hits[0].strip():\n            bad.append(\'%s 的「%s」欄位要有且只有一列、而且非空（讀到 %d 列）\'\n                       % (HANDOFF_FILE, label, len(hits)))\n    for heading in HANDOFF_SECTIONS:\n        # 比對**開頭**而不是整行：標題後面加註記（`## 目前進度（2026-11-01）`）無害，\n        # 真正的病是同一節出現兩次——那就是 B6 禁止的「往下疊成日誌」。2026-11-02 在\n        # 六個專案上實跑時量到：整行相等會把加了日期後綴的那一份判成「缺章節」，\n        # 訊息指著錯的方向，而同一份檔案真的有兩個同名章節。\n        hits = re.findall(r\'^## \' + re.escape(heading), text, re.M)\n        if len(hits) == 0:\n            bad.append(\'%s 缺少章節「## %s」（這一節放什麼見 docs/doc-guide.md 的 HANDOFF.md 一節）\'\n                       % (HANDOFF_FILE, heading))\n        elif len(hits) > 1:\n            bad.append(\'%s 有 %d 個「## %s」——它是當下快照，不要往下疊成日誌\'\n                       \'（歷史查 Git；見 B6）\' % (HANDOFF_FILE, len(hits), heading))\n    return bad\n\n\ndef handoff_field(text, label):\n    hits = re.findall(r\'^- \\*\\*\' + re.escape(label) + r\'\\*\\*：(.+)$\', text, re.M)\n    return hits[0].split(\'，\')[0].strip(\' \\t\\u3000`\').strip() if len(hits) == 1 else None\n\n\ndef handoff_refresh_problems(before, after):\n    """交棒那一次提交：工作中改回「無（已交棒）」時，交接時間也要跟著改。\n\n    2026-12-10 起共用規則 13 允許逐欄改成當下狀態、不必整份重寫；逐欄改最容易漏的是\n    沒去動的欄位。這裡只守交接時間，其他欄位寫得對不對仍靠 B6 逐項核對。\n    """\n    if before is None or after is None:\n        return []\n    if handoff_field(after, \'工作中\') != FREE_MARK or handoff_field(before, \'工作中\') in (None, FREE_MARK):\n        return []\n    if handoff_field(after, \'交接時間\') == handoff_field(before, \'交接時間\'):\n        return [\'%s 這次是交棒（工作中改回「%s」），交接時間卻跟上一版一樣：\'\n                \'逐欄核對時漏了，見共用規則 13\' % (HANDOFF_FILE, FREE_MARK)]\n    return []\n\n\ndef check_handoff_refreshed():\n    def show(spec):\n        p = subprocess.run([\'git\', \'show\', spec], capture_output=True, text=True, encoding=\'utf-8\')\n        return p.stdout if p.returncode == 0 else None\n    return handoff_refresh_problems(show(\'HEAD:\' + HANDOFF_FILE), show(\':\' + HANDOFF_FILE))\n\n\ndef budget_problems(name, text, max_lines, max_bytes=None):\n    bad = []\n    lines = len(text.splitlines())\n    if lines > max_lines:\n        bad.append(\'%s %d 行，超過 %d 行\' % (name, lines, max_lines))\n    size = len(text.encode(\'utf-8\'))\n    if max_bytes is not None and size > max_bytes:\n        bad.append(\'%s %d 位元組，超過 %d\' % (name, size, max_bytes))\n    return bad\n\n\ndef check_entry():\n    """第 8 項：常態入口的行數、位元組與金鑰樣式字串。\n\n    天花板：只量長度、只認幾種金鑰格式；入口該不該收某段內容（現況、規則、指引以外\n    的東西要搬去參考檔）仍靠寫的人判斷。\n    """\n    bad = []\n    texts = {}\n    for name in (AGENTS_FILE, CLAUDE_FILE, HANDOFF_FILE):\n        path = pathlib.Path(name)\n        if path.is_file():\n            texts[name] = path.read_text(encoding=\'utf-8\')\n        elif name != HANDOFF_FILE:   # HANDOFF.md 不在時第 7 項會報\n            bad.append(\'%s 不存在——它是每個 session 的入口\' % name)\n    agents = texts.get(AGENTS_FILE)\n    if agents is not None:\n        bad += budget_problems(AGENTS_FILE + \' 全檔\', agents, AGENTS_MAX_LINES, AGENTS_MAX_BYTES)\n        if agents.count(SHARED_START) == 1 and agents.count(SHARED_END) == 1:\n            a, b = agents.index(SHARED_START), agents.index(SHARED_END) + len(SHARED_END)\n            bad += budget_problems(AGENTS_FILE + \' 的共用制度\', agents[a:b],\n                                   SHARED_MAX_LINES, SHARED_MAX_BYTES)\n        else:\n            bad.append(\'%s 找不到成對的共用制度標記，量不到它的預算\' % AGENTS_FILE)\n    if CLAUDE_FILE in texts:\n        bad += budget_problems(CLAUDE_FILE, texts[CLAUDE_FILE], CLAUDE_MAX_LINES)\n        if texts[CLAUDE_FILE].rstrip(\'\\n\') != CLAUDE_LINE:\n            bad.append(\'%s 要恰好是 `%s` 一行：規則都寫在 %s，這個檔只由程式寫\' % (CLAUDE_FILE, CLAUDE_LINE, AGENTS_FILE))\n    for name, text in texts.items():\n        for n, line in enumerate(text.split(\'\\n\'), 1):\n            hit = SECRET_RE.search(line)\n            if hit:\n                bad.append(\'%s:%d 有金鑰樣式的字串（%s…）——入口每個 session 都會讀，祕密不能放這裡\'\n                           % (name, n, hit.group(0)[:8]))\n    return bad\n\n\ndef heading_anchor(title):\n    """GitHub 的標題錨點：小寫、去掉標點、空白換成連字號；中文字照留。"""\n    return re.sub(r\'[^\\w\\- ]\', \'\', title.strip().lower()).replace(\' \', \'-\')\n\n\ndef rule_items(agents):\n    """「### 專用規則」一節裡的每一條（編號項目連同縮排的續行）；找不到這一節回 None。"""\n    if agents.count(SHARED_END) == 1:\n        agents = agents[agents.index(SHARED_END):]\n    lines = strip_code(agents).split(\'\\n\')\n    start = next((i for i, l in enumerate(lines) if l.strip() == RULE_SECTION), None)\n    if start is None:\n        return None\n    items, current = [], None\n    for line in lines[start + 1:]:\n        if line.startswith(\'#\'):\n            break\n        if re.match(r\'\\d+\\. \', line):\n            current = [line]\n            items.append(current)\n        elif current is not None and line.startswith(\' \'):\n            current.append(line)\n        else:\n            current = None\n    return items\n\n\ndef reason_anchors(text):\n    """理由檔裡連得到的錨點：`<a id>` 與各級標題。"""\n    return (set(re.findall(r\'<a id="([^"]+)"\', text))\n            | {heading_anchor(m) for m in re.findall(r\'(?m)^#{1,6} (.+)$\', text)})\n\n\ndef check_reasons():\n    """第 9 項：每條專用規則都連到理由檔裡找得到的錨點。\n\n    天花板：只查連結與錨點在不在；理由寫得對不對、是不是這條規則的理由，靠寫的人。\n    """\n    path = pathlib.Path(AGENTS_FILE)\n    if not path.is_file():\n        return []   # 第 8 項會報入口不存在\n    items = rule_items(path.read_text(encoding=\'utf-8\'))\n    if items is None:\n        return [\'%s 找不到「%s」一節——專用規則要放在這一節，才查得到理由連結\'\n                % (AGENTS_FILE, RULE_SECTION.lstrip(\'# \'))]\n    reasons = pathlib.Path(REASON_FILE)\n    text = reasons.read_text(encoding=\'utf-8\') if reasons.is_file() else \'\'\n    anchors = reason_anchors(text)\n    bad = []\n    for item in items:\n        head = re.match(r\'(\\d+)\\.\', item[0]).group(1)\n        links = REASON_LINK_RE.findall(\'\\n\'.join(item))\n        if not links:\n            bad.append(\'專用規則 %s 沒有連到 %s 的理由連結：%s\' % (head, REASON_FILE, item[0][:40]))\n        for anchor in links:\n            if anchor not in anchors:\n                bad.append(\'專用規則 %s 的理由連結指不到 %s 裡的段落：#%s\' % (head, REASON_FILE, anchor))\n    return bad\n\n\ndef git_out(*args):\n    r = subprocess.run([\'git\', *args], capture_output=True, text=True, encoding=\'utf-8\')\n    return r.stdout if r.returncode == 0 else None\n\n\ndef git_texts(names):\n    """一次讀出多個「commit:路徑」的內容，沒有的是 None；讀不成回傳 None。逐個叫 git show 會隨歷史越來越慢。"""\n    r = subprocess.run([\'git\', \'cat-file\', \'--batch\'], input=\'\'.join(n + \'\\n\' for n in names).encode(\'utf-8\'),\n                       capture_output=True)\n    texts, at = [], 0\n    while r.returncode == 0 and at < len(r.stdout):\n        end = r.stdout.index(b\'\\n\', at)\n        head, at = r.stdout[at:end], end + 1\n        if head.endswith(b\' missing\'):\n            texts.append(None)\n            continue\n        size = int(head.split()[-1])\n        texts.append(r.stdout[at:at + size].decode(\'utf-8\', \'replace\').replace(\'\\r\\n\', \'\\n\').replace(\'\\r\', \'\\n\'))\n        at += size + 1\n    return texts if r.returncode == 0 and len(texts) == len(names) else None\n\n\ndef rules_region(text):\n    """專用規則與例外：共用制度結束標記之後，到「按需讀取」之前。"""\n    if text is None:\n        return \'\'\n    a = text.find(SHARED_END)\n    text = text[a + len(SHARED_END):] if a >= 0 else text\n    ends = [text.find(h) for h in RULES_END if h in text]\n    return text[:min(ends)] if ends else text\n\n\ndef check_history_pairs():\n    """第 10 項 → (問題, 待核對的純文字校正, 沒查成的原因或 None)。\n\n    天花板：只看同一個 commit 有沒有動歷史紀錄，不看那一筆寫得對不對；commit 訊息寫了\n    「純文字校正」是不是真的沒改含義，要人看。還沒 commit 的改動等 commit 之後才查得到。\n    """\n    if git_out(\'rev-parse\', \'--is-shallow-repository\') == \'true\\n\':\n        return [], [], \'淺層 clone 看不到完整歷史\'\n    if git_out(\'rev-parse\', \'--verify\', \'-q\', \'HEAD\') is None:\n        return [], [], None          # 還沒有任何 commit，沒東西可查\n    born = (git_out(\'log\', \'--diff-filter=A\', \'--format=%H\', \'--\', HISTORY_FILE) or \'\').split()\n    if not born:\n        return [], [], None          # 歷史紀錄還沒進 Git，規則從它出現才開始算\n    start = born[-1]\n    commits = (git_out(\'log\', \'--no-merges\', \'--format=%H\', \'HEAD\', \'--not\', start + \'^@\', \'--\', AGENTS_FILE)\n               or \'\').split()\n    bad, noted = [], []\n    for c in commits:\n        files = (git_out(\'show\', \'--format=\', \'--name-only\', c) or \'\').split(\'\\n\')\n        if HISTORY_FILE in files:\n            continue\n        before = git_out(\'show\', c + \'^:\' + AGENTS_FILE)\n        after = git_out(\'show\', c + \':\' + AGENTS_FILE)\n        if rules_region(before) == rules_region(after):\n            continue\n        subject = (git_out(\'log\', \'-1\', \'--format=%s\', c) or \'\').strip()\n        message = git_out(\'log\', \'-1\', \'--format=%B\', c) or \'\'\n        line = \'%s %s\' % (c[:7], subject[:50])\n        (noted if TEXT_FIX_MARK in message else bad).append(line)\n    return bad, noted, None\n\n\ndef plain_cell(cell):\n    """表格欄去掉裝飾後的字：HTML 標籤、連結的網址、頭尾的標點、Markdown 記號與圖示（`~~R1~~ ✅` → R1）。"""\n    cell = re.sub(r\'<[^>]*>\', \'\', cell)\n    cell = re.sub(r\'\\[([^\\]]*)\\]\\([^)]*\\)\', r\'\\1\', cell)\n    return re.sub(r\'^[\\W_]+|[\\W_]+$\', \'\', cell)\n\n\ndef roadmap_table(text):\n    """讀取項目表，保留專案加的欄。支援「## 項目」下分多張子表（如依 ### 分組）。先檢查每列，再用 ID 集合查交接引用。"""\n    ids, bad = set(), []\n    required = (\'ID\', \'項目\', \'狀態\', \'相依\', \'優先\', \'誰能動\')\n    lines = text.splitlines()\n    start = next((i for i, line in enumerate(strip_code(text).splitlines()) if line.rstrip() == ROADMAP_ITEMS), None)\n    if start is None:\n        return ids, [\'路線圖缺少項目段落\']\n    header, found_table = None, False\n    for n, line in enumerate(lines[start + 1:], start + 2):\n        if line.startswith(\'## \'):\n            break\n        line = line.strip()\n        if \'|\' not in line:\n            header = None\n            continue\n        cells = [s.strip() for s in re.split(r\'(?<!\\\\)\\|\', line.removeprefix(\'|\').removesuffix(\'|\'))]\n        if header is None:\n            found_table = True\n            header = [plain_cell(c) for c in cells]\n            for name in required:\n                if header.count(name) != 1:\n                    bad.append(\'項目表欄位「%s」缺少或重複\' % name)\n            continue\n        if all(re.fullmatch(r\':?-+:?\', c) for c in cells):\n            continue\n        row = dict(zip(header, cells))\n        if len(cells) != len(header) or any(not row.get(k) for k in required):\n            bad.append(\'項目表第 %d 行欄位不齊\' % n)\n        cell = plain_cell(row.get(\'ID\', \'\'))\n        if not ROADMAP_ID_RE.fullmatch(cell):\n            bad.append(\'項目表第 %d 行 ID 格式不符\' % n)\n        elif cell in ids:\n            bad.append(\'項目表第 %d 行 ID 重複：%s\' % (n, cell))\n        else:\n            ids.add(cell)\n    if not found_table:\n        bad.append(\'路線圖缺少項目表\')\n    return ids, bad\n\n\ndef handoff_unknown_ids(handoff, ids):\n    """HANDOFF.md 提到、看起來是項目 ID（跟 roadmap 的 ID 同一個字首）卻不在項目表的。"""\n    prefixes = sorted({ROADMAP_ID_RE.match(i).group(1) for i in ids}, key=len, reverse=True)\n    if not prefixes:\n        return []\n    pattern = re.compile(r\'(?<![A-Za-z0-9_./#-])((?:%s)\\d+[a-z]?)(?![A-Za-z0-9_.-])\' % \'|\'.join(map(re.escape, prefixes)))\n    return sorted({m.group(1) for m in pattern.finditer(strip_code(handoff))} - ids)\n\n\ndef outside_regions(text):\n    """去掉產生的區段（「<!-- X開始 … <!-- X結束 -->」）之後的文字，那些段落由範本管。"""\n    return re.sub(r\'(?s)<!-- (\\S+?)開始.*?<!-- \\1結束 -->\', \'\', text)\n\n\ndef orphan_reasons(reasons, agents, decisions=\'\'):\n    """理由檔專案部分的 ### 段落，AGENTS.md 與決策文件都沒有連結指到它（`<a id>` 或標題錨點）。"""\n    linked = set(REASON_LINK_RE.findall(agents)) | set(DECISION_LINK_RE.findall(strip_code(decisions)))\n    bad, pending = [], set()\n    for line in outside_regions(reasons).split(\'\\n\'):\n        pending |= set(re.findall(r\'<a id="([^"]+)"\', line))\n        if line.startswith(\'### \'):\n            title = line[4:].strip()\n            if not ((pending | {heading_anchor(title)}) & linked):\n                bad.append(\'%s 的「%s」沒有 %s 的規則連進來，也沒有 %s 的決策連進來：撤銷了就刪段並把理由搬進 %s\'\n                           % (REASON_FILE, title, AGENTS_FILE, DECISION_FILE, HISTORY_FILE))\n            pending = set()\n        elif line.strip() and not line.startswith(\'<a id=\'):\n            pending = set() if line.startswith(\'#\') else pending\n    return bad\n\n\ndef decision_problems(decisions, reasons):\n    """決策文件每一則（「生效中的決策」底下的 ###）：四欄齊全，「為什麼」連得到理由檔的段落。\n\n    天花板：不查是否符合收錄門檻、是否還有效、有沒有跟別的文件重複。\n    """\n    entries, inside = [], False\n    for line in strip_code(decisions).split(\'\\n\'):\n        if line.startswith(\'## \'):\n            inside = line.rstrip() == DECISION_SECTION\n        elif inside and line.startswith(\'### \'):\n            entries.append((line[4:].strip(), []))\n        elif inside and entries:\n            entries[-1][1].append(line)\n    bad, anchors = [], reason_anchors(reasons)\n    for title, body in entries:\n        fields = {m[1]: m[2] for m in (re.match(r\'- \\*\\*([^*]+)\\*\\*：\\s*(.*)$\', l) for l in body) if m}\n        for name in DECISION_FIELDS:\n            if not fields.get(name, \'\').strip():\n                bad.append(\'%s 的「%s」缺「%s」一欄\' % (DECISION_FILE, title, name))\n        links = DECISION_LINK_RE.findall(fields.get(\'為什麼\', \'\'))\n        if fields.get(\'為什麼\', \'\').strip() and not links:\n            bad.append(\'%s 的「%s」沒有連到 %s 的理由\' % (DECISION_FILE, title, REASON_FILE))\n        for anchor in links:\n            if anchor not in anchors:\n                bad.append(\'%s 的「%s」理由連結指不到 %s 裡的段落：#%s\' % (DECISION_FILE, title, REASON_FILE, anchor))\n    return bad\n\n\ndef history_entries(text):\n    """歷史紀錄每一筆（「- **」開頭的行），去掉「狀態：」以後的字：舊筆只能改狀態。"""\n    return [re.sub(r\'狀態：.*$\', \'\', l).rstrip() for l in (text or \'\').split(\'\\n\') if l.startswith(\'- **\')]\n\n\ndef check_history_edits():\n    """→ (問題, 沒查成的原因或 None)：改了歷史紀錄舊筆「狀態」以外內容的 commit。"""\n    if git_out(\'rev-parse\', \'--is-shallow-repository\') == \'true\\n\':\n        return [], \'淺層 clone 看不到完整歷史\'\n    if git_out(\'rev-parse\', \'--verify\', \'-q\', \'HEAD\') is None:\n        return [], None\n    bad = []\n    ok = set(globals().get(\'HISTORY_EDIT_OK\', ()))\n    commits = [c for c in (git_out(\'log\', \'--no-merges\', \'--format=%H\', \'HEAD\', \'--\', HISTORY_FILE) or \'\').split()\n               if c not in ok]\n    texts = git_texts([c + mark + HISTORY_FILE for c in commits for mark in (\'^:\', \':\')])\n    if texts is None:\n        return [], \'git cat-file 沒有讀出歷史紀錄的舊版本\'\n    for c, before, after in zip(commits, texts[::2], texts[1::2]):\n        if before is None:\n            continue\n        after = set(history_entries(after))\n        lost = [e for e in history_entries(before) if e not in after]\n        if lost:\n            subject = (git_out(\'log\', \'-1\', \'--format=%s\', c) or \'\').strip()\n            bad.append(\'%s %s 改了舊筆：%s\' % (c[:7], subject[:40], lost[0][:40]))\n    return bad, None\n\n\ndef check_documents():\n    """第 13 項 → (問題, 沒查成的原因清單)：協作文件之間。\n\n    天花板：ID 只認跟項目表同字首的字樣；理由段落只看有沒有規則或決策連進來，不看理由還成不成立；\n    歷史紀錄只看舊筆的文字有沒有變，不看新筆寫得對不對。\n    """\n    bad, skipped = [], []\n    texts = {n: pathlib.Path(n).read_text(encoding=\'utf-8\')\n             for n in (HANDOFF_FILE, ROADMAP_FILE, REASON_FILE, AGENTS_FILE, DECISION_FILE)\n             if pathlib.Path(n).is_file()}\n    if ROADMAP_FILE in texts:\n        ids, errors = roadmap_table(texts[ROADMAP_FILE])\n        bad.extend(errors)\n        for i in handoff_unknown_ids(texts.get(HANDOFF_FILE, \'\'), ids):\n            bad.append(\'%s 提到項目 %s，%s 的項目表沒有這個 ID\' % (HANDOFF_FILE, i, ROADMAP_FILE))\n    if REASON_FILE in texts and AGENTS_FILE in texts:\n        bad += orphan_reasons(texts[REASON_FILE], texts[AGENTS_FILE], texts.get(DECISION_FILE, \'\'))\n    if DECISION_FILE in texts:\n        bad += decision_problems(texts[DECISION_FILE], texts.get(REASON_FILE, \'\'))\n    edits, why = check_history_edits()\n    bad += edits\n    if why:\n        skipped.append(\'歷史紀錄舊筆：\' + why)\n    return bad, skipped\n\n\ndef mentions(path, text):\n    """path 在 text 裡以完整路徑出現（前後不接其他路徑字元），`docs/` 不算出現在 `docs/roadmap.md` 裡。"""\n    # 邊界只認 ASCII 路徑字元：中文緊貼著路徑（「放在docs/x.md」）也算提到。\n    return re.search(r\'(?<![A-Za-z0-9_./-])\' + re.escape(path) + r\'(?![A-Za-z0-9_.-])\', text) is not None\n\n\ndef check_structure(files):\n    """第 11 項：必備路徑、段落標題、孤兒文件、專案本體表的路徑。\n\n    天花板：只查在不在。條件式文件的條件（有沒有對外發版、有沒有符合門檻的決策）程式看不出來，\n    只在它存在時查段落標題；\n    文件內容對不對、索引那一列寫得清不清楚，靠寫的人。\n    """\n    bad = []\n    for rel in REQUIRED_PATHS:\n        if not pathlib.Path(rel).exists():\n            bad.append(\'缺必備的 %s（共用結構要每個專案都有）\' % rel)\n    for rel, heads in {**REQUIRED_HEADINGS, **CONDITIONAL_DOCS}.items():\n        path = pathlib.Path(rel)\n        if not path.is_file():\n            continue          # 必備的上面已經報缺檔；條件式的沒有就不查\n        have = {l.rstrip() for l in strip_code(path.read_text(encoding=\'utf-8\')).split(\'\\n\')}\n        for head in heads:\n            if not any(h in have for h in head.split(\'|\')):\n                bad.append(\'%s 缺段落標題「%s」\' % (rel, head.replace(\'|\', \'」或「\')))\n    arch = pathlib.Path(ARCH_FILE)\n    if not arch.is_file():\n        return bad\n    text = arch.read_text(encoding=\'utf-8\')\n    lines = text.split(\'\\n\')\n    start = next((i for i, l in enumerate(lines) if l.strip() == INDEX_SECTION), None)\n    index = []\n    for line in lines[start + 1:] if start is not None else []:\n        if line.startswith(\'## \'):\n            break\n        index.append(line)\n    index = \'\\n\'.join(index)\n    for md in files:\n        rel = md.as_posix()\n        if rel == ARCH_FILE or \'archive/\' in (\'/\' + rel):\n            continue\n        # 所在資料夾也算：兩層以上的資料夾寫在哪都算；`docs/` 這種一層的到處都提到，只有寫在查找索引才算。\n        parents = [rel.rsplit(\'/\', k)[0] + \'/\' for k in range(1, rel.count(\'/\') + 1)]\n        if not mentions(rel, text) and not any(mentions(d, text if d.count(\'/\') > 1 else index) for d in parents):\n            bad.append(\'%s 沒出現在 %s（查找索引或共用結構段）——找不到的文件跟不存在一樣\' % (rel, ARCH_FILE))\n    start = next((i for i, l in enumerate(lines) if l.strip() == BODY_SECTION), None)\n    if start is not None:\n        for line in lines[start + 1:]:\n            if line.startswith(\'## \'):\n                break\n            cells = line.strip().strip(\'|\').split(\'|\')\n            if not line.lstrip().startswith(\'|\') or not cells or cells[0].strip().startswith(\'<\'):\n                continue          # 不是表格列，或是範本給的「<…>」待填列\n            for raw in re.findall(r\'`([^`]+)`\', cells[0]):\n                target = raw.strip().rstrip(\'/\')\n                if not target or any(c in target for c in \'*?<>{}\') or \' \' in target:\n                    continue\n                if not pathlib.Path(target).exists():\n                    bad.append(\'%s「專案本體」列了 %s，但它不存在\' % (ARCH_FILE, raw.strip()))\n    return bad + guide_problems(files)\n\n\ndef guide_problems(files):\n    """第 11 項的文件指南部分：專案自己的 `docs/` 文件在「專案文件」有一節，每節有必寫的四欄。\n\n    天花板：只查有沒有那一節、四欄的標籤在不在，不查寫得對不對。\n    """\n    path = pathlib.Path(GUIDE_FILE)\n    if not path.is_file():\n        return []          # 缺檔由必備路徑報\n    lines = path.read_text(encoding=\'utf-8\').split(\'\\n\')     # 標題是 code 寫的路徑，不能先剝掉 code\n    start = next((i for i, l in enumerate(lines) if l.strip() == GUIDE_SECTION), None)\n    if start is None:\n        return []          # 缺標題由段落標題報\n    blocks, current = {}, None\n    for line in lines[start + 1:]:\n        if line.startswith(\'## \'):\n            break\n        head = re.match(r\'^###\\s+`([^`]+)`\', line)\n        if head:\n            current = head[1].strip().rstrip(\'/\')\n            blocks[current] = \'\'\n        elif current is not None:\n            blocks[current] += line + \'\\n\'\n    bad = [\'%s「專案文件」的 %s 缺「%s」一欄\' % (GUIDE_FILE, rel, col.strip(\'*\'))\n           for rel, body in blocks.items() for col in GUIDE_MUST if col not in body]\n    for md in files:\n        rel = md.as_posix()\n        if not rel.startswith(\'docs/\') or rel in REQUIRED_PATHS or \'archive/\' in (\'/\' + rel):\n            continue\n        if any(rel == c or (c.endswith(\'/\') and rel.startswith(c)) for c in CONDITIONAL_DOCS):\n            continue          # 條件式文件的規定在共用區段，不必另寫一節\n        if not any(rel == b or rel.startswith(b + \'/\') for b in blocks):\n            bad.append(\'%s 是專案自己的文件，%s「專案文件」沒有它的一節\' % (rel, GUIDE_FILE))\n    return bad\n\n\ndef frontmatter(text):\n    """SKILL.md 開頭 `---` 之間的 `鍵: 值`（只認單行值）與其後的內文；沒有 frontmatter 回 (None, text)。"""\n    lines = text.split(\'\\n\')\n    if not lines or lines[0].strip() != \'---\':\n        return None, text\n    end = next((i for i in range(1, len(lines)) if lines[i].strip() == \'---\'), None)\n    if end is None:\n        return None, text\n    keys = {}\n    for line in lines[1:end]:\n        m = re.match(r\'([A-Za-z_-]+):\\s*(.*)$\', line)\n        if m:\n            keys[m.group(1)] = m.group(2).strip().strip(\'"\\\'\')\n    return keys, \'\\n\'.join(lines[end + 1:])\n\n\ndef pointer_problems(pointer, keys_auth, target):\n    """一份指標：name、description 跟權威版相同，內文只放權威版連結與一句勿複製的提醒。"""\n    bad = []\n    rel = pointer.as_posix()\n    keys, body = frontmatter(pointer.read_text(encoding=\'utf-8\'))\n    keys = keys or {}\n    for key in (\'name\', \'description\'):\n        if keys.get(key) != keys_auth.get(key):\n            bad.append(\'%s 的 %s 跟權威版 %s 不同\' % (rel, key, target))\n    link = \'../../../\' + target\n    content = [line.strip() for line in body.splitlines() if line.strip()\n               and not line.startswith(\'<!-- source: \') and line != \'# 本檔只是指標，請讀權威版\']\n    if not any(\'](\' + link + \')\' in line for line in content):\n        bad.append(\'%s 沒連到權威版 %s\' % (rel, target))\n    if any(l.startswith(\'## \') for l in strip_code(body).split(\'\\n\')):\n        bad.append(\'%s 是指標卻有段落標題——內容只寫在權威版\' % rel)\n    elif (len(content) != 2 or not re.fullmatch(\n            r\'(?:\\*\\*權威版：)?\\[[^\\]]+\\]\\(\' + re.escape(link) + r\'\\)(?:\\*\\*)?\', content[0])\n          or not re.fullmatch(r\'[^。！？]*(?:勿|不要|禁止)[^。！？]*複製[^。！？]*(?:改|寫|更新)[^。！？]*權威版[。！]?\', content[1])):\n        bad.append(\'%s 指標只放權威版連結與一句勿複製、直接改權威版的提醒\' % rel)\n    return bad\n\n\ndef check_recipes():\n    """第 12 項：操作食譜與指標的格式。\n\n    天花板：只查格式。步驟還對不對、坑寫全沒有、有沒有把規則寫進來、description 會不會被觸發，靠寫的人。\n    """\n    bad = []\n    recipes = {}                     # 名稱 → (權威版 frontmatter, 權威版路徑)\n    for name in SHARED_SKILLS:       # 範本管的 skill 不套食譜格式，只記下 frontmatter 給指標比對\n        entry = pathlib.Path(SHARED_SKILL_DIR, name, \'SKILL.md\')\n        if entry.is_file():\n            recipes[name] = (frontmatter(entry.read_text(encoding=\'utf-8\'))[0] or {}, entry.as_posix())\n    pointers = []                    # (指標檔, 名稱)\n    root = pathlib.Path(RECIPE_DIR)\n    for folder in sorted(root.iterdir()) if root.is_dir() else []:\n        if not folder.is_dir():\n            continue\n        entry = folder / \'SKILL.md\'\n        rel = entry.as_posix()\n        # 範本管的 skill 只在 .bootstrap/ 有權威版時才當指標；還沒升級的舊專案那裡是整份，照食譜查。\n        if folder.name in SHARED_SKILLS and folder.name in recipes:\n            if entry.is_file():\n                pointers.append((entry, folder.name))\n            continue\n        if not entry.is_file():\n            bad.append(\'%s/ 沒有 SKILL.md（食譜的入口）\' % folder.as_posix())\n            continue\n        text = entry.read_text(encoding=\'utf-8\')\n        keys, _ = frontmatter(text)\n        recipes[folder.name] = (keys or {}, rel)\n        if keys is None:\n            bad.append(\'%s 開頭沒有 `---` 圍起的 frontmatter\' % rel)\n        else:\n            for key in (\'name\', \'description\'):\n                if not keys.get(key):\n                    bad.append(\'%s 的 frontmatter 缺 %s\' % (rel, key))\n            if keys.get(\'name\') and keys[\'name\'] != folder.name:\n                bad.append(\'%s 的 name 是 %s，跟目錄名 %s 不同\' % (rel, keys[\'name\'], folder.name))\n        if len(text) > RECIPE_MAX_CHARS:\n            bad.append(\'%s 有 %d 字元，超過入口上限 %d（拆子檔，入口只留摘要）\' % (rel, len(text), RECIPE_MAX_CHARS))\n        have = set()\n        for md in sorted(folder.glob(\'*.md\')):\n            have |= {l.rstrip() for l in strip_code(md.read_text(encoding=\'utf-8\')).split(\'\\n\')}\n        for head in RECIPE_HEADINGS:\n            if head not in have:\n                bad.append(\'%s 缺段落「%s」（入口或同目錄子檔都沒有）\' % (rel, head))\n    proot = pathlib.Path(RECIPE_POINTER_DIR)\n    for folder in sorted(proot.iterdir()) if proot.is_dir() else []:\n        pointer = folder / \'SKILL.md\'\n        if folder.is_dir() and pointer.is_file():\n            pointers.append((pointer, folder.name))\n    for pointer, name in pointers:\n        if name not in recipes:\n            home = SHARED_SKILL_DIR if name in SHARED_SKILLS else RECIPE_DIR\n            bad.append(\'%s 是指標，但權威版 %s/%s/SKILL.md 不存在\' % (pointer.as_posix(), home, name))\n            continue\n        bad.extend(pointer_problems(pointer, *recipes[name]))\n    return bad\n\nFILL_LATER = \'<部署後填\'\n# handoff skill 與指標裡的「<部署後填>」是在教怎麼填，不是待填的洞。\nFILL_LATER_SKIP = (\'.claude/\', \'.agents/\', \'.bootstrap/\')\n\n\ndef check_fill_later(files):\n    """第 5 項的提醒：還留著的「<部署後填…>」。反引號裡的是在談這個記號，不算。"""\n    hits = []\n    for md in files:\n        posix = md.as_posix()\n        if posix.startswith(FILL_LATER_SKIP):\n            continue\n        for n, line in enumerate(md.read_text(encoding=\'utf-8\').split(\'\\n\'), 1):\n            if FILL_LATER in re.sub(r\'`[^`]*`\', \'\', line):\n                hits.append(f\'{posix}:{n}  {line.strip()[:70]}\')\n    return hits\n\n\ndef check_counts(files):\n    bad = []\n    for md in files:\n        for n, line in enumerate(md.read_text(encoding=\'utf-8\').split(\'\\n\'), 1):\n            if line.lstrip().startswith(\'>\') and \'最後更新\' in line:\n                continue\n            m = COUNT_RE.search(line)\n            if m and any(w in line for w in COUNT_CONTEXT):\n                bad.append(f\'{md.as_posix()}:{n}  「{m.group(0)}」 {line.strip()[:70]}\')\n    return bad\n\n\n# build_kit.py 依 owners.json 重生。只比對範本管理的部分，個別專案不用保存範本。\nMANAGED = {\n  ".agents/hooks.json": {\n    "whole": "76f915fff118d3de7d806875470e3e98ab8d6b704e9be50f6b810db71474d8dd"\n  },\n  ".agents/skills/handoff/SKILL.md": {\n    "whole": "0fd33fbf8b1fa23d1808d5947f4902b017eb11ef3af001169a1c511bb8793cc4"\n  },\n  ".agents/skills/self-check/SKILL.md": {\n    "whole": "62988a26c1df8dc78f3b850fab7defdb044b1953018e7630b541525f9bee322b"\n  },\n  ".bootstrap/handoff.py": {\n    "whole": "2c5bb34806c718e4c95f62d99ff9ba30552bde17ad40b51a302662079102d6c4"\n  },\n  ".bootstrap/handoff/SKILL.md": {\n    "whole": "66026cf357f1c59279dcc66e5fdf10feacd2c1ded91f684c913bb0f8b89bd0fa"\n  },\n  ".bootstrap/handoff/env.md": {\n    "whole": "f226c92e64d160af8c1b4545540706f439179472328287cf9b8f535baa627657"\n  },\n  ".bootstrap/handoff/mode-0.md": {\n    "whole": "397b07c0e414b154ffb4889ba7dd4d32333cfd0fe43ae3b1f6fc302f0d672957"\n  },\n  ".bootstrap/handoff/mode-a-stop.md": {\n    "whole": "d4eb993482bb776f3e660bda52a26d4f0b9fb8aa28e43e463d0fa76788209117"\n  },\n  ".bootstrap/handoff/mode-a.md": {\n    "whole": "685e3c02d985046355da1b59b4c9f819659e3d9db23701761874e06bb2fd35e2"\n  },\n  ".bootstrap/handoff/mode-b.md": {\n    "whole": "778822278776dc5a94c56f51d3d3e85b5e0c61b8bb062de7375bc677a56dd53b"\n  },\n  ".bootstrap/handoff_turn.py": {\n    "whole": "1824c03dc8119b7051474de24274d9a5a4d8cf42e0741f94030d53b48532a4d0"\n  },\n  ".bootstrap/hooks/ag-wrap.sh": {\n    "whole": "e985b79f397c42c551f2a5d746db2287c769f70e443f4ad250f8c621e6ed5ffb"\n  },\n  ".bootstrap/hooks/codex-hook.cmd": {\n    "whole": "536bf0f8d5b439cc96da54eb24387a1c6cfb79f9b21d5e204fda705523a2fcad"\n  },\n  ".bootstrap/hooks/git-freshness.sh": {\n    "whole": "6c91247801f06f91f0accd7aa57fc8fa441aff191a61eff930003da3274b8ec2"\n  },\n  ".bootstrap/hooks/handoff-turn.sh": {\n    "whole": "d40590adf9eb22de5d33aa1e1ccf80e273c8dff1cb56d55392a775fe42cf472e"\n  },\n  ".bootstrap/hooks/pre-push-handoff.sh": {\n    "whole": "4ae9fd86fef0d9f9b1fefee5ba65ae35c6b28ce33a3c536355e1b2554bf6d7c2"\n  },\n  ".bootstrap/self-check/SKILL.md": {\n    "whole": "d59e135ba632e85010a254f42c526d1dd3b71ea321014299f90be6f2215a5089"\n  },\n  ".bootstrap/self-check/report.tmpl": {\n    "whole": "9ad07ce9d687d9ea2ed22d768bb5e07106b6065575bc406dab25e9c1ca43df63"\n  },\n  ".claude/settings.json": {\n    "keys": [\n      "hooks",\n      "permissions.deny"\n    ],\n    "parts": {\n      "hooks.PostToolUse": [\n        "7658b9293cc48fe4a73d6dd0ab2cf75c4db285394ed23f015eb7e127b62ccb64"\n      ],\n      "hooks.PreToolUse": [\n        "320b1a0ee1b1b242c20b5b7024a8019b1202ac450b654436b608eb4d100f33b1",\n        "7658b9293cc48fe4a73d6dd0ab2cf75c4db285394ed23f015eb7e127b62ccb64"\n      ],\n      "hooks.SessionStart": [\n        "f622bde8fc49ebdd3fff4ba8711dcb5647c6c9b8f6ddf8b14c4bd06c83847cb2"\n      ],\n      "hooks.UserPromptSubmit": [\n        "999e151208fa27c91a47844bad3514fd9fd994d86d046a5a4c0bd0f0a529e486"\n      ],\n      "permissions.deny": [\n        "1360bf267715e5649d28c4f3bc109c9827aff260f5f35affede31eb3ac60ea69",\n        "c722f3539ffcdfc3488ad8dd572c07dab8f0edeb70ba286845b47834c560591c",\n        "3a457dc4f1d16e68ef0b6fbcdcc8c068413c6b76230136483c5c051cab583370",\n        "acc499aa86336b58ea94e5d9ead338816d4736a24d2b49230c6033c6e20a120a",\n        "350d5f527a917b0af99c3383cbdd56972005aeb5c0d4873408b1167b335cd26d",\n        "70ef3dc6d983336045eaaea36e28933cc4300e90a59d6882f6681fb799327d66",\n        "ef56d71bb25fc8592e3d04da1d434919afc980545eaa28ed6334d86d4cb9da90",\n        "369baf40dcac50ac4f88658e4e76209ff19b6dfb7dfef074f3b0724614bc1af7",\n        "ba74ff6900af360174302572ba7d5c6e1c051ddb7a901498edb85478aacee68c",\n        "0adf9cc24556275870869518eec49eed75ecac39d34f77dcd840eada1eafe393",\n        "14866f3f9f5b2f377dfcededc3f7ba9a79b15ea96eaadcbe39bd71da77b9662c",\n        "ddee424d5af11c163b68ccc116da82507b61ac7e40da61b65d2e6316f5f94a15",\n        "16f0969f96b8b314b637e15efd96234908bf090a1a03cf5b469af15c5f4a2ec3",\n        "920eb60dbb43dbe9cd410af608312702cb650a530a7e7e4b73ef6fe3e50b8499",\n        "19adfd3ebfbb103d9d1eacda1a94729be48396ae067cfa54e9c7ea2f26892436",\n        "9a2fc3f8b8650c2b710a719c1ec3fa105cfd55dad33f3bdd4a4194a1a3225029",\n        "f2645a67998fee7d58b6e9e0f64713ea117a75fd5ee594d73b2ae450ea17be84",\n        "7f08b37e1d23e11f1e9d7e69202b29f55f18e790a3d173a506eb8ed740f17ee8",\n        "5d239c8607e9abad81e8ec91ae6774452995e2ab6cf1a13a933c5906e56b7ffd",\n        "3ff10a7eff09855dd8c605100d00f47b3cef0c487477a7bc9fcf3362dc6925cf",\n        "e788c701ddb97c73fb6b8135a00e6f7400ef062bcbe1c136c0d08d2f7d7592ef",\n        "9fb56eeb867166dc65954449575b8488fbc8b5a35045909785c0f871a7ce9fa9",\n        "a821acd5de461f36ea8ea77c55ef882818c5eaedb1eefadc1c91a00ccce1adfe",\n        "1df3ef1087e3be797583d26f2429b0ac0418e0751f8418b575d7a78d4b704960",\n        "982d047defcab869c89058a8f2ab7bb87a09267c08d6d649b10d8115b7f15bef",\n        "33195155e9e909338d211ea2a1d4e9899dda69ed20ba484540adb752b1bf5afb",\n        "9479c192848f2ac23d2451944c443cf3f17c71f9c3d7ce26af07de667c82fb90",\n        "6697146fecd89a0f9da7572c366e9ab25d298bba637aa122eb1c05f29632051a",\n        "dee95f0196243466cb95dba928ff0ddefdf3ab177f842eb3529b6af2e345c5d9",\n        "26d711766b3b2fbb877787225e4a8d83a3fa9808004af5d49d7f2775252116f5",\n        "9eda1d97d0e91738abb97dfd46b9f7e59242d703ae88550356a7bdca8fb9a23d",\n        "80e8ef9cd19396375d9aa334a610a0bf559e46f4be8e899cb27451c3e33a798c",\n        "e02ae417001bb7d93f71a48766eb7fd3c7a4e7fd074c6c800cef7e43f0a91f40",\n        "c750ab81f72f706649e979421f8d39989e502dbd473e8b17d9c35c843026d173",\n        "25b0c36f88e0699eb710e88c4b420a300a61e31f9e91e159a9725bae982e8645",\n        "ea22c6523efc8f366cd6d24b1f5a4248a61b2c0d9d5b3a233ebf1111e7175f4a",\n        "1f1bd76d5ecb94c32714d1b79609373105565a5b19af3895971a7fdd4311dedf",\n        "3f325bd24dc4e94aa5021b87ce5ef64f79a585ea706cf94cd34fac399171d5f7",\n        "d815aea8c919fc1eaba184c078a1da84c7b6db81675ab3136df7e86505378861",\n        "fd1910de77163f1c87bee1ad402760fd97fba540f0dd8e98667c2617fa0a56ae",\n        "a115e0202e86ff3917346fe7d53486f9cd77b3ad9e175bea75189017f6a9d3ef",\n        "f6503d2471d500f9067b523df304c906548a2b77d9cfa72ed1c8d7978b9db8b6",\n        "4cb646a33ac60fdc564676a75cb7f7ba2b806682a165968ac31470c3c507f7e1",\n        "0c003ec2f8793927fbfd6bb97ff37d75d692a8900f9ef2d6bd3210000923ec5c",\n        "5616d4993da267c11e5487a3ef9235fe863d2f605b32a6785bdbd30ab834902c",\n        "595fe4158397309600af5af8acb5e8413a71ab32dd9c20b827af5af268ef18bc",\n        "bcc611d883bbc8e1ee3c5728b3ba7662d82cfb59f38fdfcfaa4dcc2c62122ad1",\n        "6205fb1e1dcc0b3f2d5c52ec372008c18b772cae9f1e2afa4a7e2a934647af82",\n        "ca5026020cd89775b85f1713989ff4d284593de5784b7b441be2a3f8ab06e0e9",\n        "3e5ac080515ad407b80cf02ecf859caf1bfe0a990dc821aa4e12ba19eb56c3f5",\n        "7588bd15ac97dac71ff56b6d10fbec2b59ada23d89696ad5d2d73deece6c825d",\n        "602e935e664cbdc81399be4067c0e0290112026ceb3a15d716eadd9d28128169"\n      ]\n    }\n  },\n  ".claude/skills/handoff/SKILL.md": {\n    "whole": "0fd33fbf8b1fa23d1808d5947f4902b017eb11ef3af001169a1c511bb8793cc4"\n  },\n  ".claude/skills/self-check/SKILL.md": {\n    "whole": "62988a26c1df8dc78f3b850fab7defdb044b1953018e7630b541525f9bee322b"\n  },\n  ".codex/hooks.json": {\n    "keys": [\n      "hooks"\n    ],\n    "parts": {\n      "hooks.PreToolUse": [\n        "098c2314de00672df233f7682d5d1efb6f3d103275b68fb3546e1b162fd7df28"\n      ],\n      "hooks.SessionStart": [\n        "a796b5634cf98139f9ae77e8534343c3a18bb2238c2a338c872c7bd956671bf6"\n      ],\n      "hooks.UserPromptSubmit": [\n        "ac4f03e09d06efcad803da69c836d018ec9b68db026b376a858f9ad6b9e18ebd"\n      ]\n    }\n  },\n  ".codex/rules/handoff.rules": {\n    "whole": "563889da3fba71ea5dedd9a11fe1d73a8d5733583d08b49e61978e657bc73f5e"\n  },\n  ".gitattributes": {\n    "regions": {\n      "換行規則": "43b6cb33fc8260fc6074609771d800cd004a4e2e4b553c1902bed5d7eeb258ea"\n    }\n  },\n  ".gitignore": {\n    "regions": {\n      "祕密與本機檔": "3ee5bbda993289a60ba067ea6ab42473cee15d7428a4c566d39cd75021108951"\n    }\n  },\n  "AGENTS.md": {\n    "regions": {\n      "共用制度": "9f64a8118c77fac4371294cb49e4c297aed854b8280fce14d44fab0225d601e9",\n      "按需讀取": "3aa84aaec0b8aec0b39de2f7f532d3de3323f45ef71308f9434812811cbabdb7"\n    }\n  },\n  "ARCHITECTURE.md": {\n    "regions": {\n      "共用結構": "d67eea06897a9b336d19ff9133718a73aae71120da9173327f5ffd29f866192f"\n    }\n  },\n  "CLAUDE.md": {\n    "whole": "7c8dfd6a66ffe34e39388343ff3e5eb20d74ed59a6455ee7c8b062ed7b1ce404"\n  },\n  "README.md": {\n    "regions": {\n      "協作方式": "4d30390598ba181b238effb532c229963b3aa94b91a4bb8caaeac84f9af5b1b4"\n    }\n  },\n  "docs/doc-guide.md": {\n    "regions": {\n      "共用文件規定": "4eb2629cc2699ad549bdf748e26ce28308967757dc87ecd4556c54a4351e2717"\n    }\n  },\n  "docs/glossary.md": {\n    "regions": {\n      "共用名詞": "b01c946dc275d3849361caeff44f9e4bd662c26fbd6500ae9272d7f982969fa6",\n      "檔頭": "a0ba29ce465f7846fdfff394e9cc41ffa52c5bbd0e2428e7e0b8330148f757e4"\n    }\n  },\n  "docs/history.md": {\n    "regions": {\n      "檔頭": "c41fa676e3651e57b6311ebe88e6d75882f52367d38c95dcca2e14baf6632b31"\n    }\n  },\n  "docs/rationale.md": {\n    "regions": {\n      "共用規則的理由": "dd351338a6cdbb845e6083dc7a7ee1566446d0e7853dd432145c0bded10f3a02",\n      "檔頭": "cbe80784b5448feb94f908a5fffefab7c5f7cee6ff0ab7395ce45d4b00c1bc80"\n    }\n  },\n  "docs/roadmap.md": {\n    "regions": {\n      "檔頭": "6257d2a8b2d8b831f3ea4e35a62e9923f4dfc1eebfb78f17a7c5ebba83b0d63a"\n    }\n  }\n}\n\n\ndef fingerprint(value):\n    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(\',\', \':\'))\n    return hashlib.sha256(raw.encode(\'utf-8\')).hexdigest()\n\n\ndef region_text(text, name):\n    lines = text.splitlines()\n    prefix = \'<!-- \' if any(line.startswith(\'<!-- \' + name + \'開始\') for line in lines) else \'# \'\n    starts = [i for i, line in enumerate(lines) if line.startswith(prefix + name + \'開始 \')]\n    end = prefix + name + \'結束\' + (\' -->\' if prefix == \'<!-- \' else \'\')\n    if len(starts) != 1 or lines.count(end) != 1 or lines.index(end) <= starts[0]:\n        raise ValueError(\'區段標記缺失、重複或順序有誤：\' + name)\n    return \'\\n\'.join(lines[starts[0]:lines.index(end) + 1])\n\n\ndef wiring_parts(text, keys):\n    """以事件、分組條件和處理器為單位。允許專案另加接線與禁止條目。"""\n    data = json.loads(text)\n    parts = {}\n    for key in keys:\n        value = data\n        for field in key.split(\'.\'):\n            value = value[field]\n        if key == \'hooks\':\n            for event, groups in value.items():\n                for group in groups:\n                    for handler in group[\'hooks\']:\n                        parts.setdefault(\'hooks.\' + event, []).append(\n                            fingerprint([group.get(\'matcher\'), handler]))\n        elif key == \'permissions.deny\' and isinstance(value, list):\n            parts[key] = [fingerprint(item) for item in value]\n        else:\n            raise ValueError(\'設定鍵格式不符：\' + key)\n    return parts\n\n\ndef managed_problems():\n    bad = []\n    for rel, spec in MANAGED.items():\n        path = pathlib.Path(rel)\n        if not path.is_file():\n            continue  # 缺檔由第 11 項列出\n        try:\n            text = path.read_text(encoding=\'utf-8\')\n            if \'whole\' in spec and fingerprint(text) != spec[\'whole\']:\n                bad.append(rel + \' 與部署範本不同\')\n            for name, expected in spec.get(\'regions\', {}).items():\n                if fingerprint(region_text(text, name)) != expected:\n                    bad.append(\'%s 的「%s」與部署範本不同\' % (rel, name))\n            if \'keys\' in spec:\n                current = wiring_parts(text, spec[\'keys\'])\n                for key, expected in spec[\'parts\'].items():\n                    if any(current.get(key, []).count(item) != 1 for item in expected):\n                        bad.append(\'%s 的 %s 缺少、重複或改動了共用設定\' % (rel, key))\n        except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:\n            bad.append(\'%s 無法核對共用內容：%s\' % (rel, exc))\n    return bad\n\n\ndef reference_problems(files):\n    """只查共用協作文件，避免誤報專案自己的其他文件與範例。\n\n    只認不會跟專案用語撞到的寫法：範本說明或部署包的章節、帶版本前綴的決策或需求編號。\n    單獨的 Q 加數字、「見」加章節號可能是專案自己的待決事項、章節或術語（例如模型量化等級），不擋；\n    共用內容本身由建置時的範本檢查與上面的共用摘要把關。\n    """\n    pattern = re.compile(r\'(?:範本說明|部署包)\\s*第?\\s*\\d+(?:\\.\\d+)*\\s*節\'\n                         r\'|(?<![A-Za-z0-9_])v\\d+\\s*[QFD]\\d+(?![A-Za-z0-9_])\')\n    return [\'%s:%d 引用未部署的範本章節或決策編號：%s\' % (path, n, match.group())\n            for path in files if path.as_posix() in REQUIRED_PATHS or path.as_posix() == DECISION_FILE\n            for n, line in enumerate(strip_code(path.read_text(encoding=\'utf-8\')).splitlines(), 1)\n            if (match := pattern.search(line))]\n\n\ndef required_index_problems():\n    """Git 的 stage 0 一般檔案才會跟著下一次提交到別台機器。"""\n    listing = git_out(\'ls-files\', \'--stage\', \'-z\', \'--\', *REQUIRED_PATHS)\n    if listing is None:\n        return [\'無法讀取 Git 暫存區\']\n    regular = set()\n    for entry in listing.split(\'\\0\'):\n        if entry:\n            meta, path = entry.split(\'\\t\', 1)\n            mode, _, stage = meta.split()\n            if stage == \'0\' and mode in (\'100644\', \'100755\'):\n                regular.add(path)\n    return [rel for rel in REQUIRED_PATHS if rel not in regular or\n            not pathlib.Path(rel).is_file() or pathlib.Path(rel).is_symlink()]\n\n\ndef check_staged_consistency():\n    """本次文件／檢查器不得部分 stage，才能用工作樹檢查證明提交內容。"""\n    def names(*args):\n        p = subprocess.run([\'git\', \'diff\', \'--name-only\', \'-z\', *args],\n                           capture_output=True, text=True, encoding=\'utf-8\')\n        if p.returncode:\n            raise RuntimeError(\'無法讀取 Git 提交集合\')\n        return set(filter(None, p.stdout.split(\'\\0\')))\n    staged = names(\'--cached\')\n    dirty = names()\n    return sorted(p for p in staged & dirty if p.endswith(\'.md\') or p in REQUIRED_PATHS)\n\n\ndef main():\n    ap = argparse.ArgumentParser()\n    ap.add_argument(\'--quiet\', action=\'store_true\')\n    ap.add_argument(\'--staged\', action=\'store_true\', help=\'提交前檢查，拒絕本次文件／檢查器部分 stage\')\n    ap.add_argument(\'--docs-only\', action=\'store_true\',\n                    help=\'只查文件，不查交接快照（第 7 項）\')\n    args = ap.parse_args()\n\n    if args.staged:\n        missing = required_index_problems()\n        if missing:\n            print(\'[index] 暫存區或工作樹缺少必備的一般檔案：\' + \'、\'.join(missing))\n            print(\'判定：未達成——必備檔案不齊\')\n            return 2\n        partial = check_staged_consistency()\n        if partial:\n            print(\'[index] 🔴 本次文件／必備檔有未暫存變更，請先核對並重新 stage：\' + \'、\'.join(partial))\n            return 2\n    files, gone = split_missing(tracked_md())\n    others, gone_others = split_missing(tracked(*PLACEHOLDER_GLOBS))\n    gone = sorted(set(gone) | set(gone_others))\n    if not files:\n        print(\'找不到 tracked markdown——請在專案根目錄執行，且檔案已 git add\')\n        print(\'判定：未驗證——一項都沒查到\')\n        return 1\n\n    problems = 0\n    skipped = []\n    if gone:\n        problems += len(gone)\n        print(f\'[files]   🔴 {len(gone)} 個檔 Git 還在追蹤、工作樹上卻沒有，其餘各項沒查到它們：\')\n        for p in gone:\n            print(f\'            {p.as_posix()}\')\n        print(\'            搬走或刪掉的，先 git add 舊路徑與新路徑再跑；誤刪的用 git restore 還原\')\n\n    total, dead = check_links(files)\n    if not args.quiet:\n        print(f\'[links]   檢查 {total} 個相對連結\')\n    if dead:\n        problems += len(dead)\n        print(f\'[links]   🔴 {len(dead)} 個死連結：\')\n        for b in dead:\n            print(f\'            {b}\')\n\n    stale = check_stale(files)\n    if stale:\n        problems += len(stale)\n        print(f\'[stale]   🔴 {len(stale)} 處過期字串：\')\n        for b in stale:\n            print(f\'            {b}\')\n\n    undated = check_dates(files)\n    if undated:\n        problems += len(undated)\n        print(f\'[dates]   🔴 {len(undated)} 份缺「最後更新」標頭：\')\n        for b in undated:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[dates]   受管目錄全部有「最後更新」標頭\')\n\n    left = check_placeholders(others)\n    if left:\n        problems += len(left)\n        print(f\'[holes]   🔴 {len(left)} 處殘留佔位符（部署訪談沒填完，照文件做會失敗）：\')\n        for b in left:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[holes]   沒有殘留的佔位符\')\n\n    found_handoff, busy = check_busy_field(files)\n    if busy:\n        problems += len(busy)\n        print(f\'[busy]    🔴 {len(busy)} 處「工作中」欄位問題：\')\n        for b in busy:\n            print(f\'            {b}\')\n    elif not found_handoff:\n        skipped.append(\'工作中欄位\')\n        print(\'[busy]    沒有 HANDOFF.md，跳過這一項\')\n    elif not args.quiet:\n        print(\'[busy]    HANDOFF.md 的「工作中」欄位在位\')\n\n    if args.docs_only:\n        skipped.append(\'交接快照\')\n        print(\'[snap]    --docs-only：跳過交接快照檢查\')\n    else:\n        snap = check_snapshot(files)\n        if snap:\n            problems += len(snap)\n            print(f\'[snap]    🔴 {len(snap)} 處交接快照問題：\')\n            for b in snap:\n                print(f\'            {b}\')\n        elif not args.quiet:\n            print(\'[snap]    交接快照的欄位、章節與行數都合格（內容仍由 B6 核對）\')\n\n    entry = check_entry()\n    if entry:\n        problems += len(entry)\n        print(f\'[entry]   🔴 {len(entry)} 處常態入口問題：\')\n        for b in entry:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[entry]   常態入口在行數與位元組預算內，沒有金鑰樣式的字串\')\n\n    reasons = check_reasons()\n    if reasons:\n        problems += len(reasons)\n        print(f\'[reasons] 🔴 {len(reasons)} 處專用規則的理由連結問題：\')\n        for b in reasons:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[reasons] 每條專用規則都連到理由檔裡找得到的段落\')\n\n    pairs, fixes, why = check_history_pairs()\n    if why:\n        skipped.append(\'歷史配對\')\n        print(f\'[history] 沒查：{why}\')\n    if pairs:\n        problems += len(pairs)\n        print(f\'[history] 🔴 {len(pairs)} 個 commit 改了專用規則或例外，同一個 commit 卻沒改 {HISTORY_FILE}\'\n              f\'（純文字校正要在 commit 訊息寫「{TEXT_FIX_MARK}」）：\')\n        for b in pairs:\n            print(f\'            {b}\')\n    if fixes:\n        print(f\'[history] 🟡 {len(fixes)} 個 commit 自稱純文字校正、沒改 {HISTORY_FILE}，請逐筆核對沒改規範含義：\')\n        for b in fixes:\n            print(f\'            {b}\')\n    elif not (pairs or why or args.quiet):\n        print(f\'[history] 改了專用規則或例外的 commit 都同時改了 {HISTORY_FILE}\')\n\n    structure = check_structure(files)\n    structure += managed_problems()\n    structure += reference_problems(files)\n    if structure:\n        problems += len(structure)\n        print(f\'[struct]  🔴 {len(structure)} 處結構問題：\')\n        for b in structure:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[struct]  必備路徑與段落標題齊全，現行文件都出現在 ARCHITECTURE.md，專案本體的路徑都存在\')\n\n    recipes = check_recipes()\n    if recipes:\n        problems += len(recipes)\n        print(f\'[recipes] 🔴 {len(recipes)} 處操作食譜問題：\')\n        for b in recipes:\n            print(f\'            {b}\')\n    elif not args.quiet:\n        print(\'[recipes] 操作食譜與指標的格式合格（沒有食譜也算）\')\n\n    docs, why = check_documents()\n    for w in why:\n        skipped.append(\'協作文件\')\n        print(f\'[docs]    沒查：{w}\')\n    if docs:\n        problems += len(docs)\n        print(f\'[docs]    🔴 {len(docs)} 處協作文件之間的問題：\')\n        for b in docs:\n            print(f\'            {b}\')\n    elif not (why or args.quiet):\n        print(\'[docs]    HANDOFF 引用的項目 ID 都在路線圖，理由檔的段落都有規則或決策連進來，歷史紀錄舊筆沒被改\')\n\n    if args.staged:\n        refreshed = check_handoff_refreshed()\n        if refreshed:\n            problems += len(refreshed)\n            print(f\'[refresh] 🔴 {refreshed[0]}\')\n        elif not args.quiet:\n            print(\'[refresh] 不是交棒提交，或交棒時交接時間有更新\')\n\n    counts = check_counts(files)\n    if counts:\n        print(f\'[counts]  🟡 {len(counts)} 處硬編數量（會自己過期，建議改成不寫數字）：\')\n        for b in counts:\n            print(f\'            {b}\')\n\n    fill = check_fill_later(files)\n    if fill:\n        print(f\'[fill]    🟡 {len(fill)} 處還留著「<部署後填>」（剛部署是正常的；回報文件已填好之前要清掉）：\')\n        for b in fill:\n            print(f\'            {b}\')\n\n    print()\n    if problems:\n        line = f\'判定：未達成——{problems} 個問題需修正（🟡 只是提醒，不計入）\'\n        if skipped:\n            line += f\'；另有 {len(skipped)} 項未驗證（{"、".join(skipped)}）\'\n        print(line)\n        return 2\n    if skipped:\n        print(f\'判定：未驗證——{len(skipped)} 項跳過（{"、".join(skipped)}），其餘乾淨\')\n        return 1\n    print(\'判定：通過——機械檢查全部乾淨（語意與「待辦是否真的完成」仍由交接程序 B6 核對）\')\n    return 0\n\n\nif __name__ == \'__main__\':\n    sys.exit(main())\n'
TEMPLATES['tools/verify_state.py'] = '#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"""一鍵現況查證（交接用）。把接手查證從 5+ 個 AI 回合壓到 1 個回合（省 token）。\n\n用法（專案根目錄執行）：\n  python -X utf8 tools/verify_state.py\n\n輸出＝緊湊 key=value 事實快照 ＋ 最後一行判定；與 HANDOFF.md「專案驗證與期望快照」比對\n即完成查證。腳本不判斷**期望值**（那放 HANDOFF，會隨進度變，避免兩處維護）——但\n**「這一項失敗了」「這一項沒驗到」本身就是事實**，所以一定會反映在結束碼上。\n\n每項檢查保留細的狀態，共五種：\n  PASS           ＝ 通過\n  FAIL           ＝ 服務回答了，但答得不對（HTTP 非預期、命令非零退出、expect 沒出現）\n  ERROR          ＝ 根本沒問到（連線失敗、timeout、未預期例外）——不要自己推論成「未配置」\n  SKIP           ＝ 這台機器缺配置（憑證、BASE、執行檔）\n  NOT_CONFIGURED ＝ 還沒填任何檢查項\n最後一行只用三種判定：PASS 是通過；FAIL 是未達成；ERROR、SKIP、NOT_CONFIGURED 是未驗證。\n結束碼：0 全部通過、1 有未驗證、2 有未達成（兩者都有時回 2）。\n**沒驗到不等於通過**：舊版缺配置、還沒填檢查項都回 0，「exit 0 就算驗過」的下游流程會\n把沒查的東西當成查過；更早的版本連命令非零退出都回 0。\n\n接棒與交棒時 .bootstrap/handoff.py 會帶環境變數 VERIFY_STATE_REUSE=1，表示准許沿用上次的結果；本檔預設不理會，一律完整跑。\n測試很久的專案可以自己加：同一台、同一天、會影響結果的檔都沒變、上次完整跑全部通過，才沿用，並在判定那一行寫明沿用\n哪一次。查服務現況的項目（HTTP、容器）不能沿用。手動跑不帶這個變數。\n\nsource: src/kit v2027-01-02 — 初裝範本版本。\n安裝後整份檔案由專案維護，骨架更新不覆寫。可依專案需要調整檢查項或包裝自己的驗證命令。\n"""\nimport argparse\nimport json\nimport os\nimport subprocess\nimport sys\nimport urllib.error\nimport urllib.request\n\n# ── 專案設定（部署後填這裡）──────────────────────────────────\nBASE = os.environ.get(\'PROJECT_BASE_URL\', \'\')   # 例：https://example.com\nSECRET_FILE = \'.env\'                            # 憑證來源檔\nSECRET_KEY = \'API_KEY\'                          # 檔內的變數名\n\n# (顯示名稱, 相對路徑或完整 URL, 是否需要憑證[, 預期])\n# 第 4 個元素可省；省略＝只要 HTTP 2xx 就算 PASS。填 int＝必須正好是這個狀態碼\n# （例如 401，用來驗「保護真的生效」）；填 str＝這段字必須出現在回應裡。\n# **只把「有回應」當成正常是不夠的**：200 配一個空的錯誤頁照樣會 PASS，所以會\n# 影響交接判斷的那幾項請填 expect。\nHTTP_CHECKS = [\n    # (\'health\', \'/api/health\', False, \'ok\'),\n]\n# (顯示名稱, 命令 list)\nCMD_CHECKS = [\n    # (\'containers\', [\'docker\', \'ps\', \'--format\', \'{{ .Names }}\']),\n]\n# ── 專案設定結束 ──────────────────────────────────────────────\n\nOK_STATUS = range(200, 300)\n_SECRET = None\n\n\ndef read_secret():\n    """從 SECRET_FILE 讀憑證；讀不到回 None（呼叫端標 SKIPPED，不得自行找憑證）。"""\n    try:\n        for line in open(SECRET_FILE, encoding=\'utf-8\'):\n            if line.startswith(SECRET_KEY + \'=\'):\n                return line.split(\'=\', 1)[1].strip()\n    except OSError:\n        pass\n    return None\n\n\ndef mask(text):\n    """把憑證值從要印出來的字串裡遮掉。\n\n    這一層是必要的，因為印出來的東西有兩個來源不在我們控制下：命令的 stdout／stderr，\n    以及例外訊息（urllib 的錯誤字串會帶上整個 URL，而有些服務把 token 放在 query）。\n    交接快照會被貼進 HANDOFF、貼進對話、貼進 issue——祕密只要漏一次就等於洩漏。\n    """\n    if not _SECRET or len(_SECRET) < 4:\n        return text\n    return text.replace(_SECRET, \'***\')\n\n\ndef say(line):\n    print(mask(line))\n\n\ndef http(name, path, key, expect=None):\n    url = path if path.startswith(\'http\') else BASE.rstrip(\'/\') + path\n    req = urllib.request.Request(url)\n    if key:\n        req.add_header(\'Authorization\', f\'Bearer {key}\')\n    try:\n        with urllib.request.urlopen(req, timeout=20) as r:\n            body = r.read(4000).decode(\'utf-8\', \'replace\')\n            try:\n                data = json.loads(body)\n                brief = str(len(data)) + \' items\' if isinstance(data, list) else \'json ok\'\n            except json.JSONDecodeError:\n                brief = f\'{len(body)} bytes\'\n            if isinstance(expect, int) and r.status != expect:\n                say(f\'{name}=FAIL http={r.status} 預期 {expect}\')\n                return \'FAIL\'\n            if isinstance(expect, str) and expect not in body:\n                say(f\'{name}=FAIL http={r.status} 回應裡沒有「{expect}」 {brief}\')\n                return \'FAIL\'\n            if expect is None and r.status not in OK_STATUS:\n                say(f\'{name}=FAIL http={r.status} {brief}\')\n                return \'FAIL\'\n            say(f\'{name}=PASS http={r.status} {brief}\')\n            return \'PASS\'\n    except urllib.error.HTTPError as e:\n        # 4xx／5xx 也是回答。expect 指定了這個碼就算通過（驗「401 保護生效」用）。\n        if isinstance(expect, int) and e.code == expect:\n            say(f\'{name}=PASS http={e.code}（預期）\')\n            return \'PASS\'\n        say(f\'{name}=FAIL http={e.code}\')\n        return \'FAIL\'\n    except Exception as e:                      # 連線層錯誤：印事實，不下「未配置」結論\n        say(f\'{name}=ERROR {type(e).__name__}: {e}\')\n        return \'ERROR\'\n\n\ndef cmd(name, argv):\n    try:\n        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)\n        # 先遮罩完整字串，再做換行整理與截斷，否則憑證跨摘要邊界會洩出前綴。\n        out = \' | \'.join(l.strip() for l in mask(p.stdout).strip().split(\'\\n\') if l.strip())\n        tail = out[:300] or mask(p.stderr).strip()[:200]\n        # 非零退出碼**不得被吞掉**：舊版只印 `=rc7` 然後回 0（2026-11-02 改）。\n        status = \'PASS\' if p.returncode == 0 else \'FAIL\'\n        say(f\'{name}={status} rc{p.returncode} {tail}\')\n        return status\n    except FileNotFoundError:\n        say(f\'{name}=SKIP（本機沒有 {argv[0]}）\')\n        return \'SKIP\'\n    except Exception as e:\n        say(f\'{name}=ERROR {type(e).__name__}: {e}\')\n        return \'ERROR\'\n\n\ndef verdict(results):\n    """三種判定：有 FAIL 是未達成（2），有 ERROR／SKIP／NOT_CONFIGURED 是未驗證（1），否則通過（0）。"""\n    failed = [n for n, s in results if s == \'FAIL\']\n    unverified = [n for n, s in results if s in (\'ERROR\', \'SKIP\', \'NOT_CONFIGURED\')]\n    if failed:\n        line = \'判定：未達成——%d 項沒通過（%s）\' % (len(failed), \'、\'.join(failed))\n        if unverified:\n            line += \'；另有 %d 項未驗證（%s）\' % (len(unverified), \'、\'.join(unverified))\n        return 2, line\n    if unverified:\n        return 1, (\'判定：未驗證——%d 項沒驗到（%s），沒驗到不等於通過\'\n                   % (len(unverified), \'、\'.join(unverified)))\n    return 0, \'判定：通過——%d 項全部通過\' % len(results)\n\n\ndef main(argv=None):\n    global _SECRET\n    ap = argparse.ArgumentParser()\n    ap.parse_args(argv)\n\n    if not HTTP_CHECKS and not CMD_CHECKS:\n        print(\'verify_state=NOT_CONFIGURED（尚未填 HTTP_CHECKS／CMD_CHECKS，見本檔頂端）\')\n        code, line = verdict([(\'verify_state\', \'NOT_CONFIGURED\')])\n        print(line)\n        return code\n\n    _SECRET = read_secret()\n    results = []\n    for entry in HTTP_CHECKS:\n        name, path, need_key = entry[0], entry[1], entry[2]\n        expect = entry[3] if len(entry) > 3 else None\n        if need_key and not _SECRET:\n            say(f\'{name}=SKIP（{SECRET_FILE} 沒有 {SECRET_KEY}\'\n                \'——先確認是不是設定沒帶到，再下結論）\')\n            results.append((name, \'SKIP\'))\n            continue\n        if not BASE and not path.startswith(\'http\'):\n            say(f\'{name}=SKIP（未設 PROJECT_BASE_URL）\')\n            results.append((name, \'SKIP\'))\n            continue\n        results.append((name, http(name, path, _SECRET if need_key else None, expect)))\n\n    for entry in CMD_CHECKS:\n        results.append((entry[0], cmd(entry[0], entry[1])))\n\n    tally = {}\n    for _, status in results:\n        tally[status] = tally.get(status, 0) + 1\n    print(\'verify_state=\' + \' \'.join(\n        \'%s:%d\' % (s, tally[s]) for s in (\'PASS\', \'FAIL\', \'ERROR\', \'SKIP\') if tally.get(s)))\n    code, line = verdict(results)\n    print(line)\n    return code\n\n\nif __name__ == \'__main__\':\n    sys.exit(main())\n'
KIT = {'version': '2027-01-02', 'owners': OWNERS, 'templates': TEMPLATES}


# ── 以下原樣取自 tools/sync_project.py（update 模式與 sync_project.py 共用同一套合併邏輯）──
INSERTS = ('before-first-h2', 'end')


def by_update(updates, kind):
    return tuple(rel for rel, update in updates.items() if update == kind)


SKILL_DIR = '.bootstrap/handoff/'


SKILL_ENTRY = SKILL_DIR + 'SKILL.md'


LEGACY_SKILL_DIR = '.claude/skills/handoff/'


LEGACY_SKILL = LEGACY_SKILL_DIR + 'SKILL.md'


LEGACY_HOOKS = '.claude/hooks/'


HANDOFF_PROGRAM = '.bootstrap/handoff.py'


TURN_SCRIPT = 'handoff-turn.sh'


TURN_FILES = ('.bootstrap/hooks/' + TURN_SCRIPT, '.bootstrap/handoff_turn.py')


SELF_CHECK = ('.bootstrap/self-check/SKILL.md', '.bootstrap/self-check/report.tmpl',
              '.claude/skills/self-check/SKILL.md', '.agents/skills/self-check/SKILL.md')


SKILL_PARTS = tuple(rel for rel in by_update(UPDATES, 'whole')
                    if rel.startswith(SKILL_DIR) and rel != SKILL_ENTRY)


WHOLE = SKILL_PARTS + (SKILL_ENTRY,) + tuple(
    rel for rel in by_update(UPDATES, 'whole') if not rel.startswith(SKILL_DIR))


SURGICAL = 'tools/check_system.py'


SETTINGS_START = '# ── 專案設定（部署後依實際情況調整）'


SETTINGS_END = '# ── 專案設定結束'


WIRING = by_update(UPDATES, 'wiring')


BASE_SCRIPTS = ('git-freshness.sh', 'pre-push-handoff.sh')


OWNED_SCRIPTS = BASE_SCRIPTS + (TURN_SCRIPT,)


CODEX_WIRING = '.codex/hooks.json'


CODEX_LAUNCHER = '.bootstrap/hooks/codex-hook.cmd'


CODEX_RULES = '.codex/rules/handoff.rules'


AG_WIRING = '.agents/hooks.json'


AG_WRAPPER = '.bootstrap/hooks/ag-wrap.sh'


PARTIAL = by_update(UPDATES, 'lines')


INSTANCE = by_update(UPDATES, 'seed')


MOVES = (('ARCHITECT.md', 'ARCHITECTURE.md'),
         ('docs/ai-notes/roadmap.md', 'docs/roadmap.md'),
         ('tools/check_docs.py', 'tools/check_system.py'))


BUSY_FIELD = '- **工作中**：無（已交棒）'


HANDOFF_RENAMES = (('- **待續分支**', '- **工作分支**'), ('權威分支：', '預設分支：'),
                   ('## 服務查證與期望快照', '## 專案驗證與期望快照'))


VERIFY_FIELD = '- **驗證指令**：%s'


DEFAULT_VERIFY = '`python -X utf8 tools/verify_state.py`（沒有 `python` 就用 `python3`）'


OUTSIDE_SECTION = ['## repo 外成果', '',
                   '- <未填：有 repo 外的成果就寫位置、已確認的狀態、待辦；沒有就寫「無」>', '']


REGIONS = {rel: tuple((r['name'], r['insert']) for r in entry.get('regions', ()))
           for rel, entry in OWNERS.items() if entry.get('regions')}


SHARED_REGION = '共用制度'


SHARED_START = '<!-- %s開始' % SHARED_REGION


SHARED_END = '<!-- %s結束 -->' % SHARED_REGION


LEGACY_HANDOFF_HEADINGS = ('## 開工第一件事', '## 跨模型／跨機器協作規範')


LEGACY_RULES_HEADING = '## 鐵律'


def read(p):
    return p.read_text(encoding='utf-8') if p.exists() else None


def write(p, text):
    # 不用 Path.write_text(newline='')：那個參數要 3.10，見 verify_bootstrap.write_lf。
    with open(p, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


def split_settings(text, require_end):
    """切成（含起始標記的前段、專案設定、從結束標記起的後段）。切不開就回 None。"""
    lines = text.split('\n')
    i = next((k for k, l in enumerate(lines) if l.startswith(SETTINGS_START)), None)
    if i is None:
        return None
    j = next((k for k, l in enumerate(lines) if k > i and l.startswith(SETTINGS_END)), None)
    if j is None:
        if require_end:
            return None
        # 舊副本還沒有結束標記：退回用「設定區塊後的第一個非設定常數」當邊界。
        j = next((k for k, l in enumerate(lines) if k > i and l.startswith('COUNT_RE')), None)
        if j is None:
            return None
    return lines[:i + 1], lines[i + 1:j], lines[j:]


def merge_check_system(authority, current):
    """權威版的程式 ＋ 專案自己的設定。任一邊切不開就不動它（寧可不改，不要默默洗掉設定）。"""
    a = split_settings(authority, require_end=True)
    c = split_settings(current, require_end=False)
    if a is None:
        return None, '權威版切不出設定區塊（範本的標記被改壞了？）'
    if c is None:
        return None, '專案這份切不出設定區塊，不敢動——請人工比對'
    return '\n'.join(a[0] + c[1] + a[2]), None


def known_hook_commands(script):
    """只承認已發布的命令形狀，不用 shell 解析猜所有權（2026-11-03／R01）。

    Q117 把腳本從 .claude/hooks/ 搬到 .bootstrap/hooks/：兩個位置的形狀都認，舊接線才會被換成新的，
    而不是當成專案自己的 hook 留著、再補一組新的（同一支腳本掛兩次）。"""
    if script == TURN_SCRIPT:       # 後面的參數說是哪個事件；Codex 只接 prompt，多一個工具名，另有 Windows 的形狀
        unix = 'bash "$(git rev-parse --show-cdup).bootstrap/hooks/%s" ' % script
        return {unix + 'prompt', unix + 'title', unix + 'prompt codex',
                'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\').bootstrap\\hooks\\codex-hook.cmd" ' + script + ' prompt codex'}
    found = set()
    for unix, win in (('.claude/hooks/', '.claude\\hooks\\'), ('.bootstrap/hooks/', '.bootstrap\\hooks\\')):
        found |= {
            'bash ' + unix + script,
            'bash "$(git rev-parse --show-cdup)' + unix + script + '"',
            'cmd /d /c "$(git rev-parse --show-cdup)' + unix + 'codex-hook.cmd" ' + script,
            'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\')' + win + 'codex-hook.cmd" ' + script,
            'cmd /d /c "$((git rev-parse --show-cdup) -replace \'/\',\'\\\')' + win + 'codex-hook.cmd" ' + script
            + '; exit $LASTEXITCODE',
        }
    return found


def handler_scripts(handler):
    """這一個 handler 可確認由骨架擁有哪些腳本。

    `commandWindows` 也要看（2026-11-02）：Codex 的 Windows 接線把腳本名寫在那一欄，
    只看 `command` 的話「只有 Windows 命令」的 handler 會被當成專案自己的，於是骨架
    永遠不更新它，而落後的接線沒有任何徵兆。
    """
    if not isinstance(handler, dict):
        return frozenset()
    if handler.get('type') != 'command':
        return frozenset()
    commands = [handler[k] for k in ('command', 'commandWindows') if k in handler]
    for script in OWNED_SCRIPTS:
        if commands and all(isinstance(cmd, str) and cmd in known_hook_commands(script)
                            for cmd in commands):
            return frozenset((script,))
    return frozenset()


def scripts_in(group):
    """這一組 hook 裡可確認的骨架 handler；僅提到檔名不代表所有權。"""
    if not isinstance(group, dict):
        return frozenset()
    found = set()
    for h in group.get('hooks', []):
        found.update(handler_scripts(h))
    return frozenset(found)


def merge_group(auth_group, cur_group, event, key):
    """合併一組：骨架擁有的是**指向骨架腳本的那幾個 handler**，不是整組。

    2026-11-02 修（查核報告 F02）。舊版是 `cur[at] = deepcopy(g)`——只要一組裡有骨架
    handler，整組就被當成骨架的。於是專案把自己的 hook 加在同一組裡（`hooks` 陣列本來
    就能放多個，這是完全合法的形狀）就會被**靜默刪掉**，而輸出還寫著「專案其他設定原樣
    保留」。既有測試把專案的 hook 放在另一組，所以一直沒碰到這個形狀。

    組層設定（`matcher` 等）仍歸骨架：2026-09-13 那次事故要修的正是 matcher。但如果這
    一組裡有專案自己的 handler，而權威版又要改這一組的 matcher，那就會連專案那個
    handler 的觸發條件一起換掉——這種情況**拒絕並說清楚**，不要猜。
    """
    foreign = [h for h in cur_group.get('hooks', []) if not handler_scripts(h)]
    auth_own = [h for h in auth_group.get('hooks', []) if handler_scripts(h)]
    meta_now = {k: v for k, v in cur_group.items() if k != 'hooks'}
    meta_auth = {k: v for k, v in auth_group.items() if k != 'hooks'}
    # 缺 matcher 的預設是全事件，不能當成「沒有設定所以可直接補」（R02）。
    # 其餘組層欄位也保守比較；同組自訂 handler 的語意不得隨骨架升級改變。
    clash = sorted(k for k in set(meta_now) | set(meta_auth)
                   if meta_now.get(k) != meta_auth.get(k))
    if foreign and clash:
        return None, (
            '%s 的「%s」那一組裡有專案自己的 handler（%s），而權威版要改這一組的 %s'
            '（%s → %s）——改下去會連專案那個 handler 的觸發條件一起換掉，不敢猜。'
            '請把專案自己的 handler 搬到另一組，或人工比對'
            % (event, '、'.join(sorted(key)),
               '、'.join(str(h.get('command', h))[:40] for h in foreign),
               '、'.join(clash),
               '、'.join(str(meta_now.get(k, '<未設定>')) for k in clash),
               '、'.join(str(meta_auth.get(k, '<未設定>')) for k in clash)))
    merged = dict(meta_now)
    merged.update(meta_auth)
    merged['hooks'] = ([copy.deepcopy(h) for h in auth_own]
                       + [copy.deepcopy(h) for h in foreign])
    return merged, None


def merge_wiring(authority, current):
    """權威版的骨架 hook 接線 ＋ 專案自己的其他設定。

    回傳 (新內容, 說明, 錯誤)。新內容為 None 且無錯誤＝結構上已經一致，不要動它
    （照寫會把格式差異變成假變更，那種雜訊會讓人不再看同步輸出）。
    """
    try:
        a = json.loads(authority)
    except Exception as e:
        return None, None, '權威版不是合法 JSON（範本被改壞了？）：%s' % e
    try:
        c = json.loads(current)
    except Exception as e:
        return None, None, '專案這份不是合法 JSON，不敢動——請人工比對：%s' % e
    if not isinstance(c, dict) or not isinstance(c.get('hooks', {}), dict):
        return None, None, '專案這份的結構不是預期的 {"hooks": {...}}，不敢動——請人工比對'

    # 僅提到腳本名、同名客製腳本或複合命令均不自動認領，也不另補可能重複的 hook。
    # 回 conflict 保持整份零寫入，讓人明確決定如何拆開（R01）。
    for event, groups in c.get('hooks', {}).items():
        if not isinstance(groups, list):
            return None, None, event + ' 的分組不是陣列，不敢動'
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get('hooks', []), list):
                return None, None, event + ' 的 hook 分組格式不合法，不敢動'
            for handler in group.get('hooks', []):
                if not isinstance(handler, dict):
                    return None, None, event + ' 的 handler 不是物件，不敢動'
                mentions = any(s in str(handler.get(k, '')) for s in OWNED_SCRIPTS
                               for k in ('command', 'commandWindows'))
                if mentions and not handler_scripts(handler):
                    return None, None, event + ' 有提到骨架腳本但無法確認所有權的命令，請人工比對；未改任何接線'

    want = copy.deepcopy(c)
    hooks = want.setdefault('hooks', {})
    repaired = []
    for event, groups in a.get('hooks', {}).items():
        cur = hooks.get(event)
        cur = list(cur) if isinstance(cur, list) else []
        used = set()
        for g in groups:
            key = scripts_in(g)
            if not key:
                continue                      # 不指向骨架腳本的組，骨架不插手
            at = [i for i, x in enumerate(cur)
                  if i not in used and scripts_in(x) == key]
            if len(at) > 1:
                return None, None, (
                    '專案的 %s 有 %d 組都指向「%s」，不敢猜要更新哪一組——'
                    '請人工比對後只留一組' % (event, len(at), '、'.join(sorted(key))))
            if not at:
                cur.append(copy.deepcopy(g))
                used.add(len(cur) - 1)
                repaired.append('補回 %s 的接線' % '、'.join(sorted(key)))
                continue
            merged, err = merge_group(g, cur[at[0]], event, key)
            if err:
                return None, None, err
            cur[at[0]] = merged
            used.add(at[0])
        # 還指向骨架腳本、卻沒有任何權威組認領的組：分組方式跟權威版不一樣。
        # 舊版會在後面另外 append 一組，於是同一支腳本掛兩次（開場印兩遍、防呆跑兩次）。
        orphan = [x for i, x in enumerate(cur) if i not in used and scripts_in(x)]
        if orphan:
            return None, None, (
                '專案的 %s 有 %d 組指向骨架腳本、但分組方式跟權威版不同（%s）——'
                '直接補一組會讓同一支腳本掛兩次，整組換掉又會動到不屬於骨架的東西。'
                '請人工比對' % (event, len(orphan),
                             '；'.join('、'.join(sorted(scripts_in(x))) for x in orphan)))
        hooks[event] = cur

    # 權限的禁止清單（共用規則 6、7 交給工具擋的部分）：範本的每一條都要在，專案自己加的禁止
    # 與允許原樣保留。只補不刪：分不出專案那份多出來的是專案自己加的、還是範本已拿掉的舊條目。
    auth_deny = a.get('permissions', {}).get('deny', []) if isinstance(a.get('permissions'), dict) else []
    if auth_deny:
        perms = want.setdefault('permissions', {})
        if not isinstance(perms, dict) or not isinstance(perms.setdefault('deny', []), list):
            return None, None, '專案這份的 permissions 或 permissions.deny 格式不是預期的物件／陣列，不敢動——請人工比對'
        missing = [rule for rule in auth_deny if rule not in perms['deny']]
        if missing:
            perms['deny'].extend(missing)
            repaired.append('補上 %d 條權限禁止規則' % len(missing))

    if want == c:
        return None, None, None
    note = '；'.join(repaired) if repaired else '換成權威版接線，專案其他設定原樣保留'
    return json.dumps(want, ensure_ascii=False, indent=2) + '\n', note, None


def report_update(project, out=print):
    """寫入已完成。檢查的結束碼只決定第二項判定。"""
    out('更新：通過')
    if not (project / SURGICAL).is_file():
        out('制度檢查：未驗證（缺少 %s）' % SURGICAL)
        return
    try:
        result = subprocess.run([sys.executable, '-I', '-X', 'utf8', SURGICAL, '--quiet'],
                                cwd=project, capture_output=True, encoding='utf-8', errors='replace')
    except OSError as exc:
        out('制度檢查：未驗證（%s）' % exc)
        return
    for line in (result.stdout + result.stderr).splitlines():
        out('  ' + line)
    verdict = {0: '通過', 2: '未達成'}.get(result.returncode, '未驗證')
    out('制度檢查：%s（exit %d）' % (verdict, result.returncode))


def document_lines(text):
    """保留行號，忽略 Markdown 圍欄裡的範例。"""
    lines, fence = [], ''
    for line in text.split('\n'):
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ''
            lines.append('')
        elif match := re.match(r'^ {0,3}(`{3,}|~{3,})', line):
            fence = match[1]
            lines.append('')
        else:
            lines.append(line.rstrip())
    return lines


def repair_headings(authority, text, rel, plan):
    """由範本取標題。只用有唯一位置的範本原文或產生區段作錨點。"""
    notes = []
    source = document_lines(authority)
    levels = ('## ', '### ') if rel == 'AGENTS.md' else ('## ',)
    headings = [line for line in source if line.startswith(levels)]
    for head in headings:
        lines = document_lines(text)
        if head in lines or (head == '## 開發與驗證' and '## 成果在哪、怎麼確認' in lines):
            continue
        if rel == 'HANDOFF.md' and any(line.startswith(head + '（') for line in lines):
            continue
        # 自訂同層標題可能就是改名後的原節。不能另立一節切走原文。
        unknown = [l for l in lines if l.startswith(levels) and l not in headings]
        start = source.index(head) + 1
        anchor = next((l for l in source[start:] if l), '')
        previous = headings[headings.index(head) - 1] if head != headings[0] else None
        if (not unknown and (previous is None or previous in lines)
                and len(anchor) >= 8 and not anchor.startswith(('#', '- **'))
                and lines.count(anchor) == source.count(anchor) == 1):
            at = lines.index(anchor)
            if previous != next((l for l in reversed(lines[:at]) if l.startswith(levels)), None):
                plan.msgs.append('  MIGRATE %s：缺「%s」，請確認段落順序' % (rel, head))
                continue
            raw = text.split('\n')
            raw[at:at] = [head, '']
            text = '\n'.join(raw)
            notes.append('補上「%s」' % head)
        else:
            plan.msgs.append('  MIGRATE %s：缺「%s」，請確認名稱與原文歸屬' % (rel, head))
    return text, notes


def repair_roadmap_columns(text):
    """把 v3 路線圖項目表的舊欄名「誰」改成 v4 的「誰能動」（通則 3：依對照改舊名）。"""
    visible = document_lines(text)
    start = next((i for i, l in enumerate(visible) if l == '## 項目'), None)
    if start is None:
        return text, []
    raw = text.split('\n')
    changed = False
    for i in range(start + 1, len(raw)):
        if visible[i].startswith('## '):
            break
        line = visible[i].strip()
        if '|' not in line:
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if {'ID', '項目', '狀態', '相依', '優先', '誰'} <= set(cells) and '誰能動' not in cells:
            raw[i] = re.sub(r'(\|\s*)誰(\s*\|)', r'\1誰能動\2', raw[i], count=1)
            changed = True
    return ('\n'.join(raw), ['項目表欄名「誰」改「誰能動」']) if changed else (text, [])


def ensure_busy_field(text):
    """在「Git 狀態」那節補上「工作中」欄位。已經有就不動。"""
    visible = document_lines(text)
    if any(l.startswith('- **工作中**') for l in visible) or visible.count('## Git 狀態') != 1:
        return None
    lines = text.split('\n')
    git = visible.index('## Git 狀態')
    end = next((k for k in range(git + 1, len(lines)) if visible[k].startswith('## ')), len(lines))
    fields = [k for k in range(git + 1, end) if visible[k].startswith('- **')]
    if len(fields) != 1 or not visible[fields[0]].startswith('- **工作分支**：'):
        return None
    at = fields[0]
    lines.insert(at + 1, BUSY_FIELD)
    return '\n'.join(lines)


def ensure_handoff_v4(text):
    """v4 的交接欄位：改舊欄位名，補「驗證指令」欄位與「## repo 外成果」一節。內容不動。

    回傳 (新內容或 None, 註記)。驗證指令只沿用單一明確的指令，舊範本空位用預設；
    repo 外成果補的是「未填」，不替專案說「無」——有沒有要下一棒交棒時照實寫。
    """
    notes = []
    lines = text.split('\n')
    visible = document_lines(text)
    legacy = '## 服務查證與期望快照' in visible

    def matches(line, key):
        if key.endswith('分支：'):
            return line.startswith('- Repo：') and key in line
        return line == key or line.startswith((key + '：', key + '（'))

    for old, new in HANDOFF_RENAMES:
        hits = [k for k, line in enumerate(visible) if matches(line, old)]
        if len(hits) == 1 and not any(matches(line, new) for line in visible):
            at = hits[0]
            lines[at] = lines[at].replace(old, new, 1)
            notes.append('「%s」改名「%s」' % (old.strip('-*# ：'), new.strip('-*# ：')))
    visible = document_lines('\n'.join(lines))
    head = next((k for k, l in enumerate(visible) if l == '## 專案驗證與期望快照'), None)
    if (head is not None and visible.count('## 專案驗證與期望快照') == 1
            and not any(l.startswith('- **驗證指令**') for l in visible)):
        end = next((k for k in range(head + 1, len(lines)) if visible[k].startswith('## ')), len(lines))
        body = visible[head + 1:end]
        commands = [l.split('`')[1] for l in body if l.startswith('`') and l.count('`') >= 2]
        if (len(commands) > 1 or any(l.startswith('- **') for l in body)
                or (not commands and any(l and not l.startswith(('- 期望快照：', '<')) for l in body))):
            return ('\n'.join(lines) if notes else None), notes
        found = commands[0] if commands else None
        field = VERIFY_FIELD % ('`%s`' % found if found else DEFAULT_VERIFY)
        at = head + 2 if head + 1 < len(lines) and lines[head + 1] == '' else head + 1
        lines.insert(at, field)
        notes.append('補上「驗證指令」欄位')
    # 只有已知舊版且前節確實只有「無」時，才能認定原本沒有這一節。
    if (legacy and not any(l.startswith('## repo 外成果') for l in visible)
            and visible.count('## 地雷與注意事項') == 1 and head is not None and
            [l for l in visible[visible.index('## 地雷與注意事項') + 1:head] if l] == ['- 無。']):
        lines[head:head] = OUTSIDE_SECTION
        notes.append('補上「## repo 外成果」一節')
    return ('\n'.join(lines) if notes else None), notes


def ensure_progress_heading(text):
    """「## 已完成」改名「## 目前進度」，標題後面的註記保留，內容不動。已經是新名就不動。

    範本的 check_system.py 要求「目前進度」；不改名，已部署專案一同步就被擋。
    內容等該專案下次交棒時照 B6 整份重寫。
    """
    lines = text.split('\n')
    visible = document_lines(text)
    old = [k for k, l in enumerate(visible) if l == '## 已完成' or l.startswith('## 已完成（')]
    if len(old) != 1 or any(l.startswith('## 目前進度') for l in visible):
        return None
    for k in old:
        lines[k] = '## 目前進度' + lines[k][len('## 已完成'):]
    return '\n'.join(lines)


def region_marks(rel, name):
    """這個檔裡某個區段的 (開始標記前綴, 結束標記)。開始標記後面接 `source:` 版本標記。"""
    if rel.endswith('.md'):
        return '<!-- %s開始' % name, '<!-- %s結束 -->' % name
    return '# %s開始' % name, '# %s結束' % name


def region_span(text, start, end):
    """回傳 (起點, 終點) 或 None（沒有標記）；標記不成對、重複或順序反了就丟 ValueError。

    起點是開始標記那一行的行首，終點是結束標記那一行的行尾（不含換行）。
    """
    starts, ends = text.count(start), text.count(end)
    if starts == 0 and ends == 0:
        return None
    if starts != 1 or ends != 1:
        raise ValueError('%s 開始標記 %d 個、結束標記 %d 個，各要剛好 1 個'
                         % (start.split('開始')[0].lstrip('<!- #'), starts, ends))
    a = text.rfind('\n', 0, text.index(start)) + 1
    b = text.index(end) + len(end)
    if b <= a:
        raise ValueError('%s 結束標記在開始標記前面' % start.split('開始')[0].lstrip('<!- #'))
    return a, b


def merge_region(authority, current, rel, name, insert):
    """一個產生的區段：回傳 (新內容或 None, 說明, 錯誤)。標記外原樣保留。

    None 的新內容表示不必寫（已是權威版）。權威版沒有標記或裡面還有佔位符就是錯誤，
    不是「跳過」：那表示範本壞了，整段發下去會把專案的內容換成半成品。
    """
    start, end = region_marks(rel, name)
    try:
        span = region_span(authority, start, end)
    except ValueError as e:
        return None, None, '權威版 ' + str(e)
    if span is None:
        return None, None, '權威版 %s 沒有「%s」的標記' % (rel, name)
    block = authority[span[0]:span[1]]
    if '{{' in block:
        return None, None, '權威版「%s」裡有佔位符，不能原樣發出去' % name
    try:
        mine = region_span(current, start, end)
    except ValueError as e:
        return None, None, str(e) + '；先人工修好標記再同步'
    if mine is not None:
        if current[mine[0]:mine[1]] == block:
            return None, None, None
        return current[:mine[0]] + block + current[mine[1]:], '換成權威版「%s」，標記外原樣保留' % name, None
    lines = current.split('\n')
    heading = authority[:span[0]].rstrip().split('\n')[-1]
    visible = document_lines(current)
    if heading.startswith(('## ', '### ')) and visible.count(heading) == 1:
        at = visible.index(heading) + 1
        lines[at:at] = ['', block, '']
        return '\n'.join(lines), '補上「%s」（原標題下）' % name, None
    at = None if insert == 'end' else next(
        (k for k, l in enumerate(lines) if l.startswith('## ')), None)
    if at is None:
        tail = '' if current.endswith('\n') else '\n'
        where = '檔尾' if insert == 'end' else '檔尾；找不到「## 」標題'
        return current + tail + '\n' + block + '\n', '補上「%s」（%s）' % (name, where), None
    lines[at:at] = block.split('\n') + ['']
    return '\n'.join(lines), '補上「%s」（插在第一個「## 」標題前）' % name, None


def shared_block(text):
    """AGENTS.md 共用制度那一段的範圍；其他區段用 region_span。"""
    return region_span(text, SHARED_START, SHARED_END)


def merge_shared_section(authority, current):
    """AGENTS.md 的共用制度：區段機制的其中一個，排在 skill 之前寫（見 sync_shared_section）。"""
    return merge_region(authority, current, 'AGENTS.md', SHARED_REGION, 'before-first-h2')


def legacy_rule_sections(text):
    """共用制度以外、還沒搬進「### 專用規則」的舊規則（v3 Q58）：「## 鐵律」段落標題，
    以及 Q56 版緊接在結束標記後、接著共用規則編號的清單。"""
    span = shared_block(text)
    outside = text if span is None else text[:span[0]] + text[span[1]:]
    found = [l.strip() for l in outside.split('\n') if l.startswith(LEGACY_RULES_HEADING)]
    if span is not None:
        after = text[span[1]:].lstrip('\n')
        if after[:1].isdigit() and after.split('\n', 1)[0].split('. ', 1)[0].isdigit():
            found.append('結束標記後接著共用規則編號的清單')
    return found


def legacy_handoff_sections(text):
    """共用制度以外、舊版範本留下的交接段落標題。"""
    span = shared_block(text)
    outside = text if span is None else text[:span[0]] + text[span[1]:]
    return [l.strip() for l in outside.split('\n')
            if any(l.startswith(h) for h in LEGACY_HANDOFF_HEADINGS)]


class Plan:
    """一個同步目標的計畫：要改哪些檔、算不出來的有哪些。

    2026-11-02 加（查核報告 F03）。舊版邊算邊寫：`WHOLE` 那一圈在任何 JSON 驗證之前，
    所以一份壞掉的接線會在「已經覆蓋掉好幾個檔之後」才被發現；而 `FAIL` 只進訊息列、
    不影響 `changed` 也不影響結束碼，於是同步失敗一半照樣回 exit 0，最後還印
    「全部都已經是 v… 」。先算完、驗完、再寫，是這兩件事唯一的共同修法。
    """

    def __init__(self):
        self.msgs = []
        self.errors = []
        self.writes = []                      # [(path, text, rel)]
        self.moves = []                       # [(舊 path, 新 path, 說明)]
        self.removes = []                     # [(path, rel)]：搬走後舊位置沒改過的檔
        self.skips = []                       # [rel]：專案沒有，沒更新也沒比對

    def ok(self, rel):
        self.msgs.append('  ok     %s' % rel)

    def skip(self, rel, why):
        self.msgs.append('  skip   %s（%s）' % (rel, why))
        self.skips.append(rel)

    def fail(self, rel, why):
        self.msgs.append('  FAIL   %s：%s' % (rel, why))
        self.errors.append('%s：%s' % (rel, why))

    def update(self, path, rel, text, note=None):
        self.msgs.append('  UPDATE %s%s' % (rel, ('（%s）' % note) if note else ''))
        self.writes.append((path, text, rel))

    def move(self, old, new, rel, new_rel=None):
        self.msgs.append('  MOVE   %s → %s（內容原樣搬過去）' % (rel, new_rel or new.name))
        self.moves.append((old, new, rel))

    def remove(self, path, rel, new_rel):
        self.msgs.append('  REMOVE %s（已搬到 %s；內容跟歷來發布的版本相同，沒改過）' % (rel, new_rel))
        self.removes.append((path, rel))

    @property
    def changed(self):
        return len(self.writes) + len(self.moves) + len(self.removes)

    def pending(self, done):
        """apply_plan 停下時還沒套用的（含失敗的那一個），照它套用的順序：搬、寫、刪。"""
        order = ([rel for _, _, rel in self.moves] + [rel for _, _, rel in self.writes]
                 + [rel + '（刪除）' for _, rel in self.removes])
        return order[len(done):]


def apply_plan(plan):
    """逐檔原子替換，回傳 (已套用的 rel, 失敗的 (rel, 原因) 或 None)。

    先寫同目錄的暫存檔再 `os.replace`：中途斷掉也不會留下半個檔（半個 JSON 接線
    比舊的接線更糟——它會讓整份設定失效，而那是靜默的）。一旦失敗就停，已經套用的
    必須講出來，否則人不知道這個專案現在是什麼狀態。
    """
    done = []
    # 搬檔排在寫檔之前：區段與欄位的更新算在新路徑上，搬失敗就整個停住，不會在新舊兩個
    # 位置各留一份。用 os.replace 搬，不呼叫 git：專案的工作樹可能有別人未提交的變更，
    # 動 index 不是本工具的事（commit 歸交接程序的 B7）。
    for old, new, rel in plan.moves:
        try:
            new.parent.mkdir(parents=True, exist_ok=True)
            os.replace(old, new)
            done.append('%s → %s' % (rel, new.name))
        except OSError as e:
            return done, (rel, str(e))
    for path, text, rel in plan.writes:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + '.sync-tmp')
            write(tmp, text)
            # 2026-11-03：replace 換的是 inode；新暫存檔不會繼承原檔的 x bit。
            # 複製失敗須在替換前停止，否則 hook 內容升級了卻無法直接執行。
            if path.exists():
                shutil.copymode(path, tmp)
            os.replace(tmp, path)
            done.append(rel)
        except OSError as e:
            return done, (rel, str(e))
    # 刪舊位置排在最後：新位置都寫好了才刪，中途失敗時舊的還在、照舊能用。
    for path, rel in plan.removes:
        try:
            os.remove(path)
            done.append(rel + '（刪除）')
        except OSError as e:
            return done, (rel, str(e))
        try:
            path.parent.rmdir()              # 只在變成空目錄時成功
        except OSError:
            pass
    return done, None


def sync_wiring(project, gen, rels, plan):
    for rel in rels:
        dst, src = project / rel, gen / rel
        cur = read(dst)
        if cur is None:
            plan.skip(rel, '這個專案沒有這個檔')
            continue
        new, note, err = merge_wiring(read(src), cur)
        if err:
            plan.fail(rel, err)
        elif new is None:
            plan.ok(rel)
        else:
            plan.update(dst, rel, new, note)


def sync_shared_section(project, gen, plan):
    """AGENTS.md 共用制度。排在 skill 之前寫：新 skill 指向這一節，不能先有指標後有內容。"""
    rel = 'AGENTS.md'
    cur = read(project / rel)
    if cur is None:
        plan.skip(rel, '不存在')
        return
    new = sync_region_file(project, gen, plan, rel)
    if new is None:
        return
    legacy = legacy_handoff_sections(new)
    if legacy:
        plan.msgs.append('  MIGRATE AGENTS.md：標記外還有舊交接段落 %s，可能跟共用制度重疊或矛盾；'
                         '同步不刪，要人工比對' % '、'.join('「%s」' % h for h in legacy))
    rules = legacy_rule_sections(new)
    if rules:
        plan.msgs.append('  MIGRATE AGENTS.md：標記外還有 %s；專案自己的規則改放在結束標記後'
                         '「## 專案專用」的「### 專用規則」、從 1 編號（v3 Q58），同步不改寫，要人工搬並跟共用規則去重'
                         % '、'.join('「%s」' % h for h in rules))


def project_read(project, plan, rel):
    """讀專案的這一份，把同一輪還沒套用的搬檔算進去：舊位置的內容就是新路徑的現況。

    不這樣做的話，改名那一輪的區段與設定區更新會因為「新路徑還不存在」而整批跳過，
    要再跑一次同步才補上——而那一次沒有任何提示會說它漏了什麼。
    """
    target = project / rel
    for old, new, _ in plan.moves:
        if new == target:
            return read(old)
    return read(target)


def sync_moves(project, plan):
    """版本更替表：把舊檔名、舊位置搬到新的（D16）。排在所有更新之前。

    新舊都有檔就不搬：那表示專案已經有一份新的，舊的是殘留還是另一份內容只有人分得出來。
    兩邊都沒有就跳過——本工具不做補裝。
    """
    for old_rel, new_rel in MOVES:
        old_path, new_path = project / old_rel, project / new_rel
        if not old_path.is_file():
            continue
        if new_path.exists():
            plan.msgs.append('  MIGRATE %s：已經有 %s，兩份都在，同步不搬也不刪；'
                             '請人工合併後刪掉舊的' % (old_rel, new_rel))
            continue
        plan.move(old_path, new_path, old_rel, new_rel)


def owned_digest(rel, text):
    """更新時會整段換掉的部分的雜湊（前 16 碼）：整份檔、check_system.py 的程式區、產生的區段。

    安裝與更新把它記進答案檔，下次更新比對，才分得出專案有沒有就地改過（2026-12-22）。
    這個檔沒有這種部分、或標記壞了切不開，回傳 None。
    """
    if rel in WHOLE:
        part = text
    elif rel == SURGICAL:
        parts = split_settings(text, require_end=False)
        if parts is None:
            return None
        part = '\n'.join(parts[0] + parts[2])
    else:
        blocks = []
        for name, _ in REGIONS.get(rel, ()):
            try:
                span = region_span(text, *region_marks(rel, name))
            except ValueError:
                return None
            if span is not None:
                blocks.append(text[span[0]:span[1]])
        if not blocks:
            return None
        part = '\n'.join(blocks)
    return hashlib.sha256(part.encode('utf-8')).hexdigest()[:16]


def merge_all_regions(authority, current, rel):
    """這個檔宣告的每個區段逐一換。回傳 (新內容, 說明清單, 錯誤)；新內容等於 current 表示不必寫。"""
    text, notes = current, []
    for name, insert in REGIONS.get(rel, ()):
        new, note, err = merge_region(authority, text, rel, name, insert)
        if err:
            return None, notes, err
        if new is not None:
            text = new
            notes.append(note)
    return text, notes, None


def sync_region_file(project, gen, plan, rel):
    """一個有產生區段的部署文件。"""
    cur = project_read(project, plan, rel)
    if cur is None:
        if rel == 'docs/doc-guide.md' and (project / 'AGENTS.md').is_file():
            seeded = (read(gen / rel) or '').replace('{{' + 'TODAY}}', datetime.date.today().isoformat())
            plan.update(project / rel, rel, seeded, '依範本建立初稿（專案文件節留空，請補填）')
            return seeded
        plan.skip(rel, '這個專案沒有這個檔')
        return None
    authority = read(gen / rel) or ''
    text, notes, err = merge_all_regions(authority, cur, rel)
    if err:
        plan.fail(rel, err)
        return None
    if rel.endswith('.md'):
        text, repairs = repair_headings(authority, text, rel, plan)
        notes.extend(repairs)
    if rel == 'docs/roadmap.md':
        text, col_notes = repair_roadmap_columns(text)
        notes.extend(col_notes)
    if text == cur:
        plan.ok('%s（%s已是權威版）' % (rel, '、'.join('「%s」' % n for n, _ in REGIONS[rel])))
        return cur
    plan.update(project / rel, rel, text, '、'.join(notes))
    return text


def sync_regions(project, gen, plan):
    """AGENTS.md 以外、有產生區段的部署文件（owners.json 的 regions）。

    AGENTS.md 另有自己的一步（sync_shared_section）：它要排在 skill 入口之前寫，而且標記外
    還要列舊規則的 MIGRATE。其餘的檔沒有這些順序要求，一律照 owners.json 的宣告逐段換。
    """
    for rel in REGIONS:
        if rel == 'AGENTS.md':
            continue
        sync_region_file(project, gen, plan, rel)


def sync(project, gen, codex_only=False):
    """算出這個目標要改什麼，**不寫任何檔**。回傳 Plan；寫入是 apply_plan 的事。"""
    plan = Plan()
    if not codex_only:
        sync_moves(project, plan)
        core = read(project / SKILL_ENTRY) or read(project / LEGACY_SKILL) or ''
        target = read(gen / SKILL_ENTRY) or ''
        def source(text):
            return next((s.strip() for s in text.splitlines() if '<!-- source:' in s), '無版本標記')
        plan.msgs.append('  核心版本：%s → %s' % (source(core), source(target)))
        protocol = read(project / 'docs/ai-notes/handover-protocol.md')
        # 2026-11-17（v3 Q41）起不再部署這一份；已部署的舊實例不改寫也不刪，只提示人工遷移。
        if protocol is not None:
            plan.msgs.append('  MIGRATE docs/ai-notes/handover-protocol.md：已不在範本（v3 Q41），不改寫也不刪；'
                             '專案 override 搬進 AGENTS.md 的規則後由使用者決定刪不刪，程序細節以新 skill 核心為準')
        # 2026-11-17：本專案明確不支援 Gemini，範本不再產出 GEMINI.md；已部署的那一份是
        # 專案自己的檔（原本就是 seed），不改寫也不刪，只提示。
        if (project / 'GEMINI.md').exists():
            plan.msgs.append('  MIGRATE GEMINI.md：已不在範本（本專案不支援 Gemini），不改寫也不刪；刪不刪由使用者決定')
        sync_shared_section(project, gen, plan)
        sync_regions(project, gen, plan)

    if (codex_only and (project / LEGACY_HOOKS / 'git-freshness.sh').is_file()
            and not (project / '.bootstrap/hooks/git-freshness.sh').is_file()):
        plan.fail(CODEX_WIRING, '共用 hook 還在舊位置 %s，先做一次完整同步（不加 --codex-only）' % LEGACY_HOOKS)
        return plan
    has_skill = (project / SKILL_ENTRY).is_file() or (project / LEGACY_SKILL).is_file()
    moved_to = {new: old for old, new, _ in RETIRED}
    for rel in WHOLE:
        if codex_only and rel not in (CODEX_LAUNCHER, CODEX_RULES):
            continue
        dst, src = project / rel, gen / rel
        cur = read(dst)
        if cur is None:
            # 模式檔是 2026-11-10 才有的：專案有入口就補上，不能因為「原本沒有」而跳過，
            # 否則新入口會指向五個不存在的檔。
            adds_part = rel in SKILL_PARTS + (SKILL_ENTRY,) and has_skill
            # 搬到新位置的檔：舊位置有就在新位置補上（舊的之後照 RETIRED 處理）。
            adds_moved = rel in moved_to and (project / moved_to[rel]).is_file()
            adds_launcher = rel in (CODEX_LAUNCHER, CODEX_RULES) and (project / CODEX_WIRING).exists()
            adds_ag = rel in (AG_WIRING, AG_WRAPPER) and all(
                (project / '.bootstrap/hooks' / name).is_file() or (project / LEGACY_HOOKS / name).is_file()
                for name in BASE_SCRIPTS)
            # F57（2026-12-18）：有 handoff skill 的已部署專案升級時一併補齊 self-check。
            adds_self_check = rel in SELF_CHECK and has_skill
            adds_program = rel in (HANDOFF_PROGRAM, *TURN_FILES) and has_skill
            if not (adds_part or adds_moved or adds_launcher or adds_ag or adds_self_check or adds_program):
                plan.skip(rel, '這個專案沒有這個檔')
                continue
        new = read(src)
        if (rel == AG_WIRING and cur is not None and cur != new
                and hashlib.sha256(cur.replace('\r\n', '\n').encode('utf-8')).hexdigest()
                not in REPLACEABLE.get(rel, ())):
            # JSON 沒有 source 標記，不能假定同名檔由範本擁有。
            rel += '.bootstrap-new'
            dst = project / rel
            plan.msgs.append('  REVIEW 保留 .agents/hooks.json，請比對 ' + rel)
            cur = read(dst)
            if cur is not None and cur != new:
                plan.fail(rel, '已有不同的待合併內容')
                continue
        if cur == new:
            plan.ok(rel)
        else:
            plan.update(dst, rel, new)

    if not codex_only:
        # 搬走的舊位置（Q138）：內容是歷來發布過的版本就刪，改過的留著交給人。
        for old_rel, new_rel, digests in RETIRED:
            text = read(project / old_rel)
            if text is None:
                continue
            if hashlib.sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest() in digests:
                plan.remove(project / old_rel, old_rel, new_rel)
            else:
                plan.msgs.append('  MIGRATE %s：已搬到 %s；舊位置這份跟歷來發布的版本都不同（改過），同步不刪，'
                                 '請人工比對後處理' % (old_rel, new_rel))
        retired_names = {pathlib.PurePosixPath(old).name for old, _, _ in RETIRED if old.startswith(LEGACY_SKILL_DIR)}
        for folder, known in ((SKILL_DIR, {pathlib.PurePosixPath(rel).name for rel in SKILL_PARTS + (SKILL_ENTRY,)}),
                              (LEGACY_SKILL_DIR, retired_names | {'SKILL.md'})):
            if not (project / folder).is_dir():
                continue
            for extra in sorted(p.name for p in (project / folder).iterdir()
                                if p.name not in known and not p.name.endswith('.sync-tmp')):
                plan.msgs.append('  EXTRA  %s%s（骨架不認得的檔，同步不會動它；確認是不是舊版留下或專案就地加的）'
                                 % (folder, extra))

    if codex_only:
        sync_wiring(project, gen, (CODEX_WIRING,), plan)
        return plan

    dst, src = project / SURGICAL, gen / SURGICAL
    cur = project_read(project, plan, SURGICAL)
    if cur is None:
        plan.skip(SURGICAL, '這個專案沒有這個檔')
    else:
        merged, err = merge_check_system(read(src), cur)
        if err:
            plan.fail(SURGICAL, err)
        elif merged == cur:
            plan.ok(SURGICAL)
        else:
            plan.update(dst, SURGICAL, merged, '保留專案設定區塊')

    sync_wiring(project, gen, WIRING, plan)

    h = project / 'HANDOFF.md'
    cur = read(h)
    if cur is None:
        plan.skip('HANDOFF.md', '不存在')
    else:
        authority = read(gen / 'HANDOFF.md') or ''
        new, notes = ensure_handoff_v4(cur)
        text = new or cur
        renamed = ensure_progress_heading(text)
        if renamed is not None:
            text = renamed
            notes.append('「## 已完成」改名「## 目前進度」')
        text, repairs = repair_headings(authority, text, 'HANDOFF.md', plan)
        notes.extend(repairs)
        busy = ensure_busy_field(text)
        if busy is not None:
            text = busy
            notes.append('補上「工作中」欄位')
        for field in re.findall(r'^- \*\*([^*]+)\*\*：', authority, re.M):
            if not any(l.startswith('- **%s**：' % field) for l in document_lines(text)):
                plan.msgs.append('  MIGRATE HANDOFF.md：缺「%s」，請確認欄位名稱與內容' % field)
        if text != cur:
            plan.update(h, 'HANDOFF.md', text, '、'.join(notes))
        else:
            plan.ok('HANDOFF.md（無自動修改）')

    return plan


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:], KIT, sys.modules[__name__]))
