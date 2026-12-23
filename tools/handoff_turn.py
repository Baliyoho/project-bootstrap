#!/usr/bin/env python3
"""接棒與交棒各用一次模型回話做完（Q150，AGENTS.md 例外 5）。由 .claude/hooks/repo-handoff-turn.sh 呼叫，
stdin 是 Claude Code 的 hook JSON，stdout 是 hook 的回答；跟接棒、交棒無關時什麼都不印。

每多回一次話就重讀整段對話，所以把不需要判斷的步驟搬到模型回話之前與之後：
prompt（UserPromptSubmit）
  「接棒」：跑 repo_handoff.py takeover --claim（換分支、快轉、驗證、推開工標記），設 session 名，輸出放進對話。
    模型只寫回報。「接棒，做某事」也算，回報併進那件工作；問句、只讀或說不要的不動，交給模型。
  「交棒」：只讀不寫。fetch 後把狀態、HANDOFF.md 全文、剩多少位元組與步驟放進對話，模型不必先查。
title（set_session_title 的 PreToolUse、PostToolUse，只看本 session 改成「↗」）
  之前：origin 上還不是「無（已交棒）」、或本機有沒推的 commit，就擋下改名（共用規則 15：推上後才改）。
  之後：這一輪是只說「交棒」的那一輪，就結束這一輪，不再叫模型。
任何例外都不擋使用者：印一行原因，照 AGENTS.md 專用規則 7 由模型自己做。
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import repo_handoff as rh  # noqa: E402

TOOL = 'Claude Code'
RENAME = 'mcp__ccd_session_mgmt__set_session_title'
# Claude Code 單一欄位超過 10,000 字就改成存檔加 2,000 字預覽，模型會少看到內容；留一點餘裕。
LIMIT = 9500
TAKEOVER_SECONDS = 170      # 比 settings.json 給這支 hook 的 180 秒短，逾時才有機會說明
SPLIT = r'[，,。.、；;：:！!\s]+'
# 桌面 App 會把 hook 設的名稱轉成半形（㊣→正、全形空格→空格、｜→|），用改名工具設的則照原樣；兩種都要認得。
TITLE = re.compile(r'^[㊣正↗][　 ](\d\d\.\d\d\.\d\d)[｜|]([^｜|]*)[｜|][^｜|]*[｜|]交棒(\d+)次$')


def classify(prompt):
    """→ ('takeover', 同一則交代的工作)、('handoff', 是不是只說交棒) 或 None。"""
    text = prompt.strip()
    # 問號在中間也算提問（「少了基本指令？例如 接棒、交棒」）；誤放過只是交給模型自己做，誤認會叫模型去交棒。
    if not text or re.search(r'[？?]|[嗎呢]$', text):
        return None
    found = re.match(r'(?:請|先|請先)?接棒吧?(?:%s(.*))?$' % SPLIT, text, re.S)
    if found:
        rest = (found.group(1) or '').strip()
        return None if re.search(r'唯讀|只讀|只看|不要|不用|不寫|別|先不|怎麼|什麼', rest) else ('takeover', rest)
    parts = [part for part in re.split(SPLIT, text) if part]
    if len(text) <= 60 and any(re.fullmatch(r'(?:先|請|那|就|好|可以|直接|現在|幫我)*交棒[吧了]?', part) for part in parts):
        return 'handoff', len(parts) == 1
    return None


def state_path():
    return rh.ROOT / rh.out('rev-parse', '--git-path', 'handoff-turn.json')


def load():
    try:
        data = json.loads(state_path().read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(data):
    data['sessions'] = dict(list(data.get('sessions', {}).items())[-10:])
    state_path().write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def machine():
    return {'darwin': 'Mac', 'win32': 'Windows'}.get(sys.platform, sys.platform)


def working_title(old, rest, now=None):
    """接棒後的 session 名：已照格式的沿用時間、主題與次數（共用規則 15），否則從 0 開始。"""
    kept = TITLE.match(old or '')
    if kept:
        return '㊣　%s｜%s｜工作中｜交棒%s次' % kept.groups()
    topic = rest if rest and len(rest) <= 10 and '｜' not in rest and '／' not in rest and '\n' not in rest else '待指派'
    return '㊣　%s｜%s｜工作中｜交棒0次' % ((now or datetime.datetime.now()).strftime('%m.%d.%H'), topic)


def done_title(old, plus):
    kept = TITLE.match(old or '')
    if not kept:
        return '↗　<接棒時的 MM.DD.HH>｜<主題，10 字內>｜已交棒｜交棒<原次數%s>次' % ('加 1' if plus else '')
    when, topic, count = kept.groups()
    return '↗　%s｜%s｜已交棒｜交棒%d次' % (when, '<主題，10 字內>' if topic == '待指派' else topic, int(count) + plus)


def context(event, text, **more):
    return {'hookSpecificOutput': dict(hookEventName=event, additionalContext=text, **more)}


def fit(head, body, where):
    """head 一定留，body 太長時先縮等決定的 Q，再截斷並說明去哪讀。"""
    if len(head) + len(body) > LIMIT:
        body = re.sub(r'(?ms)^(\[pending\] [^\n]*\n[^\n]*)\n.*?(?=^\[)', r'\1（內容太長沒放，要用再讀那份檔）\n', body)
    if len(head) + len(body) > LIMIT:
        note = '\n（超過 hook 能放的長度，後面沒放：讀 %s）' % where
        body = body[:LIMIT - len(head) - len(note)] + note
    return head + body


def takeover(data, rest):
    known, session = load(), data.get('session_id', '')
    if session in known.get('sessions', {}):        # 這個 session 已經接過棒、還沒交：沒有東西要推
        return None
    title = working_title(data.get('session_title'), rest)
    claim = '%s ／ %s ／ %s' % (machine(), TOOL, title)
    done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/repo_handoff.py', 'takeover', '--hook', '--claim', claim],
                          cwd=rh.ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace',
                          timeout=TAKEOVER_SECONDS)
    output = done.stdout + (('\n' + done.stderr.strip()) if done.stderr.strip() else '')
    if rh.CLAIMED not in output:
        return context('UserPromptSubmit', fit(
            '[接棒] hook 已替你跑過 takeover，但沒寫成開工標記，也沒改 session 名；原因在下面的輸出。'
            '照 AGENTS.md 共用規則 4 判讀，處理好再自己跑專用規則 7 的指令。\n', output, 'HANDOFF.md'))
    known.setdefault('sessions', {})[session] = claim
    save(known)
    head = ('[接棒] hook 已接棒完成：開工標記「%s」已推上，session 名已設好。不要再跑 takeover 或讀 HANDOFF.md。\n' % claim)
    if rest:
        head += ('使用者同一則訊息還交代了工作，直接開始做；接棒回報（驗證判定、跟快照不同的地方、session 名）併進做完時的回報。\n')
    else:
        head += ('這一輪只寫回報，不呼叫工具、不開任務清單、不用 wrap_up（AGENTS.md 例外 5）。' + rh.REPORT
                 + '最後一行寫 session：%s\n' % title)
    head += ('之後第一次用工具時，同一則訊息順便用 ToolSearch 載入 %s；再下一次用工具時，順便用它把 self 改成「%s」'
             '（主題還是「待指派」就換成這次的工作，10 字內），因為桌面 App 會把 hook 設的名稱轉成半形。都不要為此多回一次話。'
             '使用者說交棒時 hook 會印步驟；沒印就照 tools/repo_handoff.py 的 HANDOFF_STEPS。\n' % (RENAME, title))
    return context('UserPromptSubmit', fit(head, output, 'HANDOFF.md'), sessionTitle=title)


STEPS = '''步驟（整個交棒一次回話做完：不開任務清單、不先查別的、不用 wrap_up）。同一則訊息依序送出：
1. 先寫回報，5 行內：這次的結果、驗證了什麼與沒驗證什麼、接手最容易搞砸的一件事、等使用者決定的事，最後一行「session：{title}（推上後才會變成這個名字）」。推送還沒發生，不要寫成已交棒。
2. 接著一支 Bash。今天學到的先寫進該放的維護文件，等決定的事先在待決事項開 Q，都放在同一支裡：
{python} -X utf8 tools/repo_handoff.py handoff --claim "{claim}" -m "chore: 交棒，<一句話>" --edit - HANDOFF.md [其他檔] <<'EDIT'
@@ 換 <那一行的開頭，夠認出唯一一行就好>
<新的整行，可以多行>
@@ 刪 <那一行的開頭>
@@ 加 <那一行的開頭；新內容插在它後面>
<新的行>
@@ 改 <全文只出現一次的字串>
<換成的字串>
EDIT
   逐欄核對、改成當下狀態：做完的待辦與過時的刪掉，不寫經過與 commit hash；驗證只寫實際跑過的，沒跑的列「未驗證」；懸置只列 Q 編號與一句話；repo 外成果寫位置與待辦。「工作中」、交接時間、「交棒提交的驗證」由程式改。
3. 最後用 {rename} 把 self 改成「{title}」。沒推上時 hook 會擋下改名，照原因處理；推上了 hook 會結束這一輪。這個工具還沒載入的話，跟第 2 步同時載入，下一次回話再改名。
第 2 步停下、或有沒做完的工作要收，才讀 handoff skill 的 mode-b.md。
'''
READ_ONLY = '''origin 上的「工作中」已經是「無（已交棒）」。本 session 沒有未交付成果時照共用規則 13 只讀交棒：同一則訊息先寫回報（含 session：{title}），再用 {rename} 把 self 改成「{title}」，不改檔、不提交；還有成果沒交付就停下來告訴使用者。
'''


def handoff(data, alone):
    now = rh.state()
    if now is None:
        return context('UserPromptSubmit', '[交棒] hook 沒能 fetch origin 或 origin 沒有這條分支：照 AGENTS.md 共用規則 4 處理，先不要交棒。')
    branch, behind, ahead, dirty = now
    busy = rh.origin_busy(branch)
    free = rh.is_free(busy)
    known, session = load(), data.get('session_id', '')
    mine = known.get('sessions', {}).get(session)
    held = busy[0].partition('：')[2].strip() if len(busy) == 1 else ''
    parts = rh.identity(held)
    claim = ' ／ '.join(parts) if parts else '<origin 上的「工作中」，去掉（開工 …）>'
    if free:
        whose = '沒有人在做'
    elif mine and rh.is_mine(busy, rh.identity(mine)):
        whose = '是本 session 推上的'
    elif mine:
        whose = '不是本 session 接棒時寫的「%s」，照共用規則 4 停下來' % mine
    else:
        whose = 'hook 沒有本 session 的接棒紀錄，先確認是你在這段對話裡推上的；不是就停下來'
    text = (rh.ROOT / 'HANDOFF.md').read_text(encoding='utf-8')
    limit = rh.HANDOFF_MAX_BYTES - rh.HANDOFF_RESERVE
    size = len((text.replace(held, rh.FREE, 1) if held else text).encode('utf-8'))
    room = '還能加 %d' % (limit - size) if size <= limit else '已超過 %d，要先刪掉這麼多' % (size - limit)
    title = done_title(data.get('session_title'), 0 if free else 1)
    head = '\n'.join([
        '[交棒] hook 已 fetch：分支 %s；本機落後 origin %d 個 commit、領先 %d 個；未提交或未追蹤 %d 個檔%s' % (
            branch, behind, ahead, len(dirty), ('：' + '；'.join(dirty[:10])) if dirty else ''),
        'origin 上的「工作中」：%s（%s）' % (held or '讀不到剛好一行', whose),
        'HANDOFF.md 交棒時 %d 位元組，上限 %d：%s（一個中文字 3 位元組；超過會停下，多跑一趟，所以刪的要比加的多）' % (
            size, limit, room),
        (READ_ONLY if free else STEPS).format(title=title, claim=claim, rename=RENAME,
                                             python=rh.deploy_records.interpreter())])
    if alone:
        known['handoff'] = {'session': session, 'prompt': data.get('prompt_id')}
        save(known)
    return context('UserPromptSubmit', fit(head, '以下是本機 HANDOFF.md 現在的全文：\n' + text, 'HANDOFF.md'))


def undelivered():
    """還不能說已交棒的原因；可以就回傳 None。只看本機記的 origin：handoff 推完已經 fetch 過。"""
    branch = rh.out('rev-parse', '--abbrev-ref', 'HEAD')
    counts = rh.left_right(branch)
    if counts is None:
        return 'origin 上沒有分支 %s' % branch
    if counts[1]:
        return '本機還有 %d 個 commit 沒推上' % counts[1]
    if not rh.is_free(rh.origin_busy(branch)):
        return 'origin 上的「工作中」還不是「%s」' % rh.FREE
    return None


def rename(data):
    given = data.get('tool_input') or {}
    title = given.get('title') or ''
    if not title.startswith('↗') or given.get('session_id') != 'self':
        return None
    reason = undelivered()
    if data.get('hook_event_name') == 'PreToolUse':
        return reason and {'hookSpecificOutput': {
            'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
            'permissionDecisionReason': '還沒交棒，不能改成 ↗（共用規則 15）：%s。看上一個指令的輸出，處理好再改名。' % reason}}
    if reason:
        return None
    known = load()
    turn = known.pop('handoff', None)
    known.get('sessions', {}).pop(data.get('session_id'), None)
    save(known)
    if not turn or not turn.get('prompt') or turn != {'session': data.get('session_id'), 'prompt': data.get('prompt_id')}:
        return None
    return {'continue': False, 'stopReason': '交棒完成：%s 已推上，session 名已改成「%s」。' % (
        rh.out('log', '--oneline', '-1'), title)}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    data, answer = {}, None
    try:
        data = json.loads(sys.stdin.buffer.read().decode('utf-8'))
        if sys.argv[1] == 'title':
            answer = rename(data)
        elif data.get('permission_mode') != 'plan':
            asked = classify(data.get('prompt') or '')
            if asked:
                answer = {'takeover': takeover, 'handoff': handoff}[asked[0]](data, asked[1])
    except (Exception, SystemExit) as error:
        if sys.argv[1:] == ['prompt']:
            answer = context('UserPromptSubmit', '[hook] 接棒／交棒的 hook 沒跑完（%s：%s）。先看 git 狀態與 origin 上的「工作中」，'
                             '再照 AGENTS.md 專用規則 7 自己做。' % (type(error).__name__, error))
    if answer:
        print(json.dumps(answer, ensure_ascii=False))


if __name__ == '__main__':
    main()
