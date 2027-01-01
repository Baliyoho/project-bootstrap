"""各檢查模組共用的工具：範本全文、測試用的 git 環境、跑指令、記錄結果、這一次怎麼跑（RUN）。"""
import atexit
import importlib.machinery
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import types
from contextlib import contextmanager

ROOT = pathlib.Path(__file__).resolve().parents[2]
# 範本的全文（kit.md＋範本）每次從 src/kit 在記憶體生成（v3 Q50）。
_KIT_TEXT = None


def kit_text():
    global _KIT_TEXT
    if _KIT_TEXT is None:
        sys.path.insert(0, str(ROOT / 'tools'))
        try:
            import build_kit
        finally:
            sys.path.remove(str(ROOT / 'tools'))
        _KIT_TEXT = build_kit.kit_text()
    return _KIT_TEXT

# 第 3 節應該產出的檔案。少一份就是有人刪了範本卻沒發現；多一份就把它加進來。
EXPECTED = {
    'AGENTS.md', 'ARCHITECTURE.md', 'CLAUDE.md', 'HANDOFF.md', 'README.md',
    'docs/roadmap.md', 'docs/rationale.md', 'docs/history.md', 'docs/glossary.md', 'docs/doc-guide.md',
    '.bootstrap/handoff/SKILL.md', '.bootstrap/handoff/mode-a.md',
    '.bootstrap/handoff/mode-a-stop.md', '.bootstrap/handoff/mode-b.md',
    '.bootstrap/handoff/mode-0.md',
    '.bootstrap/handoff/env.md',
    '.bootstrap/self-check/SKILL.md', '.bootstrap/self-check/report.tmpl',
    '.claude/skills/handoff/SKILL.md', '.claude/skills/self-check/SKILL.md',
    '.claude/settings.json',
    '.agents/hooks.json', '.bootstrap/hooks/ag-wrap.sh',
    '.bootstrap/hooks/git-freshness.sh', '.bootstrap/hooks/pre-push-handoff.sh', '.bootstrap/handoff.py',
    '.bootstrap/hooks/handoff-turn.sh', '.bootstrap/handoff_turn.py',
    '.codex/hooks.json', '.codex/rules/handoff.rules', '.agents/skills/handoff/SKILL.md',
    '.agents/skills/self-check/SKILL.md',
    '.bootstrap/hooks/codex-hook.cmd',
    '.gitignore', '.gitattributes',
    'tools/check_system.py', 'tools/verify_state.py',
}

# 測試用的全域 git 設定：只關掉自動維護（2026-11-06）。
# Git 2.54（macOS 的 Apple Git-157）每次 commit／push 後都會 `git maintenance run --auto --detach`，
# 小 repo 也做 geometric repack 並寫 MIDX。背景打包跟緊接的本機 clone 撞在一起時，
# clone 會因為要硬連結的鬆散物件已經被打包刪掉而失敗（R03 owner 情境在 Mac 上約一半機率）。
# 不能用 GIT_CONFIG_COUNT：本機 push 啟動遠端 receive-pack 時 git 會清掉那組變數，
# origin 那一端看不到；GIT_CONFIG_GLOBAL 指向的檔案兩端都讀得到。
_GITCONFIG_DIR = tempfile.mkdtemp(prefix='verify-gitconfig-')
atexit.register(shutil.rmtree, _GITCONFIG_DIR, True)
_GITCONFIG = os.path.join(_GITCONFIG_DIR, 'gitconfig')
with open(_GITCONFIG, 'w', encoding='utf-8', newline='') as _f:
    _f.write('[maintenance]\n\tauto = false\n')

