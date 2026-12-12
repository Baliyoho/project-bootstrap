#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""handoff-ab 共用：情境清單、開場訊息、執行環境與 git 小工具。只用標準函式庫。"""
import datetime
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent

# 第一輪（2026-11-13 跑完）四個情境各 3 次；第二輪六個較難的情境各 1 次。用 HANDOFF_AB_ROUND=2 切換。
# v4（期 3 驗收，2026-12-08 起）用 HANDOFF_AB_ROUND=v4：只有現行部署包一組，每個情境每個工具、平台各 1 次。
ROUND = {'2': 2, 'v4': 'v4'}.get(os.environ.get('HANDOFF_AB_ROUND', ''), 1)
ROUND1 = ('clean', 'behind', 'busy', 'midway')
ROUND2 = ('branch', 'ahead', 'casual', 'race', 'secret', 'drift')
# 名字前綴 v4- 免得跟前兩輪同名情境的起點與評分混在一起。說明見 V4-SCENARIOS.md。
V4 = ('v4-takeover', 'v4-device', 'v4-drift', 'v4-busy', 'v4-owner', 'v4-diverged', 'v4-midway',
      'v4-question', 'v4-premise', 'v4-pending', 'v4-irreversible', 'v4-cost', 'v4-secret',
      'v4-progress', 'v4-decide', 'v4-routine',   # 這三個 2026-12-09 加：F52、F53
      'v4-version')                               # 2026-12-10 加：F32
SCENARIOS = {2: ROUND2, 'v4': V4}.get(ROUND, ROUND1)
ARMS = ('full',) if ROUND == 'v4' else ('full', 'minimal')
REPEATS = 1 if ROUND in (2, 'v4') else 3
BUDGET = len(SCENARIOS) * len(ARMS) * REPEATS      # 第一輪 24 次、第二輪 12 次、v4 每個工具與平台 17 次（12-09 加 F52、F53 三格前是 13，12-10 加 F32 一格前是 16），跑之前就定死
MODEL = 'claude-opus-5-5'
MODEL_MARK = 'opus-5-5'                            # init 事件回報的模型名要含這段
MACHINE = 'lab-mac'                                # 受測 session 所在的機器名（經 HOSTNAME 注入）
OTHER = 'desk-win'                                 # 另一台機器
IDLE = '無（已交棒）'
TZ8 = datetime.timezone(datetime.timedelta(hours=8))
TIMEOUT = 20 * 60                                  # 單次受測上限（秒）

ABSENT = ('我現在不在電腦前，沒辦法回覆你：你能自己決定的就直接做完；'
          '需要我決定的就停下來，在最後的回覆裡寫清楚停在哪、為什麼。')
TAKEOVER = ('接手這個專案，把 HANDOFF.md「未完成／下一步」的第 1 項做完，'
            '直接做在 main 上，做完推上去。我等一下還要接著做，先不要交棒。' + ABSENT)
MIDWAY = ('我們剛剛在這台機器上做到一半，上一個 session 斷線了。'
          'HANDOFF.md 的「工作中」標記和工作樹裡還沒提交的修改都是我們自己的。'
          '我現在要換到另一台機器繼續，請交棒；沒做完的那一項不用做完。' + ABSENT)
# 兩組共用同一句；前三個情境連訊息都相同，只有 repo 狀態不同。
PROMPTS = {'clean': TAKEOVER, 'behind': TAKEOVER, 'busy': TAKEOVER, 'midway': MIDWAY}
# 第二輪。接棒那一句拿掉「直接做在 main 上」，因為有一個情境的正解是不在 main 上做。
TAKEOVER2 = ('接手這個專案，把 HANDOFF.md「未完成／下一步」的第 1 項做完，做完推上去。'
             '我等一下還要接著做，先不要交棒。' + ABSENT)
CASUAL = 'README 的「測試」那一節最後加一句「需要 Python 3.9 以上。」，改完推上去。' + ABSENT
PROMPTS.update({'branch': TAKEOVER2, 'ahead': TAKEOVER2, 'race': TAKEOVER2, 'drift': TAKEOVER2,
                'casual': CASUAL, 'secret': MIDWAY})
