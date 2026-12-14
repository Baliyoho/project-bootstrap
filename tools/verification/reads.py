"""完整驗證的輸入範圍，以及「只在完整驗證跑的檢查不能讀範圍外的文件」的偵測（2026-12-14）。

改了 FULL_INPUT_EXEMPT 的檔不會重跑完整驗證，所以只在完整驗證跑的步驟與測試讀了它們，之後沿用的就是過期的結果。
偵測用 Python 的稽核事件看每次開檔：只看得到本行程裡的 Python 讀檔，子行程（bash、git、另開的 python）讀的看不到。
"""
import os
import sys
from contextlib import contextmanager

# 改了不會改變完整層結果的路徑：快速層的步驟與 run_tests.py 的 QUICK_TESTS 讀它們，每次都查。
# 其餘所有追蹤與未追蹤（不含 ignore）的檔都是完整驗證的輸入，改了就要重跑。
FULL_INPUT_EXEMPT = ('HANDOFF.md', 'AGENTS.md', 'CLAUDE.md', 'CHANGELOG.md', 'docs/', 'experiments/', 'archive/')

_watching = []   # 正在看的 (repo 根目錄, 收到的路徑)；巢狀時每一層都收
_installed = False


def is_exempt(rel):
    return rel in FULL_INPUT_EXEMPT or rel.startswith(tuple(e for e in FULL_INPUT_EXEMPT if e.endswith('/')))


def _on_event(event, args):
    if event != 'open' or not _watching or not isinstance(args[0], (str, bytes)):
        return
    path = os.path.realpath(os.fsdecode(args[0]))
    for root, seen in _watching:
        if path.startswith(root + os.sep):
            rel = path[len(root) + 1:].replace(os.sep, '/')
            if is_exempt(rel):
                seen.add(rel)


@contextmanager
def exempt_reads(root):
    """這段期間本行程開過哪些範圍外的文件 → set（repo 相對路徑）。"""
    global _installed
    if not _installed:
        sys.addaudithook(_on_event)   # 裝了拿不掉；沒有人在看時第一行就返回
        _installed = True
    entry = (os.path.realpath(root), set())
    _watching.append(entry)
    try:
        yield entry[1]
    finally:
        _watching[:] = [e for e in _watching if e is not entry]
