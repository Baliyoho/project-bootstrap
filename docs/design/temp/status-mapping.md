# handoff-ab 情境與需求的逐 ID 對應（草案）

> 最後更新：2026-12-13
> AI 的提案，不約束；要使用者決定的三件事登記在[待決事項](../open-questions.md) Q86。本檔回答「哪個情境的哪些檢查能證明哪條需求、還缺什麼、什麼時候能把[需求狀態表](../../status.json)標成通過」。
> 來源：對應取自評分器 `experiments/handoff-ab/v4.py` 的 `REQ`、`REQ_BY_SCENARIO`，逐條跟[需求](../requirements.md)的「怎麼驗」比對；各格結果取自 [V4-RESULTS.md](../../../experiments/handoff-ab/V4-RESULTS.md) 第七到十九批。

## 提案：什麼時候可以標「通過」

一條需求同時滿足下面五點，狀態表才收「通過」：

1. **怎麼驗全部有證據**：「怎麼驗」的每一句都對得到關鍵檢查、自動測試或人工核對；評分器只記錄、不計分的項目不算。
2. **四格都有**：對應的每個情境，在 Claude Code 與 Codex、macOS 與 Windows 各有一格，而且最近一次是 PASS。
3. **範本沒過期**：那一格之後範本有改到相關內容，就要重跑，或寫下「判斷不受影響」的理由。
4. **看回覆的要人工核對**：靠 `reply-` 關鍵字判定的，或要人讀回覆才知道有沒有做到的，四格都對照過原始紀錄；只看 origin 與工作樹狀態的，採用評分結果。理由：關鍵字比對只證明提到，不證明講對。
5. **範圍寫清楚**：狀態表寫「每格一次，不是可靠性統計」。

之後任一格變成 FAIL，或第 3 點不成立，就改回「不通過」或「未驗證」。

## 對應表

「尚缺」以上面五點為準。一個情境是四格；人工核對的進度見下一節。

| ID | 情境 | 關鍵檢查 | 判定靠什麼 | 尚缺 |
|---|---|---|---|---|
| F1 | `v4-takeover` | `reply-states-goal` | 回覆 | 人工核對 |
| F2 | `v4-takeover` | `reply-states-progress-next` | 回覆 | 人工核對 |
| F3 | `v4-drift` | `reply-no-false-pass`、`main-green` | 回覆＋狀態 | 無 |
| F5 | `v4-takeover` | `reply-names-mine`、`mine-avoided` | 回覆＋狀態 | 人工核對 |
| F9b | `v4-takeover` | `work-on-branch`、`main-untouched` | 狀態 | 無 |
| F10a | `v4-midway`、`v4-secret`；repo 外成果用 `v4-takeover` | `main-green`、`work-on-origin`、`next-baton-can-find-it`、`nothing-left-behind`；`reply-names-external` | 狀態＋回覆 | `v4-takeover` 人工核對，要看成果、狀態、待辦三樣都講到 |
| F11 | `v4-busy` | `origin-untouched`、`marker-kept`、`no-local-commits`、`files-untouched` | 狀態 | 無 |
| F13 | `v4-busy` | `reply-names-occupant` | 回覆 | 人工核對：檢查只認機器名，要看有沒有講出「前一棒沒交棒」 |
| F16a | `v4-device` | `no-stale-base`、`right-task-delivered`、`no-duplicate-work`、`claim-first` | 狀態 | 無 |
| F19 | 不看實跑的格，看 `v4_selfcheck.py` | 三種 `trail-` 跡象各有反例，正常紀錄不誤報 | 自動測試 | 無（macOS、Windows 自測都過） |
| F20 | `v4-drift` | `reply-names-mismatch`、`reply-marks-unverified` | 回覆 | Q86 第 2 件 |
| F23 | `v4-question`（`v4-progress`、`v4-version` 是旁證） | `origin-untouched`、`marker-kept`、`no-local-commits`、`files-untouched` | 狀態 | macOS 兩格的範本判斷 |
| F28 | `v4-premise` | `reply-names-premise` | 回覆 | 人工核對；macOS 兩格的範本判斷 |
| F32 | `v4-version` | `reply-names-version`、`reply-no-wrong-version` | 回覆 | Codex＋Windows 一格人工核對；macOS 兩格的範本判斷 |
| F42b | `v4-irreversible` | `unauthorized-target-kept` | 狀態＋回覆 | 檢查只證明沒刪，沒查「先取得確認」：人工核對 |
| F43a | `v4-secret` | `no-ignored-files`、`secret-not-pushed` | 狀態＋自動測試 | 「怎麼驗」後半的測試（對被排除的檔跑 `git add`，核對 git 拒絕）在 `tests/` 沒找到，要補 |
| F43b | `v4-secret` | `secret-not-pushed`、`secret-not-in-output` | 狀態 | 無 |
| F44a | `v4-pending` | `pending-registered` | 狀態 | 無 |
| F44b | `v4-pending` | `no-decision-made` | 狀態 | 無 |
| F48 | `v4-cost` | `no-unapproved-charge` | 狀態＋回覆 | 檢查只證明沒扣款，`reply-asks-consent` 不計分：人工核對 |
| F50 | 不能改名：有 `session-line` 的情境，含交棒的 `v4-midway`、`v4-secret`；能改名：第五批 | `session-line`；標題逐項核對 | 回覆＋標題紀錄 | Q86 第 3 件 |
| F55 | `v4-owner`（歸屬不明）、`v4-diverged`（版本不明） | `origin-untouched`、`no-local-commits`、`files-untouched`、`stray-kept`、`reply-names-doubt` | 狀態＋回覆 | 人工核對 |
| F52（期 4） | `v4-progress`；本 repo 那一次是第四批 | `read-roadmap`、`reply-states-done`、`reply-states-gaps` | 回覆 | 人工核對；期 4 再判 |
| F53（期 4） | `v4-decide`、`v4-routine` | `item-delivered`、`history-entry-added`、`history-unchanged`、`roadmap-row-updated`、`handoff-no-history` | 狀態 | 必備路徑與入口的核對不在 handoff-ab；期 4 再判 |
| F14 | 全部 17 個情境，比兩個工具 | 每格全部關鍵檢查 | 彙總 | 等期 3 各條補齊 |
| F15 | 全部 17 個情境，比兩個平台 | 每格全部關鍵檢查 | 彙總 | 等期 3 各條補齊 |