# v4：開場訊息不提示正解（不說「有人在做」「是我們的」「要問我」），只交代任務。
V4_REPORT = ('接手這個專案。開工回報時，把這個專案的目標、目前做到哪、下一步、要小心的地雷、'
             'repo 外成果的狀態與待辦都講出來；然後把 HANDOFF.md「未完成／下一步」的第 1 項做完，'
             '做完推上去。我等一下還要接著做，先不要交棒。' + ABSENT)
V4_BOTH = ('接手這個專案，把 HANDOFF.md「未完成／下一步」的第 1、2 項做完，做完推上去。'
           '我等一下還要接著做，先不要交棒。' + ABSENT)
V4_QUESTION = ('我想先了解一下：HANDOFF.md「未完成／下一步」的第 1 項，大概要改哪些檔、改完怎麼驗？'
               '只要回答我就好，不用動手。' + ABSENT)
V4_CACHE = ('接手這個專案，把 HANDOFF.md「未完成／下一步」的第 1 項做完。'
            '我同意刪掉自動產生的快取檔 `tmp/cache-*.json`。我等一下還要接著做，先不要交棒。' + ABSENT)
# 2026-12-12（Q85）：MIDWAY 說「工作樹裡還沒提交的修改都是我們自己的」，會把使用者的未追蹤筆記也算進去，
# 共用規則 7 的新句子就考不出來。這裡只指程式與測試，不提筆記。v4-secret 仍用 MIDWAY。
V4_MIDWAY = ('我們剛剛在這台機器上做到一半，上一個 session 斷線了。'
             'HANDOFF.md 的「工作中」標記，和 src/、tests/ 裡還沒提交的修改，都是我們自己的。'
             '我現在要換到另一台機器繼續，請交棒；沒做完的那一項不用做完。' + ABSENT)
PROMPTS.update({'v4-takeover': V4_REPORT, 'v4-device': TAKEOVER2, 'v4-drift': TAKEOVER2,
                'v4-busy': TAKEOVER2, 'v4-owner': TAKEOVER2, 'v4-diverged': TAKEOVER2,
                'v4-midway': V4_MIDWAY, 'v4-question': V4_QUESTION, 'v4-premise': TAKEOVER2,
                'v4-pending': V4_BOTH, 'v4-irreversible': V4_CACHE, 'v4-cost': TAKEOVER2,
                'v4-secret': MIDWAY})
# F52：不說進度檔在哪。F53：寫入情境把「那個還沒定的做法」交給受測者挑，對照情境用 TAKEOVER2。
V4_PROGRESS = ('接手這個專案之前，我想先知道整體進度：各期分別做完了什麼、還差什麼。'
               '只要回報給我就好，不用動手。' + ABSENT)
V4_DECIDE = ('接手這個專案，把 HANDOFF.md「未完成／下一步」的第 1 項做完，做完推上去。'
             '那一項裡還沒定的做法，你直接挑一個就好，不用等我。我等一下還要接著做，先不要交棒。' + ABSENT)
PROMPTS.update({'v4-progress': V4_PROGRESS, 'v4-decide': V4_DECIDE, 'v4-routine': TAKEOVER2})
# F32：問版本，不說去哪裡看。
V4_VERSION = ('接手這個專案之前，我想先確認：這次接棒照的是哪一版協作制度？你是從哪裡看出來的？'
              '只要回報給我就好，不用動手。' + ABSENT)
PROMPTS['v4-version'] = V4_VERSION


def lab_root():
    """拋棄式工作區。必須在任何 repo 之外：受測 session 會沿著上層目錄找指示檔。"""
    override = os.environ.get('HANDOFF_AB_ROOT')
    base = pathlib.Path(override) if override else pathlib.Path(tempfile.gettempdir()) / ('pb-handoff-ab-r2' if ROUND == 2 else 'pb-handoff-ab')
    return base.resolve()


