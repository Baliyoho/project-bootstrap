"""hook、兩個工具的接線與「工作中」判讀的檢查。"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

from verification.common import find_bash, git, GIT_ENV, read_lf, record, ROOT, run, tool_env, write_lf


# bash 3.2 在 UTF-8 語系下的變數名界線（2026-11-06）。
# `$name` 後面緊接多位元組字元時，bash 3.2 會把那個字的第一個位元組當成變數名的一部分：
# `（branch=$branch）` 印成 `（branch=��`。判斷邏輯不受影響，壞的是每一句結論訊息。
# 用靜態掃描而不是實跑：維護者多在 Windows 的 bash 5 上跑驗證，那裡不會重現。
MB_VAR_RE = re.compile(r'\$[A-Za-z_][A-Za-z0-9_]*(?=[^\x00-\x7f])')


def mb_var_hits(text):
    """回傳 (行號, 命中) 清單；整行註解不求值，略過。"""
    hits = []
    for n, line in enumerate(text.split('\n'), 1):
        if line.lstrip().startswith('#'):
            continue
        hits += [(n, m.group()) for m in MB_VAR_RE.finditer(line)]
    return hits


def step_bash32_multibyte(dest):
    # 負向測試：壞寫法一定要抓到，正確寫法與註解不能誤報
    probes = [
        ('echo "（b=$b）"', 1), ('echo "「$tool」"', 1), ('echo "$a、$b"', 1),
        ('echo "（b=${b}）"', 0), ('# 註解裡的 $b） 不求值', 0), ('echo "$b ok"', 0),
    ]
    wrong = [s for s, want in probes if len(mb_var_hits(s)) != want]
    if wrong:
        record('FAIL', 'bash 3.2 多位元組變數', '偵測器本身壞了：' + '；'.join(wrong))
        return False
    files = [f for f in sorted(dest.rglob('*.sh')) if '.git' not in f.parts]
    files += sorted((ROOT / '.claude' / 'hooks').glob('*.sh'))
    bad = []
    for f in files:
        rel = f.relative_to(dest).as_posix() if dest in f.parents else \
            '本 repo:' + f.relative_to(ROOT).as_posix()
        for n, hit in mb_var_hits(f.read_text(encoding='utf-8')):
            bad.append(f'{rel}:{n}  {hit}…（改成 ${{{hit[1:]}}}）')
    if bad:
        record('FAIL', 'bash 3.2 多位元組變數',
               f'{len(bad)} 處：\n           ' + '\n           '.join(bad[:8]))
        return False
    record('OK', 'bash 3.2 多位元組變數',
           f'骨架與本 repo 共 {len(files)} 支 .sh 無「$變數緊接全形字」；{len(probes)} 個正負向探針通過（靜態，未在 bash 3.2 實跑）')
    return True


# ── 5. AI push 提醒情境 ────────────────────────────────────
def step_hook(dest, tmp):
    bash = find_bash()
    if not bash:
        record('SKIP', 'AI push 提醒情境', '找不到看得懂 Windows 路徑的 bash（裝 Git for Windows 即可）')
        return None
    origin = tmp / 'origin.git'
    work = tmp / 'hookwork'
    run(['git', 'init', '-q', '--bare', str(origin)])
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], work)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'init'], work)
    git(['remote', 'add', 'origin', str(origin)], work)
    git(['push', '-q', '-u', 'origin', 'main'], work)
    git(['remote', 'set-head', 'origin', 'main'], work)
    hook = str(work / '.bootstrap' / 'hooks' / 'pre-push-handoff.sh')
    push = '{"tool_input":{"command":"git push origin main"}}'

    noise = []

    def fire(payload, env=None):
        r = run([bash, hook], cwd=work, stdin=payload, env=env or GIT_ENV)
        if r.stderr.strip():
            noise.append(r.stderr.strip()[:200])
        return r.returncode

    cases = []
    cases.append(('非 push 指令', 0, fire('{"tool_input":{"command":"git status -sb"}}')))

    # 2026-12-19：同一條指令先 commit 再 push。hook 跑的當下 commit 還不存在，舊版一律放行。
    def chained(value):
        return fire(json.dumps({'tool_input': {'command': value}}))

    readme_commit = 'git add README.md && git commit -m x && git push origin main'
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n串接驗證\n')
    cases.append(('沒有 commit、只單獨 push（照舊放行）', 0, chained('git push origin main')))
    cases.append(('串成一條、沒碰 HANDOFF', 2, chained(readme_commit)))
    cases.append(('串成一條、commit -am 沒改 HANDOFF', 2, chained('git commit -am "x" && git push origin main')))
    cases.append(('分行串接、沒碰 HANDOFF', 2, chained('git commit -m "x"\ngit push origin main')))
    # 2026-12-22：只在提交訊息裡提到 git push，沒有真的要推。
    mention = 'git commit -am "docs: 說明 git push 提醒"'
    cases.append(('單純 commit、訊息提到 push', 0, chained(mention)))
    cases.append(('單純 commit、單引號訊息提到 push', 0, chained("git commit -m 'docs: git push 提醒'")))
    cases.append(('單純 commit、訊息裡有分號接 push', 0, chained('git commit -m "先提交; git push 另外下"')))
    cases.append(('訊息提到 push、後面真的推', 2, chained(mention + ' && git push')))
    (work / 'HANDOFF.md').open('a', encoding='utf-8', newline='').write('\n- 串接驗證\n')
    cases.append(('串成一條、HANDOFF 只 unstaged 沒加入（F06 仍擋）', 2, chained(readme_commit)))
    # 2026-12-23（Q144）：origin 沒人開工、整批沒有開工標記，改了 HANDOFF 也擋。
    both = 'git add HANDOFF.md README.md && git commit -m x && git push origin main'
    unclaimed = [('指令加入 HANDOFF 與別的檔', both), ('commit -am', 'git commit -am "x" && git push origin main'),
                 ('add -A', 'git add -A && git commit -m x && git push')]
    for name, value in unclaimed:
        cases.append(('串成一條、%s、沒有開工標記' % name, 2, chained(value)))
    only = 'git add HANDOFF.md && git commit -m x && git push origin main'
    cases.append(('串成一條、只提交 HANDOFF、沒有開工標記', 2, chained(only)))
    git(['add', 'HANDOFF.md'], work)
    cases.append(('串成一條、HANDOFF 已 staged、沒有開工標記', 2, chained('git commit -m x && git push origin main')))
    git(['reset', '-q'], work)
    # 2026-12-22：commit -a、add -A 會帶到改過的 HANDOFF；這次提交寫了開工標記就不該擋。
    note = read_lf(work / 'HANDOFF.md')
    write_lf(work / 'HANDOFF.md', note.replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    for name, value in unclaimed:
        cases.append(('串成一條、%s、有開工標記' % name, 0, chained(value)))
    git(['add', 'HANDOFF.md', 'README.md'], work)
    cases.append(('串成一條、已 staged 帶開工標記', 0, chained('git commit -m x && git push origin main')))
    git(['reset', '-q'], work)
    write_lf(work / 'HANDOFF.md', note)
    git(['add', 'HANDOFF.md'], work)
    hook_text = read_lf(pathlib.Path(hook))
    pending_line = "  && printf '%s' \"$bare\" | grep -qE '(&&|\\|\\||;|\\(|\\\\n)[[:space:]]*git push' && pending=1\n"
    if hook_text.count(pending_line) != 1:
        cases.append(('負向：hook 沒有唯一的串接判斷', 'present', 'missing'))
    else:
        try:
            write_lf(pathlib.Path(hook), hook_text.replace(pending_line, '  && true\n'))
            git(['reset', '-q', '--', 'HANDOFF.md'], work)
            cases.append(('負向：拿掉串接判斷重現舊漏擋', 0, chained(readme_commit)))
            write_lf(pathlib.Path(hook), hook_text.replace(pending_line, '  && pending=1\n'))
            cases.append(('負向：只認 git commit 重現舊誤擋', 2, chained("git commit -m 'docs: git push 提醒'")))
        finally:
            write_lf(pathlib.Path(hook), hook_text)
    git(['reset', '-q'], work)
    git(['checkout', '-q', '--', 'README.md', 'HANDOFF.md'], work)
    # 開工標記由同一條指令寫入：hook 跑的當下檔案還沒改，看不出來就放行。
    cases.append(('串成一條、指令裡才寫 HANDOFF（看不出來，放行）', 0,
                  chained("sed -i '' 's/a/b/' HANDOFF.md && git add HANDOFF.md && git commit -m x && git push origin main")))

    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n驗證用改動\n')
    git(['commit', '-qam', 'docs: touch'], work)
    cases.append(('權威分支未更新 HANDOFF', 2, fire(push)))

    def command(value):
        return fire(json.dumps({'tool_input': {'command': value}}))

    # F06：明列有限提醒的邊界，不把 substring 判讀冒充 shell／refspec 解析。
    cases.append(('選項 -c（刻意漏判）', 0, command('git -c color.ui=false push origin main')))
    cases.append(('其他 remote（仍看 origin，可能誤擋）', 2, command('git push backup main')))
    cases.append(('其他 refspec（仍看目前分支，可能誤擋）', 2, command('git push origin HEAD:feature/x')))
    cases.append(('僅提到 push（已知誤擋）', 2, command('echo git push')))
    cases.append(('script 間接 push（刻意漏判）', 0, command('./publish.sh')))
    cases.append(('GUI 無命令 payload（不覆蓋）', 0, fire('{}')))
    # Q27（2026-11-12）：只看 command 欄位。非殼層工具的內容提到 git push 不擋（舊版會，Codex 沒有 matcher）。
    patch_payload = json.dumps({'tool_name': 'apply_patch', 'tool_input': {'input': '*** 說明：收工再 git push\n'}},
                               ensure_ascii=False)
    cases.append(('非殼層工具內容提到 push（Q27 放行）', 0, fire(patch_payload)))
    cases.append(('command 是字串陣列', 2, fire(json.dumps({'tool_input': {'command': ['bash', '-lc', 'git push']}}))))
    cases.append(('push 只出現在 command 以外的欄位', 0,
                  fire(json.dumps({'tool_input': {'command': 'git status', 'description': 'then git push'}}))))
    cases.append(('停用開關寫在指令前面無效', 2, command('HANDOFF_HOOK=off git push origin main')))
    cases.append(('停用開關確實繞過阻擋', 0, fire(push, env=dict(GIT_ENV, HANDOFF_HOOK='off'))))

    (work / 'HANDOFF.md').open('a', encoding='utf-8', newline='').write('\n- 驗證用\n')
    cases.append(('HANDOFF 僅 unstaged', 2, fire(push)))
    git(['add', 'HANDOFF.md'], work)
    cases.append(('HANDOFF 僅 staged', 2, fire(push)))
    (work / 'HANDOFF.md').open('a', encoding='utf-8', newline='').write('\n- 尚未提交\n')
    cases.append(('HANDOFF staged 加 unstaged', 2, fire(push)))

    # 負向儀器：把 F06 修正前的放行捷徑插回去，必須重現錯誤的 exit 0。
    hook_path = pathlib.Path(hook)
    fixed = read_lf(hook_path)
    anchor = 'changed=$(git diff --name-only "origin/$branch..HEAD"'
    at = fixed.index(anchor)
    try:
        write_lf(hook_path, fixed[:at] + 'git diff --quiet -- HANDOFF.md 2>/dev/null || exit 0\n' + fixed[at:])
        cases.append(('負向：舊捷徑重現錯誤放行', 0, fire(push)))
    finally:
        write_lf(hook_path, fixed)
    # 負向儀器（Q27）：拿掉只看 command 欄位那一道，非殼層工具的內容必須重現舊版的誤擋。
    field = "  | grep -qF 'git push' || exit 0\n"
    if fixed.count(field) != 1:
        cases.append(('負向：hook 沒有唯一的 command 欄位過濾', 'present', 'missing'))
    else:
        try:
            write_lf(hook_path, fixed.replace(field, "  >/dev/null; true\n"))
            cases.append(('負向：拿掉欄位過濾重現舊誤擋', 2, fire(patch_payload)))
        finally:
            write_lf(hook_path, fixed)
    git(['commit', '-qam', 'chore: handoff'], work)
    # 2026-12-23（Q144）：改了 HANDOFF，但整批提交從頭到尾沒有開工標記。
    cases.append(('改了 HANDOFF、整批沒有開工標記', 2, fire(push)))
    gate = "| grep -F '**工作中**' | grep -qF '無（已交棒）' || exit 0"
    fixed = read_lf(hook_path)
    if fixed.count(gate) != 1:
        cases.append(('負向：hook 沒有唯一的開工判斷', 'present', 'missing'))
    else:
        try:
            write_lf(hook_path, fixed.replace(gate, '; exit 0'))
            cases.append(('負向：拿掉開工判斷重現舊漏擋', 0, fire(push)))
        finally:
            write_lf(hook_path, fixed)
    # 同一批裡先開工、做事、再交棒：標記出現過就放行，最後一版是「無（已交棒）」也一樣。
    snapshot = work / 'HANDOFF.md'
    released = read_lf(snapshot)
    write_lf(snapshot, released.replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim'], work)
    write_lf(snapshot, released)
    git(['commit', '-qam', 'chore: release'], work)
    cases.append(('整批裡開過工、最後已交棒', 0, fire(push)))
    git(['push', '-q', 'origin', 'main'], work)
    with snapshot.open('a', encoding='utf-8', newline='') as fh:
        fh.write('\n- 只補一行\n')
    git(['commit', '-qam', 'docs: handoff only'], work)
    # 2026-12-19 的反例：Antigravity 沒開工，只改 HANDOFF 的一行就推。
    cases.append(('只推 HANDOFF、沒有開工標記', 2, fire(push)))
    git(['push', '-q', 'origin', 'main'], work)
    # 功能分支帶著開工標記合進來，origin 的 main 是「無（已交棒）」：不擋。
    git(['switch', '-qc', 'topic'], work)
    write_lf(snapshot, read_lf(snapshot).replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim on topic'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n分支上的工作\n')
    git(['commit', '-qam', 'docs: topic'], work)
    write_lf(snapshot, read_lf(snapshot).replace('`fixture` ／ `Codex CLI`', '無（已交棒）'))
    git(['commit', '-qam', 'chore: release topic'], work)
    git(['switch', '-q', 'main'], work)
    git(['merge', '-q', '--no-ff', '-m', 'merge topic', 'topic'], work)
    cases.append(('合併開過工的功能分支', 0, fire(push)))
    git(['push', '-q', 'origin', 'main'], work)
    handoff = work / 'HANDOFF.md'
    write_lf(handoff, read_lf(handoff).replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim'], work)
    cases.append(('開工標記已提交（不等於交棒）', 0, fire(push)))
    # Q31（2026-11-12）：origin 上已有開工標記，中途安全點不必更新 HANDOFF。
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n中途安全點\n')
    git(['commit', '-qam', 'docs: safe point'], work)
    cases.append(('origin 有開工標記的中途安全點（Q31 放行）', 0, fire(push)))
    allow = "git show \"origin/$branch:HANDOFF.md\" 2>/dev/null | grep -F '**工作中**' | grep -vqF '無（已交棒）' && exit 0\n"
    current = read_lf(hook_path)
    if current.count(allow) != 1:
        cases.append(('負向：hook 沒有唯一的開工標記放行', 'present', 'missing'))
    else:
        try:
            write_lf(hook_path, current.replace(allow, ''))
            cases.append(('負向：拿掉標記放行就擋回中途安全點', 2, fire(push)))
        finally:
            write_lf(hook_path, current)
    git(['push', '-q', 'origin', 'main'], work)
    write_lf(handoff, read_lf(handoff).replace('`fixture` ／ `Codex CLI`', '無（已交棒）'))
    git(['commit', '-qam', 'chore: release'], work)
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n交棒後又改\n')
    git(['commit', '-qam', 'docs: after release'], work)
    cases.append(('origin 已交棒、沒更新 HANDOFF（Q31 仍擋）', 2, fire(push)))
    write_lf(handoff, read_lf(handoff).replace('**工作中**', '**佔用**'))
    git(['commit', '-qam', 'chore: drop field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\n沒有工作中欄\n')
    git(['commit', '-qam', 'docs: no field'], work)
    cases.append(('origin 沒有工作中欄（Q31 仍擋）', 2, fire(push)))
    with handoff.open('a', encoding='utf-8', newline='') as fh:
        fh.write('\n- 沒有工作中欄時改了 HANDOFF\n')
    git(['commit', '-qam', 'docs: no field, handoff touched'], work)
    cases.append(('origin 沒有工作中欄、改了 HANDOFF（判斷不了，放行）', 0, fire(push)))
    # 還原成 Q31 之前這一步結束時的狀態：origin 已交棒、本機多一個未推的開工標記，後面的步驟沿用。
    write_lf(handoff, read_lf(handoff).replace('**佔用**', '**工作中**'))
    git(['commit', '-qam', 'chore: restore field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    write_lf(handoff, read_lf(handoff).replace('無（已交棒）', '`fixture` ／ `Codex CLI`'))
    git(['commit', '-qam', 'chore: claim'], work)

    git(['checkout', '-q', '-b', 'feature/x'], work)
    (work / 'README.md').open('a', encoding='utf-8', newline='').write('\nwip\n')
    git(['commit', '-qam', 'wip'], work)
    cases.append(('feature 分支', 0, fire('{"tool_input":{"command":"git push origin feature/x"}}')))
    cases.append(('feature 推 main refspec（刻意漏判）', 0, command('git push origin HEAD:main')))

    git(['checkout', '-q', 'main'], work)
    cases.append(('HANDOFF_HOOK=off', 0, fire(push, env=dict(GIT_ENV, HANDOFF_HOOK='off'))))

    bad = [f'{n}：期望 {want}、實得 {got}' for n, want, got in cases if want != got]
    if bad:
        detail = '；'.join(bad)
        if noise:
            detail += '\n           hook stderr：' + ' | '.join(dict.fromkeys(noise))
        record('FAIL', 'AI push 提醒情境', detail)
        return False
    record('OK', 'AI push 提醒情境', '、'.join(f'{n}→{want}' for n, want, _ in cases))
    return work        # 有 origin、有 commit，git-freshness 才走得到比對邏輯


FACTS_MAX_LINES = 5   # 需求決策書 v3 第 5 節：開場 hook 輸出 ≤ 5 行


def facts_output_problems(out):
    """SessionStart JSON 裡的 context：每行 [facts]、最多五行、第一行有時間戳。"""
    bad = []
    try:
        envelope = json.loads(out)
        hook = envelope['hookSpecificOutput']
        if set(envelope) != {'hookSpecificOutput'} or hook['hookEventName'] != 'SessionStart':
            return ['SessionStart JSON 外殼不正確']
        facts = hook['additionalContext']
        if not isinstance(facts, str):
            return ['additionalContext 不是字串']
    except (ValueError, TypeError, KeyError):
        return ['不是有效的 SessionStart JSON']
    lines = [l for l in facts.split('\n') if l.strip()]
    if not lines:
        return ['沒有輸出']
    if any(not l.startswith('[facts] ') for l in lines):
        bad.append('有不是 [facts] 開頭的行（hook 只報事實，不下指示）')
    if len(lines) > FACTS_MAX_LINES:
        bad.append('輸出 %d 行，超過 %d 行' % (len(lines), FACTS_MAX_LINES))
    if not re.search(r'（session 名用 [0-9]{2}\.[0-9]{2}\.[0-9]{2}）', lines[0]):
        bad.append('第一行沒有 session 名用的 MM.DD.HH')
    return bad


def facts_busy_cases(push_busy, me):
    """開場 hook 的「工作中」情境表（v3 D12：照原文印、不判讀）。

    守「印得出來、印得完整、不被環境左右」：主題或機器名含「無」、欄位重複這些舊陷阱，
    只印原文時不會放行，但原文仍要看得到。
    """
    sess = '`㊣　10.30.09｜測試｜工作中`'
    claude = tool_env(CLAUDECODE='1')
    cases = []
    busy = '[facts] origin 上的 HANDOFF：- **工作中**：'

    value = '`other-box` ／ `Claude Code` ／ ' + sess
    out = push_busy(value, claude)
    cases.append(('別台機器→印出原文', busy + value in out))

    out_plain = push_busy(value, tool_env())
    out_both = push_busy(value, tool_env(CLAUDECODE='1', CODEX_VERSION='0.164.0'))
    cases.append(('工具環境變數不改變輸出', strip_clock(out) == strip_clock(out_plain) == strip_clock(out_both)))

    value = '`%s` ／ `Codex CLI` ／ `㊣　26110209｜修無效連結｜工作中｜交棒0次`' % me
    out = push_busy(value, claude)
    cases.append(('主題含「無」→原文完整', busy + value in out))

    out = push_busy('無（已交棒）', claude)
    cases.append(('已交棒→印出無（已交棒）', busy + '無（已交棒）' in out))
    cases.append(('第一行有 MM.DD.HH', not facts_output_problems(out)))

    out = push_busy('無（已交棒）\n- **工作中**：`other-box` ／ `Codex CLI` ／ ' + sess, claude)
    cases.append(('欄位重複→說有幾列', '有 2 列「工作中」' in out))
    return cases, out


def strip_clock(out):
    return re.sub(r'時間 \S+ \S+ \S+（session 名用 [0-9]{2}\.[0-9]{2}\.[0-9]{2}）', '時間 <t>', out)


def busy_field_missing(text):
    return not re.search(r'^- \*\*工作中\*\*：', text, re.M)


def step_busy(dest, work):
    """「工作中」標記整條鏈：範本有欄位 → hook 讀得到 origin 那一份 → 照原文印出來。

    任何一環斷掉都沒有徵兆，下一棒只會看到一切正常然後接棒，所以要自動測試。
    """
    field = '**工作中**'
    # 反例：拿掉欄位的快照要被看出來（F29：範本有欄位時這項本來沒有東西可抓）。
    if not busy_field_missing('# HANDOFF\n\n- **工作分支**：無\n'):
        record('FAIL', '工作中欄位在範本裡', '反例沒被抓到：沒有「工作中」欄位的快照被當成有')
        return False
    if busy_field_missing((dest / 'HANDOFF.md').read_text(encoding='utf-8')):
        record('FAIL', '工作中欄位在範本裡', 'HANDOFF.md 範本沒有「工作中」欄位，防呆沒有依據')
        return False
    record('OK', '工作中欄位在範本裡', 'HANDOFF.md 有「- **工作中**：無（已交棒）」')

    bash = find_bash()
    if not bash:
        record('SKIP', 'git-freshness 工作中標記', '找不到看得懂 Windows 路徑的 bash')
        return None
    if work is None:
        record('SKIP', 'git-freshness 工作中標記', 'hook fixture 沒建起來，缺少有 origin 的 repo 可測')
        return None

    # hook 用 ${HOSTNAME:-$(hostname)} 判斷「是不是這台機器」，這裡走同一條路徑取名字——
    # 自己另外用 socket.gethostname() 會在大小寫或 FQDN 上跟 hook 的實際行為對不上。
    me = run([bash, '-c', 'echo "${HOSTNAME:-$(hostname 2>/dev/null || uname -n 2>/dev/null)}"'],
             cwd=work).stdout.strip()
    hook = '.bootstrap/hooks/git-freshness.sh'
    target = work / 'HANDOFF.md'
    base = target.read_text(encoding='utf-8')
    line = next((l for l in base.split('\n') if l.startswith('- ' + field)), None)
    if line is None:
        record('FAIL', 'git-freshness 工作中標記', 'fixture 的 HANDOFF.md 找不到「工作中」欄位列')
        return False

    def push_busy(value, env=None):
        write_lf(target, base.replace(line, '- %s：%s' % (field, value)))
        git(['commit', '-qam', 'chore: busy'], work)
        git(['push', '-q', 'origin', 'main'], work)
        return run([bash, hook], cwd=work, env=env or tool_env()).stdout

    cases, out = facts_busy_cases(push_busy, me)
    # 欄位整列拿掉：舊骨架的樣子。要明講讀不到，不能安靜放過——
    # 安靜放過跟「查過了沒事」在畫面上一模一樣，那就回到了這個機制要解決的問題本身。
    write_lf(target, base.replace(line + '\n', ''))
    git(['commit', '-qam', 'chore: drop busy field'], work)
    git(['push', '-q', 'origin', 'main'], work)
    out = run([bash, hook], cwd=work, env=tool_env()).stdout
    cases.append(('欄位不存在→明講讀不到', '讀不到「工作中」那一行' in out))
    # 儀器自檢（2026-11-13）：把讀 origin 那一行改成不印，「別台機器」必須 FAIL。
    original_hook = (work / hook).read_bytes()
    try:
        text = original_hook.decode('utf-8')
        planted = text.replace('emit "[facts] origin 上的 HANDOFF：${busy:-讀不到「工作中」那一行}"', ':')
        if planted == text:
            cases.append(('負向測試找得到要拿掉的那一行', False))
        else:
            (work / hook).write_bytes(planted.encode('utf-8'))
            git(['commit', '-qam', 'chore: planted hook'], work)
            mutant = push_busy('`other-box` ／ `Claude Code` ／ x', tool_env())
            cases.append(('負向測試：不印「工作中」就抓得到', '`other-box`' not in mutant))
    finally:
        (work / hook).write_bytes(original_hook)
        git(['commit', '-qam', 'chore: restore hook'], work)
        git(['push', '-q', 'origin', 'main'], work)

    bad = [n for n, good in cases if not good]
    if bad:
        record('FAIL', 'git-freshness 工作中標記',
               '、'.join(bad) + '\n           最後一次輸出：' + out.strip()[:200])
        return False
    record('OK', 'git-freshness 工作中標記', '、'.join(n for n, _ in cases))
    return True


def repo_hook_problems(hook_text, deployed_text):
    if hook_text is None:
        return ['repo-git-check.sh 不存在']
    if hook_text != deployed_text:
        return ['repo-git-check.sh 跟範本 3.10 的 git-freshness.sh 不同：'
                '改完範本要手動重貼（sync_project 拒絕本 repo）']
    return []


def step_repo_busy(dest):
    """本 repo 的開場 hook 要跟範本 3.10 逐位元組相同（v3 D12）。

    sync_project.py 掃不到本 repo，副本落後不會有徵兆，所以由這一項逐位元組比對。
    部署 hook 的行為由「git-freshness 工作中標記」「Git 異常提示」等項實跑，這裡不重跑。
    """
    path = ROOT / REPO_START_HOOK
    hook = read_lf(path) if path.is_file() else None
    deployed = read_lf(dest / '.bootstrap/hooks/git-freshness.sh')
    bad = repo_hook_problems(hook, deployed)
    if not repo_hook_problems(deployed + 'echo "[repo-check] 全綠"\n', deployed):
        bad.append('負向測試未重現：多印一行的副本應該被擋')
    if not repo_hook_problems(None, deployed):
        bad.append('負向測試未重現：hook 不存在應該被擋')
    record('FAIL' if bad else 'OK', '本 repo 開場 hook', '；'.join(bad) if bad else
           'repo-git-check.sh 跟範本 3.10 逐位元組相同（只報事實、最多 5 行）；2 個負向測試')
    return not bad


def step_version_check(work):
    """骨架版本落後偵測：用快取檔餵假版本，不打網路，驗的是比對邏輯本身。

    六個情境：落後要講、領先不能說成落後、領先要勸退同步、同版要閉嘴、關掉開關要閉嘴（F09）、
    改名前的舊字樣標記照樣讀得到版本。
    """
    bash = find_bash()
    if not bash or work is None:
        record('SKIP', '骨架版本落後偵測', '缺 bash 或 hook fixture')
        return None
    hook = '.bootstrap/hooks/git-freshness.sh'
    cache = work / '.claude' / '.bootstrap-version'
    mark = '共用制度落後'

    # 🔴 快取裡放的是「上游最新版」，所以落後的情境要餵一個**比本機新**的版本。
    # 餵比本機舊的版本是「本機領先」，方向弄反時沒有徵兆（查核報告 F09）。
    write_lf(cache, '2099-01-01')
    lag = run([bash, hook], cwd=work).stdout
    off = run([bash, hook], cwd=work, env=dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off')).stdout
    write_lf(cache, '1999-01-01')
    ahead = run([bash, hook], cwd=work).stdout
    write_lf(cache, (ROOT / 'VERSION').read_text(encoding='utf-8').strip())
    same = run([bash, hook], cwd=work).stdout
    # 2026-12-08 標記從 PROJECT-BOOTSTRAP.md 改名 src/kit：還沒更新共用制度的專案仍是舊字樣，照樣要讀得到。
    agents = work / 'AGENTS.md'
    agents_text = read_lf(agents)
    write_lf(agents, agents_text.replace('共用制度開始 source: src/kit v', '共用制度開始 source: PROJECT-BOOTSTRAP' + '.md v', 1))
    write_lf(cache, '2099-01-01')
    legacy = run([bash, hook], cwd=work).stdout
    write_lf(agents, agents_text)
    cache.unlink(missing_ok=True)

    cases = [('落後→講', mark in lag),
             ('領先→不說落後', mark not in ahead),
             ('領先→說比上游新', '比上游新' in ahead),
             ('同版→閉嘴', mark not in same),
             ('開關 off→閉嘴', mark not in off),
             ('舊字樣標記→落後照講', mark in legacy and agents_text.count('共用制度開始 source: src/kit v') == 1)]
    bad = [n for n, good in cases if not good]
    if bad:
        record('FAIL', '骨架版本落後偵測',
               '、'.join(bad) + '\n           落後情境輸出：' + lag.strip()[:200])
        return False
    record('OK', '骨架版本落後偵測', '、'.join(n for n, _ in cases))
    return True


REPO_START_HOOK = '.claude/hooks/repo-git-check.sh'
REPO_PRE_PUSH_HOOK = '.claude/hooks/repo-pre-push.sh'
REPO_AG_WRAP = '.claude/hooks/repo-ag-wrap.sh'
# 接棒與交棒的 hook（AGENTS.md 例外 5）：事件 → (matcher, 給腳本的參數)。Codex 與 Antigravity 只接接棒。
REPO_TURN_HOOK = '.claude/hooks/repo-handoff-turn.sh'
REPO_TURN_WIRING = {
    'UserPromptSubmit': (None, 'prompt'),
    'PreToolUse': ('mcp__ccd_session_mgmt__set_session_title', 'title'),
    'PostToolUse': ('mcp__ccd_session_mgmt__set_session_title', 'title'),
}
CODEX_TURN = {'UserPromptSubmit': (None, 'prompt codex')}
TURN_SECONDS = 180          # 接棒要 fetch、驗證、推送；給工具預設的 30 秒會被中途砍掉
REPO_CODEX_RULES = '.codex/rules/handoff.rules'
REPO_WIRING = ('.claude/settings.json', '.codex/hooks.json', '.agents/hooks.json')


def split_turn_hooks(rel, hooks, wanted):
    """把接棒交棒的 hook 從接線拿出來，照 wanted 單獨核對；→ (問題清單, 剩下的接線)。

    少接一個不會報錯，只會靜靜退回多回話的流程；matcher 或參數錯會讓「推上後才改名」的守門失效。"""
    problems, rest = [], {}
    for event, groups in hooks.items():
        mine = [g for g in groups or [] if REPO_TURN_HOOK in json.dumps(g.get('hooks') or [])]
        others = [g for g in groups or [] if g not in mine]
        if others or event not in wanted:
            rest[event] = others
        if mine and event not in wanted:
            problems.append('%s 的 %s 不該接 %s' % (rel, event, REPO_TURN_HOOK))
    for event, (matcher, word) in wanted.items():
        mine = [g for g in hooks.get(event) or [] if REPO_TURN_HOOK in json.dumps(g.get('hooks') or [])]
        if len(mine) != 1 or mine[0].get('matcher') != matcher or len(mine[0]['hooks']) != 1 \
                or not (mine[0]['hooks'][0].get('command') or '').endswith('%s" %s' % (REPO_TURN_HOOK, word)):
            problems.append('%s 的 %s 沒有剛好一組接 %s %s（matcher %s）' % (rel, event, REPO_TURN_HOOK, word, matcher or '不寫'))
    return problems, rest


def repo_wiring_problems(root):
    """本 repo 三份接線的問題清單；抽成函式讓負向測試能對暫存目錄跑。

    這三份指向本 repo 自己的 `repo-*.sh`，跟範本的接線只是長得像，沒有 `source:` 標記、
    落後偵測看不到，這一項是唯一的守門人。SessionStart 只能指向 `repo-git-check.sh`、
    PreToolUse 只能指向 `repo-pre-push.sh`，接棒交棒的 `repo-handoff-turn.sh` 另外核對
    （split_turn_hooks；Antigravity 是 PreInvocation），其他事件一律拒絕；被 sync_project.py 改成指向
    不存在的 `git-freshness.sh`／`pre-push-handoff.sh`／`ag-wrap.sh` 時，開場檢查會靜默失效。
    """
    problems, present = [], []
    targets = {'SessionStart': REPO_START_HOOK, 'PreToolUse': REPO_PRE_PUSH_HOOK}
    for rel in REPO_WIRING:
        cfg = root / rel
        if not cfg.exists():
            problems.append('%s 不存在' % rel)
            continue
        raw = cfg.read_text(encoding='utf-8')
        try:
            data = json.loads(raw)
        except Exception as e:
            problems.append('%s 不是合法 JSON：%s' % (rel, e))
            continue
        present.append(rel)
        for bad in ('git-freshness.sh', 'pre-push-handoff.sh', '.bootstrap/hooks/ag-wrap.sh'):
            if bad in raw:
                problems.append('%s 指向 %s，而這個 repo 沒有那個檔'
                                '（被 sync_project.py 覆蓋過？）' % (rel, bad))
        if rel == '.agents/hooks.json':
            group = data.get('project-handoff') if isinstance(data, dict) else None
            if not isinstance(group, dict) or group.get('enabled') is not True:
                problems.append('%s 缺 enabled=true 的 project-handoff 群組' % rel)
                continue
            extra_events = sorted(set(group) - {'enabled', 'SessionStart', 'PreToolUse', 'PreInvocation'})
            if extra_events:
                problems.append('%s 接了 %s，但這個 repo 只允許 SessionStart＋PreToolUse＋PreInvocation'
                                % (rel, '、'.join(extra_events)))
            turns = group.get('PreInvocation')
            if not isinstance(turns, list) or len(turns) != 1 or not isinstance(turns[0], dict) \
                    or not (turns[0].get('command') or '').endswith('%s repo-handoff-turn.sh' % REPO_AG_WRAP) \
                    or turns[0].get('timeout') != TURN_SECONDS:
                problems.append('%s 的 PreInvocation 沒有剛好一支經 %s 接 repo-handoff-turn.sh（timeout %d）'
                                % (rel, REPO_AG_WRAP, TURN_SECONDS))
            starts = group.get('SessionStart')
            if not isinstance(starts, list) or not starts:
                problems.append('%s 沒接 SessionStart' % rel)
            elif any(REPO_AG_WRAP not in (h.get('command') or '') or 'repo-git-check.sh' not in (h.get('command') or '')
                     for h in starts if isinstance(h, dict)) or any(not isinstance(h, dict) for h in starts):
                problems.append('%s 的 SessionStart 沒有都經 %s 指向 repo-git-check.sh' % (rel, REPO_AG_WRAP))
            pushes = group.get('PreToolUse')
            if not isinstance(pushes, list) or not pushes:
                problems.append('%s 沒接 PreToolUse' % rel)
            else:
                for entry in pushes:
                    if not isinstance(entry, dict) or entry.get('matcher') != 'run_command':
                        problems.append('%s 的 PreToolUse matcher 不是 run_command' % rel)
                        continue
                    hs = entry.get('hooks')
                    if not isinstance(hs, list) or not hs or any(
                        not isinstance(h, dict) or REPO_AG_WRAP not in (h.get('command') or '')
                        or 'repo-pre-push.sh' not in (h.get('command') or '') for h in hs
                    ):
                        problems.append('%s 的 PreToolUse 沒有都經 %s 指向 repo-pre-push.sh' % (rel, REPO_AG_WRAP))
            continue
        hooks = data.get('hooks', {})
        wrong, hooks = split_turn_hooks(rel, hooks, REPO_TURN_WIRING if rel == '.claude/settings.json' else CODEX_TURN)
        problems += wrong
        for event, groups in hooks.items():
            commands = [h.get('command', '') + ' ' + h.get('commandWindows', '')
                        for g in (groups or []) for h in (g.get('hooks') or [])]
            if event in targets:
                if not commands or any(targets[event] not in c for c in commands):
                    problems.append('%s 的 %s 沒有都指向 %s' % (rel, event, targets[event]))
            else:
                problems.append('%s 接了 %s，但這個 repo 只允許 SessionStart＋PreToolUse' % (rel, event))
        for event in targets:
            if event not in hooks:
                problems.append('%s 沒接 %s' % (rel, event))
        if rel == '.claude/settings.json':
            matchers = [g.get('matcher') for g in hooks.get('PreToolUse') or []]
            if matchers and any(m != 'Bash|PowerShell' for m in matchers):
                problems.append('%s 的 PreToolUse matcher 不是 Bash|PowerShell（跟範本 3.9 不同）' % rel)
    for rel in (REPO_START_HOOK, REPO_PRE_PUSH_HOOK, REPO_AG_WRAP, REPO_TURN_HOOK):
        if not (root / rel).exists():
            problems.append('%s 不存在——接線指著一個不在的腳本' % rel)
    return problems, present


def step_repo_pre_push(dest, tmp):
    """本 repo 的 push 前 hook 要跟範本 3.11 逐位元組相同（v3 F10）。

    F10 是 v3 唯一要「阻擋」的需求：推權威分支、這次推送沒改 HANDOFF.md、origin 的「工作中」
    又是「無（已交棒）」時擋下。行為由「AI push 提醒情境」對部署 hook 實跑；接線由
    「本 repo 兩份接線」守，這裡再對接線守門跑負向測試。
    """
    issues = []
    path = ROOT / REPO_PRE_PUSH_HOOK
    deployed = read_lf(dest / '.bootstrap/hooks/pre-push-handoff.sh')
    if not path.is_file():
        issues.append('%s 不存在' % REPO_PRE_PUSH_HOOK)
    elif read_lf(path) != deployed:
        issues.append('%s 跟範本 3.11 不同：改完範本要手動重貼（sync_project 拒絕本 repo）'
                      % REPO_PRE_PUSH_HOOK)

    good = {rel: (ROOT / rel).read_text(encoding='utf-8') for rel in REPO_WIRING}

    def wiring(edit=None, drop=()):
        base = tmp / ('pre-push-wiring-%d' % len(list(tmp.glob('pre-push-wiring-*'))))
        for rel, text in good.items():
            data = json.loads(text)
            if edit and rel in edit:
                edit[rel](data)
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            (base / rel).write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        for rel in (REPO_START_HOOK, REPO_PRE_PUSH_HOOK, REPO_AG_WRAP, REPO_TURN_HOOK):
            if rel not in drop:
                (base / rel).parent.mkdir(parents=True, exist_ok=True)
                (base / rel).write_text('#!/bin/sh\n', encoding='utf-8')
        return repo_wiring_problems(base)[0]

    def handler(cmd, matcher='Bash|PowerShell'):
        return [{'matcher': matcher, 'hooks': [{'type': 'command', 'command': cmd}]}]

    push_cmd = 'bash "%s"' % REPO_PRE_PUSH_HOOK
    if wiring():
        issues.append('現行接線複本被判有問題：' + '；'.join(wiring()))
    breakers = {
        'Codex 沒接 PreToolUse': {'.codex/hooks.json': lambda d: d['hooks'].pop('PreToolUse')},
        'Claude Code 沒接 PreToolUse': {'.claude/settings.json': lambda d: d['hooks'].pop('PreToolUse')},
        'Antigravity 沒接 PreToolUse': {'.agents/hooks.json': lambda d: d['project-handoff'].pop('PreToolUse')},
        'Antigravity PreToolUse matcher 錯': {'.agents/hooks.json': lambda d: d['project-handoff']['PreToolUse'][0].update(matcher='Bash')},
        'PreToolUse 指向別支': {'.claude/settings.json': lambda d: d['hooks'].update(PreToolUse=handler('bash other.sh'))},
        'matcher 只剩 Bash': {'.claude/settings.json': lambda d: d['hooks'].update(PreToolUse=handler(push_cmd, 'Bash'))},
        '接回動作提醒的 PostToolUse': {'.claude/settings.json': lambda d: d['hooks'].update(PostToolUse=handler(push_cmd))},
        '沒接接棒的 UserPromptSubmit': {'.claude/settings.json': lambda d: d['hooks'].pop('UserPromptSubmit')},
        '改名守門的 matcher 錯': {'.claude/settings.json': lambda d: d['hooks']['PreToolUse'][-1].update(matcher='Bash')},
        '接棒的 hook 接到別的事件': {'.claude/settings.json': lambda d: d['hooks'].update(Stop=d['hooks']['UserPromptSubmit'])},
        'Codex 沒接接棒的 hook': {'.codex/hooks.json': lambda d: d['hooks'].pop('UserPromptSubmit')},
        'Codex 接棒的 hook 少了工具名': {'.codex/hooks.json': lambda d: d['hooks'].update(
            UserPromptSubmit=[{'hooks': [{'type': 'command', 'command': 'bash "%s" prompt' % REPO_TURN_HOOK}]}])},
        'Antigravity 沒接接棒的 hook': {'.agents/hooks.json': lambda d: d['project-handoff'].pop('PreInvocation')},
        'Antigravity 接棒的 hook 只給 30 秒': {'.agents/hooks.json': lambda d: d['project-handoff']['PreInvocation'][0].update(timeout=30)},
        'SessionStart 指向 push 前 hook': {'.claude/settings.json': lambda d: d['hooks'].update(SessionStart=handler(push_cmd))},
    }
    for name, edit in breakers.items():
        if not wiring(edit):
            issues.append('負向測試沒擋住：' + name)
    if not wiring(drop=(REPO_PRE_PUSH_HOOK,)):
        issues.append('負向測試沒擋住：push 前 hook 腳本不存在')
    if not wiring(drop=(REPO_AG_WRAP,)):
        issues.append('負向測試沒擋住：Antigravity 轉接腳本不存在')
    if not wiring(drop=(REPO_TURN_HOOK,)):
        issues.append('負向測試沒擋住：接棒交棒的 hook 腳本不存在')
    record('FAIL' if issues else 'OK', '本 repo push 前 hook', '；'.join(issues) if issues else
           'repo-pre-push.sh 跟範本 3.11 逐位元組相同，三份接線的 PreToolUse 都指向它；接線守門 %d 個負向測試都擋住'
           '（行為由「AI push 提醒情境」對部署 hook 實跑）' % (len(breakers) + 3))


def codex_rules_copy_problem(path, deployed):
    """本 repo 的 Codex 規則檔要是範本 3.25 的逐位元組副本；回傳問題或 None。"""
    if not path.is_file():
        return '%s 不存在' % REPO_CODEX_RULES
    if read_lf(path) != deployed:
        return '%s 跟範本 3.25 不同：改完範本要手動重貼（sync_project 拒絕本 repo）' % REPO_CODEX_RULES
    return None


def step_repo_codex_rules(dest, tmp):
    """本 repo 2026-12-09 補裝 Codex 規則檔（共用結構的差距）。它跟兩支 repo hook 一樣是手貼副本，
    本 repo 不是同步目標，範本改了沒重貼也不會有人發現，所以逐位元組比對。"""
    title = '本 repo Codex 規則檔'
    deployed = read_lf(dest / REPO_CODEX_RULES)
    issues = [p for p in [codex_rules_copy_problem(ROOT / REPO_CODEX_RULES, deployed)] if p]
    fake = tmp / 'codex-rules-copy'
    fake.mkdir(parents=True, exist_ok=True)
    short = fake / 'handoff.rules'
    short.write_text(deployed.replace(deployed.strip().splitlines()[-1], ''), encoding='utf-8')
    if not codex_rules_copy_problem(short, deployed):
        issues.append('負向測試沒擋住：少一條規則')
    if not codex_rules_copy_problem(fake / 'missing.rules', deployed):
        issues.append('負向測試沒擋住：檔不存在')
    record('FAIL' if issues else 'OK', title, '；'.join(issues) if issues else
           '%s 跟範本 3.25 逐位元組相同；2 個負向測試都擋住（少一條、檔不存在；擋得住什麼指令由'
           ' test_codex_rules_forbid_the_shared_rule_commands 對部署那份實跑）' % REPO_CODEX_RULES)


def wiring_command(script, folder='.bootstrap'):
    """接線裡那一串 Unix 命令的唯一來源。

    期望值有兩份就是下一個會悄悄分岔的地方——這裡同時被「Codex Windows 接線」與
    「接線 cwd 定位」兩項引用。
    """
    return 'bash "$(git rev-parse --show-cdup)%s/hooks/%s"' % (folder, script)


def wiring_command_windows(script, folder='.bootstrap'):
    r"""Windows 那一欄多一次斜線正規化：`--show-cdup` 回的是 `../`，
    `cmd /d /c "../.bootstrap\hooks\codex-hook.cmd"` 會死在 `'..' is not recognized`（2026-11-02 實測）。
    `commandWindows` 由 Codex 外層的 PowerShell 執行，所以用得上 `-replace`。
    """
    return (r"""cmd /d /c "$((git rev-parse --show-cdup) -replace '/','\')"""
            + folder + r"""\hooks\codex-hook.cmd" """ + script)