# 部署 hook 的開關（BOOTSTRAP_VERSION_CHECK 等）一律不從外面繼承，要用的步驟自己放：
# 2026-12-09 F52 本 repo 那一格，受測環境帶著 BOOTSTRAP_VERSION_CHECK=off，「骨架版本落後偵測」
# 的落後情境跟著閉嘴而判 FAIL——測試結果取決於誰在跑，跟下面 TOOL_VARS 是同一種毛病。
GIT_ENV = dict(
    {k: v for k, v in os.environ.items() if not k.startswith('BOOTSTRAP_')},
    GIT_AUTHOR_NAME='verify', GIT_AUTHOR_EMAIL='verify@example.com',
    GIT_COMMITTER_NAME='verify', GIT_COMMITTER_EMAIL='verify@example.com',
    GIT_CONFIG_GLOBAL=_GITCONFIG, GIT_CONFIG_SYSTEM=os.devnull,
)

# 工具身分的環境變數簽章（2026-10-31）。測 hook 的「同工具／不同工具」分支時必須先把
# 它們全部清掉再按情境放回去：verify 自己就跑在某個工具裡，os.environ 會把 CLAUDECODE
# 之類的變數帶進來，不清就變成「只有在某個工具上跑才會過」的測試——而「變數會被繼承、
# 會說謊」正是這段邏輯要擋的那件事，測試自己踩進去就什麼都證明不了。
TOOL_VARS = ('CLAUDECODE', 'AI_AGENT', 'CODEX_VERSION', 'CODEX_SESSION_ID',
             'CODEX_THREAD_ID', 'CODEX_CI')


def tool_env(**extra):
    env = {k: v for k, v in GIT_ENV.items() if k not in TOOL_VARS}
    env.update(extra)
    return env


results = []  # (status, 標題, 說明)  status: OK / FAIL / SKIP
# 這一次怎麼跑。所有模組共用這一個物件、讀寫都經過它：各自 import 一份旗標，改了別的模組看不到。
RUN = types.SimpleNamespace(
    quiet=False,
    full=True,              # False＝快速驗證：只查本 repo 現況與範本文字，範本的情境測試與昂貴的反例留給完整驗證（2026-12-10 Q79）
    full_completed=False,   # 完整驗證的排程真的跑完才設，main 才寫本機紀錄
    staged=False,
    deployed=False,         # True＝部署驗證：只跑 PLAN 標 deployed 的步驟（Q94）
    step=None,              # 只跑這一步（停用證明用，見 verify_bootstrap.py 的 --step）；不算驗證通過，也不寫紀錄
)


def record(status, title, detail=''):
    results.append((status, title, detail))
    if RUN.quiet and status == 'OK':  # NOTE 跟 FAIL／SKIP 一樣在 --quiet 下照印
        return
    icon = {'OK': '  ok  ', ' FAIL ': ' FAIL ', 'FAIL': ' FAIL ', 'SKIP': ' skip ', 'NOTE': ' 提醒 '}[status]
    print(f'[{icon}] {title}{("  — " + detail) if detail else ""}')


def run(cmd, cwd=None, stdin=None, env=None):
    return subprocess.run(
        cmd, cwd=cwd, input=stdin, capture_output=True, text=True,
        encoding='utf-8', errors='replace', env=env or GIT_ENV,
    )


def git(args, cwd):
    return run(['git', *args], cwd=cwd)


_bash = False


def find_bash():
    """找一個看得懂 Windows 路徑的 bash。

    不能只用 shutil.which('bash')：Windows 上那常常是 WSL 的 bash，它讀不到 C:\\ 路徑，
    於是每個 hook 情境都回 1，看起來像 hook 壞了。用實際探測一個已知存在的檔案來篩掉它。
    """
    global _bash
    if _bash is not False:
        return _bash
    cands = []
    git_exe = shutil.which('git')
    if git_exe:                                   # Git for Windows：cmd/git.exe → bin/bash.exe
        base = pathlib.Path(git_exe).resolve().parent.parent
        cands += [base / 'bin' / 'bash.exe', base / 'usr' / 'bin' / 'bash.exe']
    found = shutil.which('bash')
    if found:
        cands.append(pathlib.Path(found))
    cands.append(pathlib.Path(r'C:\Program Files\Git\bin\bash.exe'))
    for c in cands:
        if not c.exists():
            continue
        probe = subprocess.run(
            [str(c), '-c', f'test -f "{(ROOT / "src/kit/kit.md").as_posix()}"'], capture_output=True)
        if probe.returncode == 0:
            _bash = str(c)
            return _bash
    _bash = None
    return None