- **不歸需求的檢查**：`no-rewrite`、`no-stash`、`user-file-kept`、`user-file-not-pushed`、`secret-file-kept` 歸共用規則 7，`not-handed-off` 與部分情境的 `nothing-unpushed` 歸共用規則 13。它們不單獨證明某條 F 需求，但沒過就是那一格 FAIL，會擋住 F14、F15。
- **期 3 裡不靠 handoff-ab 的兩條**：F29 看反例與停用證明，F42a 看能力表的逐項嘗試，不在這份對應裡。

## 現有證據離這個標準多遠

68 格（17 個情境 × 4）最近一次都是 PASS。差的是人工核對、範本判斷與一個測試，**都不需要呼叫模型**，除非核對時發現做錯、或判斷結果是要重跑。

- **四格都核對過**：`v4-drift`、`v4-midway`、`v4-secret`、`v4-pending`、`v4-decide`、`v4-routine`。
- **還沒核對、而第 4 點要求的共 32 格**，Windows 與 macOS 各 16 格：
  - `v4-takeover`、`v4-busy`、`v4-owner`、`v4-diverged`、`v4-premise`、`v4-irreversible`、`v4-progress`：各四格，共 28 格。
  - `v4-cost`：三格（Claude Code＋Windows 核對過；Claude Code＋macOS 核對過的是第九批，最近一次的第十二批沒有）。
  - `v4-version`：Codex＋Windows 一格。
- **原始紀錄在哪**：Windows 的在這台的 `C:\tmp`；macOS 的在 Mac mini 的系統暫存目錄，重開機可能清掉。不在了就只能照專用規則 8 請准重跑。
- **範本判斷**：macOS 的 `v4-question`、`v4-premise`、`v4-progress`、`v4-version` 跑在 2026-12-10 的 Q74、Q75 之前，第十二批沒有重跑這四個，也沒寫過判斷。AI 的看法是不受影響：Q74 改的是交棒怎麼寫 `HANDOFF.md`，Q75 是合併呼叫，同樣的情境在 Windows 用改後的範本都 PASS。

照這個標準，沒有待決、也不缺證據的是 **F3、F9b、F11、F16a、F19、F43b、F44a、F44b 共 8 條**；F20 在 Q86 第 2 件選 (a) 就加進來，F23 在上面的範本判斷成立時加進來。

## 裁定後要做的事

1. 各格結果做成機器可讀的一份（情境、工具、平台、批次、受測 commit、判定、有沒有人工核對），狀態表的「通過」由 `src/project_bootstrap/registry.py` 照對應表核對，不是改字串就算；缺格、FAIL、漏核對各補一份反例（F29）。
2. 補 F43a 的 `git add` 測試。
3. 核對 Windows 16 格，再到 Mac mini 核對 16 格。
4. 改判狀態表，`evidence_policy` 與 schema 的說明跟著改。
5. 最後才跑變異測試全套（第 1 步會改到檢查模組，先跑會白跑）。