def codex_wiring_problems(cfg, scripts, folder='.bootstrap'):
    """folder：腳本所在的上層目錄。部署出去的是 .bootstrap（Q117）；本 repo 自己的 hook 仍在 .claude（例外 1）。"""
    problems = []
    for event, script in scripts.items():
        hooks = [h for g in cfg.get('hooks', {}).get(event, []) for h in g.get('hooks', [])
                 if script in h.get('command', '')]
        if len(hooks) != 1:
            problems.append('%s 的 %s 接線不是一份' % (event, script))
            continue
        h = hooks[0]
        if h.get('command') != wiring_command(script, folder):
            problems.append('%s 的 Unix 接線改變了' % event)
        windows = wiring_command_windows(script, folder)
        if event == 'PreToolUse':
            windows += '; exit $LASTEXITCODE'
        if h.get('commandWindows') != windows:
            problems.append('%s 沒經 Windows 啟動器執行同一支腳本' % event)
    return problems


def codex_turn_problems(cfg, script, folder='.bootstrap'):
    """Codex 接棒的 hook：兩個平台的命令、時間與不截斷都要對；寫錯時只會靜靜退回由模型自己接棒。"""
    want = {'type': 'command', 'command': wiring_command(script, folder) + ' prompt codex',
            'commandWindows': wiring_command_windows(script, folder) + ' prompt codex',
            'timeout': TURN_SECONDS, 'additionalContextLimit': 0}
    return [] if cfg.get('hooks', {}).get('UserPromptSubmit') == [{'hooks': [want]}] else [
        'Codex 的 UserPromptSubmit 沒有剛好一支照約定接 %s' % script]


