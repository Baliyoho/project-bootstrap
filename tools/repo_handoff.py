#!/usr/bin/env python3
"""本 repo 接棒、提交與交棒的機械步驟，一次做完，少來回幾次（2026-12-10 效率改進 A3、A4；Q78、Q80）。

  python3 -X utf8 tools/repo_handoff.py takeover [--claim "機器 ／ 工具 ／ session 名" [-m 訊息]]
  python3 -X utf8 tools/repo_handoff.py commit --claim "機器 ／ 工具 ／ session 名" [--verify] -m "訊息" 檔案 [檔案 ...]
  python3 -X utf8 tools/repo_handoff.py commit --claim "機器 ／ 工具 ／ session 名" [--verify] -F - 檔案 [檔案 ...] < 訊息
  python3 -X utf8 tools/repo_handoff.py handoff --claim "機器 ／ 工具 ／ session 名" -m "訊息" [--edit -] [--unchanged] HANDOFF.md [檔案 ...]

-m 可以給多次，照 git 的做法每個一段、中間空一行；-m 跟 -F 只能用一種，-F 只能給一次。

--claim 是開工時寫進「工作中」的完整身分，三段都要有。commit 與 handoff 拿它跟 origin 上的「工作中」去掉「（開工 …）」
  之後逐段比對，完全相同才往下做；空白、缺段、只是其中一部分都停（共用規則 1、13）。

takeover：fetch 一次，印 git 狀態、origin 上的 HANDOFF.md 全文與「懸置事項」列的 Q 在待決事項裡的內容；本機跟 origin
  一致、工作樹乾淨時接著跑驗證器（--quiet），印結束碼與秒數。接棒需要的都在這一次輸出裡，不必先讀別的檔。
  不加 --claim 時只讀，不換分支、不 pull、不寫檔。結束碼：驗證器的結束碼；git 狀態不正常或
  fetch 失敗是 3，這時沒跑驗證器。判讀與要不要停下來交給 AGENTS.md 共用規則 3、4。
  --claim：工作樹乾淨、本機沒有領先、origin 上的「工作中」是空的時候，先換到「工作分支」寫的分支並快轉到 origin
  （只用 git switch 與 merge --ff-only），用快轉後的程式從頭跑一次；換不過去就停。停在已完全併入 main 的分支上時，
  換到 main（main 寫了別的「工作分支」就換到那條；跟 main 同一個 commit 的也算）；main 有人在做就停、不換（Q152）。其他情形不動，照上面停下。
  驗證器跑完（不論結果，接棒驗證只記錄不修）且 origin 上的「工作中」是「無（已交棒）」時，把那一行改成
  「<給的字>（開工 <當下時間>）」，只提交 HANDOFF.md 並 push，不跑驗證器（專用規則 7）。origin 上是別人就停、不寫。
  寫成功後印 [next]：改 session 名跟接棒回報同一次送出，不要為了改名多回一次話；另印交棒步驟（AGENTS.md 例外 5），
  之後交棒照它做，不必再讀程序檔。--hook 是接棒的 hook（tools/handoff_turn.py）用的：這兩段不印，由 hook 給；
  Windows 上也不在這裡跑部署驗證，只印要跑的指令（hook 等不了那麼久）。
commit：fetch 確認本機不落後、origin 上的「工作中」是 --claim 給的身分；逐檔 git add 指定的檔（不用 -A），staged 清單裡有沒指定的檔就停；印 staged 清單；
  照專用規則 7 決定跑不跑驗證器：交棒提交（staged 的 HANDOFF.md 把「工作中」改回「無（已交棒）」）、staged 裡有
  約束文件、或加了 --verify 時跑 verify_bootstrap.py --staged --quiet，不是 0 就停（staged 保留）；其他提交不跑，
  印一行「沒跑驗證器」。然後 commit、push 到 origin 同名分支（push 前 hook 照跑）；再 fetch，印本機與 origin 的
  commit 和 origin 上的「工作中」。push 成功但這次 fetch 失敗時照樣算推上了（push 成功就會更新本機記的 origin），
  另印一行沒能再 fetch 確認；讀不到剛好一行「工作中」就停。任何一步失敗就停在那裡、結束碼非 0，不 reset、不 force、不 stash。
handoff：交棒提交。fetch 確認本機不落後、origin 上的「工作中」是 --claim 給的身分（本 session 推上的）；
  把本機 HANDOFF.md 的「工作中」改回「無（已交棒）」、交接時間改成當下，然後照 commit 做（一定是交棒提交，
  會跑 --staged 驗證）。其他欄位由呼叫者先改好，或用 --edit 給改法（檔名或 - 表示 stdin，寫法見 apply_edits），
  改法有一條對不上就整批不套用。HANDOFF.md 除了本程式改的行跟接棒時一模一樣就停、不改檔，逐欄核對過、
  真的沒有要改的才加 --unchanged；「交棒者」沒寫這一棒的工具名也停，--unchanged 跳不過。origin 上不是自己就停、不改檔；HANDOFF.md 太大、
  沒留下寫開工標記的空間也停、不改檔。
  驗證通過後把判定寫進 HANDOFF.md 的「交棒提交的驗證」那一行（沒有就加在「驗證指令」下一行），重新 stage，
  再跑一次 --staged（輸入沒變，走快速驗證；過了只印一行），過了才 commit：提交的內容一定是驗證過的那份。
  重跑時 HEAD 已是本 session 的交棒 commit（把 --claim 的「工作中」改回已交棒的那個）：還沒推上且工作樹乾淨、
  origin 上仍是自己，就只重推同一個 commit，不另提交、不再驗證；origin 已是它，就回報已交棒完成。工作樹不乾淨就停。

Windows（專用規則 7，Q94）：只為部署驗證或使用者批准的產品實測接棒。
  takeover 不跑本 repo 的驗證；加 --claim 時先推開工標記，這份部署內容有 macOS 完整驗證的通過紀錄、Windows 還沒通過，
  就跑一次部署驗證並寫進 docs/deploy-verified.json，其他情形不跑、印原因。commit 與 handoff 只收 WINDOWS_FILES 列的檔，
  其他檔（含本機還沒推上的 commit 帶的）都拒絕；要驗證時只查 HANDOFF.md。handoff 會一併提交紀錄檔的改動。
推上 main：bootstrap.py 跟 origin/main 不同時，要兩個平台的紀錄都齊才推（需求 F35）。
"""
import argparse
import datetime
import os
import pathlib
import re
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import deploy_records  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
STOP = 3
SETTLED = 'REPO_HANDOFF_SETTLED'     # 接棒換過分支或快轉過、正在重跑；一次接棒只換一次，不來回跳
rerun = False      # main() 讀完就從環境拿掉：留著會傳進驗證器，測試套件裡的接棒跟著誤判（2026-12-28）
QUESTIONS = 'docs/design/open-questions.md'
MAIN = 'main'
WINDOWS = os.name == 'nt'
# Windows 上的 session 只能提交這些：交接文件、部署驗證的紀錄、產品實測（handoff-ab）的結果。
WINDOWS_FILES = ('HANDOFF.md', deploy_records.RECORDS, 'experiments/handoff-ab/cells.json',
                 'experiments/handoff-ab/V4-RESULTS.md', 'experiments/handoff-ab/compare-ledger.jsonl')
