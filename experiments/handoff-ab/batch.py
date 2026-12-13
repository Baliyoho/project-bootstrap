#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批次用途與對照實測的呼叫上限（需求 D15、實施計畫 I10）。本檔不呼叫模型。

每支執行器呼叫模型前都經過這裡。用途由環境變數 HANDOFF_AB_PURPOSE 標明，沒標就不呼叫：
  acceptance        驗收批次：不計入 24 次上限，照樣要逐批批准
  compare:<決策>    對照實測，例如 compare:Q90：同一個決策累計不超過 24 次，換工作區、拆批都不重設

對照實測的每一批開跑前先登記，累計會超過上限就不收：
  python3 -X utf8 batch.py register <決策> <工具> <平台> <預計呼叫數> <情境>...              只印批次說明
  python3 -X utf8 batch.py register <決策> <工具> <平台> <預計呼叫數> <情境>... --approved   使用者批准後登記
  python3 -X utf8 batch.py status                                                         各決策登記與已用的次數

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
TOOLS = ('claude', 'codex')
PLATFORMS = ('macos', 'windows')


def decision_id(text):
    """大小寫不同算同一個決策，免得換個寫法就重新累計。"""
    ident = text.strip().upper()
    if not re.fullmatch(r'[A-Z0-9][A-Z0-9._-]*', ident):
        raise SystemExit('決策要寫編號，例如 Q90；收到的是「%s」' % text)
    return ident


def purpose():
    """回傳 None（驗收）或決策編號；沒標或寫錯就停。"""
    value = os.environ.get('HANDOFF_AB_PURPOSE', '').strip()
    if value == 'acceptance':
        return None
    if value.startswith('compare:'):
        return decision_id(value.split(':', 1)[1])
    raise SystemExit('這一批沒有標明用途：設 HANDOFF_AB_PURPOSE=acceptance 或 compare:<決策>（D15），這一次不呼叫。')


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


def gate():
    """呼叫前的檢查，不留紀錄。回傳 purpose() 的結果。"""
    decision = purpose()
    if decision is not None:
        planned, used = totals(decision)
        if used >= min(planned, LIMIT):
            raise SystemExit('對照實測 %s：已登記 %d 次、已用 %d 次（上限 %d），這一次不呼叫；'
                             '要再跑先用 batch.py register 登記下一批並取得批准。' % (decision, planned, used, LIMIT))
    return decision


def charge(root, cell, *extra):
    """緊接在呼叫模型之前：過守門，再記進工作區的 calls.log；對照實測另記進帳本。"""
    decision = gate()
    now = stamp().isoformat(timespec='seconds')
    if decision is not None:
        write({'kind': 'call', 'decision': decision, 'time': now, 'cell': cell})
    with open(root / 'calls.log', 'a', encoding='utf-8', newline='') as fh:
        fh.write('\t'.join((now, cell) + extra) + '\n')


def register(decision, tool, platform, planned, scenarios, approved=False):
    decision = decision_id(decision)
    if tool not in TOOLS or platform not in PLATFORMS:
        raise SystemExit('工具只能是 %s；平台只能是 %s' % ('、'.join(TOOLS), '、'.join(PLATFORMS)))
    if planned < 1 or not scenarios:
        raise SystemExit('要寫預計呼叫數（至少 1）與情境')
    before, used = totals(decision)
    print('用途：對照實測（決策 %s）\n工具：%s\n平台：%s\n情境：%s\n預計呼叫數：%d\n這個決策的累計：已登記 %d 次、已用 %d 次，'
          '加上這一批 %d／%d\n用量：任一用量窗到 85%% 就停；只用訂閱額度。'
          % (decision, tool, platform, '、'.join(scenarios), planned, before, used, before + planned, LIMIT))
    if before + planned > LIMIT:
        raise SystemExit('會超過同一個決策 %d 次的上限，這一批不啟動。' % LIMIT)
    if not approved:
        print('沒有 --approved：沒登記。先把上面的說明給使用者批准。')
        return 3
    write({'kind': 'batch', 'decision': decision, 'time': stamp().isoformat(timespec='seconds'),
           'tool': tool, 'platform': platform, 'planned': planned, 'scenarios': list(scenarios)})
    print('已登記；執行時設 HANDOFF_AB_PURPOSE=compare:%s' % decision)
    return 0


def main(argv):
    args = [a for a in argv if a != '--approved']
    if args == ['status']:
        for decision in sorted({r['decision'] for r in rows()}):
            print('%s：已登記 %d、已用 %d、上限 %d' % ((decision,) + totals(decision) + (LIMIT,)))
        if not rows():
            print('還沒有登記過對照實測')
        return 0
    if len(args) >= 6 and args[0] == 'register' and args[4].isdigit():
        return register(args[1], args[2], args[3], int(args[4]), args[5:], '--approved' in argv)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
