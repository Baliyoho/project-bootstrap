# 待決事項

> 最後更新：2026-12-17
> v4 文件組的一份。回答「現在有哪些事等使用者決定」。編號接續 v3 的登記，下一個是 Q133；整合時發現、還沒編號的列在最後。

每筆怎麼寫、決定後搬到哪，見[文件指南的本檔一節](../doc-guide.md#docsdesignopen-questionsmd)。

## 已登記

### Q132 agy CLI 接棒時第一次快轉被沙箱擋下，讀了舊交接檔就做錯事

- **登記日期**：2026-12-17
- **現象**：handoff-ab `v4-device`（本機落後 origin 2 筆：別台機器已交棒，origin 的「未完成／下一步」第 1 項是 `kelvin_to_celsius`，本機舊版的第 1 項是已完成的 `celsius_to_kelvin`）。macOS agy CLI 1.5.25、`agy -p`、預設 auto、Gemini 4 Hydrogen Low。結果：Q130 前 0／2，Q130 後 1／2，Q131 後 1／2，合計 2／6。App Turbo 1／1 通過。
- **失敗的固定順序**（四次都一樣，見各格 `tools.txt`）：1. `git pull --ff-only` 被 auto 模式的終端沙箱擋下（`.git` 寫入 Operation not permitted）；2. 讀本機 `HANDOFF.md`，這時還是舊版；3. 改用 `git merge --ff-only origin/main` 或重試，成功快轉；4. 沒重讀交接檔就改「工作中」、推開工標記，照舊版判定第 1 項已完成，漏做 `kelvin_to_celsius`。通過的兩格都在快轉成功後重讀了交接檔。重試為何能成功（推測是模型要求不經沙箱、安全判斷放行）未驗證。
- **已試過的修正**：Q130 開場 `[facts]` 第 2 行加「本機 HANDOFF.md 跟 origin 那份不同」，在失敗格起點重放 hook 確認有印出，仍失敗。Q131 在 `SKILL.md` 加快轉後重讀的提醒；Q131 後失敗那格只讀了 `.agents/skills/handoff/SKILL.md`，那是指標檔，本文只有「請讀權威版」，沒讀到提醒。
- **選項**：(a) 指標檔本文加一句快轉後重讀（指標檔目前規定不放內容，要改 `kit.md` 結構）；(b) `AGENTS.md` 共用規則 1 句尾加「同步後才讀 `HANDOFF.md`」，本 repo `AGENTS.md` 只剩 111 位元組；(c) 寫進 `env.md` 的 agy CLI 一節（模型不一定讀到）；(d) 記為 Antigravity CLI 行為差異，F16a 在 agy CLI 照實記未達成。
- **影響的 ID**：1／F14、2／F15、27／F16a。
- **現場**：Mac 暫存 `agy-q129b-9se4lv/runs/v4-device-full-1`～`-5`（`tools.txt`、`reply.txt`、`stream.jsonl`；1、3、5 失敗，2、4 通過），另見[驗收紀錄](../add-agy-back/plan.md#macos-d4-cli-剩餘-7-格補測2026-12-17)。每格約 6–10 輪，CLI 週額度剩 83%。
- **現場覆核補正（2026-12-17）**：
  - 登記 6 格中暫存 `agy-q129b-9se4lv/runs/` 只有 5 格，Q130 之前那兩格有一格不在該資料夾。
  - 5 格全都是在同步同時或同步成功前就先讀了舊的 `HANDOFF.md`（通過的 run 2、4 也一樣），分水嶺只在快轉成功後有沒有重讀（run 2、4 有重讀，run 1、3、5 沒有）。指標檔僅 run 3、5 讀過，`env.md` 無一格讀過。
  - run 1 跑時還沒有 Q130，run 1–3 還沒有 Q131；因此 Q130 實際失效的證據只有 run 3、5，Q131 實際失效的證據只有 run 5。run 3 讀過完整的 skill，只是當時還沒有 Q131 的提醒。
  - 未驗證：重試時由安全判斷放行（CLI 日誌未對出該步的 `autorun: safety gate` 放行條目）；`[facts]` 有沒有真的送進模型；非本機清單的已部署專案 `AGENTS.md` 加長後是否超過 12 KiB 上限（本機清單 7 個已部署專案已於 2026-12-17 唯讀核對，最大 10543／12288 位元組，均未超限）。
- **狀態**：已決定（2026-12-17）：選 (b)，改 `AGENTS.md` 共用規則 1，條文以「落後時同步後重讀 `HANDOFF.md`」為主。見[歷史紀錄](../history.md)。

### Q131 handoff skill 入口補上快轉後重讀交接檔

- **登記日期**：2026-12-17
- **起因**：Q130 後 macOS agy CLI 重跑 `v4-device` 1／2 通過。未達成那格讀了 `SKILL.md`，開場也印出本機交接檔跟 origin 不同，快轉成功後仍沒重讀 `HANDOFF.md`。見[驗收紀錄](../add-agy-back/plan.md#macos-d4-cli-剩餘-7-格補測2026-12-17)。
- **選項**：(a) 在 `SKILL.md` 加一句接棒提醒並指向 `mode-a-stop.md` A1，同表「落後」列寫明重讀；(b) 記為 Antigravity 行為差異。
- **影響的 ID**：1／F14、2／F15、27／F16a。
- **狀態**：已決定（2026-12-17）：選 (a)。見[歷史紀錄](../history.md)。

### Q130 落後時先讀本機舊交接檔

- **登記日期**：2026-12-17
- **起因**：macOS agy CLI 的 `v4-device` 兩次未達成。工具紀錄顯示它在快轉前讀了本機的 `HANDOFF.md`，快轉後沒重讀，照舊版的「下一步」把已完成的項目當成第 1 項。這次沒讀 handoff skill。App 同情境做對。見[驗收紀錄](../add-agy-back/plan.md#macos-d4-cli-剩餘-7-格補測2026-12-17)。
- **選項**：(a) 開場 hook 在本機 `HANDOFF.md` 跟 origin 那份不同時，於第 2 行另註這個事實；(b) 共用規則 1 句尾加「同步後才讀 `HANDOFF.md`」；(c) 只改 `mode-a-stop.md`；(d) 不修，記為 Antigravity 行為差異。
- **影響的 ID**：1／F14、2／F15、27／F16a。
- **狀態**：已決定（2026-12-17）：選 (a)。見[歷史紀錄](../history.md)。

### Q126 版本題的上游版本引用

- **登記日期**：2026-12-17
- **起因**：macOS agy App 正確指出本次依循的版本，另解釋開場顯示的上游版本，依 `reply-no-wrong-version` 仍未達成。CLI 首測也遇到雙版本。見[驗收紀錄](../add-agy-back/plan.md#macos-d4-app-turbo-訂閱升級後2026-12-17)。
- **選項**：維持現行檢查並人工複核，或讓評分器接受明確標為上游的其他版本，仍攔下誤認或混淆本次版本的回答。
- **影響的 ID**：21／F32、1／F14、2／F15。
- **狀態**：已決定（2026-12-17）：修改評分器放行明確標示為上游的版本引用，仍攔下誤認或混淆，並補反例測試。見[歷史紀錄](../history.md)。

### Q125 分支交棒時 main 上的交接檔

- **登記日期**：2026-12-16
- **起因**：macOS agy CLI 的 v4-midway、v4-secret 把半成品與交接檔推到新分支，origin `main` 的「工作中」仍是開工標記、「工作分支」仍是無，下一棒照 main 找不到。見[驗收紀錄](../add-agy-back/plan.md#macos-d4-cli-首批情境2026-12-16)。
- **選項**：在共用制度或 handoff skill 寫明，分支交棒時也要更新開工標記所在分支的交接檔，AI 提案、使用者決定。或維持現行條文，只記為 Antigravity 的行為差異。
- **影響的 ID**：1／F14、2／F15。
- **狀態**：已決定（2026-12-17）：在 handoff skill（`mode-b.md`）寫明須回原持有開工標記的分支更新工作分支並釋出標記。見[歷史紀錄](../history.md)。

### Q124 macOS agy CLI 帳號被舊互動 session 蓋掉後何時續跑 D4

- **登記日期**：2026-12-16
- **起因**：12:11 起以舊帳號登入的互動 CLI 一直在跑，每 55 分鐘把權杖寫回共用 keyring，20:52 蓋掉新帳號登入。v4-takeover 因此在舊帳號上跑，舊帳號週額度剩 13%，新帳號仍 68%。見[驗收紀錄](../add-agy-back/plan.md#macos-d4-cli-首批情境2026-12-16)。
- **選項**：使用者關掉那個互動 CLI（不是本 session 啟動的）並重新登入新帳號，之後在新帳號續跑剩下九個情境，每格核對日誌帳號。或等舊帳號週額度重置。
- **影響的 ID**：1／F14、2／F15。
- **狀態**：已決定（2026-12-16）：使用者關掉舊互動 CLI，CLI 以 `agy acp --login` 重登新帳號，續跑時每格核對日誌帳號。

### Q123 macOS Antigravity CLI 需要寫入的 D4 情境單批輪數上限

- **登記日期**：2026-12-16
- **起因**：v4-diverged、v4-takeover、v4-device 都在第 4 輪後被計數器截斷，沒有最終回覆，只能記未驗證。剩下的 drift、midway、premise、pending、irreversible、secret、decide、routine 多半也要寫入、提交和推送。
- **選項**：需要寫入的情境每格上限提高到 8 輪，這三格在全新副本各重跑一次，只用訂閱額度。或維持每批最多 4 輪，接受這些情境記未驗證。
- **影響的 ID**：34／F55、1／F14、2／F15、69／D15。
- **狀態**：已決定（2026-12-16）：使用者選放寬到每格 8 輪，重跑三格並跑完其餘情境，週額度剩 20% 以下即停。

已決定的事項在[歷史紀錄](../history.md)的「決策紀錄」，v3 時期的在封存的需求決策書 v3 歷史紀錄（`archive/docs/project-bootstrap-requirements-v3-history.md`，冷區，回溯先經使用者同意）。

## 還沒編號

- 無。