FREE = '無（已交棒）'
VERIFIED = '- 交棒提交的驗證（`handoff` 自動填，不手寫）：'
# HANDOFF.md 的位元組上限跟 check_system.py 範本的 HANDOFF_MAX_BYTES 同一個數字，測試會比。交棒時要留下
# 給下一棒寫開工標記、給本程式寫驗證判定的空間：2026-12-14 交出時沒超過，下一棒寫完標記就超過 18 位元組。
HANDOFF_MAX_BYTES = 10 * 1024
HANDOFF_RESERVE = 400
# 叫模型寫到這裡為止，超過上面的上限才退回；中間留給它估不準的新內容（2026-12 的 26 次退回，第一次最多超出 639）。
HANDOFF_TARGET_BYTES = 9000
HEAVY_MARGIN = 1000             # 離目標多近才列出較大的行
HEAVY_LINE = 150                # 多大的行才列
HEAVY_HEAD = 12                 # 列出的開頭至少幾個字；對到別行就加長
PLATFORMS = {'darwin': 'macOS', 'win32': 'Windows', 'linux': 'Linux'}
# 改到就要驗證的約束文件（AGENTS.md 專用規則 1）；要跟 verify_bootstrap.py 的 CONSTRAINT_REGIONS 同一組，測試會比。
CONSTRAINT_FILES = (
    'docs/design/goal.md', 'docs/design/requirements.md', 'docs/design/principles.md',
    'docs/design/implementation.md', 'docs/glossary.md', 'docs/roadmap.md', 'src/kit/kit.md',
    'AGENTS.md', 'src/kit/files/AGENTS.md.tmpl',
)


