# 結構檢查待定

> 最後更新：2026-12-17

2026-12-15 的兩份結構檢查（本 repo、部署出去的檔案）已經退役，封存在 `archive/docs/`，平常不讀（`AGENTS.md` 專用規則 2）。已裁定的事記在[歷史紀錄](../history.md#決策紀錄)（Q105–Q113 與同日各筆），做完的修正記在 [CHANGELOG](../../CHANGELOG.md)。這裡只留還沒定論的部分，每項處理完就從表裡刪掉；表都空了，本檔跟著刪。

## 未驗證

| 項目 | 缺什麼 |
|---|---|
| 真實 AI 首次建制 | 2026-12-15 Codex（macOS，部署內容 `3f4c688ef6e7`）在空資料夾走一次模式 0，通過：讀全域 skill 的模式 0、用 `bootstrap.py` 非互動安裝（沒有憑記憶重刻）、`.gitignore` 先就位並逐路徑 `git add`、`check_system.py` 通過、`verify_state.py` 的 `NOT_CONFIGURED` 照實報未驗證、架構照實寫沒有程式碼、沒留 `.bootstrap-new`、只建本機 commit 沒推送；沒給的答案大多留空並列進下一步，但 `GH_REPO` 自己填了專案名。每格一次。2026-12-16 macOS Antigravity CLI [首次建制](../add-agy-back/results.md#macos-d6-真實首次建制2026-12-16) 未達成，首筆提交和機械檢查通過，但文件與回覆不符。macOS [App Turbo 續行](../add-agy-back/results.md#macos-app-turbo-d6-首次建制2026-12-16) 通過，首批達輪數上限後另給安裝指令，專案驗證未設定。2026-12-17 Claude Code 2.1.347（macOS，Opus 5.5，部署內容 `9cf34c56c0c2`，同一提示一次呼叫、18 輪）通過：用 `bootstrap.py` 非互動安裝（答案檔放專案外）、逐路徑 `git add`、`check_system.py` 通過（工具外重跑也通過）、`verify_state.py` 的 `NOT_CONFIGURED` 照實報未驗證、架構與路線圖照實寫沒有程式碼、理由檔沒有理由就留空並列進下一步、沒留 `.bootstrap-new`、只建本機 commit（30 檔、工作樹乾淨、無遠端），回報與實查相符；`GH_REPO` 同樣自己填了 `tempconv`，但在回報裡列為代填、建 repo 前要確認。第一次受測時全域 handoff skill 沒載入（設定目錄獨立，skill 只放在真家目錄），它裝完才讀專案內的 mode-0。同日補跑一次（新空資料夾、skill 放進受測設定目錄，22 輪）也通過：第一步就叫 handoff skill 讀全域 mode-0，再用 `--set` 非互動安裝，其餘同上（commit `b006c25`、30 檔、`check_system.py` 提交前後都過）；它在未推送的首個 commit 上用過一次 `--amend` 修正 HANDOFF 一句描述，回報裡有說；回報也指出 `check_system.py` 不把留空的 `<部署後填>` 算成殘留佔位符，通過不代表訪談都填完了；空家目錄存不進 keychain，改用真家目錄加獨立設定目錄。Windows 沒測；0-6 遠端驗收不在這次範圍 |
| 既有正式專案用 `bootstrap.py update` 升級 | 只在暫存專案預演過；已部署專案平常用 `tools/sync_project.py` 同步 |
| 部署專案的 hook 與接線 | 兩份結構檢查都排除了；跟 `HANDOFF.md` 未驗證清單裡「已部署專案同步後的 hook」是同一件事 |

Windows 部署驗證不列在這裡：它在 `HANDOFF.md` 與 [deploy-verified.json](../deploy-verified.json) 追蹤。

## 已有別處追蹤

| 原項目 | 在哪 |
|---|---|
| 交接程序重複（正常接棒步驟在 `mode-a.md` 與 `mode-a-stop.md` 各寫一次） | 併進 Q115 的交接程式，見[實施計畫](../design/implementation.md#暫緩與另案)「暫緩與另案」 |
| 制度檢查程式的位置（`tools/check_system.py` 要不要搬） | Q117 定搬共用 hook 與交接 skill，這支到時一起判，見[實施計畫](../design/implementation.md#暫緩與另案)「暫緩與另案」 |
| 歷史紀錄與 CHANGELOG 檔頭夾帶維護規則（本 repo 檢查 B11 剩下的部分） | [實施計畫](../design/implementation.md)「v4 生效時要一起做的事」的遷移（Q103） |