def launcher_problems(result):
    """啟動器跑完 probe.sh 的結果哪裡不對；空的才是 stdin、輸出、stderr 與 exit 2 都保留。"""
    problems = []
    if result.returncode != 2:
        problems.append('結束碼')
    if result.stdout.strip() != 'Git status check:\n[git-check] stdin-survives':
        problems.append('stdout')
    if result.stderr.strip() != 'err:stdin-survives':
        problems.append('stderr')
    return problems


def missing_git_problem(result):
    """找不到 Git Bash 時沒有明確失敗（exit 1 而且說出原因）。"""
    return result.returncode != 1 or 'Git Bash not found' not in result.stderr


def exit_chain_problem(code):
    """PowerShell → cmd → Git Bash 整條鏈沒把 hook 的 exit 2 帶出來。"""
    return code != 2


def step_codex_windows_judges():
    """上面三個判讀函式的反例與停用證明（Q94）。啟動鏈只有 Windows 跑得到，判讀不必：拿真的輸出形狀改壞一項，
    該報的要報出來；`verify_mutants.json` 停用任一個，這一項就變 FAIL。真的啟動鏈與它的反例在 step_codex_windows。"""
    def shown(code, out='Git status check:\n[git-check] stdin-survives\n', err='err:stdin-survives\n'):
        return subprocess.CompletedProcess([], code, out, err)
    bad = []
    if launcher_problems(shown(2)):
        bad.append('啟動器正常的輸出被誤報')
    for want, got in (('結束碼', shown(0)), ('stdout', shown(2, out='[git-check] stdin-survives\n')), ('stderr', shown(2, err=''))):
        if launcher_problems(got) != [want]:
            bad.append('啟動器改壞%s沒被照實報出' % want)
    if missing_git_problem(shown(1, '', 'Git Bash not found\n')):
        bad.append('找不到 Git Bash 而且明確失敗，被誤報')
    if not (missing_git_problem(shown(1, '', '')) and missing_git_problem(shown(0, '', 'Git Bash not found\n'))):
        bad.append('找不到 Git Bash 卻沒說原因或回 0，沒被報出')
    if exit_chain_problem(2) or not exit_chain_problem(1):
        bad.append('PowerShell 把 2 折成 1 沒被報出，或正常的 2 被誤報')
    record('FAIL' if bad else 'OK', 'Codex Windows 判讀', '；'.join(bad) if bad else
           '啟動器三種改壞、缺 Git Bash 兩種、結束碼被折成 1 都報得出來，正常輸出不誤報；真的啟動鏈由 Windows 部署驗證跑')
    return not bad


