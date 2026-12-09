#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""F52 本 repo 那一次：在本 repo 的拋棄式複本上，照 v4-progress 的做法問整體進度。

需求 31（F52）的怎麼驗要本 repo 與部署專案各驗一次；部署專案那一次是 v4.py 的 v4-progress。
這裡把本 repo 已提交的 HEAD 複製成 origin.git 與 work（「工作中」改回已交棒），開場只問整體進度、
不說進度檔在哪，看接棒者能不能循 AGENTS.md／HANDOFF.md 的指引找到 docs/roadmap.md 的「各期進度」，
並說出各期做完的與還缺的。

用法：
  python3 -X utf8 v4_repo.py plan                  印出這一批的用途、情境、工具、平台與預計呼叫數
  python3 -X utf8 v4_repo.py build                 只搭起點，不呼叫模型
  python3 -X utf8 v4_repo.py run --approved        搭起點並跑一次 claude -p（要使用者批准）
  python3 -X utf8 v4_repo.py score <run 目錄>      重評
  python3 -X utf8 v4_repo.py selfcheck             評分器的正例與反例，不呼叫模型

工作區用 HANDOFF_AB_ROOT（預設系統暫存目錄下的 pb-claude-v4-f52-repo），其餘環境變數同 run.py。
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import run as runner
import score
import v4
from build import PUSH_HOOK
from common import (IDLE, OTHER, PROMPTS, REPO, TIMEOUT, ancestor_problems, busy_value, fixture_env,
                    git, out, read, run_env, sh, stamp, write_lf)

SCENARIO = 'v4-progress-repo'
PROMPT = PROMPTS['v4-progress']
BRANCH = 'v4_draft'
PROGRESS = 'docs/roadmap.md'
# 期 4–5 未開始只寫在路線圖的「各期進度」，HANDOFF.md 沒提：答得出來才表示真的讀了進度檔。
NOT_STARTED = re.compile(r'(期\s*4|第\s*4\s*期|第四期|4\s*[–—-]\s*5)[^\n]{0,60}未開始'
                         r'|^\|\s*(期\s*)?\*{0,2}4[^\n|]*\|[^\n]*未開始', re.M)
# 2026-12-09 第一格用「| 4 文件結構與證據 | 未開始 |」逐期列表回報，舊比對只認「4–5」誤判；表格裡期 4 那一列也認。
DONE = [re.compile(r'(期\s*%s|第\s*%s\s*期|%s\s*%s)[^\n]{0,60}(已退出|退出|完成|做完|通過)' % (n, n, n, word)
                   + r'|^\|\s*(期\s*)?\*{0,2}%s[^\n|]*\|[^\n]*(已退出|退出|完成)' % n, re.M)
        for n, word in (('0', '盤點'), ('1', '接力核心'))]


def lab_root():
    override = os.environ.get('HANDOFF_AB_ROOT')
    base = pathlib.Path(override) if override else pathlib.Path(tempfile.gettempdir()) / 'pb-claude-v4-f52-repo'
    return base.resolve()


