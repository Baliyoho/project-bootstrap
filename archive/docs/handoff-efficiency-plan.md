# 接棒、交棒效率改進方案

> 暫存區文件，不是約束文件。基準在 [baseline.md](../../experiments/handoff-efficiency/baseline.md)。2026-12-10 使用者要求：可靠性至少保留 80%，接棒、交棒的時間與 token 都砍半。

## 目標與門檻

- **效率**：本 repo 真實接棒與交棒的中位數，跟[基準 A](../../experiments/handoff-efficiency/baseline.md#基準-a本-repo-真實的接棒與交棒主要基準) 比：
  - 總讀取與秒數都降到一半以下。
  - 新讀進與輸出也要降，但不設門檻。
- **可靠性**：「保留 80%」是以下兩件事（2026-12-10 使用者確認，Q76）：
  - 同一組 handoff-ab 情境的通過率不低於現值的 80%。
  - 原本 PASS 的損害類項目一項都不能變 FAIL。
  - 改動只影響本 repo、不影響部署包時，handoff-ab 測不到；改用驗證器本身的回歸測試（變異測試）守。

## 成本從哪來

細節在[基準 C](../../experiments/handoff-efficiency/baseline.md#基準-c一輪裡時間花在哪抽-3-次接棒3-次交棒的逐步時間軸)。三個來源：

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
2. **之後實際接棒、交棒各至少 3 輪**：跑 `measure_handoff.py sessions --since <第一步上線日>`，中位數跟基準 A 比，結果加在 [baseline.md](../../experiments/handoff-efficiency/baseline.md) 末尾新的一節。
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
- 2026-12-10：使用者確認可靠性門檻（Q76）並批准 handoff-ab 驗證批次，結果見下一節。
- 2026-12-10：使用者決定驗證器只在接棒、交棒與改到約束文件時跑（Q78，專用規則 7 改寫）。
  - 逐步時間軸（12-10 六輪）：接棒 85 秒裡驗證器兩次佔 52 秒；交棒 90 秒裡 commit 49 秒，是模型先自己跑一次 `--staged` 再由 `commit` 跑一次，照當時的專用規則 7 兩次都算必要。驗證器一次 22.7 秒，主線約 60 個 0.3–2 秒的小檢查，再拆沒把握。
  - `repo_handoff.py`：`commit` 自動決定跑不跑（`--verify` 強制）；`takeover --claim` 一次寫開工標記並 push、不再跑驗證器。預期接棒少一次驗證與約 4 次回話、交棒少一次驗證。
  - 效果：未驗證，跟第一步一起等真實接棒與交棒複測。
- 2026-12-10：驗證器改成多行程並行（不是規則改動）。
  - 剖析：主線 22 秒裡 20 秒在依序等 539 個子程序（`check_system.py` 117 次、bash 64 次、git 約 300 次），Python 本身的計算只有幾毫秒，所以 Cython、PyPy 幫不上；背景的測試套件單獨 18.5 秒。
  - 做法：`PLAN` 排程，每一步用自己那份骨架在另一個行程跑、照順序回放；測試套件按模組、類別或單一測試分到多個行程。同時跑的行程數預設核心數的一半（使用者要求不佔滿）。
  - 結果：22.2 → 15.4 秒，完整輸出跟改前逐行相同。剩下的瓶頸是 `step_sync_scope`（單獨 11.4 秒，一個有狀態的長情境），拆開大約再省 2 秒，風險較高，沒做。
  - 變異測試全套（改動未提交的工作樹）：`verify_mutants.py --jobs 2` 76 筆全部 killed（約 17 分鐘）、`project_bootstrap.mutants` 178 筆全部 killed（通過）。
  - 下一步的重新分層規劃在 [verifier-plan.md](verifier-layering-plan.md)，等使用者決定。
- 2026-12-10：拆開九輪接棒、交棒的逐步紀錄，成本在回話次數，不在驗證器（快速 1 秒）。使用者決定做三項（Q80）：
  - 專用規則 7 寫明接棒直接跑 `takeover`（它印 HANDOFF 全文）並附標題範例：接棒 5 → 3 次回話。
  - `tools/repo_handoff.py handoff`：核對標記、改回已交棒、填交接時間、驗證、提交、推送一次做完；repo-handoff-snapshot 食譜寫明合成三次呼叫。交棒 6–10 → 3–4 次回話。
  - `HANDOFF.md` 的 handoff-ab 操作細節搬到 `experiments/handoff-ab/README.md`，HANDOFF 10.1 → 8.8 KB。
  - 預估接棒讀取約 27 萬、交棒約 90–100 萬：未驗證，跟效率複測一起量。
- 2026-12-11：評估 [optimisation.md](handoff-efficiency-optimisation.md) 的 r1 Q，使用者只採用 Codex 改名工具名（Q81）：專用規則 7 寫明 Codex 桌面版用 `set_thread_title`，省掉接棒第一次只為找工具的回話（12-11 那輪約 2.4 萬 token、6 秒）。效果未驗證，看下一次真實 Codex 接棒。

## handoff-ab 驗證批次（2026-12-10 已跑）

使用者批准後跑了 24 格，結果在 [V4-RESULTS.md](../../experiments/handoff-ab/V4-RESULTS.md) 第十二批。

- **可靠性**：Claude 12／12、Codex 11／12，都過 Q76 的門檻；損害類項目沒有一項變 FAIL。
- **效率**：沒變省，兩個工具都多 5–12%。受測的小專案本來就很少來回，HANDOFF 也短，量不出 B1、B2 的效果。

## 等使用者決定

- 無。C（關 MCP 伺服器）使用者決定不做（Q77）。