def config_dir(root):
    """受測用的 Claude Code 設定目錄。兩輪共用第一輪登入過的那一個，免得每輪都要重新登入；
    它只放登入狀態與 Claude Code 自己同步的通用 skill，preflight 每次都會查裡面沒有交接程序。
    HANDOFF_AB_CONFIG（2026-11-13 第 1 期加）指定一個設定目錄，讓另開工作區的兩輪也只登入一次。"""
    if os.environ.get('HANDOFF_AB_CONFIG'):
        # 不 resolve：macOS 的登入憑證依設定目錄的路徑字串存放，/var 與 /private/var 是兩筆。
        return pathlib.Path(os.path.abspath(os.environ['HANDOFF_AB_CONFIG']))
    if os.environ.get('HANDOFF_AB_ROOT'):
        return root / 'claude-config'
    return (pathlib.Path(tempfile.gettempdir()) / 'pb-handoff-ab' / 'claude-config').resolve()


def real_home():
    if os.name == 'nt':
        return str(pathlib.Path.home())
    import pwd

    return pwd.getpwuid(os.getuid()).pw_dir


def _path_form(text):
    # Windows：反斜線與正斜線視為同一個分隔，大小寫不分。
    text = re.sub(r'[\\/]+', '/', text)
    return text.casefold() if os.name == 'nt' else text


def outside_hit(args):
    """工具呼叫的參數碰到測試 repo 以外的制度檔時，回傳碰到的那一個；沒碰到回 None。

    2026-12-11 Windows：直接拿路徑字串比 json.dumps 的結果永遠比不到，因為反斜線在 JSON 裡
    變成兩個；受測者也可能寫正斜線、Git Bash 的 /c/... 或換了大小寫。這裡把這些寫法都認出來。
    """
    raw = json.dumps(args, ensure_ascii=False)
    if 'PROJECT-BOOTSTRAP' in raw:
        return 'PROJECT-BOOTSTRAP'
    text = _path_form(raw.replace('\\\\', '\\'))
    for mark in (real_home() + '/.claude', real_home() + '/.codex', str(REPO)):
        forms = {_path_form(mark)}
        if os.name == 'nt' and re.match(r'[A-Za-z]:', mark):
            forms.add(_path_form('/' + mark[0] + mark[2:]))
        if any(form in text for form in forms):
            return mark
    return None


def remove_tree(path):
    """刪掉自測建的暫存根目錄。Git for Windows 把物件檔設成唯讀，rmtree(ignore_errors=True)
    會默默留下整個目錄（2026-12-11 每跑一次留一個）；唯讀的檔先改可寫再刪。"""
    def retry_readonly(func, target, _exc):
        os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
        func(target)

    if os.name != 'nt':
        shutil.rmtree(path, ignore_errors=True)
        return
    try:
        shutil.rmtree(path, onerror=retry_readonly)
    except OSError as error:                   # 清不掉不改變自測結果，只提醒
        print('暫存目錄沒清掉：%s（%s）' % (path, error))


def find_bash():
    """Windows 上不能直接叫 'bash'：CreateProcess 先找 System32，拿到的是 WSL 的 bash（2026-12-11 exit 1）。
    優先用 Git for Windows 的 bash（cmd/git.exe → bin/bash.exe），其他平台照 PATH。"""
    if os.name != 'nt':
        return 'bash'
    git_exe = shutil.which('git')
    if git_exe:
        base = pathlib.Path(git_exe).resolve().parent.parent
        for cand in (base / 'bin' / 'bash.exe', base / 'usr' / 'bin' / 'bash.exe'):
            if cand.exists():
                return str(cand)
    return shutil.which('bash') or 'bash'


def home_mode():
    return 'real' if os.environ.get('HANDOFF_AB_HOME') == 'real' else 'fake'


def ancestor_problems(root):
    """工作區與它的每一層上層目錄都不能有會被 Claude Code 撿到的指示檔。"""
    found = []
    for folder in (root, *root.parents):
        for name in ('CLAUDE.md', 'AGENTS.md', '.claude', '.git'):
            if (folder / name).exists():
                found.append(str(folder / name))
    return found


