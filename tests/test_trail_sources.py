"""F6／F7／F8 adapters on synthetic documents shaped like the real (v4) ones."""

import unittest

from project_bootstrap.trail import (check_decisions, check_roadmap, check_rules,
                                  rejected_routes, why)
from project_bootstrap.trail_sources import (absences_from_architect, decisions_from_history,
                                          deferrals_from_plan, roadmap_from_plan,
                                          routes_from_history, rules_from_agents)

PLAN = '''# 實施計畫

## 分期與退出條件

| 期 | 做什麼 | 實作 | 退出條件 |
|---|---|---|---|
| 0 盤點 | 對照現況 | 全部 | 每項有判定 |
| 1 接力核心 | 切換約束文件 | I1 | 測試通過 |
| 合計 | 全部 | 無 | 無 |
| 3 | 沒寫期名 | I3 | 不算一期 |
| 2 跨工具 | 三欄 | 少一格 |

### 過渡期間

| 期 | 不是 | 分期 | 表 |
|---|---|---|---|
| 9 別的 | x | y | z |

## 暫緩與另案

| 項目 | 牽涉的 ID | 狀態與條件 |
|---|---|---|
| 原子 claim | F12 | 另案，未排期 |
| 驗證分層 | F22 |  |
| 壞列 | 只有兩格 |

## 之後

| 不屬於暫緩 | F1 | 別節 |
|---|---|---|
| x | y | z |
'''


class SourceTests(unittest.TestCase):
    def test_phase_table_gives_milestones_and_ignores_other_tables(self):
        milestones = roadmap_from_plan(PLAN, {'phase-1': 'active'})
        self.assertEqual([(m['id'], m['goal'], m['exit'], m['status']) for m in milestones],
                         [('phase-0', '對照現況', '每項有判定', 'planned'),
                          ('phase-1', '切換約束文件', '測試通過', 'active')])
        self.assertEqual(check_roadmap(milestones, []), [])
        self.assertEqual(check_roadmap(roadmap_from_plan('# 空\n', {}), []),
                         [('roadmap', 'no-open-milestone')])

    def test_deferral_rows_are_routes_not_taken_and_missing_condition_is_reported(self):
        decisions = deferrals_from_plan(PLAN, '2026-12-05')
        self.assertEqual(decisions[0], {'id': 'plan-deferral-1', 'title': '原子 claim',
                                        'status': 'rejected', 'date': '2026-12-05',
                                        'baseline': '實施計畫「暫緩與另案」',
                                        'rationale': '另案，未排期'})
        self.assertEqual(len(decisions), 2)
        findings, by_id = check_decisions(decisions)
        self.assertEqual(findings, [('plan-deferral-2', 'decision-missing-rationale')])
        self.assertEqual(len(rejected_routes(by_id)), 2)
        self.assertEqual(deferrals_from_plan('# 空\n', 'd'), [])


HISTORY = '''# 歷史紀錄

## 決策紀錄

- **2026-11-23 甲方案**（已取代 → 2026-12-03 乙方案）：先做甲。出處：使用者。
- **2026-12-03 乙方案**：改做乙。出處：使用者。
- **2026-12-04 丙方案**（r1 A 項次 9）：補丙。
- **2026-12-05 丁方案**（已取代 → 2026-12-09 不存在）：做丁。
- **2026-12-06 空的**：
- **沒有日期的一筆**：不算。
  - **2026-12-07 巢狀**：不是頂層。

## 放棄的路線

- **保留舊分期**：2026-11-01 提出，沿用估算；代價是對不上。否決：2026-11-17 使用者選「不算數」。
- **另一條**：沒寫日期也沒寫原因以外的東西。

## 之後

- **2026-12-08 別節**：不屬於決策紀錄，也不是放棄的路線。
'''


class HistoryTests(unittest.TestCase):
    def test_decision_bullets_carry_date_title_and_rationale(self):
        decisions = decisions_from_history(HISTORY)
        self.assertEqual([d['id'] for d in decisions],
                         ['history:2026-11-23 甲方案', 'history:2026-12-03 乙方案',
                          'history:2026-12-04 丙方案', 'history:2026-12-05 丁方案',
                          'history:2026-12-06 空的'])
        self.assertEqual(decisions[2], {'id': 'history:2026-12-04 丙方案', 'title': '丙方案',
                                        'status': 'accepted', 'date': '2026-12-04',
                                        'baseline': '歷史紀錄「決策紀錄」', 'rationale': '補丙。'})

    def test_replacement_links_up_and_a_dangling_one_is_reported(self):
        decisions = decisions_from_history(HISTORY)
        by_id = {d['id']: d for d in decisions}
        self.assertEqual((by_id['history:2026-11-23 甲方案']['status'],
                          by_id['history:2026-11-23 甲方案']['superseded_by']),
                         ('superseded', 'history:2026-12-03 乙方案'))
        self.assertEqual(by_id['history:2026-12-03 乙方案']['supersedes'], 'history:2026-11-23 甲方案')
        self.assertEqual(by_id['history:2026-11-23 甲方案']['rationale'], '先做甲。出處：使用者。')
        findings, _ = check_decisions(decisions)
        self.assertEqual(sorted(findings), [('history:2026-12-05 丁方案', 'superseded-without-successor'),
                                            ('history:2026-12-06 空的', 'decision-missing-rationale')])
        self.assertEqual(decisions_from_history('# 沒有這節\n'), [])

    def test_abandoned_routes_carry_reason_and_last_date(self):
        routes = routes_from_history(HISTORY)
        self.assertEqual(routes[0], {'id': 'route-1', 'title': '保留舊分期', 'status': 'rejected',
                                     'date': '2026-11-17', 'baseline': '歷史紀錄「放棄的路線」',
                                     'rationale': '2026-11-01 提出，沿用估算；代價是對不上。否決：2026-11-17 使用者選「不算數」。'})
        findings, by_id = check_decisions(routes)
        self.assertEqual(findings, [('route-2', 'decision-date-invalid')])
        self.assertEqual(len(rejected_routes(by_id)), 2)
        self.assertEqual(routes_from_history('# 沒有這節\n'), [])


