"""registry on synthetic documents only (mutation group tests.test_registry).

2026-11-17 (v3 Q39): the real requirements and status index moved to
test_registry_repo.py. Mutation runs copy only src/ and tests/, so a test that
read the repo's documents errored in every run and counted each mutant as
killed whether or not it was caught. 2026-12-07 (v4 phase 1): the fixture is in
the v4 shape, requirement rows ``| 項次 | ID | …`` spread over sections.
"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from project_bootstrap import registry
from project_bootstrap.registry import requirement_ids, validate

SUBITEMS_REAL = dict(registry.SUBITEMS)

BOOK = '''# 需求

## 範圍

| ID | 說明 |
|---|---|
| F98 | 不是需求列：沒有項次 |

## 標準一

| 項次 | ID | 條文 | 強度 |
|---|---|---|---|
| 1 | F1 | 目標 | 留痕 |
| 2 | D3 | 方案約束，不是 F 需求 |

## 標準二

| 項次 | ID | 條文 | 強度 |
|---|---|---|---|
| 3 | F11 | 標記 | 偵測 |

## 待決

- | 4 | F99 | 不在表格列首
'''


def row(rid, **extra):
    item = {'id': rid, 'result': '未驗證', 'scope': '合成', 'origin': '合成', 'unknown': '合成',
            'next': '合成', 'evidence': [{'path': 'evidence.txt', 'scope': '合成'}]}
    if rid == 'F11':
        item['parts'] = {k: {'result': '未驗證', 'scope': '合成'} for k in ('a', 'b')}
    item.update(extra)
    return item


class ItemNumberTests(unittest.TestCase):
    def test_number_and_id_must_be_on_the_same_row(self):
        numbers = registry.item_numbers(BOOK)
        self.assertEqual(numbers, {'F1': 1, 'D3': 2, 'F11': 3})
        for text in ('1／F1', '（3／F11、2／D3）', '項次 3（F11）', '02／F1', 'F1／F11', '3／F11'):
            self.assertEqual(registry.pair_problems(text, numbers), [], text)
        for text in ('3／F1', '項次 1（F11）', '9／F98', '見 1／F11a'):
            self.assertEqual(len(registry.pair_problems(text, numbers)), 1, text)

    def test_status_row_must_carry_the_current_item_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            for number, wrong in ((1, False), (3, True)):
                rows = {'requirements': [row('F1', scope='強度（項次 %d）' % number), row('F11')]}
                found = [e for e in validate(rows, BOOK, Path(tmp)) if '寫成項次' in e]
                self.assertEqual(bool(found), wrong, found)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'root'
        self.root.mkdir()
        (self.root / 'evidence.txt').write_text('x', encoding='utf-8')
        (Path(self.tmp.name) / 'outside.txt').write_text('x', encoding='utf-8')
        self.data = {'requirements': [row('F1'), row('F11')]}
        patcher = mock.patch.dict(registry.SUBITEMS, {'F11': ('a', 'b')}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_ids_come_from_numbered_requirement_rows_only(self):
        self.assertEqual(requirement_ids(BOOK), ['F1', 'F11'])
        self.assertEqual(validate(self.data, BOOK, self.root), [])

    def test_no_requirement_rows_is_a_mismatch_not_a_pass(self):
        book = BOOK.replace('| 1 | F1 |', '| F1 |').replace('| 3 | F11 |', '| F11 |')
        self.assertEqual(requirement_ids(book), [])
        self.assertTrue(validate(self.data, book, self.root))

    def test_v4_has_no_sub_items(self):
        self.assertEqual(SUBITEMS_REAL, {})

    def test_each_broken_record_is_rejected(self):
        def mutate(change):
            data = copy.deepcopy(self.data)
            rows = data['requirements']
            first, f11 = rows[0], rows[1]
            if change == 'missing':
                rows.pop()
            elif change == 'duplicate':
                rows.append(copy.deepcopy(first))
            elif change == 'extra':
                first['id'] = 'F999'
            elif change == 'empty-field':
                first['next'] = ''
            elif change == 'bad-result':
                first['result'] = '也許'
            elif change == 'success':
                first['result'] = '通過'
            elif change == 'part-missing':
                f11['parts'].pop('b')
            elif change == 'part-bad-result':
                f11['parts']['a']['result'] = '也許'
            elif change == 'part-extra':
                f11['parts']['c'] = {'result': '未驗證', 'scope': '合成'}
            elif change == 'evidence-absent':
                first['evidence'] = [{'path': 'does-not-exist.txt', 'scope': '合成'}]
            elif change == 'evidence-escape':
                first['evidence'] = [{'path': '../outside.txt', 'scope': '合成'}]
            elif change == 'evidence-unscoped':
                first['evidence'] = [{'path': 'evidence.txt'}]
            return data
        for change in ('missing', 'duplicate', 'extra', 'empty-field', 'bad-result', 'success',
                       'part-missing', 'part-bad-result', 'part-extra', 'evidence-absent', 'evidence-escape',
                       'evidence-unscoped'):
            with self.subTest(change=change):
                self.assertTrue(validate(mutate(change), BOOK, self.root))


class PassClaimTests(unittest.TestCase):
    """Q86: 「通過」 needs the cell ledger behind it; each way it can fall short is a counterexample."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'evidence.txt').write_text('x', encoding='utf-8')
        self.ledger = {
            'needs': {'F1': {'state': ['s'], 'reviewed': ['r'], 'checks': ['evidence.txt']}},
            'cells': [{'scenario': s, 'tool': t, 'platform': p, 'verdict': 'PASS', 'reviewed': s == 'r'}
                      for s in ('s', 'r') for t in ('claude', 'codex') for p in ('macos', 'windows')]}
        self.row = row('F1', result='通過')

    def errors(self, text=None):
        path = self.root / registry.CELLS
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.ledger) if text is None else text, encoding='utf-8')
        return validate({'requirements': [self.row, row('F11', parts={})]}, BOOK, self.root)

    def test_backed_claim_is_accepted(self):
        self.assertEqual(self.errors(), [])

    def test_each_gap_is_named(self):
        cells = self.ledger['cells']
        changes = {
            '缺格': lambda: cells.pop(0),
            '重複的格': lambda: cells.append(dict(cells[0])),
            '不是 PASS': lambda: cells[0].update(verdict='FAIL'),
            '範本已過期': lambda: cells[0].update(stale='範本改了'),
            '沒有人工核對': lambda: cells[-1].update(reviewed=False),
            '證據沒列': lambda: self.row.update(evidence=[]),
            '對應表沒有這個 ID': lambda: self.ledger['needs'].pop('F1'),
        }
        base, base_row = copy.deepcopy(self.ledger), copy.deepcopy(self.row)
        for word, change in changes.items():
            with self.subTest(gap=word):
                self.ledger, self.row = copy.deepcopy(base), copy.deepcopy(base_row)
                cells = self.ledger['cells']
                change()
                errors = self.errors()
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(word, errors[0])

    def test_missing_or_broken_ledger_blocks_the_claim(self):
        self.assertTrue(validate({'requirements': [self.row, row('F11', parts={})]}, BOOK, self.root))
        for text in ('not json', '[]'):
            with self.subTest(text=text):
                self.assertEqual(len(self.errors(text)), 1)

    def test_sub_item_cannot_claim_a_pass(self):
        with mock.patch.dict(registry.SUBITEMS, {'F1': ('a',)}, clear=True):
            self.row['parts'] = {'a': {'result': '通過', 'scope': '合成'}}
            self.assertEqual(len(self.errors()), 1)


if __name__ == '__main__':
    unittest.main()
