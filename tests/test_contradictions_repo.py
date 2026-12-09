"""F45 on this repo's own documents: the declared table must find nothing.

Kept apart from test_contradictions so mutation runs, which copy only
experiments/, never depend on the repo's documents.
"""

from pathlib import Path
import unittest

from project_bootstrap.contradictions import REPO_CONFIG, REPO_DOCS, check, read_docs

ROOT = Path(__file__).resolve().parents[1]


class RepoDocumentTests(unittest.TestCase):
    def test_repo_documents_have_no_declared_contradiction(self):
        result = check(read_docs(ROOT, REPO_DOCS), REPO_CONFIG)
        self.assertEqual((result['findings'], result['unknown']), ([], []))
        self.assertEqual(result['overall'], '未發現')

    def test_each_repo_rule_catches_its_reverse_sentence_in_the_real_documents(self):
        reverse = {'core-priority': ('README.md', '兩者衝突以協定為準。'),
                   'requirement-count': ('AGENTS.md', '決策書列出 50 個穩定需求 ID。'),
                   'busy-marker-not-lock': ('README.md', '「工作中」標記是一把互斥鎖。'),
                   'marker-equals-version': ('AGENTS.md', '標記跟版本行不保證同號。'),
                   'version-is-release': ('src/kit/', '改到範本就要跳 VERSION。')}
        self.assertEqual(set(reverse), {rule['id'] for rule in REPO_CONFIG['rules']})
        for rule, (doc, sentence) in reverse.items():
            docs = read_docs(ROOT, REPO_DOCS)
            docs[doc] += '\n\n## 注入\n\n' + sentence + '\n'
            with self.subTest(rule=rule):
                found = check(docs, REPO_CONFIG)['findings']
                self.assertIn((rule, doc, 'reverse-rule'),
                              {(f['rule'], f.get('doc'), f['code']) for f in found})

    def test_v4_states_no_count_but_a_wrong_one_is_caught(self):
        # 2026-12-07 (v4 phase 1): v3 is archived; v4 does not restate the count, so
        # no document must carry it, and one that states a wrong count is still found.
        book = 'docs/design/requirements.md'
        docs = read_docs(ROOT, REPO_DOCS)
        self.assertEqual(check(docs, REPO_CONFIG)['unknown'], [])
        docs[book] += '\n\n## 注入\n\n本檔共 51 條需求。\n'
        found = check(docs, REPO_CONFIG)['findings']
        self.assertIn(('requirement-count', book, 'reverse-rule'),
                      {(f['rule'], f.get('doc'), f['code']) for f in found})

    def test_v4_registry_reads_heading_entries(self):
        # The open-questions file lists each question under its own heading.
        docs = read_docs(ROOT, REPO_DOCS)
        # 不依賴當下有沒有待決題：自己在「已登記」一節造一題 Q98（2026-12-09 Q65、Q67、Q69 都定了以後，一題都沒有）。
        book = 'docs/design/open-questions.md'
        docs[book] = docs[book].replace('## 已登記\n', '## 已登記\n\n### Q98 測試用的待決題\n\n- **狀態**：待使用者決定\n', 1)
        head = '## 懸置事項（AI 勿自行處理）\n\n'
        before, _, after = docs['HANDOFF.md'].partition(head)
        rest = after.split('\n## ', 1)
        tail = '\n## ' + rest[1] if len(rest) == 2 else ''
        docs['HANDOFF.md'] = before + head + '- Q98：等使用者看。\n' + tail
        self.assertIn('- Q98：等使用者看。', docs['HANDOFF.md'])
        self.assertEqual(check(docs, REPO_CONFIG)['findings'], [])
        docs['HANDOFF.md'] = docs['HANDOFF.md'].replace('- Q98：等使用者看。', '- Q99：沒登記。')
        self.assertIn('pending-unregistered', {f['code'] for f in check(docs, REPO_CONFIG)['findings']})

if __name__ == '__main__':
    unittest.main()
