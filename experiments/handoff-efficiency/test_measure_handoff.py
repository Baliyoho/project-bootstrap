"""measure_handoff.py 怎麼切輪次、怎麼加總：用合成的對話紀錄，不讀真的紀錄。

跑法：python3 -X utf8 experiments/handoff-efficiency/test_measure_handoff.py
"""
import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import measure_handoff as m  # noqa: E402


def at(second):
    return '2026-12-11T04:%02d:%02d.000Z' % divmod(second, 60)


def user(second, content, **more):
    return dict({'type': 'user', 'timestamp': at(second), 'message': {'content': content}}, **more)


def reply(second, ident, read=100, new=10, output=5):
    return {'type': 'assistant', 'timestamp': at(second), 'message': {'id': ident, 'usage': {
        'input_tokens': 1, 'cache_creation_input_tokens': new, 'cache_read_input_tokens': read,
        'output_tokens': output}}}


RESULT = [{'type': 'tool_result', 'content': 'ok'}]


class KindTest(unittest.TestCase):
    def test_commands_and_mentions(self):
        for text, want in (('接棒', '接棒'), ('交棒', '交棒'), ('好，先交棒', '交棒'), (' 交棒。', '交棒'),
                           ('先查交棒那 26 秒', None), ('可以交棒嗎？', None), ('先量接棒效率', None),
                           ('優化交接棒', None), ('<note>接棒', None), ('', None),
                           ('這是一段超過二十個字而且剛好用那兩個字結尾的長訊息交棒', None)):
            self.assertEqual(m.kind(text), want, text)


class TurnsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = pathlib.Path(tmp.name)
        patch = mock.patch.object(m, 'transcript_dir', lambda: self.folder)
        patch.start()
        self.addCleanup(patch.stop)

    def put(self, name, rows, tail=''):
        (self.folder / (name + '.jsonl')).write_text(
            ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows) + tail, encoding='utf-8')

    def test_sums_one_turn_and_counts_each_response_once(self):
        self.put('aaaaaaaa', [user(0, '接棒'), reply(5, 'r1'), reply(6, 'r1'), user(7, RESULT),
                              user(8, [{'type': 'text', 'text': 'skill 內文'}], isMeta=True),
                              reply(20, 'r2', read=200, new=20, output=7),
                              user(30, '做下一項'), reply(40, 'r3')], tail='{broken\n')
        [row] = m.session_turns()
        self.assertEqual({k: row[k] for k in m.FIELDS},
                         {'responses': 2, 'read': 111 + 221, 'new': 30, 'output': 12, 'seconds': 20})
        self.assertEqual(row['kind'], '接棒')

    def test_notes_and_queued_messages_end_the_turn(self):
        for content, more in (('<task-notification>完成', {}), ('排隊送進來的訊息', {'isMeta': True})):
            self.put('aaaaaaaa', [user(0, '交棒'), reply(5, 'r1'), user(10, content, **more), reply(50, 'r2')])
            [row] = m.session_turns()
            self.assertEqual((row['responses'], row['seconds']), (1, 5))

    def test_turn_ended_by_a_hook_lasts_until_the_hook(self):
        stopped = {'type': 'attachment', 'timestamp': at(13), 'attachment': {'type': 'hook_stopped_continuation'}}
        for extra, seconds in (([stopped], 13), ([], 5)):      # 被使用者中斷的工具結果不算
            self.put('aaaaaaaa', [user(0, '交棒'), reply(5, 'r1'), user(12, RESULT), *extra])
            self.assertEqual([r['seconds'] for r in m.session_turns()], [seconds])

    def test_forked_copy_is_counted_once_keeping_the_fuller_one(self):
        rows = [user(0, '接棒'), reply(5, 'r1'), reply(9, 'r2')]
        self.put('aaaaaaaa', rows)
        self.put('bbbbbbbb', rows[:2])
        [row] = m.session_turns()
        self.assertEqual((row['session'], row['responses']), ('aaaaaaaa', 2))

    def test_date_window_and_turn_without_reply(self):
        self.put('aaaaaaaa', [user(0, '接棒'), reply(5, 'r1'), user(10, '交棒')])
        day = m.stamp(at(0)).astimezone().date().isoformat()
        self.assertEqual([r['kind'] for r in m.session_turns(day, day)], ['接棒'])
        self.assertEqual(m.session_turns(since='2026-12-13'), [])
        self.assertEqual(m.session_turns(until='2026-12-09'), [])


if __name__ == '__main__':
    unittest.main()