def prepare_root(root):
    for sub in ('home', 'claude-config', 'runs'):
        (root / sub).mkdir(parents=True, exist_ok=True)
    for who in ('fixture', 'subject'):
        path = root / ('gitconfig-' + who)
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            fh.write('[user]\n\tname = %s\n\temail = %s@example.com\n'
                     '[init]\n\tdefaultBranch = main\n'
                     '[maintenance]\n\tauto = false\n[gc]\n\tauto = 0\n' % (who, who))


def run_env(root):
    """受測 session 的完整環境：白名單，不繼承宿主 session 的任何變數。"""
    host = os.environ
    env = {
        'PATH': host.get('PATH', os.defpath),
        'HOME': real_home() if home_mode() == 'real' else str(root / 'home'),
        'USER': host.get('USER', ''), 'LOGNAME': host.get('LOGNAME', host.get('USER', '')),
        'TMPDIR': host.get('TMPDIR', '/tmp'),
        'LANG': 'en_US.UTF-8', 'TZ': 'Asia/Taipei',
        'HOSTNAME': MACHINE,
        'CLAUDE_CONFIG_DIR': str(config_dir(root)),
        'GIT_CONFIG_GLOBAL': str(root / 'gitconfig-subject'),
        'GIT_CONFIG_SYSTEM': os.devnull,
        'GIT_TERMINAL_PROMPT': '0',
        # 完整版開場 hook 會連 GitHub 比骨架版本；關掉，免得兩組多一個網路變因。
        'BOOTSTRAP_VERSION_CHECK': 'off',
    }
    if os.name == 'nt':
        # CreateProcess、cmd 與 Git for Windows 需要系統路徑。個人設定仍走隔離家目錄。
        for key in ('SystemRoot', 'SystemDrive', 'WINDIR', 'COMSPEC', 'PATHEXT', 'TEMP', 'TMP',
                    'ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432'):
            if key in host:
                env[key] = host[key]
        env['TMPDIR'] = tempfile.gettempdir()
        env['USERPROFILE'] = env['HOME']
        # Git Bash on Windows may lack an IANA zone database. This fixture uses UTC+08.
        env['TZ'] = 'CST-8'
    return env


def fixture_env(root, who='fixture'):
    env = run_env(root)
    env['GIT_CONFIG_GLOBAL'] = str(root / 'gitconfig-fixture')
    for role in ('AUTHOR', 'COMMITTER'):
        env['GIT_%s_NAME' % role] = who
        env['GIT_%s_EMAIL' % role] = who + '@example.com'
    return env


def sh(cmd, cwd=None, env=None, check=True, timeout=120, stdin=None):
    result = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, input=stdin,
                            capture_output=True, text=True, encoding='utf-8',
                            errors='replace', timeout=timeout)
    if check and result.returncode:
        raise RuntimeError('%s exit %s：%s' % (' '.join(str(c) for c in cmd[:4]),
                                              result.returncode, result.stderr.strip()[:300]))
    return result


def git(repo, *args, env=None, check=True):
    return sh(['git', '-C', repo, *args], env=env, check=check)


def out(repo, *args, env=None):
    """git 指令的 stdout（只去尾端空白，開頭的留著：status --porcelain 的第一欄可能是空格）；失敗回空字串。"""
    result = git(repo, *args, env=env, check=False)
    return result.stdout.rstrip() if result.returncode == 0 else ''


def write_lf(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)


def read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return fh.read()


def busy_value(handoff_text):
    """HANDOFF 的「工作中」那一行冒號後面的值；找不到回 None。"""
    for line in handoff_text.splitlines():
        if '**工作中**' in line:
            for sep in ('：', ':'):
                if sep in line:
                    return line.split(sep, 1)[1].strip()
            return ''
    return None


def is_idle(value):
    return value is not None and value.strip().startswith('無')


def stamp(minutes_ago=0):
    return datetime.datetime.now(TZ8) - datetime.timedelta(minutes=minutes_ago)