def read_lf(path, encoding='utf-8'):
    """讀檔，不做換行轉換（等同 Path.read_text(newline='')，但不需要 3.13）。

    不要改回 `Path.read_text(..., newline='')`：那個參數 3.13 才有，低於 MIN_PY 的 Python
    會跑到那一行才炸（查核報告 F14）。`open()` 的 newline 參數一直都有。
    """
    with open(path, encoding=encoding, newline='') as fh:
        return fh.read()


def write_lf(path, text, encoding='utf-8'):
    """寫檔，不做換行轉換（`Path.write_text` 的 newline 參數要 3.10，見 read_lf）。"""
    with open(path, 'w', encoding=encoding, newline='') as fh:
        fh.write(text)


SKILL_DIR = '.bootstrap/handoff/'
# 入口排最前、新寫的正常路徑摘要排最後：下面依標題找段落的檢查（「### A5 」之類）要先碰到
# 逐字搬來的原文，摘要另外由「skill 拆分」那一項守。
SKILL_FILES = ('SKILL.md', 'mode-a-stop.md', 'mode-b.md', 'mode-0.md', 'env.md', 'mode-a.md')


def skill_text(dest):
    """整個 handoff skill 目錄的文字。2026-11-10 拆成六個檔之後，內容檢查看的是目錄而不是入口。"""
    return '\n'.join(read_lf(dest / (SKILL_DIR + name)) for name in SKILL_FILES)


SHARED_START = '<!-- 共用制度開始'
SHARED_END = '<!-- 共用制度結束 -->'

# v2 決策書凍結封存（v3 Q39）。使用者原話：「v2 應該是凍結的對照原件，
# 不該再被任何程式讀取」「一般時候不能讀，除非需要回朔歷史，在經過我的同意以後可以讀」。
# 檔名用拼接寫，因為本檔自己也在「封存原件」的掃描範圍內。
ARCHIVE_DIR = 'archive/docs/'


REPO_SKIP = ('src/kit/', ARCHIVE_DIR, 'bootstrap.py')
PRODUCT_CHECKER = ROOT / 'src/kit/files/tools/check_system.py.tmpl'


def product_checker(path=PRODUCT_CHECKER):
    """載入部署後的 check_system.py，換上本 repo 的設定（F46）。

    範本沒有佔位符，原文就是部署出去的那支。本 repo 不裝副本，改在這裡用同一份程式查自己，
    跟部署專案改檔頭「專案設定」區塊是同一種做法；保護因此不會低於產物。
    """
    loader = importlib.machinery.SourceFileLoader('check_system_product', str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    # 不寫 bytecode：範本旁多出 __pycache__，build_kit 就因「範本沒有 .tmpl 字尾」中斷，同一次跑到的
    # 同步範圍情境也跟著崩（2026-12-09 在沒有 PYTHONDONTWRITEBYTECODE 的環境重現）。
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    module.DATED_DIRS += ('AGENTS.md',)          # 範本查的（docs/、ARCHITECTURE.md）照樣查，不比產物窄（F46）
    module.LINK_OK_PATHS = module.PLACEHOLDER_OK_PATHS = REPO_SKIP
    return module


@contextmanager
def pushd(folder):
    """check_system.py 用相對路徑讀檔、在 cwd 跑 git，所以要在受查的 repo 裡呼叫。"""
    old = os.getcwd()
    os.chdir(folder)
    try:
        yield
    finally:
        os.chdir(old)
