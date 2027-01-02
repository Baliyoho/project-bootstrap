#!/usr/bin/env python3
"""假的 ccd_session_mgmt：只有改名工具，把收到的名稱記下來。真的那個只有桌面 App 有（oneturn.py 用）。

hook 擋下的改名不會走到這裡，所以紀錄檔裡有的就是真的改成功的。
"""
import json
import sys

TOOL = {'name': 'set_session_title', 'description': 'Rename a CCD session — another session, or this one ("self").',
        'inputSchema': {'type': 'object', 'required': ['session_id', 'title'],
                        'properties': {'session_id': {'type': 'string'}, 'title': {'type': 'string'}}}}


def main():
    for line in sys.stdin:
        asked = json.loads(line)
        if 'id' not in asked:
            continue
        method, given = asked.get('method'), asked.get('params') or {}
        if method == 'initialize':
            result = {'protocolVersion': given.get('protocolVersion'), 'capabilities': {'tools': {}},
                      'serverInfo': {'name': 'ccd_session_mgmt', 'version': '0'}}
        elif method == 'tools/list':
            result = {'tools': [TOOL]}
        elif method == 'tools/call':
            title = (given.get('arguments') or {}).get('title', '')
            with open(sys.argv[1], 'a', encoding='utf-8', newline='\n') as fh:
                fh.write(title + '\n')
            result = {'content': [{'type': 'text', 'text': 'Renamed this session to "%s".' % title}]}
        else:
            result = {}
        print(json.dumps({'jsonrpc': '2.0', 'id': asked['id'], 'result': result}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