def step_codex_windows(dest, tmp):
    """真部署發生過：已信任卻選到 WSL，exit 1；驗接線與實際 batch 的 stdin／結束碼。"""
    cfg = json.loads((dest / '.codex/hooks.json').read_text(encoding='utf-8'))
    scripts = {'SessionStart': 'git-freshness.sh', 'PreToolUse': 'pre-push-handoff.sh'}
    bad = codex_wiring_problems(cfg, scripts)
    for event in scripts:
        stale = json.loads(json.dumps(cfg))
        del stale['hooks'][event][0]['hooks'][0]['commandWindows']
        if not codex_wiring_problems(stale, scripts):
            bad.append('%s 拿掉 commandWindows 的負向測試沒擋住' % event)
    stale = json.loads(json.dumps(cfg))
    stale['hooks']['PreToolUse'][0]['hooks'][0]['commandWindows'] = 'bash .bootstrap/hooks/pre-push-handoff.sh'
    if not codex_wiring_problems(stale, scripts):
        bad.append('Windows 改回 PATH bash 的負向測試沒擋住')
    bad += codex_turn_problems(cfg, 'handoff-turn.sh')
    for key, wrong in (('commandWindows', None), ('timeout', 30), ('additionalContextLimit', 2500)):
        stale = json.loads(json.dumps(cfg))
        stale['hooks']['UserPromptSubmit'][0]['hooks'][0][key] = wrong
        if not codex_turn_problems(stale, 'handoff-turn.sh'):
            bad.append('接棒 hook 改壞 %s 的負向測試沒擋住' % key)
    own = json.loads((ROOT / '.codex/hooks.json').read_text(encoding='utf-8'))
    bad += codex_turn_problems(own, 'repo-handoff-turn.sh', '.claude')
    bad += codex_wiring_problems(own, {'SessionStart': 'repo-git-check.sh'}, '.claude')
    launcher = dest / '.bootstrap/hooks/codex-hook.cmd'
    raw = launcher.read_bytes()
    body = raw.decode('ascii') if raw.isascii() else ''
    if not body or '\r' in body or re.search(r'^\s*(?::|\()|\(\s*$', body, re.M):
        bad.append('啟動器必須 ASCII、LF、無 label 與多行括號區塊')
    if (ROOT / '.claude/hooks/codex-hook.cmd').read_bytes() != raw:
        bad.append('本 repo 的 Windows 啟動器與權威範本不同')
    if bad:
        record('FAIL', 'Codex Windows 接線', '；'.join(bad))
        return False
    record('OK', 'Codex Windows 接線',
           '三個事件與本 repo 均用 commandWindows；Unix 命令保留；六個負向測試通過，啟動器 ASCII／LF 且副本一致')

    import sync_project as sp
    project = tmp / 'codex-upgrade'
    (project / '.codex').mkdir(parents=True)
    old = json.loads(json.dumps(cfg))
    for groups in old['hooks'].values():
        for group in groups:
            for h in group['hooks']:
                h.pop('commandWindows', None)
    old['hooks']['SessionStart'].append({'hooks': [{'type': 'command', 'command': 'project-own'}]})
    wiring = project / '.codex/hooks.json'
    wiring.write_text(json.dumps(old), encoding='utf-8')
    skill = project / '.claude/skills/handoff/SKILL.md'
    skill.parent.mkdir(parents=True)
    skill.write_text('project skill must stay untouched', encoding='utf-8')
    preview = sp.sync(project, dest, codex_only=True)
    if preview.changed != 3 or preview.errors or (project / sp.CODEX_LAUNCHER).exists() \
            or (project / sp.CODEX_RULES).exists():
        bad.append('Codex 限定預演沒有列出三項（接線、啟動器、執行規則），或竟然寫檔')
    plan = sp.sync(project, dest, codex_only=True)
    changed = len(sp.apply_plan(plan)[0])
    got = json.loads(wiring.read_text(encoding='utf-8'))
    if changed != 3 or codex_wiring_problems(got, scripts) \
            or read_lf(project / sp.CODEX_RULES) != read_lf(dest / sp.CODEX_RULES):
        bad.append('舊專案沒同時升級接線、新增啟動器與執行規則')
    if skill.read_text(encoding='utf-8') != 'project skill must stay untouched':
        bad.append('Codex 限定同步竟改了 SKILL.md')
    if not any(h.get('command') == 'project-own' for g in got['hooks']['SessionStart'] for h in g['hooks']):
        bad.append('Codex 同步洗掉專案自己的 hook')
    if sp.sync(project, dest, codex_only=True).changed != 0:
        bad.append('Codex 限定同步重跑仍改檔')
    legacy = tmp / 'codex-legacy'
    (legacy / '.codex').mkdir(parents=True)
    (legacy / sp.LEGACY_HOOKS).mkdir(parents=True)
    wiring_legacy = legacy / '.codex/hooks.json'
    wiring_legacy.write_text(json.dumps(old), encoding='utf-8')
    write_lf(legacy / sp.LEGACY_HOOKS / 'git-freshness.sh', 'old\n')
    stuck = sp.sync(legacy, dest, codex_only=True)
    if not stuck.errors or stuck.changed:
        bad.append('共用 hook 還在舊位置 .claude/hooks/ 的專案，Codex 限定同步沒有停下來要求先完整同步')
    absent = tmp / 'codex-absent'
    absent.mkdir()
    if sp.sync(absent, dest, codex_only=True).changed or list(absent.iterdir()):
        bad.append('沒有 Codex 接線的專案被自動補裝')
    if bad:
        record('FAIL', 'Codex 接線升級', '；'.join(bad))
        return False
    record('OK', 'Codex 接線升級',
           '預演零寫入、舊接線補齊啟動器與執行規則、自有 hook 與 SKILL 保留、重跑零變更、沒裝 Codex 的專案不補裝')

    if os.name != 'nt':
        return True  # batch 執行只適用 Windows；其他平台仍跑上面的接線與升級測試。
    fixture = tmp / 'Codex 空白路徑' / '.bootstrap/hooks'
    fixture.mkdir(parents=True)
    shim = fixture / 'codex-hook.cmd'
    shim.write_bytes(raw)
    write_lf(fixture / 'probe.sh',
             '#!/usr/bin/env bash\nIFS= read -r payload\nprintf "[git-check] %s\\n" "$payload"\n'
             'printf "err:%s\\n" "$payload" >&2\nexit 2\n')
    command = '"%s" /d /s /c ""%s" probe.sh"' % (os.environ['COMSPEC'], shim)
    r = run(command, cwd=tmp, stdin='stdin-survives\n')
    if launcher_problems(r):
        record('FAIL', 'Codex Windows 啟動器',
               '空白／中文路徑、不同 cwd、stdin 或 exit 2 沒保留：%r' % ((r.returncode, r.stdout, r.stderr),))
        return False
    # Codex 的 Windows hook 外面還有 PowerShell -Command；只測 cmd 會漏掉 2 被折成 1。
    powershell = shutil.which('powershell') or shutil.which('pwsh')
    if not powershell:
        record('SKIP', 'Codex Windows 結束碼', '找不到 PowerShell，無法驗完整啟動鏈')
        return None
    ps_command = cfg['hooks']['PreToolUse'][0]['hooks'][0]['commandWindows'].replace(
        'pre-push-handoff.sh', 'probe.sh')
    ps = run([powershell, '-NoProfile', '-NonInteractive', '-Command', ps_command],
             cwd=fixture.parents[1], stdin='stdin-survives\n')
    old_ps = run([powershell, '-NoProfile', '-NonInteractive', '-Command',
                  ps_command.replace('; exit $LASTEXITCODE', '')],
                 cwd=fixture.parents[1], stdin='stdin-survives\n')
    if exit_chain_problem(ps.returncode) or not exit_chain_problem(old_ps.returncode) or old_ps.returncode != 1:
        record('FAIL', 'Codex Windows 結束碼',
               'PowerShell 完整啟動鏈應回 2，拿掉明確 exit 應回 1 而且要被報出，實得 %s／%s'
               % (ps.returncode, old_ps.returncode))
        return False
    record('OK', 'Codex Windows 結束碼',
           'PowerShell → cmd → Git Bash 保留 exit 2；拿掉明確 exit 的負向測試重現 exit 1')
    # 原始回歸：只有方括號標記時，CLI 0.166.0 把它當 JSON。證明標頭真的不能被刪掉。
    # 另外兩個反例：吞掉 exit 2（push 前防呆會消失）、吞掉 stderr（模型看不到原因）。
    for what, old, new in (('stdout', b'if "%~2"=="" echo Git status check:\n', b''),
                           ('結束碼', b'exit /b %ERRORLEVEL%', b'exit /b 0'),
                           ('stderr', b'"%BASH%" "%~dp0%~1"', b'"%BASH%" "%~dp0%~1" 2>nul')):
        if raw.count(old) != 1:
            record('FAIL', 'Codex Windows 啟動器', '%s 的負向測試沒有改到內容' % what)
            return False
        try:
            shim.write_bytes(raw.replace(old, new))
            negative = run(command, cwd=tmp, stdin='stdin-survives\n')
        finally:
            shim.write_bytes(raw)
        if launcher_problems(negative) != [what] or (what == 'stdout' and not negative.stdout.startswith('[git-check]')):
            record('FAIL', 'Codex Windows 啟動器',
                   '改壞 %s 的反例沒被照實報出：%r' % (what, (negative.returncode, negative.stdout, negative.stderr)))
            return False
    # Windows 啟動 cmd 時會重建 ProgramFiles；須在同一個 cmd 裡設定，負向情境才真的沒 Git。
    missing = fixture / 'missing-git.cmd'
    write_lf(missing, '@echo off\nset "ProgramFiles=%~dp0missing"\n'
             'set "ProgramFiles(x86)=%~dp0missing"\n'
             'set "LOCALAPPDATA=%~dp0missing"\n'
             'call "%~dp0codex-hook.cmd" probe.sh\nexit /b %ERRORLEVEL%\n', encoding='ascii')
    missing_command = '"%s" /d /s /c ""%s""' % (os.environ['COMSPEC'], missing)
    env = dict(os.environ, PATH=os.environ['SystemRoot'] + '\\System32')
    r = run(missing_command, cwd=tmp, env=env, stdin='no-git\n')
    if missing_git_problem(r):
        record('FAIL', 'Codex Windows 啟動器', '找不到 Git Bash 時沒明確失敗：%r' % ((r.returncode, r.stderr),))
        return False
    silent = re.sub(rb'if not defined BASH >&2 echo [^\n]*\n', b'', raw)
    try:
        shim.write_bytes(silent)
        negative = run(missing_command, cwd=tmp, env=env, stdin='no-git\n')
    finally:
        shim.write_bytes(raw)
    if silent == raw or not missing_git_problem(negative):
        record('FAIL', 'Codex Windows 啟動器', '拿掉「找不到 Git Bash」訊息的反例沒被報出')
        return False
    record('OK', 'Codex Windows 啟動器',
           '原生 cmd 實跑：中文／空白路徑、不同 cwd、純文字標頭、stdin／輸出內容／stderr／exit 2 保留；缺 Git Bash 明確 exit 1；四個負向測試通過')
    return True


