---
name: self-check
description: 使用者說「自檢」時才讀，不自動跑。以 docs/design/ 為標準檢查本 repo 與在暫存目錄實裝的部署骨架（check_system.py、verify_state.py），另找可合併、拆開、拿掉的檔；報告寫進 docs/check/checking-YYMMDD.md，只報告不修。Triggers on 自檢、設計自檢、合規檢查、文件合規、self-check。
---

# 設計自檢

## 什麼時候用

使用者在聊天中說「自檢」（或明確要求做一次設計合規檢查）時。不自動跑、不排程、不放進部署骨架；交棒、改規則或跑完驗證器都不算觸發。報告只列問題，不修：要修的項目由使用者看完報告再指派，改約束文件照 [AGENTS.md](../../../AGENTS.md) 專用規則 1。[為什麼](../../../docs/rationale.md#self-check)

## 步驟

1. **定基準**：讀 `docs/design/` 的目標、需求、設計原則、實施計畫（約束範圍照專用規則 1），再讀 `docs/history.md` 的決策紀錄、`docs/design/open-questions.md`、`AGENTS.md` 的例外與實施計畫「v4 生效時要一起做的事」。這些是後面排除誤報的依據。
2. **實裝骨架**：在暫存目錄（scratchpad 或 `mktemp -d`，不在本 repo 裡）跑 `python3 -X utf8 bootstrap.py --target <暫存目錄> --non-interactive`，在暫存目錄 `git add .`（暫存骨架不推送，不受共用規則 6 約束；本 repo 照舊逐檔加入），再在那裡跑 `python3 -X utf8 tools/check_system.py` 與 `python3 -X utf8 tools/verify_state.py`，記下 exit code 與輸出。剛部署的專案留著 `<部署後填>` 與 `NOT_CONFIGURED` 是預期狀態，不算已壞。
3. **逐項比對**：以需求逐項（項次＋ID）對照本 repo 文件與暫存骨架的實際檔案。每項判定只用共用規則 12 的三種：通過、未達成、未驗證；未達成再分「沒做完」（路線圖或實施計畫排在後面、已知待辦）與「已壞」（應已成立卻不成立）。
4. **找可合併、拆開、拿掉的檔**：每個候選寫證據（重複或空洞的段落）、引用者（`grep` 找連結與程式讀取點）、要跟著改的連結與程式，以及會不會改到部署雜湊（動 `src/kit/` 範本、`installer.py` 或 `sync_project.py` 合併函式就會，見 kit-change）。
5. **排除誤報後才列問題**：每筆問題列出前，確認它不是已宣告的例外、實施計畫「v4 生效時要一起做的事」與路線圖期 5 的項目、`docs/history.md` 已決的事、驗證器刻意比對的固定字串；並親自開檔看原文，不憑 grep 片段或記憶下判定。
6. **寫報告**：`docs/check/checking-YYMMDD.md`（日期用當天，同日第二份加 `-2`），段落照[文件指南](../../../docs/doc-guide.md#docscheck)：比對基準（含 commit 與部署內容雜湊）、已合規項、實質不合規、結構／用語偏離、已知過渡差異、未驗證範圍、建議處理順序與合併拆分候選。需要使用者決定的項目只在報告裡標出，正式登記待決事項等使用者看過再做。
7. **同步入口**：`ARCHITECTURE.md`「找什麼看哪份」的合規檢查列改寫成指向這份報告；跟報告同一個 commit 推上。

[為什麼](../../../docs/rationale.md#self-check)

## 坑

- `check_system.py` 只看已追蹤的檔：裝完沒 `git add` 會印「找不到 tracked markdown」並判未驗證，不是骨架壞了（2026-12-18 實跑確認）。暫存骨架也不要裝在本 repo 底下，免得報告或暫存檔被誤提交。[為什麼](../../../docs/rationale.md#self-check)
- 封存區 `archive/` 是冷區（專用規則 2）：舊的檢查報告在那裡，要參考先經使用者同意，不要自己開。[為什麼](../../../docs/rationale.md#doc-roles)
- 「沒做完」與「已壞」混在一起，下一棒會把排在期 5 的事當成故障去修，或把真的故障當成待辦擱著；兩者分開列。[為什麼](../../../docs/rationale.md#self-check)
- 同一類發現在兩份以上報告重複出現、又能用字串或結構機械判斷時，在報告的建議處理順序裡提議補進驗證器（照 verifier-change），不要每次自檢都人工再找一次。[為什麼](../../../docs/rationale.md#self-check)
- 會呼叫模型的檢查（例如找受測者實跑）不在自檢範圍；要做先照專用規則 8 請准。[為什麼](../../../docs/rationale.md#cost)

## 做完怎麼確認

報告檔存在、每筆判定只有通過／未達成／未驗證三種且附證據（檔名與行號或指令輸出）；`python3 -X utf8 tools/verify_bootstrap.py` 通過；本 repo 除了報告與 `ARCHITECTURE.md` 那一列沒有其他改動（`git status`）；暫存骨架留在暫存目錄，不提交。[為什麼](../../../docs/rationale.md#self-check)
