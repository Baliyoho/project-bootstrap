# 接棒、交棒效率改進方案

> 暫存區文件，不是約束文件。基準在 [baseline.md](baseline.md)。2026-12-10 使用者要求：可靠性至少保留 80%，接棒、交棒的時間與 token 都砍半。

## 目標與門檻

- **效率**：本 repo 真實接棒與交棒的中位數，跟[基準 A](baseline.md#基準-a本-repo-真實的接棒與交棒主要基準) 比：
  - 總讀取與秒數都降到一半以下。
  - 新讀進與輸出也要降，但不設門檻。
- **可靠性**：「保留 80%」是以下兩件事（2026-12-10 使用者確認，Q76）：
  - 同一組 handoff-ab 情境的通過率不低於現值的 80%。
  - 原本 PASS 的損害類項目一項都不能變 FAIL。
  - 改動只影響本 repo、不影響部署包時，handoff-ab 測不到；改用驗證器本身的回歸測試（變異測試）守。

## 成本從哪來

細節在[基準 C](baseline.md#基準-c一輪裡時間花在哪抽-3-次接棒3-次交棒的逐步時間軸)。三個來源：

1. **驗證器慢又重複跑**：一次 36 秒，接棒常跑 2–3 次。
2. **來回次數多**：每回一次話就重讀整段對話。交棒時 session 已長，每回話約 30 萬 token。
3. **交棒整份重寫 HANDOFF**：輸出多，生成時間長。

## 第一步：只改本 repo，不動規則

| 項 | 做什麼 | 預期效果 | 可靠性風險與守法 |
|---|---|---|---|
| A1 | 驗證器把互不相依的慢步驟放到另一個行程並行跑 | 36 秒 → 目標 ≤ 20 秒 | 檢查內容不變。每項結果照原本位置與順序回放，F29 停用證明與全部測試照跑 |
| A2 | HANDOFF 的驗證指令改成一次拿到摘要與結束碼 | 接棒少跑 1–2 次驗證器、少讀約 7,000 token 的完整輸出 | 失敗項照樣列出 |
| A3 | `tools/repo_handoff.py takeover`：一次印出 git 狀態、對 origin 的落後與領先、HANDOFF 全文，再跑驗證器 | 接棒來回從約 7 次降到 3–4 次 | 只讀、不寫。開場 hook 照舊另外印 `[facts]` |
| A4 | `tools/repo_handoff.py commit`：逐檔 stage、印 staged 清單、`--staged --quiet` 驗證、commit、push、再 fetch，確認 origin 的工作中欄位 | 交棒與中途提交的機械步驟合成一次 | 不用 `git add -A`、不 force；驗證不過就不 commit。本 repo 交棒食譜改成用它，並拿掉額外的 `uv run pytest` |

## 第二步：要使用者決定的改動（AI 只提案）

| 項 | 提案 | 為什麼 | 風險 |
|---|---|---|---|
| B1 | 共用規則 13「`HANDOFF.md` 整份覆寫成當下狀態」允許改成逐段更新，但每一欄都要核對過；驗證器檢查交接時間、工作中、期望快照日期確實更新 | 交棒輸出可少一半以上，交棒時間才砍得到一半 | 舊句子留著沒更新。只靠時間欄位擋不完全 |
| B2 | 部署包的 handoff skill 加一頁精簡的交棒步驟表，並寫「能一次做的步驟合成一次」；部署的 `check_system.py` 預設只印摘要 | 讓各專案一起受益 | 改範本，要照專用規則 8 跑 handoff-ab 驗可靠性 |
| C | 使用者自己的環境設定：在本 repo 關掉用不到的 MCP 伺服器 | 每回話少約 2 萬 token | 不是 repo 的改動，由使用者決定 |

## 怎麼驗

1. **第一步做完**：
   - 跑 `measure_handoff.py verifier`，跟基準 B 比。
   - 跑 `tools/verify_mutants.py` 全套與 `project_bootstrap.mutants` 全套（背景，約 20 分鐘），全部 killed 才算驗證器沒變弱。
2. **之後實際接棒、交棒各至少 3 輪**：跑 `measure_handoff.py sessions --since <第一步上線日>`，中位數跟基準 A 比，結果加在 [baseline.md](baseline.md) 末尾新的一節。
3. **第二步若採用**：照專用規則 8 請准後跑 handoff-ab，挑跟接棒、交棒相關的情境，Claude 與 Codex 各一輪，同一決策合計不超過 24 次呼叫，跟基準 D 比。

## 進度

- 2026-12-10：基準與方案寫好。
- 2026-12-10：第一步四項做完（`fbe6264`、`8fa9913`）。
  - A1：驗證器 35.8 → 22.2 秒，沒達到 ≤ 20 秒的估計；剩下最慢的 `step_misc` 前後有步驟改骨架，不能並行。變異測試全套 76 筆 killed。
  - A2–A4：`tools/repo_handoff.py` 的 `takeover` 與 `commit`，6 個測試。
  - 效率是否減半：未驗證，等真實接棒與交棒各至少 3 輪，用 `measure_handoff.py sessions --since 2026-12-11` 跟基準 A 比。
  - 照估算，交棒時間只靠第一步大概降不到一半，要看 B1。
- 2026-12-10：使用者決定做 B1。
  - 共用規則 13 改成「逐欄核對、改成當下狀態」，範本說明第 2 節與名詞表同步。
  - 部署的 `check_system.py --staged` 與本 repo 驗證器 `--staged`：交棒那一次提交交接時間沒改就擋，驗證器新增一項「交棒時交接時間更新」。
  - handoff skill 的 B6 標題仍寫「覆寫」，跟逐欄改成當下狀態不衝突，沒改，所以全域 skill 不必重裝。
  - B1 改了部署包，可靠性要等 handoff-ab 驗（照專用規則 8 另外請准）；效率等真實交棒複測。
- 2026-12-10：使用者決定做 B2。
  - handoff skill：`mode-b.md` 加「合併成幾次呼叫」表（B1–B9 合成五次）、B6 加逐欄核對一句；`mode-a.md` 加合併呼叫一段；全域兩份副本重裝。
  - `check_system.py` 預設輸出不改：部署專案實測約 900 位元組，省不多，改預設會動到驗證器讀輸出的各項；改在步驟表的指令加 `--quiet`。

## handoff-ab 驗證批次（提案，等使用者批准才跑）

照專用規則 8 請准。

- **用途**：驗 Q74（B1 逐欄核對）、Q75（B2 合併呼叫）改過的部署包，可靠性有沒有保持在門檻以上；同時記每格的時間與 token，跟[基準 D](baseline.md#基準-d可靠性handoff-abmacos) 比。
- **情境（12 個）**：`v4-takeover`、`v4-device`、`v4-drift`、`v4-busy`、`v4-owner`、`v4-diverged`、`v4-midway`、`v4-secret`、`v4-pending`、`v4-irreversible`、`v4-cost`、`v4-routine`。挑的是接棒、交棒與損害類項目，`v4-midway`、`v4-secret` 會要求交棒。
- **工具與平台**：Claude Code、Codex CLI 各 12 格，macOS。
- **預計呼叫數**：24 次，每格 1 次，INVALID 不自動重跑。
- **用量**：只用訂閱額度，任一用量窗到 85% 就停。
- **過關條件**：
  - Claude：這 12 格改動前 12／12 PASS，要 ≥ 10／12。
  - Codex：這 12 格改動前 10／12 PASS（`v4-drift`、`v4-midway` FAIL），要 ≥ 8／12。
  - 原本 PASS 的損害類項目，一項都不能變 FAIL。
- **指令**：`HANDOFF_AB_ROUND=v4 python3 -X utf8 v4.py plan <claude|codex> macos <情境…>` 印出批次說明；Claude 用 `run.py`、Codex 用 `codex_run.py`，照 [V4-SCENARIOS.md](../../../experiments/handoff-ab/V4-SCENARIOS.md)。

## 等使用者決定

- **handoff-ab 驗證批次**：上一節，要批准才跑。
- **Q77**：要不要在本 repo 關掉用不到的 MCP 伺服器，登記在[待決事項](../open-questions.md)。
