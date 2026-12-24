#!/usr/bin/env python3
"""量接棒、交棒的時間與 token，給效率改進方案當基準與複測用。

只讀本機紀錄、只印數字，不複製紀錄內容。

  python3 -X utf8 experiments/handoff-efficiency/measure_handoff.py sessions [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--list]
  python3 -X utf8 experiments/handoff-efficiency/measure_handoff.py verifier [--runs N]
  python3 -X utf8 experiments/handoff-efficiency/measure_handoff.py ab RUNS_DIR [RUNS_DIR ...]

sessions：讀 Claude Code 存在家目錄的本 repo 對話紀錄，找要求接棒或交棒的使用者訊息（短於 20 字、不是問句，
以逗號句號切開後有一段以「接棒」或「交棒」結尾，例如「交棒」「好，先交棒」；「先查交棒那 26 秒」不算），
算到下一則進來的訊息為止（使用者訊息、背景工作通知、分叉附註都算；工具結果與載入的 skill 內文不算）。
同一輪出現在幾個檔（續聊或分叉會複製前面的紀錄）只算一次，取回話數最多的那份。每一輪的數字：
  回話數    帶 usage 的模型回應數（同一個 message id 只算一次）
  總讀取    每次回應的 input + cache 建立 + cache 讀取 的加總（每回話都重讀整段對話，所以會累加）
  新讀進    cache 建立的加總（第一次讀進的內容）
  輸出      output token 加總
  秒        從使用者訊息到最後一次模型回應的時間；由 hook 結束的那一輪（Q150 的交棒）算到 hook 結束，才含推送
verifier：照 HANDOFF 的驗證指令計時跑驗證器。
ab：讀 experiments/handoff-ab 的受測紀錄（run.py 的 stream.jsonl、codex_run.py 的 codex-events.jsonl）。
"""
import argparse
import datetime as dt
import json
import pathlib
import re
import statistics
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]


def stamp(text):
    return dt.datetime.fromisoformat(text.replace('Z', '+00:00'))


def transcript_dir():
    return pathlib.Path.home() / '.claude' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', str(ROOT))


def kind(text):
    text = text.strip()
    if not text or text.startswith('<') or len(text) >= 20 or '?' in text or '？' in text:
        return None
    for clause in re.split(r'[，,。；;！!、\s]+', text):
        if clause.endswith('交棒'):
            return '交棒'
        if clause.endswith('接棒') and not clause.endswith('交接棒'):
            return '接棒'
    return None


def incoming(row):
    """這一列是不是進來的訊息（開始新的一輪模型回應）；回傳使用者打的字，不是就回 None。
    工具結果、載入的 skill 內文與圖片（isMeta 的清單）不算；排隊送進來的訊息（isMeta 的字串）算；
    系統附註（< 開頭的段）不算使用者打的字。"""
    if row.get('type') != 'user' or not row.get('timestamp'):
        return None
    content = (row.get('message') or {}).get('content')
    if row.get('isMeta') and not isinstance(content, str):
        return None
    if isinstance(content, str):
        pieces = [content]
    elif isinstance(content, list):
        if any(isinstance(x, dict) and x.get('type') == 'tool_result' for x in content):
            return None
        pieces = [x.get('text', '') for x in content if isinstance(x, dict) and x.get('type') == 'text']
    else:
        return None
    return ' '.join(p.strip() for p in pieces if not p.strip().startswith('<'))


def hook_ended(row):
    return (row.get('attachment') or {}).get('type') == 'hook_stopped_continuation' and bool(row.get('timestamp'))