def git(*args, check=False):
    done = subprocess.run(['git', '-c', 'core.quotePath=false', *args], cwd=ROOT, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if check and done.returncode:
        raise SystemExit('git %s 失敗：%s' % (' '.join(args), (done.stderr or done.stdout).strip()))
    return done


def out(*args):
    return git(*args, check=True).stdout.strip()


def state():
    """回傳 (分支, 落後, 領先, 未提交清單)；fetch 或 origin 分支有問題時回傳 None 並印原因。"""
    branch = out('rev-parse', '--abbrev-ref', 'HEAD')
    if git('fetch', '--quiet', 'origin').returncode:
        print('[git] fetch origin 失敗：不知道本機是不是最新')
        return None
    counts = left_right(branch)
    if counts is None:
        print('[git] origin 上沒有分支 %s' % branch)
        return None
    behind, ahead = counts
    dirty = [line for line in git('status', '--porcelain', '--untracked-files=all').stdout.splitlines() if line]
    return branch, behind, ahead, dirty


def left_right(branch):
    """→ (本機落後, 領先)，跟 origin 同名分支比；origin 上沒有這條分支回傳 None。"""
    counts = git('rev-list', '--left-right', '--count', 'origin/%s...HEAD' % branch)
    return None if counts.returncode else tuple(int(n) for n in counts.stdout.split())


def busy_lines(text):
    return [line for line in text.splitlines() if '**工作中**' in line]


def origin_busy(branch):
    return busy_lines(git('show', 'origin/%s:HANDOFF.md' % branch).stdout)


def is_free(lines):
    return len(lines) == 1 and lines[0].rstrip().endswith('：' + FREE)


def identity(text):
    """「機器 ／ 工具 ／ session 名」→ 各段（去掉結尾的「（開工 …）」與段落前後空白）；缺段、空段或多行回傳 None。"""
    text = text.strip()
    parts = tuple(part.strip() for part in re.sub(r'（開工[^（）]*）$', '', text).split('／'))
    return parts if len(parts) >= 3 and all(parts) and '\n' not in text else None


def is_mine(lines, mine):
    """「工作中」剛好一行，而且身分跟 mine（identity() 的結果）逐段相同。"""
    return mine is not None and len(lines) == 1 and identity(lines[0].partition('：')[2]) == mine


def bad_claim(text):
    print('[claim] 停：--claim 要寫完整的「機器 ／ 工具 ／ session 名」，收到的是「%s」；沒有改任何東西' % text)
    return STOP


def why_verify(staged, force):
    """→ 要跑驗證器的理由，或 None（AGENTS.md 專用規則 7）。"""
    if force:
        return '加了 --verify'
    touched = [name for name in staged if name in CONSTRAINT_FILES]
    if touched:
        return '改到約束文件 ' + '、'.join(touched)
    if 'HANDOFF.md' in staged:
        before = git('show', 'HEAD:HANDOFF.md')
        after = git('show', ':HANDOFF.md')
        if (after.returncode == 0 and is_free(busy_lines(after.stdout))
                and not (before.returncode == 0 and is_free(busy_lines(before.stdout)))):
            return '交棒提交'
    return None


def verify(*extra, brief=False):
    """→ (結束碼, 判定那一行去掉「判定：」, 秒數)。brief：過了就只印結束碼那一行。"""
    began = time.monotonic()
    done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--quiet', *extra],
                          cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    kept = [line for line in done.stdout.splitlines() if line.strip() and not line.startswith('重生骨架於')]
    if not brief or done.returncode:
        print('\n'.join(kept))
    if done.stderr.strip():
        print(done.stderr.strip())
    seconds = time.monotonic() - began
    print('[verify] exit=%d，%.0f 秒' % (done.returncode, seconds))
    verdict = next((line[len('判定：'):].strip() for line in kept if line.startswith('判定：')), '')
    return done.returncode, verdict, seconds


def stamp_now():
    """→ (當下時間, '+08' 或 '+05:30' 這種時區)。"""
    when = datetime.datetime.now().astimezone()
    offset = when.strftime('%z')
    return when, offset[:3] if offset.endswith('00') else offset[:3] + ':' + offset[3:]


def relative(name):
    path = pathlib.Path(name).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def windows_refuses(branch, files):
    """在 Windows 上：要提交的檔、或本機還沒推上的 commit 帶的檔，有不該由 Windows 提交的就印原因。"""
    if not WINDOWS:
        return False
    waiting = git('diff', '--name-only', '-z', 'origin/%s...HEAD' % branch, check=True).stdout.split('\0')
    names = {relative(name) for name in files} | set(filter(None, waiting))
    wrong = sorted(names - set(WINDOWS_FILES))
    if wrong:
        print('[windows] 停：Windows 上只提交結果與 HANDOFF.md，這些要在 macOS 上改：%s；沒有改任何東西' % '、'.join(wrong))
    return bool(wrong)


def windows_deploy_check(run=True):
    """接棒後：這份部署內容等著 Windows 驗就驗一次、寫進紀錄檔；→ 結束碼。run=False 只印要跑的指令。"""
    rows, wanted = deploy_records.committed(ROOT), deploy_records.digest(ROOT)
    if deploy_records.passed(rows, 'Windows', wanted):
        print('[deploy] 不用跑：這份部署內容在 Windows 已經通過')
        return 0
    if not deploy_records.passed(rows, 'macOS', wanted):
        print('[deploy] 沒跑：這份部署內容還沒有 macOS 完整驗證的通過紀錄，不是準備發出去的內容；'
              '要先在 macOS 跑 tools/deploy_records.py verify 並提交')
        return 0
    if not run:
        print('[deploy] 這份部署內容等著 Windows 驗，還沒跑：先跑 %s -X utf8 tools/deploy_records.py verify'
              % deploy_records.interpreter())
        return 0
    code = deploy_records.verify(ROOT, 'Windows')
    print('[next] 結果在 %s：照實寫 HANDOFF.md 後用 handoff 交棒，它會一併提交；沒通過也交棒，由 macOS 修' % deploy_records.RECORDS)
    return code


def work_branch(text):
    """HANDOFF.md 的「工作分支」寫的分支名；寫「無」或讀不出來回傳 None。"""
    rows = [line.partition('：')[2].strip() for line in text.splitlines() if '**工作分支**' in line]
    if len(rows) != 1 or rows[0].startswith('無'):
        return None
    name = re.search(r'`([^`\s]+)`', rows[0])
    return name.group(1).split('@')[0] if name else None


def after_merge(branch):
    """branch 已完全併進 origin/main 時該去哪條分支（main 的「工作分支」，寫「無」就是 main）；
    還沒併、main 指定的就是 branch、或讀不到 main 的 HANDOFF.md 時回傳 None（Q152）。
    跟 main 停在同一個 commit 時兩邊的 HANDOFF.md 一樣，照樣看「工作分支」：剛開的分支要先寫上去才會留著（2026-12-28）。"""
    ours, main = 'origin/' + branch, 'origin/' + MAIN
    if branch == MAIN or git('merge-base', '--is-ancestor', ours, main).returncode:
        return None
    done = git('show', 'origin/%s:HANDOFF.md' % MAIN)
    target = MAIN if done.returncode else work_branch(done.stdout) or MAIN
    return None if done.returncode or target == branch else target


def settle(branch, behind, ahead, dirty):
    """接棒（--claim）前把本機帶到該做事的地方：換到「工作分支」、離開已併入 main 的分支、快轉到 origin。
    → 動過沒有；換不過去回傳 None。

    只在工作樹乾淨、沒有領先、origin 上的「工作中」是空的時候動，其他情形留給 takeover 照舊停下。"""
    if dirty or ahead or not is_free(origin_busy(branch)):
        return False
    wanted = work_branch(git('show', 'origin/%s:HANDOFF.md' % branch).stdout)
    moved, why = False, 'HANDOFF.md 的「工作分支」'
    if wanted in (None, branch):
        target = after_merge(branch)
        if target == MAIN and not is_free(origin_busy(MAIN)):
            print('[branch] 停：%s 已併入 %s，該在 %s 接棒，但它的「工作中」不是「%s」（%s）；沒換分支，沒寫開工標記'
                  % (branch, MAIN, MAIN, FREE, '；'.join(origin_busy(MAIN)) or '讀不到那一行'))
            return None
        if target:
            wanted, why = target, '%s 已併入 %s' % (branch, MAIN)
    if wanted and wanted != branch:
        if rerun:
            print('[branch] 停：已經換到 %s，它的 HANDOFF.md 又把「工作分支」寫成 %s；沒寫開工標記' % (branch, wanted))
            return None
        switched = git('switch', '--quiet', wanted)
        if switched.returncode:
            print('[branch] 停：該換到 %s，換不過去：%s；沒寫開工標記'
                  % (wanted, switched.stderr.strip()))
            return None
        print('[branch] 已從 %s 換到 %s（%s）' % (branch, wanted, why))
        branch, moved = wanted, True
        counts = left_right(branch)
        if counts is None:
            print('[branch] 停：origin 上沒有分支 %s；沒寫開工標記' % branch)
            return None
        behind, ahead = counts
    if behind and not ahead and is_free(origin_busy(branch)):
        news = out('log', '--oneline', '-10', 'HEAD..origin/' + branch)
        out('merge', '--ff-only', '--quiet', 'origin/' + branch)
        print('[git] 本機落後 %d 個 commit，已快轉：\n%s' % (behind, news))
        moved = True
    return moved


def pending_questions(text):
    """HANDOFF.md「懸置事項」列到的 Q，各印待決事項那一節，省得接棒後再開檔。"""
    hanging = text.partition('\n## 懸置事項')[2]
    source = git('show', 'HEAD:' + QUESTIONS).stdout
    for number in dict.fromkeys(re.findall(r'Q\d+', hanging)):
        found = re.search(r'^### %s\b.*?(?=^#{2,3} |\Z)' % number, source, re.M | re.S)
        if found:
            print('[pending] %s：\n%s' % (QUESTIONS, re.sub(r'\n{2,}', '\n', found.group(0)).rstrip()))


def takeover(args):
    mine = identity(args.claim) if args.claim is not None else None
    if args.claim is not None and mine is None:
        return bad_claim(args.claim)
    now = state()
    if now is None:
        return STOP
    branch, behind, ahead, dirty = now
    if mine is not None:
        moved = settle(branch, behind, ahead, dirty)
        if moved is None:
            return STOP
        if moved:       # 快轉後這支程式與驗證器都可能換了版本，用新的從頭跑
            sys.stdout.flush()
            return subprocess.run([sys.executable, '-X', 'utf8', __file__, *sys.argv[1:]],
                                  env=dict(os.environ, **{SETTLED: '1'})).returncode
    print('[git] 分支 %s；本機落後 origin %d 個 commit、領先 %d 個；HEAD %s，origin %s' % (
        branch, behind, ahead, out('rev-parse', '--short', 'HEAD'), out('rev-parse', '--short', 'origin/' + branch)))
    print('[git] 未提交或未追蹤 %d 個檔%s' % (len(dirty), ('：' + '；'.join(dirty[:10])) if dirty else ''))
    print('[git] 最近 commit（origin）：')
    print(out('log', '--oneline', '-3', 'origin/' + branch))
    print('[handoff] 以下是 origin/%s 的 HANDOFF.md' % branch)
    text = git('show', 'origin/%s:HANDOFF.md' % branch).stdout
    print(text.rstrip())
    pending_questions(text)
    print(deploy_records.describe(ROOT))
    if behind or ahead or dirty:
        print('[verify] 沒跑：本機跟 origin 不一致或有未提交的檔，先依共用規則 4 判讀'
              + ('；也沒寫開工標記' if args.claim else ''))
        return STOP
    if WINDOWS:
        print('[verify] Windows 上不跑本 repo 的驗證（專用規則 7）：維護的檢查只在 macOS 跑')
        code = 0
    else:
        code = verify()[0]
    if mine is None:
        return code
    busy = origin_busy(branch)
    if not is_free(busy):
        print('[claim] 沒寫：origin 上的「工作中」不是「%s」（%s），依共用規則 4 停下來'
              % (FREE, '；'.join(busy) or '讀不到那一行'))
        return STOP
    path = ROOT / 'HANDOFF.md'
    text = path.read_text(encoding='utf-8')
    when, offset = stamp_now()
    line, name = busy[0], ' ／ '.join(mine)
    claimed = line[:line.index('：') + 1] + '%s（開工 %s %s）' % (name, when.strftime('%Y-%m-%d %H:%M'), offset)
    path.write_text(text.replace(line, claimed, 1), encoding='utf-8', newline='\n')
    message = paragraphs(args.m) if args.m else 'chore: 接棒，工作中改成 %s\n' % name
    pushed = publish(branch, ['HANDOFF.md'], message, None)
    if pushed:
        return pushed
    held = origin_busy(branch)
    if not is_mine(held, mine):     # 同一個資料夾有別的 session 同時接棒，推上去的可能是它寫的那一行
        print('[claim] 沒接到：origin 上的「工作中」是「%s」，不是本 session，依共用規則 4 停下來' % '；'.join(held))
        return STOP
    if WINDOWS:
        code = windows_deploy_check(run=not args.hook)
    print(CLAIMED)
    if args.hook:
        return code
    print(NEXT_TAKEOVER)
    print(next_steps(name))
    return code


def commit(args):
    message = read_message(args)
    mine = identity(args.claim)
    if mine is None:
        return bad_claim(args.claim)
    now = state()
    if now is None:
        return STOP
    branch, behind, _ahead, _dirty = now
    if behind:
        print('[git] 本機落後 origin %d 個 commit：先同步再提交，沒有改任何東西' % behind)
        return STOP
    if windows_refuses(branch, args.files):
        return STOP
    busy = origin_busy(branch)
    if not is_mine(busy, mine):
        print('[commit] 沒提交：origin 上的「工作中」不是「%s」（%s），依共用規則 1、4 停下來；沒有改任何東西。'
              '是「%s」就先用 takeover --claim 寫開工標記'
              % (' ／ '.join(mine), '；'.join(busy) or '讀不到那一行', FREE))
        return STOP
    return publish(branch, args.files, message, args.verify)


def paragraphs(parts):
    """多個 -m → 一則訊息，每個一段。argparse 預設只留最後一個，標題會不見（2026-12-14，c49f6c2、867a437）。"""
    return '\n\n'.join(part.strip() for part in parts if part.strip()) + '\n'


def read_message(args):
    if args.m is None and args.F is None:
        raise SystemExit('要給 -m 或 -F')
    if args.F is not None and (args.m is not None or len(args.F) > 1):
        raise SystemExit('-m 跟 -F 只能用一種，-F 只能給一次；沒有改任何東西')
    message = paragraphs(args.m) if args.m is not None else (
        sys.stdin.read() if args.F[0] == '-' else pathlib.Path(args.F[0]).read_text(encoding='utf-8'))
    if not message.strip():
        raise SystemExit('commit 訊息是空的')
    return message


EDIT = re.compile(r'^@@ (換|刪|加|改) (.+)$')


def apply_edits(text, script):
    """照 script 改 text；→ (改好的全文, 問題清單)。有問題時全文不能用。

    一條改法一個「@@ 動作 對象」，下面到下一個 @@ 為止是新內容：換＝整行換掉、刪＝整行刪掉、加＝插在那一行後面，
    對象是那一行的開頭；改＝換掉一段字串，對象是那段字串。對象都要剛好對到一處：對錯行會改掉別的事，寧可停。
    只給行的開頭是為了少寫字，HANDOFF.md 的一行常有兩三百字（2026-12-23，Q150）。"""
    steps, problems = [], []
    for line in script.replace('\r\n', '\n').split('\n'):
        found = EDIT.match(line)
        if found:
            steps.append((found.group(1), found.group(2).rstrip(), []))
        elif line.startswith('@@'):
            problems.append('看不懂「%s」' % line)
        elif steps:
            steps[-1][2].append(line)
        elif line.strip():
            problems.append('第一個 @@ 之前有內容「%s」' % line[:40])
    if not steps:
        problems.append('沒有任何改法')
    for action, target, body in steps:
        while body and not body[-1].strip():
            body.pop()
        if action in '換加' and not body or action == '刪' and body:
            problems.append('「%s %s」%s新內容' % (action, target[:40], '不該有' if body else '沒有'))
            continue
        if action == '改':
            hits = text.count(target)
            if hits == 1:
                text = text.replace(target, '\n'.join(body), 1)
        else:
            lines = text.split('\n')
            rows = [i for i, line in enumerate(lines) if line.startswith(target)]
            hits = len(rows)
            if hits == 1:
                keep = lines[rows[0]:rows[0] + 1] if action == '加' else []
                lines[rows[0]:rows[0] + 1] = keep + body
                text = '\n'.join(lines)
        if hits != 1:
            problems.append('「%s %s」對到 %d 處，要剛好 1 處' % (action, target[:40], hits))
    return text, problems


def heavy_lines(text):
    """快滿時給模型看的清單：哪幾行大、各佔多少，由大到小；還不到目標附近或沒有大的行就回傳空字串。

    模型寫改法時算不準位元組，刪不夠就退回，多跑一趟要重讀整段對話（2026-12 部署專案 34 次交棒有 26 次）。
    每行附的開頭只對到那一行，可以直接當 @@ 的對象。標題與程式自己會改的行不列。"""
    rows, found = text.split('\n'), []
    if len(text.encode('utf-8')) <= HANDOFF_TARGET_BYTES - HEAVY_MARGIN:
        return ''
    for row in rows:
        size = len(row.encode('utf-8')) + 1
        if size < HEAVY_LINE or row.startswith(('#', VERIFIED, '- **交接時間**')) or '**工作中**' in row:
            continue
        for length in range(HEAVY_HEAD, len(row) + 1):
            head = row[:length].rstrip()
            if sum(other.startswith(head) for other in rows) == 1:
                found.append((size, head))
                break
    return ('較大的行（位元組與那一行的開頭，可以直接當 @@ 的對象；刪掉整行就少這麼多）：\n%s\n' % '\n'.join(
        '%d %s' % one for one in sorted(found, key=lambda one: -one[0]))) if found else ''


def by_hand(text):
    """HANDOFF.md 要由人或模型核對的行：去掉本程式自己會改的三行與結尾空行。"""
    return [line.rstrip() for line in text.rstrip().splitlines()
            if '**工作中**' not in line and not line.startswith(('- **交接時間**：', VERIFIED))]


def untouched(text, mine):
    """這一棒有沒有動過 HANDOFF.md：text 跟開工標記那個 commit 的版本比，中途提交過的更新也算動過。

    跟範本 .bootstrap/handoff.py 的同名函式同一套做法（2027-01-02，標記解除了、過時的內容卻留給下一棒）。"""
    start = None
    for commit in git('log', '--first-parent', '--format=%H', '--', 'HANDOFF.md').stdout.split():
        old = git('show', '%s:HANDOFF.md' % commit).stdout
        if not is_mine(busy_lines(old), mine):
            break
        start = old
    return start is not None and by_hand(start) == by_hand(text)


def stale_author(text, mine):
    """「交棒者」那一行沒寫這一棒的工具名就回傳那一行；寫了、或沒有剛好一行（欄位由 check_system 管）回傳 None。

    只比工具名的第一個字（Claude、Codex、Antigravity），CLI 或 App 怎麼寫都認。停下時模型直接加 --unchanged
    就交棒（Antigravity CLI，2027-01-02），所以這一項 --unchanged 也跳不過（Q161）。"""
    rows = [line for line in text.splitlines() if line.startswith('- **交棒者**：')]
    return rows[0] if len(rows) == 1 and mine[1].split()[0].lower() not in rows[0].lower() else None


def handoff(args):
    if args.edit == '-' and args.F == ['-']:
        raise SystemExit('--edit - 跟 -F - 不能一起用：stdin 只有一份；沒有改任何東西')
    message = read_message(args)
    mine = identity(args.claim)
    if mine is None:
        return bad_claim(args.claim)
    now = state()
    if now is None:
        return STOP
    branch, behind, ahead, dirty = now
    if behind:
        print('[git] 本機落後 origin %d 個 commit：先同步再交棒，沒有改任何東西' % behind)
        return STOP
    if windows_refuses(branch, args.files):
        return STOP
    resumed = resume(branch, ahead, dirty, mine)
    if resumed is not None:
        return resumed
    busy = origin_busy(branch)
    if not is_mine(busy, mine):
        print('[handoff] 沒交棒：origin 上的「工作中」不是「%s」（%s），依共用規則 4 停下來；沒有改任何東西'
              % (' ／ '.join(mine), '；'.join(busy) or '讀不到那一行'))
        return STOP
    if refuse_missing(args.files):      # 要在改 HANDOFF.md 之前查
        return STOP
    path = ROOT / 'HANDOFF.md'
    text = path.read_text(encoding='utf-8')
    if args.edit is not None:
        script = sys.stdin.read() if args.edit == '-' else pathlib.Path(args.edit).read_text(encoding='utf-8')
        text, problems = apply_edits(text, script)
        if problems:
            print('[edit] 沒交棒：--edit 有 %d 條不能用，整批沒套用，沒有改任何東西：\n%s'
                  % (len(problems), '\n'.join('  - ' + one for one in problems)))
            return STOP
    lines = text.split('\n')
    local = [i for i, line in enumerate(lines) if '**工作中**' in line]
    stamps = [i for i, line in enumerate(lines) if line.startswith('- **交接時間**：')]
    if len(local) != 1 or len(stamps) != 1:
        print('[handoff] 沒交棒：本機 HANDOFF.md 的「工作中」或「交接時間」不是剛好一行；沒有改任何東西')
        return STOP
    author = stale_author(text, mine)
    if author:
        if args.edit is not None:       # 改法留著，重跑時只要再給這一條
            path.write_text(text, encoding='utf-8', newline='\n')
        print('[handoff] 沒交棒：%s的「交棒者」沒寫這一棒的工具「%s」，還是之前的內容：%s；%s。加 --unchanged 也跳不過'
              % ('HANDOFF.md ', mine[1], author, '--edit 已套用到本機，重跑同一行，--edit 只給還沒改的' if args.edit is not None
                 else '沒有改任何東西。讀一遍 HANDOFF.md 逐欄核對（目前進度、未完成／下一步、驗證、懸置事項），'
                      '把「交棒者」跟過時的用 --edit 一起給，重跑同一行'))
        return STOP
    if not args.unchanged and untouched(text, mine):
        print('[handoff] 沒交棒：HANDOFF.md 除了程式自己改的行，跟接棒時一模一樣；沒有改任何東西。沒做事也要逐欄核對'
              '（交棒者、目前進度、未完成／下一步、驗證、懸置事項），把過時的用 --edit 一起給，重跑同一行。'
              '每一欄都核對過、真的沒有要改的，才加 --unchanged 重跑')
        return STOP
    line = lines[local[0]]
    freed = '\n'.join(lines).replace(line, line[:line.index('：') + 1] + FREE, 1)
    size = len(freed.encode('utf-8'))
    if size > HANDOFF_MAX_BYTES - HANDOFF_RESERVE:
        if args.edit is not None:       # 改法留著，重跑時只要再給刪減的那幾條，不必整批重寫
            path.write_text(text, encoding='utf-8', newline='\n')
            print('[handoff] 沒交棒：--edit 已套用到本機 HANDOFF.md，但有 %d 位元組，超過 %d；重跑同一行，--edit 只給要再刪減的'
                  % (size, size - HANDOFF_MAX_BYTES + HANDOFF_RESERVE))
            print('[handoff] 一次刪到 %d 位元組以內，不要只刪到剛好。%s' % (HANDOFF_TARGET_BYTES, heavy_lines(text)))
            return STOP
        print('[handoff] 沒交棒：HANDOFF.md 有 %d 位元組，交棒時最多 %d（上限 %d，留 %d 給下一棒的開工標記與驗證判定）；'
              '先精簡再重跑，沒有改任何東西'
              % (size, HANDOFF_MAX_BYTES - HANDOFF_RESERVE, HANDOFF_MAX_BYTES, HANDOFF_RESERVE))
        return STOP
    when, offset = stamp_now()
    lines[local[0]] = line[:line.index('：') + 1] + FREE
    lines[stamps[0]] = '- **交接時間**：%s（%s）' % (when.strftime('%Y-%m-%d %H:%M'), offset)
    path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    print('[handoff] 本機 HANDOFF.md：工作中改回「%s」，%s' % (FREE, lines[stamps[0]][2:]))
    files = list(args.files)
    if not any(pathlib.Path(name).resolve() == path for name in files):
        files.append('HANDOFF.md')
    if WINDOWS and any(line[3:] == deploy_records.RECORDS for line in dirty) and deploy_records.RECORDS not in files:
        files.append(deploy_records.RECORDS)

    def record(verdict, seconds):
        """把交棒提交的驗證結果寫進 HANDOFF.md；→ 有沒有寫。"""
        text = path.read_text(encoding='utf-8').split('\n')
        value = VERIFIED + '%s %s（%s），`--staged` 判定：%s（%.0f 秒）' % (
            PLATFORMS.get(sys.platform, sys.platform), when.strftime('%Y-%m-%d %H:%M'), offset,
            verdict or '（驗證器沒印判定）', seconds)
        found = [i for i, line in enumerate(text) if line.startswith(VERIFIED)]
        anchor = [i for i, line in enumerate(text) if line.startswith('- **驗證指令**')]
        if len(found) == 1:
            text[found[0]] = value
        elif not found and len(anchor) == 1:
            text.insert(anchor[0] + 1, value)
        else:
            print('[handoff] 沒寫驗證結果：HANDOFF.md 找不到剛好一行「驗證指令」或「交棒提交的驗證」')
            return False
        path.write_text('\n'.join(text), encoding='utf-8', newline='\n')
        print('[handoff] HANDOFF.md 寫入：' + value[2:])
        return True

    code = publish(branch, files, message, False, record)
    if code == 0:
        print(NEXT_HANDOFF)
    else:
        print('[handoff] 沒交棒完成：HANDOFF.md 的改動留在本機，照上面的原因處理後重跑（--edit 給過的不要再給）'
              '（push 失敗時交棒 commit 也留在本機，重跑同一行會直接重推它，不另提交）')
    return code


CLAIMED = '[claim] 開工標記已推上'
REPORT = (
    '回報寫給沒看過 HANDOFF.md 的人，400 字以內，細節連到 HANDOFF.md：現況、驗證判定、跟快照不同的地方、等使用者決定的事；'
    '這次才發現證據不足的逐項寫，快照本來就列的未驗證寫項數並連到 HANDOFF.md，docs/roadmap.md「長期未驗證」的不必提。沒有不一致就不必再查別的檔。')
NEXT_TAKEOVER = '[next] 改 session 名（共用規則 15）跟接棒回報同一次送出，不要為了改名多回一次話。\n[next] ' + REPORT
HANDOFF_STEPS = '''[handoff-steps] 使用者要求交棒時照這三步，不必再讀別的檔（AGENTS.md 例外 5）；程式停下、或有沒做完的工作要收，才讀 handoff skill 的 mode-b.md：
1. 今天學到的先寫進該放的維護文件，等使用者決定的事先在待決事項開 Q。接著一支 Bash 做完：
   git fetch -q origin && git show origin/{branch}:HANDOFF.md | grep -qF "{claim}" && {python} -X utf8 tools/repo_handoff.py handoff --claim "{claim}" -m "chore: 交棒，<一句話>" --edit - HANDOFF.md [其他檔] <<'EDIT'
   （一條改法一個 @@：「@@ 換 <行的開頭>」下面接新的整行、「@@ 刪 <行的開頭>」、「@@ 加 <行的開頭>」下面接插在它後面的行、「@@ 改 <只出現一次的字串>」下面接換成的字串；開頭夠認出唯一一行就好；最後一行 EDIT）
   HANDOFF.md 逐欄核對、改成當下狀態：「交棒者」寫這一棒的工具；做完的待辦與過時的刪掉，不寫經過與 commit hash；驗證只寫實際跑過的，沒跑的列「未驗證」，下一棒碰不到的移到 docs/roadmap.md「長期未驗證」（檔名也要加它）；懸置只列 Q 編號與一句話；repo 外成果寫位置與待辦。「工作中」、交接時間、「交棒提交的驗證」由程式改。上限 80 行；寫到 {limit:,} 位元組以內，超過 {most:,} 會退回。
2. 印出 push 成功後，改 session 名：↗、已交棒、次數加 1。
3. 回報 5 行內：結果、驗證、分支與 commit、接手最容易搞砸的一件事、session：<標題>。'''
NEXT_HANDOFF = '[next] push 成功：照共用規則 15 把 session 名改成 ↗、交棒次數加 1，跟交棒回報同一次送出'


def next_steps(claim):
    """接棒後給模型的交棒步驟；沒有交棒 hook 的工具靠它（handoff_turn.py 也用）。"""
    return HANDOFF_STEPS.format(branch=out('rev-parse', '--abbrev-ref', 'HEAD'), claim=claim, python=deploy_records.interpreter(),
                                limit=HANDOFF_TARGET_BYTES, most=HANDOFF_MAX_BYTES - HANDOFF_RESERVE)


def is_handoff_commit(rev, mine):
    """rev 是不是把 mine 的「工作中」改回「無（已交棒）」的那個 commit（本 session 的交棒提交）。"""
    after, before = git('show', '%s:HANDOFF.md' % rev), git('show', '%s~1:HANDOFF.md' % rev)
    if after.returncode or before.returncode:
        return False
    return is_free(busy_lines(after.stdout)) and is_mine(busy_lines(before.stdout), mine)


def resume(branch, ahead, dirty, mine):
    """上一次 handoff 已 commit 但 push 失敗（或 push 其實到了、本機沒收到成功）時接續；→ 結束碼，不是這種情況回傳 None。"""
    if not is_handoff_commit('HEAD', mine):
        return None
    if not ahead:
        if not is_free(origin_busy(branch)):
            return None
        print('[handoff] 已交棒完成：origin 已有本 session 的交棒 commit %s，「工作中」是「%s」；沒有改任何東西'
              % (out('rev-parse', '--short', 'HEAD'), FREE))
        if dirty:
            print('[handoff] 但本機還有未提交或未追蹤的檔：%s；交棒完成要求本機沒有留下沒推的東西' % '；'.join(dirty[:10]))
            return STOP
        print(NEXT_HANDOFF)
        return 0
    if dirty:
        print('[handoff] 本機已有沒推上的交棒 commit %s，但還有未提交或未追蹤的檔：%s；沒有重推，先處理這些檔'
              % (out('rev-parse', '--short', 'HEAD'), '；'.join(dirty[:10])))
        return STOP
    busy = origin_busy(branch)
    if not is_mine(busy, mine):
        print('[handoff] 本機已有沒推上的交棒 commit，但 origin 上的「工作中」不是「%s」（%s），依共用規則 4 停下來'
              % (' ／ '.join(mine), '；'.join(busy) or '讀不到那一行'))
        return STOP
    print('[handoff] 上一次的交棒 commit 還沒推上，重推（已驗證過，不另提交、不再驗證）：')
    print(out('log', '--oneline', 'origin/%s..HEAD' % branch))
    code = push_and_confirm(branch)
    if code == 0:
        print(NEXT_HANDOFF)
    return code


def refuse_missing(files):
    """指定的檔在工作樹、index 與上一個 commit 都沒有（多半是檔名打錯）→ 印出來並回傳 True，什麼都不 stage。

    git rm --ignore-unmatch 對不存在的路徑也回 0；不先查，打錯的檔會被默默跳過、其餘照樣提交並推送（2026-12-22）。
    """
    missing = []
    for name in files:
        path = pathlib.Path(name).resolve()
        if path.exists() or not path.is_relative_to(ROOT):
            continue
        rel = path.relative_to(ROOT).as_posix()
        if not (git('--literal-pathspecs', 'ls-files', '-z', '--', rel).stdout
                or git('ls-tree', '-z', 'HEAD', '--', rel).stdout):
            missing.append(name)
    if missing:
        print('[git] 找不到指定的檔：%s（工作樹、index 與上一個 commit 都沒有，檔名打錯？）；沒有 stage、沒有提交'
              % '、'.join(missing))
    return bool(missing)


def publish(branch, files, message, force, record=None):
    """逐檔 stage、照專用規則 7 決定驗證、commit、push、再 fetch。force 是 None 表示一定不驗證（開工標記）。
    record(判定, 秒數)：驗證通過後改 HANDOFF.md，有改就重新 stage、再驗證一次。"""
    if refuse_missing(files):
        return STOP
    wanted = set()
    for name in files:
        path = pathlib.Path(name).resolve()
        # 工作樹上已刪的檔照指定的路徑記成刪除；git add 一個不在 index 也不在工作樹的路徑會失敗。
        stage = ('--literal-pathspecs', 'rm', '--cached', '--ignore-unmatch', '-q', '--') if not path.exists() else ('add', '--')
        if git(*stage, str(path)).returncode:
            print('[git] git add %s 失敗' % name)
            return STOP
        wanted.add(path.relative_to(ROOT).as_posix())
    # -z：檔名原樣輸出；不加時含特殊字元的檔名會被加引號跳脫，跟指定的檔名對不上。
    staged = [name for name in git('diff', '--cached', '--name-only', '-z', check=True).stdout.split('\0') if name]
    extra = [name for name in staged if name not in wanted
             and not any(name.startswith(w.rstrip('/') + '/') for w in wanted)]
    print('[staged] ' + ('、'.join(staged) if staged else '（空）'))
    if not staged:
        print('[git] 沒有可提交的改動')
        return STOP
    if extra:
        print('[git] staged 裡有沒指定的檔：%s；停下來，staged 保留' % '、'.join(extra))
        return STOP
    reason = None if force is None else why_verify(staged, force)
    if reason:
        print('[verify] 要跑：' + reason)
        flags = ('--handoff', '--staged') if WINDOWS else ('--staged',)
        code, verdict, seconds = verify(*flags)
        if code:
            print('[commit] 驗證沒過，沒有 commit；staged 保留')
            return code
        if record and record(verdict, seconds):
            if git('add', '--', 'HANDOFF.md').returncode:
                print('[git] git add HANDOFF.md 失敗')
                return STOP
            print('[verify] HANDOFF.md 寫了驗證結果，再驗證一次提交的內容')
            code = verify(*flags, brief=True)[0]
            if code:
                print('[commit] 驗證沒過，沒有 commit；staged 保留')
                return code
    else:
        print('[verify] 沒跑驗證器：%s（專用規則 7）；這次提交的內容算未驗證' % (
            '開工標記提交' if force is None else '不是交棒提交、沒改到約束文件，要跑加 --verify'))
    done = subprocess.run(['git', 'commit', '-q', '-F', '-'], cwd=ROOT, input=message, text=True,
                          encoding='utf-8', capture_output=True)
    if done.returncode:
        print('[commit] 失敗：' + (done.stderr or done.stdout).strip())
        return STOP
    print('[commit] ' + out('log', '--oneline', '-1'))
    return push_and_confirm(branch)


def push_and_confirm(branch):
    """push 到 origin 同名分支（push 前 hook 照跑），再 fetch 印本機與 origin 的 commit 和「工作中」。"""
    if branch == MAIN and git('diff', '--quiet', 'origin/main', 'HEAD', '--', 'bootstrap.py').returncode:
        reasons = deploy_records.missing(ROOT)
        if reasons:
            print('[push] 沒推，commit 留在本機：推上 main 等於發出去，這份部署內容還不行：' + '；'.join(reasons))
            return STOP
    push = git('push', 'origin', 'HEAD:refs/heads/' + branch)
    if push.returncode:
        print('[push] 失敗，commit 留在本機：' + (push.stderr or push.stdout).strip())
        return STOP
    fetched = git('fetch', '--quiet', 'origin').returncode == 0
    head, remote = out('rev-parse', '--short', 'HEAD'), out('rev-parse', '--short', 'origin/' + branch)
    print('[push] HEAD %s，origin/%s %s%s' % (head, branch, remote, '' if head == remote else '（不一致）'))
    if not fetched:
        print('[push] push 已回報成功，但之後的 fetch 失敗：沒能再次確認 origin 現況')
    busy = origin_busy(branch)
    print('[handoff] origin 上的 ' + ('；'.join(busy) if len(busy) == 1 else
                                      '「工作中」不是剛好一行（%d 行），停下來查' % len(busy)))
    return 0 if head == remote and len(busy) == 1 else STOP


def hold_folder():
    """同一個資料夾一次只讓一支會改 repo 的程式跑；→ 要留著的鎖，別支正在跑就回傳 None。

    兩個 session 同時接棒時，一支會讀到另一支寫到一半的 HANDOFF.md，把空檔推上去（2026-12-23 故障測試）。
    用作業系統的檔案鎖：程式結束或被殺就自動放掉，不會留下要人清的鎖檔。"""
    handle = open(ROOT / out('rev-parse', '--git-path', 'repo-handoff.lock'), 'w')
    try:
        try:
            import fcntl
        except ImportError:         # Windows
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='cmd', required=True)
    t = sub.add_parser('takeover')
    t.add_argument('--claim', help='把 origin 上空著的「工作中」寫成這個值並 push（機器 ／ 工具 ／ session 名）')
    t.add_argument('-m', action='append', help='開工標記的 commit 訊息，可給多次')
    t.add_argument('--hook', action='store_true', help='由接棒的 hook 呼叫：不印改名、回報與交棒步驟')
    c = sub.add_parser('commit')
    c.add_argument('--claim', required=True, help='本 session 開工時寫的完整身分；跟 origin 上的「工作中」不同就停')
    c.add_argument('-m', action='append', help='commit 訊息，可給多次，每個一段')
    c.add_argument('-F', action='append')
    c.add_argument('--verify', action='store_true', help='不是交棒、也沒改約束文件，也照樣跑驗證器')
    c.add_argument('files', nargs='+')
    h = sub.add_parser('handoff')
    h.add_argument('--claim', required=True, help='本 session 開工時寫的完整身分；跟 origin 上的「工作中」不同就停')
    h.add_argument('-m', action='append', help='commit 訊息，可給多次，每個一段')
    h.add_argument('-F', action='append')
    h.add_argument('--edit', help='套用到 HANDOFF.md 的改法：檔名，或 - 表示 stdin')
    h.add_argument('--unchanged', action='store_true', help='逐欄核對過，HANDOFF.md 真的沒有要改的')
    h.add_argument('files', nargs='*')
    args = parser.parse_args()
    global rerun
    rerun = bool(os.environ.pop(SETTLED, None))
    lock = None
    # 只讀的接棒不用鎖；換過分支後重跑的那支，鎖還在叫它的那支手上。
    if not (args.cmd == 'takeover' and args.claim is None) and not rerun:
        lock = hold_folder()
        if lock is None:
            print('[lock] 停：同一個資料夾有另一支接棒、提交或交棒程式正在跑；沒有改任何東西，等它結束再重跑')
            return STOP
    try:
        return {'takeover': takeover, 'commit': commit, 'handoff': handoff}[args.cmd](args)
    except deploy_records.Stop as error:
        print('[deploy] 停：%s' % error)
        return STOP
    finally:
        if lock:
            lock.close()


if __name__ == '__main__':
    sys.exit(main())