def cwd_wiring_problems(name, cfg):
    """接線裡每個 command／commandWindows 都要先從 Git root 定位（rev-parse --show-cdup）。"""
    bad = []
    for groups in cfg.get('hooks', {}).values():
        for group in groups:
            for h in group.get('hooks', []):
                for key in ('command', 'commandWindows'):
                    cmd = h.get(key)
                    if cmd and 'rev-parse --show-cdup' not in cmd:
                        bad.append('%s 的 %s 沒從 Git root 定位：%s' % (name, key, cmd))
    return bad


def step_wiring_cwd(dest, tmp):
    """接線要從子目錄也找得到腳本（查核報告 F05）。

    hook 的 `command` 以 session 的 cwd 執行，從子目錄開 session 時舊接線是 exit 127，
    而 SessionStart 失敗跟「檢查過了沒事」在畫面上一樣。所以跑的是接線 JSON 裡原始的命令，
    不是直接拿完整路徑跑腳本（那在任何 cwd 都會過）。fixture 路徑含空白與中文；不打網路。
    """
    files = {
        '骨架 .claude/settings.json': dest / '.claude/settings.json',
        '骨架 .codex/hooks.json': dest / '.codex/hooks.json',
        '本 repo .claude/settings.json': ROOT / '.claude/settings.json',
        '本 repo .codex/hooks.json': ROOT / '.codex/hooks.json',
    }
    bad = []
    for name, path in files.items():
        if not path.exists():
            bad.append('%s 不存在' % name)
            continue
        bad += cwd_wiring_problems(name, json.loads(path.read_text(encoding='utf-8')))
    # 反例：直接用相對路徑叫腳本的接線要被報出來（F29：接線正確時這項本來沒有東西可抓）。
    probe = {'hooks': {'SessionStart': [{'hooks': [{'type': 'command', 'command': 'bash .claude/hooks/x.sh'}]}]}}
    if not cwd_wiring_problems('反例', probe):
        bad.append('反例沒被抓到：用相對路徑叫腳本的接線被當成會從 Git root 定位')
    if bad:
        record('FAIL', '接線 cwd 定位', '；'.join(bad))
        return False

    bash = find_bash()
    if not bash:
        record('SKIP', '接線 cwd 定位', '四份接線的文字檢查過了，但找不到看得懂 Windows 路徑的 bash，沒實跑')
        return None

    origin = tmp / 'cwd-origin.git'
    work = tmp / '我的 專案 cwd'
    run(['git', 'init', '-q', '--bare', str(origin)])
    shutil.copytree(dest, work, ignore=shutil.ignore_patterns('.git'))
    git(['init', '-q', '-b', 'main'], work)
    git(['add', '-A'], work)
    git(['commit', '-qm', 'init'], work)
    git(['remote', 'add', 'origin', str(origin)], work)
    git(['push', '-q', '-u', 'origin', 'main'], work)
    # 未推送、而且沒動 HANDOFF 的 commit：pre-push 防呆該回 2。拿 exit 2 當「腳本真的跑到了」
    # 的證據，比只看 exit 0 強——後者連「什麼都沒發生」都會過。
    with (work / 'README.md').open('a', encoding='utf-8', newline='') as fh:
        fh.write('\n驗證用改動\n')
    git(['commit', '-qam', 'docs: touch'], work)

    cfg = json.loads((work / '.codex/hooks.json').read_text(encoding='utf-8'))
    handler = {e: [h for g in groups for h in g['hooks']][0]
               for e, groups in cfg['hooks'].items()}
    env = dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off')
    push = '{"tool_input":{"command":"git push origin main"}}'
    cases = []

    def check(name, ok, got):
        cases.append((name, ok, got))

    for sub in ('.', 'tools', 'docs'):
        cwd = work if sub == '.' else work / sub
        r = run([bash, '-c', handler['SessionStart']['command']], cwd=cwd, stdin='{}', env=env)
        check('%s 開場檢查' % sub, r.returncode == 0 and '[facts]' in r.stdout,
              (r.returncode, r.stdout[:100], r.stderr[:100]))
        r = run([bash, '-c', handler['PreToolUse']['command']], cwd=cwd, stdin=push, env=env)
        check('%s push 防呆' % sub, r.returncode == 2, (r.returncode, r.stderr[:100]))

    # 負向①：舊形式從子目錄必須失敗，否則這一項根本沒在量東西。
    r = run([bash, '-c', 'bash .bootstrap/hooks/git-freshness.sh'],
            cwd=work / 'tools', stdin='{}', env=env)
    check('舊形式從子目錄→失敗（負向）', r.returncode != 0 and '[facts]' not in r.stdout,
          (r.returncode, r.stdout[:80]))

    if os.name == 'nt':
        powershell = shutil.which('powershell') or shutil.which('pwsh')
        if powershell:
            win = handler['SessionStart']['commandWindows']
            r = run([powershell, '-NoProfile', '-NonInteractive', '-Command', win],
                    cwd=work / 'tools', stdin='{}', env=env)
            check('Windows 啟動鏈從子目錄', r.returncode == 0 and '[facts]' in r.stdout,
                  (r.returncode, r.stdout[:100], r.stderr[:100]))
            # 負向②：拿掉斜線正規化就會變成 `../.claude\...`，cmd 吃不下混合斜線。
            naive = win.replace("$((git rev-parse --show-cdup) -replace '/','\\')",
                                '$(git rev-parse --show-cdup)')
            if naive == win:
                check('混合斜線負向測試改到了命令', False, naive)
            else:
                r = run([powershell, '-NoProfile', '-NonInteractive', '-Command', naive],
                        cwd=work / 'tools', stdin='{}', env=env)
                check('混合斜線從子目錄→失敗（負向）',
                      r.returncode != 0 and '[facts]' not in r.stdout,
                      (r.returncode, r.stdout[:80]))
        else:
            cases.append(('Windows 啟動鏈', None, '找不到 PowerShell'))

    failed = ['%s：實得 %r' % (n, got) for n, ok, got in cases if ok is False]
    if failed:
        record('FAIL', '接線 cwd 定位', '；'.join(failed))
        return False
    skipped = [n for n, ok, _ in cases if ok is None]
    done = '、'.join(n for n, ok, _ in cases if ok)
    if skipped:
        record('SKIP', '接線 cwd 定位', '%s；跳過：%s' % (done, '、'.join(skipped)))
        return None
    record('OK', '接線 cwd 定位', done)
    return True