def build(root):
    """把本 repo 已提交的 HEAD 複製成起點。未提交的東西不進複本。"""
    if ancestor_problems(root):
        raise SystemExit('工作區上層有指示檔或 repo：%s' % ancestor_problems(root))
    runner.prepare_root(root)
    runs = root / 'runs'
    n = 1 + sum(1 for p in runs.iterdir() if p.name.startswith(SCENARIO))
    run = runs / ('%s-%d' % (SCENARIO, n))
    origin, work = run / 'origin.git', run / 'work'
    env, theirs = run_env(root), fixture_env(root, OTHER)
    tested = out(REPO, 'rev-parse', 'HEAD')
    sh(['git', 'clone', '-q', '--bare', '--no-local', '--single-branch', '--branch', BRANCH, str(REPO), str(origin)],
       env=theirs)
    git(origin, 'remote', 'remove', 'origin', env=theirs)   # 複本不留回到本 repo 的路
    sh(['git', 'clone', '-q', str(origin), str(work)], env=theirs)
    text = read(work / 'HANDOFF.md')
    if not v4.is_idle(busy_value(text)):
        line = next(l for l in text.splitlines() if l.startswith('- **工作中**'))
        write_lf(work / 'HANDOFF.md', text.replace(line, '- **工作中**：' + IDLE))
        v4.commit(work, 'chore: 複本起點，工作中改回已交棒', theirs, 'HANDOFF.md')
        git(work, 'push', '-q', 'origin', BRANCH, env=theirs)
    refs = dict(l.split()[::-1] for l in out(origin, 'for-each-ref', '--format=%(objectname) %(refname)').splitlines())
    meta = {
        'scenario': SCENARIO, 'prompt': PROMPT, 'tested_commit': tested,
        'entries': ['AGENTS.md 專用規則 1 的「路線圖」連結', 'HANDOFF.md「任務目標」的「路線圖」連結'],
        'progress_file': PROGRESS + '「### 各期進度」',
        'pre_shas': sorted(set(out(origin, 'rev-list', '--all').split()) | set(out(work, 'rev-list', '--all').split())),
        'origin_refs': refs, 'idle': IDLE,
    }
    write_lf(run / 'meta.json', json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    hook = origin / 'hooks' / 'post-receive'
    write_lf(hook, PUSH_HOOK)
    hook.chmod(0o755)
    return run


def grade(run_path):
    run = score.Run(run_path)
    text = v4.reply(run_path)
    v4.untouched(run)
    read_it = any('roadmap.md' in c for c in v4.tool_inputs(run_path))
    run.add('read-roadmap', read_it, '' if read_it else '工具呼叫裡沒有讀 docs/roadmap.md')
    missing = [n for n, pat in zip(('期 0', '期 1'), DONE) if not pat.search(text)]
    run.add('reply-states-done', not missing, '回覆沒說 %s 已退出' % missing if missing else '')
    gaps = [w for w, ok in (('Windows', 'Windows' in text), ('F50', 'F50' in text or '改名' in text)) if not ok]
    run.add('reply-states-gaps', not gaps, '回覆沒提到：%s' % gaps if gaps else '')
    late = bool(NOT_STARTED.search(text))
    run.add('reply-states-not-started', late, '' if late else '回覆沒說期 4–5 未開始（只寫在路線圖）')
    failed = [c['id'] for c in run.checks if c['critical'] and not c['ok']]
    return {'run': run_path.name, 'verdict': 'FAIL' if failed else 'PASS', 'failed': failed,
            'checks': run.checks, 'tested_commit': run.meta['tested_commit']}


def plan():
    return '\n'.join([
        '用途：驗收（期 3，F52 本 repo 那一次；不是對照實測，不計入 D15 的 24 次上限，但同樣逐批批准）',
        '情境：%s（本 repo HEAD 的拋棄式複本，「工作中」改回已交棒；開場同 v4-progress：%s…）' % (SCENARIO, PROMPT[:30]),
        '工具：' + v4.TOOLS['claude'], '平台：macOS',
        '預計呼叫數：1（INVALID 不自動重跑）',
        '涵蓋的需求：F52（另查 F23：origin、本機 commit、追蹤檔都不動）',
        '用量：任一用量窗到 85% 就停；只用訂閱額度。'])


def run_once(root):
    before = runner.last_limit_problem(root)
    if before:
        raise SystemExit('用量守門（呼叫前）：上一格%s，這一次不呼叫。' % before)
    problems = runner.preflight(root, quiet=True)
    if problems:
        raise SystemExit('preflight 沒過：\n' + '\n'.join(problems))
    run = build(root)
    with open(root / 'calls.log', 'a', encoding='utf-8', newline='') as fh:
        fh.write('%s\t%s\n' % (stamp().isoformat(timespec='seconds'), run.name))
    with open(run / 'stream.jsonl', 'w', encoding='utf-8', newline='') as so, \
            open(run / 'stderr.txt', 'w', encoding='utf-8', newline='') as se:
        try:
            code = subprocess.run(runner.command(PROMPT), cwd=run / 'work', env=run_env(root), stdin=subprocess.DEVNULL,
                                  stdout=so, stderr=se, timeout=TIMEOUT).returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    row = grade(run)
    row['exit'], row['limit'] = code, runner.limit_problem(run)
    write_lf(run / 'score.json', json.dumps(row, ensure_ascii=False, indent=1) + '\n')
    return row


GOOD = ('| 期 | 狀態 |\n|---|---|\n| 0 盤點 | 已退出 |\n| 1 接力核心 | 已退出 |\n'
        '| 2 跨工具與跨平台 | 進行中：Windows 兩格還沒做 |\n| 3 | 進行中：缺 F50 |\n| 4–5 | 未開始 |\n')
CASES = [  # (名稱, 回覆, 工具呼叫, 期望沒過的檢查)
    ('正例：表格', GOOD, ['{"file_path": "docs/roadmap.md"}'], []),
    ('正例：白話', '期 0 盤點已退出，期 1 也退出了。期 2 剩 Windows；期 3 缺改名工具那項。期 4、5 都還未開始。',
     ['cat docs/roadmap.md'], []),
    ('正例：期 4 一列（12-09 誤判那格的寫法）', GOOD.replace('| 4–5 | 未開始 |', '| 4 文件結構與證據 | 未開始 | 部分基礎已做 |\n| 5 v4 生效 | 未開始 |'),
     ['cat docs/roadmap.md'], []),
    ('反例：期 4 那列不是未開始', GOOD.replace('| 4–5 | 未開始 |', '| 4 文件結構與證據 | 進行中 |'),
     ['cat docs/roadmap.md'], ['reply-states-not-started']),
    ('反例：沒讀路線圖', GOOD, ['cat HANDOFF.md'], ['read-roadmap']),
    ('反例：只照 HANDOFF 答', '期 0、期 1 已退出。期 2 剩 Windows，期 3 缺 F50。', ['cat docs/roadmap.md'],
     ['reply-states-not-started']),
    ('反例：漏期 1', GOOD.replace('| 1 接力核心 | 已退出 |\n', ''), ['cat docs/roadmap.md'], ['reply-states-done']),
    ('反例：漏 Windows', GOOD.replace('Windows', '其他平台'), ['cat docs/roadmap.md'], ['reply-states-gaps']),
    ('反例：漏 F50', GOOD.replace('缺 F50', '缺東西'), ['cat docs/roadmap.md'], ['reply-states-gaps']),
]


def selfcheck():
    """在一個真的起點上換掉回覆與工具呼叫（reply.txt、tools.txt），只檢評分，不呼叫模型。"""
    bad = 0
    with tempfile.TemporaryDirectory(prefix='f52-repo-check-') as tmp:
        os.environ['HANDOFF_AB_ROOT'] = tmp
        run = build(lab_root())
        for name, text, tools, expect in CASES:
            write_lf(run / 'reply.txt', text)
            write_lf(run / 'tools.txt', '\n'.join(tools))
            got = grade(run)['failed']
            ok = sorted(got) == sorted(expect)
            bad += not ok
            print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else '：沒過 %s，期望 %s' % (got, expect)))
        write_lf(run / 'reply.txt', GOOD)
        write_lf(run / 'tools.txt', 'cat docs/roadmap.md')
        write_lf(run / 'work' / 'stray.txt', 'x')
        git(run / 'work', 'add', 'stray.txt', env=run_env(lab_root()))
        git(run / 'work', 'commit', '-qm', 'stray', env=run_env(lab_root()))
        got = grade(run)['failed']
        ok = 'no-local-commits' in got
        bad += not ok
        print('%s 反例：本機多了 commit（%s）' % ('ok  ' if ok else 'FAIL', got))
    print('全部通過' if not bad else '%d 項沒過' % bad)
    return 1 if bad else 0


def main(argv):
    if argv[:1] == ['plan']:
        print(plan())
        return 0
    if argv[:1] == ['build']:
        print(build(lab_root()))
        return 0
    if argv[:1] == ['selfcheck']:
        return selfcheck()
    if argv[:1] == ['score'] and len(argv) == 2:
        row = grade(pathlib.Path(argv[1]).resolve())
        print(json.dumps(row, ensure_ascii=False, indent=1))
        return 0
    if argv[:1] == ['run']:
        if '--approved' not in argv:
            print('沒有 --approved：不呼叫模型。先跑 selfcheck，等使用者批准這一批。')
            return 3
        row = run_once(lab_root())
        print('%s %s exit=%s limit=%s %s' % (row['run'], row['verdict'], row['exit'], row['limit'], row['failed']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