def session_turns(since=None, until=None):
    # 續聊或分叉的 session 會把前面的紀錄複製到新檔，同一輪會出現好幾次；分叉的那份可能只複製到一半，
    # 所以同一個開始時間只留回話數最多的那份。
    best = {}
    for path in sorted(transcript_dir().glob('*.jsonl')):
        rows = []
        with path.open(encoding='utf-8') as source:
            for line in source:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        prompts = [(i, r, text) for i, r in enumerate(rows) for text in [incoming(r)] if text is not None]
        for j, (i, r, text) in enumerate(prompts):
            label = kind(text)
            if not label:
                continue
            start = stamp(r['timestamp'])
            day = start.astimezone().date().isoformat()
            if (since and day < since) or (until and day > until):
                continue
            end = prompts[j + 1][0] if j + 1 < len(prompts) else len(rows)
            usage = {}
            for row in rows[i:end]:
                message = row.get('message') or {}
                if row.get('type') == 'assistant' and isinstance(message.get('usage'), dict):
                    usage[message.get('id')] = (row['timestamp'], message['usage'])
            if not usage:
                continue
            parts = [u for _, u in usage.values()]
            last = max([stamp(t) for t, _ in usage.values()]
                       + [stamp(row['timestamp']) for row in rows[i:end] if hook_ended(row)])
            key = (label, r['timestamp'])
            if key in best and best[key]['responses'] >= len(parts):
                continue
            best[key] = ({
                'kind': label, 'session': path.stem[:8], 'start': start.astimezone().strftime('%m-%d %H:%M'),
                'responses': len(parts),
                'read': sum(u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0)
                            + u.get('cache_read_input_tokens', 0) for u in parts),
                'new': sum(u.get('cache_creation_input_tokens', 0) for u in parts),
                'output': sum(u.get('output_tokens', 0) for u in parts),
                'seconds': round((last - start).total_seconds()),
            })
    return sorted(best.values(), key=lambda r: (r['session'], r['start']))


FIELDS = ('responses', 'read', 'new', 'output', 'seconds')


def summary(rows):
    for label in ('接棒', '交棒'):
        group = [r for r in rows if r['kind'] == label]
        if not group:
            print(f'{label}：沒有紀錄')
            continue
        parts = []
        for field in FIELDS:
            values = [r[field] for r in group]
            parts.append(f'{field} 中位數 {statistics.median(values):,.0f}（{min(values):,}–{max(values):,}）')
        print(f'{label} {len(group)} 輪：' + '；'.join(parts))


def cmd_sessions(args):
    rows = session_turns(args.since, args.until)
    if args.list:
        print('kind|session|start|' + '|'.join(FIELDS))
        for r in rows:
            print('|'.join(str(r[k]) for k in ('kind', 'session', 'start', *FIELDS)))
    summary(rows)


def cmd_verifier(args):
    times = []
    for _ in range(args.runs):
        began = time.monotonic()
        done = subprocess.run([sys.executable, '-X', 'utf8', 'tools/verify_bootstrap.py', '--quiet'],
                              cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        times.append(time.monotonic() - began)
        print(f'exit {done.returncode}，{times[-1]:.1f} 秒，輸出 {len(done.stdout.encode())} 位元組')
    print(f'中位數 {statistics.median(times):.1f} 秒')


def cmd_ab(args):
    print('tool|scenario|seconds|turns|read|cached|output')
    for folder in args.dirs:
        for run in sorted(pathlib.Path(folder).iterdir()):
            if run.name.startswith('invalid'):
                continue
            stream, events = run / 'stream.jsonl', run / 'codex-events.jsonl'
            if stream.exists():
                result = None
                for line in stream.read_text(encoding='utf-8').splitlines():
                    if line.strip():
                        row = json.loads(line)
                        if row.get('type') == 'result':
                            result = row
                if result:
                    u = result['usage']
                    read = u['input_tokens'] + u['cache_creation_input_tokens'] + u['cache_read_input_tokens']
                    print(f"Claude|{run.name}|{result['duration_ms'] / 1000:.0f}|{result['num_turns']}|"
                          f"{read}|{u['cache_read_input_tokens']}|{u['output_tokens']}")
            elif events.exists():
                usage, commands = None, 0
                for line in events.read_text(encoding='utf-8').splitlines():
                    row = json.loads(line)
                    if row.get('type') == 'turn.completed':
                        usage = row['usage']
                    if row.get('type') == 'item.completed' and row['item'].get('type') == 'command_execution':
                        commands += 1
                if usage:
                    # Codex 的事件沒有時間戳，秒數用起點檔到事件檔的修改時間差估。
                    seconds = events.stat().st_mtime - (run / 'prompt-input.json').stat().st_mtime
                    print(f"Codex|{run.name}|{seconds:.0f}|{commands}|{usage['input_tokens']}|"
                          f"{usage['cached_input_tokens']}|{usage['output_tokens']}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('sessions')
    s.add_argument('--since')
    s.add_argument('--until')
    s.add_argument('--list', action='store_true')
    v = sub.add_parser('verifier')
    v.add_argument('--runs', type=int, default=3)
    a = sub.add_parser('ab')
    a.add_argument('dirs', nargs='+')
    args = parser.parse_args()
    {'sessions': cmd_sessions, 'verifier': cmd_verifier, 'ab': cmd_ab}[args.cmd](args)


if __name__ == '__main__':
    main()
