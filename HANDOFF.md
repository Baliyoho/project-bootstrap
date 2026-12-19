# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-19 11:10（+08）
- **交棒者**：Antigravity／Windows（`2026-12-18.2` 雜湊 `97eb155832c1` Windows `--deployed` 未達成：1 項失敗入檔 `docs/deploy-verified.json`，待 macOS 修測試 CRLF 與 hook 撞鎖改進）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已於 2026-12-18 正式發布（`v2026-12-18`）並生效，期 0–5 全部退出；現在做期 5 退出後排定的 Q115（通用交接程式）與 Q117（工具中立目錄），同一輪做、一起發布。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`fix/handoff-stage`（`2026-12-18.2` 修補，雙平台驗證後併 main）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.19.11｜修CRLF與撞鎖｜工作中｜交棒0次（開工 2026-12-19 11:12 +08）
- **骨架版本**：`2026-12-18.3`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- **v4 與 `v2026-12-18.1` 已發布**：`v2026-12-18`（`3cac425`）期 5 退出；`q115-q117` 已併入 `main` 並發布 `v2026-12-18.1`（`6b7c728`，紀錄在 `docs/releases.json`）。
- **實跑抓出 `.bootstrap/handoff.py` 錯誤並完成修補**：同步第 1 個專案 `claude code內部操作`（`f1f522c`，已確認）並實跑 `handoff` 帶其他檔案時，發現二次 `stage([str(path)])` 被「staged 裡有沒指定的檔」擋下，與 `verify_state.py` 沒印判定時雙括號兩項問題。
- **`2026-12-18.2`（`97eb155832c1`）雙平台驗證現況**：macOS 完整驗證 85／85 通過；Windows `--deployed` **未達成**（執行 49、失敗 1、錯誤 0、跳過 0，已入檔 `docs/deploy-verified.json`）。失敗項為 `test_handoff_program_repo.py` 新增測試 `test_handoff_commits_other_files_and_deletions_along_with_handoff`：`write_text` 未設 `newline='\n'`，在 Windows 寫出 CRLF 被 `git diff --cached --check` 報 `note.txt:1: trailing whitespace.`。

## 未完成／下一步

1. 回 macOS 在 `fix/handoff-stage` 修補 `tests/test_handoff_program_repo.py`（`test_handoff_commits_other_files_and_deletions_along_with_handoff` 的 `write_text` 補 `newline='\n'`）。
2. 回 macOS 實作 SessionStart hook 撞鎖與診斷改進（使用者 2026-12-19 指示，部署出去的專案亦會遇到）：改 `src/kit/files/.bootstrap/hooks/git-freshness.sh.tmpl`（同步 `.claude/hooks/repo-git-check.sh` 並重生 `bootstrap.py`），`git fetch` 遇 `cannot lock ref`／`.lock` 時等 1–2 秒重試一次，仍失敗則於 `[facts]` 印出精簡錯誤原因（不自動刪 `.lock`）；並於 `src/kit/files/.bootstrap/handoff/env.md.tmpl` 補 Windows／IDE 背景 `git.autofetch` 殘留 `.lock` 排查與關閉建議。改動範本後跳版重跑 macOS 完整驗證與 Windows `--deployed`。
3. 雙平台驗證通過後，在 macOS 將 `fix/handoff-stage` 併 `main`、發布新版、同步 7 個已部署專案（含 Q136 (a) 刪除舊檔與 Codex 重新審核 hook），並更新 Windows 三工具全域 handoff skill。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 11758 位元組，距 12 KiB 剩 530。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：Mac mini 三工具（agy／Claude Code／Codex）已更新至 `v2026-12-18.2`（六檔與範本逐字相同）；Windows 三工具仍為 `v2026-12-18`；MacBook Pro 舊版暫緩。
- 7 個已部署專案：`claude code內部操作` 在 `v2026-12-18.1`（已刪 `reasons.md`、`f1f522c`、已確認），其餘 6 個在 `v2026-12-18`（均已推上各自 origin 並交棒，NAA_TR、grist-workflow 在各自工作分支）；grist 的 `HISTORY_EDIT_OK` 加了 `163c9aa`。Q136 (a) 已核准於同步 `v2026-12-18.2` 時逐案刪除舊檔。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-19 11:10（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（1 秒）
- 12-19 本棒（Antigravity／Windows）：`2026-12-18.2`（`97eb155832c1`）Windows `--deployed` **未達成**（執行 49、失敗 1、錯誤 0、跳過 0，11:09 入檔 `docs/deploy-verified.json`）；本 repo 維護檢查依專用規則 7 不在 Windows 跑（未驗證）。
- 12-19 上一棒（Antigravity／Mac）：`2026-12-18.2`（`97eb155832c1`）macOS 完整驗證 85／85 通過（10:38，1 提醒：約束文件歷史配對），已入檔 `docs/deploy-verified.json`；`test_handoff_program_repo.py` 15／15 通過；3 支外部套件 pytest 未重跑。
- 未驗證：
  - Q115 交接程式：三工具的模型照新版 skill 真的去跑它；macOS 只在暫存專案試跑過一輪接棒／提交／交棒，Windows 已隨部署驗證跑過 `test_handoff_program_repo`。
  - Q117 搬家：三工具在 `.bootstrap/` 新路徑下的實際開場與 push 前提醒、已部署專案真實升級（含 Codex 重新審核 hook）。
  - 部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑。
  - 已部署專案：新版 hook（含 Antigravity 接線）在新 session 的實際執行；NAS_MAINT windhall2（Tailscale 連不到）、grist `--nas` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
