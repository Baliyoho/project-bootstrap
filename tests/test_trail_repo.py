"""F6／F7／F8 on this repo's real documents (v4 since 2026-12-07, phase 1).

v3's decision book, plan and history are archived and no program reads them;
the routes, phases, deferrals and decision record now come from the v4
implementation plan and history file.

Kept apart from test_trail_sources so mutation runs, which copy only
experiments/, never depend on the repo's documents.
"""

from pathlib import Path
import unittest

from project_bootstrap.trail import check_decisions, check_roadmap, check_rules, rejected_routes, why
from project_bootstrap.trail_sources import (absences_from_architect, decisions_from_history,
                                          deferrals_from_plan, roadmap_from_plan,
                                          routes_from_history, rules_from_agents)

ROOT = Path(__file__).resolve().parents[1]
PLAN = 'docs/design/implementation.md'
ROADMAP = 'docs/roadmap.md'
HISTORY = 'docs/history.md'


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


class RepoTrailTests(unittest.TestCase):
    def test_abandoned_routes_are_findable_with_reason_and_date(self):
        # v4 F7: the history file's 放棄的路線, each with what was weighed, why and when.
        routes = routes_from_history(read(HISTORY))
        findings, by_id = check_decisions(routes)
        self.assertEqual(findings, [])
        self.assertGreaterEqual(len(routes), 1)
        self.assertEqual(len(rejected_routes(by_id)), len(routes))

    def test_roadmap_has_the_six_phases_and_an_open_one(self):
        # v4 F8: phases 0–5 (in the roadmap since 2026-12-07); phase 0 exited 2026-12-06, phase 1 is open.
        milestones = roadmap_from_plan(read(ROADMAP), {'phase-0': 'done', 'phase-1': 'active'})
        self.assertEqual([m['id'] for m in milestones], ['phase-%d' % n for n in range(6)])
        self.assertEqual(check_roadmap(milestones, []), [])

    def test_architect_declared_absences_each_have_reason_and_date(self):
        # 2026-11-10 first run: the CI bullet had no date; the git first-appearance date was added.
        decisions = absences_from_architect(read('ARCHITECTURE.md'))
        self.assertGreaterEqual(len(decisions), 3)
        self.assertEqual(check_decisions(decisions)[0], [])


    def test_every_agents_rule_walks_to_a_dated_reason(self):
        # 2026-11-10 first run: four sections had no date; git first-appearance dates were added.
        # 2026-11-17 (v3 Q40): the on-demand rules moved out of AGENTS; both files are the rule set.
        # 2026-11-18 (v3 Q48): they lived in docs/maintenance.md, the reasons in docs/rationale.md.
        # 2026-12-08 (Q66): the manual became the operation recipes under .claude/skills/.
        recipes = sorted((ROOT / '.claude' / 'skills').glob('*/*.md'))
        self.assertGreaterEqual(len(recipes), 5)
        rules, decisions = rules_from_agents(
            '\n'.join([read('AGENTS.md')] + [p.read_text(encoding='utf-8') for p in recipes]),
            read('docs/rationale.md'))
        self.assertGreaterEqual(len(rules), 20)
        findings, by_id = check_decisions(decisions)
        self.assertEqual(findings, [])
        self.assertEqual(check_rules(rules, by_id), [])
        cited = {r['decision'] for r in rules}
        self.assertEqual(sorted(set(by_id) - cited), [])
        self.assertTrue(all(why(r['id'], rules, by_id) for r in rules))


    def test_decision_record_is_dated_and_replacements_link_up(self):
        decisions = decisions_from_history(read(HISTORY))
        self.assertGreaterEqual(len(decisions), 90)
        self.assertEqual(check_decisions(decisions)[0], [])
        by_id = {d['id']: d for d in decisions}
        old = by_id['history:2026-11-23 進度另開一份']
        self.assertEqual(old['superseded_by'], 'history:2026-12-03 本 repo 文件組照 F53')
        self.assertEqual(by_id[old['superseded_by']]['supersedes'], old['id'])

    def test_plan_deferrals_each_carry_a_condition(self):
        decisions = deferrals_from_plan(read(PLAN), '2026-12-05')
        self.assertTrue(decisions, '讀不到「暫緩與另案」的任何一列')   # 做完的會刪掉，不寫死筆數
        self.assertEqual(check_decisions(decisions)[0], [])


if __name__ == '__main__':
    unittest.main()
