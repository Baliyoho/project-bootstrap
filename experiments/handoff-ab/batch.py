#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批次用途與對照實測的呼叫上限（需求 D15、實施計畫 I10）。本檔不呼叫模型。

每支執行器呼叫模型前都經過這裡。用途由環境變數 HANDOFF_AB_PURPOSE 標明，沒標就不呼叫：
  acceptance        驗收批次：不計入 24 次上限，照樣要逐批批准
  compare:<批次>    對照實測，例如 compare:Q90/1（決策 Q90 的第 1 批）：同一個決策累計不超過 24 次，
                    換工作區、拆批都不重設

對照實測的每一批開跑前先登記，累計會超過上限就不收；登記時印出批次編號。每次呼叫前核對工具、平台、
情境、起點都在那一批批准的範圍內、那一批還有剩、同一個決策還沒到上限，有一項不合就不呼叫：
  python3 -X utf8 batch.py register <決策> <工具> <平台> <預計呼叫數> <情境>...              只印批次說明
  python3 -X utf8 batch.py register <決策> <工具> <平台> <預計呼叫數> <情境>... --approved   使用者批准後登記
  python3 -X utf8 batch.py status                                                         各決策與各批登記、已用的次數

登記與每次呼叫都記在同目錄的 compare-ledger.jsonl，跟結果一起提交，換機器才累計得到。沒提交、沒推上去的
那幾筆別台機器看不到；用途標成 acceptance 其實是對照實測的，這裡也查不出來。
"""
import json
import os
import pathlib
import re
import sys

from common import stamp

LIMIT = 24
LEDGER = pathlib.Path(__file__).resolve().parent / 'compare-ledger.jsonl'
TOOLS = ('claude', 'codex', 'antigravity-cli')      # 名稱要跟執行器傳給 gate() 的相同；App 的格子靠人工送出，記不了帳，不收
PLATFORMS = ('macos', 'windows')
HERE = {'darwin': 'macos', 'win32': 'windows'}.get(sys.platform, sys.platform)


def decision_id(text):
    """大小寫不同算同一個決策，免得換個寫法就重新累計。"""
    ident = text.strip().upper()
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._-]*', ident):
        raise SystemExit('決策要寫編號，例如 Q90；收到的是「%s」' % text)
    return ident


def variant():
    """這次的起點跟現行範本差在哪；登記與呼叫都照環境變數算，兩邊要一樣。"""
    drop = os.environ.get('HANDOFF_AB_DROP_RULE', '').strip()
    silent = os.environ.get('HANDOFF_AB_NO_FACTS', '').strip()
    return '、'.join((['拿掉共用規則 ' + drop] if drop else []) + (['沒有開場 [facts]'] if silent else [])) or '現行範本'


def purpose():
    """回傳 None（驗收）或批次編號（例如 Q90/1）；沒標或寫錯就停。"""
    value = os.environ.get('HANDOFF_AB_PURPOSE', '').strip()
    if value == 'acceptance':
        if variant() != '現行範本':
            raise SystemExit('改過起點的批次（' + variant() + '）是對照實測，不能標成 acceptance：設 compare:<批次>（D10、D15），這一次不呼叫。')
        return None
    if value.startswith('compare:'):
        decision, _, number = value.split(':', 1)[1].partition('/')
        if not re.fullmatch(r'[1-9][0-9]*', number):
            raise SystemExit('用途要寫到哪一批，例如 compare:Q90/1；收到的是「%s」。編號用 batch.py status 查。' % value)
        return '%s/%s' % (decision_id(decision), number)
    raise SystemExit('這一批沒有標明用途：設 HANDOFF_AB_PURPOSE=acceptance 或 compare:<批次>（D15），這一次不呼叫。')


def rows():
    if not LEDGER.exists():
        return []
    # 壞掉的行直接報錯：略過會讓累計變少。
    return [json.loads(line) for line in LEDGER.read_text(encoding='utf-8').splitlines() if line.strip()]


def totals(decision):
    """（已登記的預計呼叫數, 已經呼叫的次數）"""
    mine = [r for r in rows() if r['decision'] == decision]
    return (sum(r['planned'] for r in mine if r['kind'] == 'batch'),
            sum(r['kind'] == 'call' for r in mine))


def write(row):
    with open(LEDGER, 'a', encoding='utf-8', newline='') as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + '\n')


def find(ident):
    """（登記那一列, 這一批已經呼叫的次數）；沒登記、或兩台機器各自登記出同一個編號就停。"""
    ledger = rows()
    found = [r for r in ledger if r['kind'] == 'batch' and r['batch'] == ident]
    if len(found) != 1:
        raise SystemExit('對照實測批次 %s 在帳本裡有 %d 筆登記（要剛好 1 筆），這一次不呼叫；'
                         '先用 batch.py register 登記並取得批准。' % (ident, len(found)))
    return found[0], sum(r['kind'] == 'call' and r['batch'] == ident for r in ledger)


def gate(tool, scenario):
    """呼叫前的檢查，不留紀錄。回傳 None（驗收）或登記的那一批。"""
    ident = purpose()
    if ident is None:
        return None
    row, done = find(ident)
    wrong = ['%s是 %s，批准的是 %s' % (name, actual, '、'.join(allowed))
             for name, actual, allowed in (('工具', tool, [row['tool']]), ('平台', HERE, [row['platform']]),
                                           ('情境', scenario, row['scenarios']),
                                           ('起點', variant(), [row.get('variant', '現行範本')])) if actual not in allowed]
    if wrong:
        raise SystemExit('對照實測批次 %s：%s，這一次不呼叫。' % (ident, '；'.join(wrong)))
    used = totals(row['decision'])[1]
    if done >= row['planned'] or used >= LIMIT:
        raise SystemExit('對照實測批次 %s：這一批登記 %d 次、已用 %d 次，決策 %s 累計已用 %d 次（上限 %d），這一次不呼叫；'
                         '要再跑先用 batch.py register 登記下一批並取得批准。'
                         % (ident, row['planned'], done, row['decision'], used, LIMIT))
    return row


def charge(root, cell, tool, scenario, *extra):
    """緊接在呼叫模型之前：過守門，再記進工作區的 calls.log；對照實測另記進帳本。"""
    row = gate(tool, scenario)
    now = stamp().isoformat(timespec='seconds')
    if row is not None:
        write({'kind': 'call', 'batch': row['batch'], 'decision': row['decision'], 'time': now,
               'tool': tool, 'platform': HERE, 'variant': variant(), 'scenario': scenario, 'cell': cell})
    with open(root / 'calls.log', 'a', encoding='utf-8', newline='') as fh:
        fh.write('\t'.join((now, cell) + extra) + '\n')


def register(decision, tool, platform, planned, scenarios, approved=False):
    decision = decision_id(decision)
    if tool not in TOOLS or platform not in PLATFORMS:
        raise SystemExit('工具只能是 %s；平台只能是 %s' % ('、'.join(TOOLS), '、'.join(PLATFORMS)))
    if planned < 1 or not scenarios:
        raise SystemExit('要寫預計呼叫數（至少 1）與情境')
    before, used = totals(decision)
    print('用途：對照實測（決策 %s）\n起點：%s\n工具：%s\n平台：%s\n情境：%s\n預計呼叫數：%d\n這個決策的累計：已登記 %d 次、已用 %d 次，'
          '加上這一批 %d／%d\n用量：任一用量窗到 85%% 就停；只用訂閱額度。'
          % (decision, variant(), tool, platform, '、'.join(scenarios), planned, before, used, before + planned, LIMIT))
    if before + planned > LIMIT:
        raise SystemExit('會超過同一個決策 %d 次的上限，這一批不啟動。' % LIMIT)
    if not approved:
        print('沒有 --approved：沒登記。先把上面的說明給使用者批准。')
        return 3
    ident = '%s/%d' % (decision, 1 + sum(r['kind'] == 'batch' and r['decision'] == decision for r in rows()))
    write({'kind': 'batch', 'batch': ident, 'decision': decision, 'time': stamp().isoformat(timespec='seconds'),
           'tool': tool, 'platform': platform, 'variant': variant(), 'planned': planned, 'scenarios': list(scenarios)})
    print('已登記為批次 %s；執行時設 HANDOFF_AB_PURPOSE=compare:%s' % (ident, ident))
    return 0


def main(argv):
    args = [a for a in argv if a != '--approved']
    if args == ['status']:
        for decision in sorted({r['decision'] for r in rows()}):
            print('%s：已登記 %d、已用 %d、上限 %d' % ((decision,) + totals(decision) + (LIMIT,)))
            for r in rows():
                if r['kind'] == 'batch' and r['decision'] == decision:
                    print('  %s：%s、%s、%s；登記 %d、已用 %d' % (r['batch'], r['tool'], r['platform'],
                                                          '、'.join(r['scenarios']), r['planned'], find(r['batch'])[1]))
        if not rows():
            print('還沒有登記過對照實測')
        return 0
    if len(args) >= 6 and args[0] == 'register' and args[4].isdigit():
        return register(args[1], args[2], args[3], int(args[4]), args[5:], '--approved' in argv)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