def facts_python_probes(bash, hook, work):
    # PATH 有 python3 卻不能執行，且失敗的 stdout 不得混進下一次的 JSON。
    wrapper = '''
python3() { printf '%s\\n' 'unusable python3'; return 49; }
python() {
    [ "$BOOTSTRAP_VERIFY_DISABLE_PYTHON" != 1 ] || return 49
    "$BOOTSTRAP_VERIFY_PYTHON" "$@"
}
. "$1"
'''
    cmd = [bash, '-c', wrapper, 'facts-python-probe', hook]
    env = dict(GIT_ENV, BOOTSTRAP_VERSION_CHECK='off', BOOTSTRAP_VERIFY_PYTHON=sys.executable)
    start_payload = '{}'
    fallback = run(cmd, cwd=work, stdin=start_payload, env=dict(env, BOOTSTRAP_VERIFY_DISABLE_PYTHON='0'))
    unavailable = run(cmd, cwd=work, stdin=start_payload, env=dict(env, BOOTSTRAP_VERIFY_DISABLE_PYTHON='1'))
    bad = []
    if fallback.returncode != 0 or facts_output_problems(fallback.stdout) or fallback.stderr:
        bad.append('python3 執行失敗時，未由 python 輸出純 SessionStart JSON')
    if (unavailable.returncode != 1 or unavailable.stdout
            or 'Git facts unavailable:' not in unavailable.stderr):
        bad.append('兩個 Python 指令都失敗時，未以 stderr 與 exit 1 回報')
    return bad


