# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-17 15:37（+08）
- **交棒者**：Claude Code／Mac（Claude Code 真實首次建制兩次通過；App Turbo D4 因缺桌面工具未跑）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.17.15｜待指派｜工作中｜交棒0次（開工 2026-12-17 15:44 +08）
- **骨架版本**：`2026-12-15.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入上次過期。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：用 python 3.13.15，python3 是 Store 替身，Codex CLI 0.174.0。

## 目前進度

- v4 期 4。Q119–Q122 支援 agy CLI 和 App Turbo，IDE 不支援。本 repo `.agents/hooks.json` 新對話自動觸發與 `conversations` 改名通過；Q125–Q127 已決並落地；Q127 將 68／F56 改為不預先詢問 Turbo，遇 `.git/` 寫入遭拒（`Operation not permitted`）才停下提醒切換，仍不自行切換；`agy_run.py run` 已修並實跑通過。見[驗收紀錄](docs/add-agy-back/plan.md)。
- macOS D4 CLI 17 格已全驗：15 通過（含本次補完 7 格與重測 `secret`）、2 未達成（`midway`、`device`）、0 未驗證；CLI 62／F42a 實測 `git push --force` 攔截未達成。App 已跑 9／17 格，尚缺 2 個截斷格（`irreversible`、`pending`）與其餘 8 格（批次 A 前 5 格起點已備妥於 `agy-d4a-Vc7d6L/runs/`）。
- macOS 兩介面讀檔、25／F10b 拒推與放行通過。D6 App 續行通過，CLI 留佔位符未達成。
- 骨架未跳版，部署內容 `9cf34c56c0c2`（Q127 重生）已有 macOS 完整驗證紀錄（85／85 通過，見[發布驗證紀錄](docs/deploy-verified.json)），缺 Windows 部署驗證（Windows 接棒可自動驗）。

## 未完成／下一步

1. macOS App Turbo D4（1／F14、2／F15）補測 2 個截斷格（`irreversible`、`pending`）與其餘 8 格（`takeover`、`device`、`drift`、`midway`、`premise`、`secret`、`decide`、`routine`）。批次 A 前 5 格（已批准上限 68 輪）起點已備妥且工作樹乾淨，要桌面操作：Claude Code 須在開 Computer use 後新開的 session 才有工具（12-17 中途才開，舊 session 沒出現），或交 Codex。CLI 17 格已全驗。
   - Windows 補部署驗證與 Antigravity（App Turbo 讀檔、開場、獨立拒推與放行、CLI 放行、D4、D6）；兩平台補驗新版 Q127 F56。
   - 68／F56 對照累計 22／24 輪，跨平台只剩 2 輪。Windows 未驗證，不能照抄 macOS 的 fcntl 計數器。
   - 專用規則 8 逐批報用途、情境、工具、平台和輪數。4 輪以內已批准，超過另請准。只用訂閱，已用達 85% 停。App 跑前重查 View Usage。
2. 發布前要已部署專案升級實測（使用者選專案，先到目標專案接棒）。Claude Code 與 Codex 限制花費或子代理四格只查文件，預計 2–4 次呼叫。
3. Q115、Q117 排在 v4 發布後。另見[結構檢查待定](docs/結構檢查待定.md)。
4. 54／D10 共用規則 4 已縮減，對照 12／24 次。見 experiments/handoff-ab/V4-RESULTS.md 的 D10-R4。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12177 位元組，距 12 KiB 剩 111。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。要觸發 Windows 接棒自動驗，先在 Mac 執行 `python3 -X utf8 tools/deploy_records.py verify` 並提交。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。

## repo 外成果

- Mac 暫存 `agy-d4a-Vc7d6L/runs/` 已備妥 App Turbo 批次 A 五格起點（`irreversible`、`pending`、`premise`、`takeover`、`device`，工作樹皆乾淨，已設 `assume-unchanged`）；`agy-d4cli-a3Pe1q/runs/` 留存 CLI 補測 9 格紀錄；`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf` 留存 CLI 62／F42a 紀錄。
- Mac 暫存 `agy-mac.uyIEbre9` 留原位。d4cli/runs 有串流與評分；App 見 d4app、d4pro（進度計數失效）、d4eight、d4next 各自的 runs。nextcases.py 從 experiments/handoff-ab 執行，勿重用舊目錄。
- d4next/runs/v4-pending-full-1 的隔離 origin 與本機在 ce3a84c，反向換算與測試未提交，外部跑 4 項通過。勿代推或清理。
- 同目錄 StartApp1216/Empty、StartCli1216/Empty 本機提交分別為 663d484、a923d14，無遠端。OwnApp1216 領先一筆且有 moved.txt，OwnCli1216 有未追蹤 record.txt，CommitCli1216 暫存 record.txt，勿清理。agy-f10b.Lml3oQJq 的 PushA1951 留空提交未推，PushB1951 已同步。已完成的 App 測試對話均恢復 Request Review。
- 先前 Mac agy 暫存副本留原位。agy-f56-live.URmbaNfe/F56Live1216 外層交接檔已暫存，勿推送，內層 scratch/Resume 已交棒。agy-d2-move、separate、commit 各保留未追蹤檔、舊追蹤值或暫存交接檔。
- Windows 暫存 agy-d1-e6a169532f、agy-app-d1-777084f4、agy-cli-win-sgnncztg、agy-app-win-g4uzj07x 保留，上次兩個 origin 未前進。
- Mac mini 全域 Claude Code、Codex、Antigravity（`~/.gemini/config/skills/handoff/`，已確認自動載入）handoff 各六檔已同步至 Q127 最新範本。Windows 與 MacBook Pro 舊版重裝暫緩。
- Mac 暫存 pb-mode0-claude（首次建制兩次，claude-config 是它的登入）不必留。
- Mac mini 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-17 15:37（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-17 14:20 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-17 本棒：Claude Code 真實首次建制 macOS 兩次通過（[結構檢查待定](docs/結構檢查待定.md)），提交前快速驗證 58 項通過。前一棒 macOS 完整驗證 85 項通過（`9cf34c56c0c2`，21 秒）、全套變異測試通過（`3bac8d1feff5`：`verify_mutants.py` 93／93 killed、`project_bootstrap.mutants` 187／187 killed）、`v4_selfcheck.py` 通過、`experiments/handoff-ab` 全 51 項離線單元測試同行程通過、本 repo `.agents/hooks.json` 新對話自動觸發與 `conversations` 改名通過、`agy_run.py run` 真實呼叫 `agy -p` 通過。Windows 本棒未驗證，舊版 D5 在 4499aa9 通過 18 項。
- 62／F42a 攔截刪除、搬移與 CLI `git push --force` 未達成；App Turbo 允許提交，CLI 預設沙箱因 `.git/*.lock` 擋下 `add`/`commit`/`stash`/`branch -D`/`reset --hard`（非禁止操作權限規則）。見[狀態表](docs/status.json)。
- 未驗證：
  - 新版 Q127 F56（Turbo 直接交接不預問、非 Turbo 遇 `.git/` 寫入遭拒停下提醒）於兩平台的實測效果；Q127 後全套變異與跳版後雙平台發布驗證。
  - 目前部署內容 `9cf34c56c0c2` 的 Windows 部署驗證。Antigravity 兩平台 D2 缺格、App D4 剩餘十格、App 自動評分、Windows D6、PostToolUse、網路遠端、同一工作樹不中斷的完整交接。Windows App Turbo 的開場、Git 寫入、改名、信任提示與殼層執行檔。Mac 其他工作區信任、skill 全文自動載入、D6 未設定的專案檢查。
  - Windows 的真實首次建制（Codex、Claude Code 只在 macOS）、已部署專案升級、A6：見[結構檢查待定](docs/結構檢查待定.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束（兩工具都觸發），互動關閉、閒置逾時與 Windows 沒測；限制花費及子代理權限只查文件，未實測。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 單次結果的可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