ARCHITECTURE = '''# ARCHITECTURE

## 這個 repo 刻意沒有的東西

> 宣告（2026-11-06）：不裝下面三項。

- **沒有 skill（2026-10-29 評估）。** 它是來源；2026-10-30 再確認。
- **跨機器標記：2026-10-30 補上了。** 不是減項。
- **`hook.sh`：2026-10-30 決定不裝，2026-11-01 重新評估仍不裝。** 攔不住已知故障。
- **沒有 CI。** 驗證是一個指令。
  - **沒有巢狀項。** 不是頂層。
- **沒有理由的一條（2026-11-02）。**

## 下一節

- **沒有別節的東西（2026-11-03）。** 不屬於這節。
'''


class ArchitectAbsenceTests(unittest.TestCase):
    def test_absence_bullets_become_decisions_and_gaps_are_reported(self):
        decisions = absences_from_architect(ARCHITECTURE)
        self.assertEqual([(d['title'][:6], d['date']) for d in decisions],
                         [('沒有 ski', '2026-10-29'), ('`hook.', '2026-11-01'),
                          ('沒有 CI。', ''), ('沒有理由的一', '2026-11-02')])
        self.assertEqual(decisions[0]['rationale'], '它是來源；2026-10-30 再確認。')
        self.assertEqual({d['baseline'] for d in decisions}, {'ARCHITECTURE「這個 repo 刻意沒有的東西」'})
        findings, _ = check_decisions(decisions)
        self.assertEqual(sorted(findings), [('architect-absent-3', 'decision-date-invalid'),
                                            ('architect-absent-4', 'decision-missing-rationale')])

    def test_date_falls_back_to_the_first_in_the_bullet_and_missing_section_yields_nothing(self):
        decisions = absences_from_architect(ARCHITECTURE.replace('**沒有 CI。** 驗證',
                                                              '**沒有 CI。** 2026-09-13 起驗證'))
        self.assertEqual(decisions[2]['date'], '2026-09-13')
        self.assertEqual(absences_from_architect('# 無\n\n- **沒有 x（2026-01-01）。** y\n'), [])


class AgentsRuleTests(unittest.TestCase):
    AGENTS = (
        '- **規則一。** [為什麼](docs/rationale.md#one)\n'
        '- **規則二。** [為什麼](rationale.md#two)\n'
        '- 食譜裡的規則 [為什麼](../../../docs/rationale.md#two)\n'
        '- **連到不存在的段落。** [為什麼](docs/rationale.md#gone)\n'
        '- 舊檔名不算 [為什麼](AGENTS-reasons.md#one)\n'
        '- 一般連結不算 [說明](README.md#one)\n')
    REASONS = (
        '# 理由\n\n> 最後更新：2026-11-10\n\n'
        '<a id="one"></a>\n\n## 規則一\n\n2026-11-02 改；最早 2026-10-30 踩到。\n\n'
        '<a id="two"></a>\n\n## 規則二\n\n沒有寫日期的理由；行內寫 `<a id="inline"></a>` 不算新段落。\n')

    def test_each_why_link_is_a_rule_and_each_section_a_decision(self):
        rules, decisions = rules_from_agents(self.AGENTS, self.REASONS)
        self.assertEqual(rules, [{'id': 'agents#one', 'decision': 'reasons#one'},
                                 {'id': 'agents#two', 'decision': 'reasons#two'},
                                 {'id': 'agents#two', 'decision': 'reasons#two'},
                                 {'id': 'agents#gone', 'decision': 'reasons#gone'}])
        self.assertEqual(decisions[0], {
            'id': 'reasons#one', 'title': '規則一', 'status': 'accepted',
            'date': '2026-10-30', 'baseline': 'docs/rationale.md',
            'rationale': '2026-11-02 改；最早 2026-10-30 踩到。'})
        self.assertEqual([d['id'] for d in decisions], ['reasons#one', 'reasons#two'])

    def test_missing_date_and_missing_section_are_reported(self):
        rules, decisions = rules_from_agents(self.AGENTS, self.REASONS)
        findings, by_id = check_decisions(decisions)
        self.assertEqual(findings, [('reasons#two', 'decision-date-invalid')])
        self.assertEqual(check_rules(rules, by_id), [('agents#gone', 'rule-without-decision')])
        self.assertEqual(why('agents#one', rules, by_id)[0]['rationale'],
                         '2026-11-02 改；最早 2026-10-30 踩到。')

    def test_section_without_heading_or_body_is_reported(self):
        rules, decisions = rules_from_agents('', '<a id="bare"></a>\n\n')
        self.assertEqual(rules, [])
        findings, _ = check_decisions(decisions)
        self.assertEqual(sorted(findings), [('reasons#bare', 'decision-date-invalid'),
                                            ('reasons#bare', 'decision-missing-rationale'),
                                            ('reasons#bare', 'decision-missing-title')])


if __name__ == '__main__':
    unittest.main()