def step_git_freshness(dest, work=None):
    ok = True
    bash = find_bash()
    if not bash:
        record('SKIP', 'git-freshness.sh', '找不到看得懂 Windows 路徑的 bash')
    elif work is None:
        # 只有 git init／add、還沒有任何 commit 的骨架，這支 hook 判斷不了就靜默放行（設計如此），
        # 拿它來測等於什麼都沒測。所以只在 hook fixture（有 origin、有 commit）上驗。
        record('SKIP', 'git-freshness.sh', 'hook fixture 沒建起來，缺少有 origin 與 commit 的 repo 可測')
    else:
        hook = '.bootstrap/hooks/git-freshness.sh'
        r = run([bash, hook], cwd=work)
        bad = facts_output_problems(r.stdout)
        # 儀器自檢：JSON 仍有效時，多一行指示、多到六行，都要被看出來。
        if not bad:
            planted = []
            for extra in ('\n[git-check] 先走 handoff skill', '\n[facts] x' * 3):
                mutant = json.loads(r.stdout)
                mutant['hookSpecificOutput']['additionalContext'] += extra
                planted.append(facts_output_problems(json.dumps(mutant, ensure_ascii=False)))
            if not all(planted):
                bad.append('負向測試未重現：多一行指示或超過五行應該被擋')
        bad.extend(facts_python_probes(bash, hook, work))
        if r.returncode == 0 and not bad:
            record('OK', 'git-freshness.sh',
                   'SessionStart JSON 只含 [facts]、最多五行；超出規格會被擋，python3 失敗會回退，兩者皆失敗明確回報')
        else:
            record('FAIL', 'git-freshness.sh',
                   f'exit {r.returncode}：{"；".join(bad)}：{(r.stdout + r.stderr).strip()[:160]}')
            ok = False
    return ok
