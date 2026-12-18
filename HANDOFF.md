# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-18 22:48（+08）
- **交棒者**：Antigravity／Mac（A5／B9 回報模板改 Markdown 條列，`2026-12-18.1` 新雜湊 `f09f3a932292` macOS 完整驗證 85／85 通過入檔）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已於 2026-12-18 正式發布（`v2026-12-18`）並生效，期 0–5 全部退出；現在做期 5 退出後排定的 Q115（通用交接程式）與 Q117（工具中立目錄），同一輪做、一起發布。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`q115-q117`（Q115、Q117 實作，未完成前不併 main）
- **工作中**：Mac ／ Antigravity App ／ ㊣　12.18.22｜待指派｜工作中｜交棒0次（開工 2026-12-18 22:49 +08）
- **骨架版本**：`2026-12-18.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- **v4 已生效**：`v2026-12-18` 於 2026-12-18 發布（`3cac425`，部署內容 `ef02d9b93240` 雙平台通過，紀錄在 `docs/releases.json`）；期 5 同日退出，7 個已部署專案都在這一版。
- **Q138（2026-12-18，使用者決定）**：中立目錄叫 `.bootstrap/`；`tools/check_system.py` 不搬；自檢 skill 一起搬；升級時舊位置的檔內容是發布過的版本才刪，改過的留著列 `MIGRATE`。記在 `docs/history.md`（main 上 `f6d7d77`）。
- **Q117 已在工作分支做完（`63c5fda`）**：範本的 hook 四支在 `.bootstrap/hooks/`，交接程序在 `.bootstrap/handoff/`，自檢在 `.bootstrap/self-check/`；`.claude/skills/` 的兩個 `SKILL.md` 改成指標。升級靠 `src/kit/retired.json`（舊位置與歷來發布版本的雜湊），`sync_project.py` 與 `bootstrap.py update` 共用；`check_system.py` 的第 12 項改成照 `.bootstrap/` 找權威版。約束文件只改路徑，記在 `docs/history.md`。本 repo 自己的 hook 照例外 1 留在 `.claude/hooks/`。
- **Q115 已在工作分支做完**：交接程式 `.bootstrap/handoff.py`（範本 3.31，takeover／commit／handoff）；skill 的正常接棒步驟只留在 `mode-a.md`，`mode-b.md` 的機械步驟改成跑它；升級時自動補上。位置與驗證方式是 Q139（使用者選），記在 `docs/history.md`。本 repo 不部署它，`ARCHITECTURE.md` 部署結構表寫明用 `tools/repo_handoff.py`。
- **2026-12-18.1 跳版與 A5／B9 版式調整（`09a35f7`、`a5eb26d`、`665cc4b`、`b93e7da`、`e267a3d`）**：`README.md.tmpl` 補常用說法表、本 repo `README.md` 修兩處 Q117 舊路徑；`VERSION` 跳至 `2026-12-18.1`；A5／B9 回報模板改 Markdown 條列，同步更新 `wording.py`、`skill_split_baseline.json`、`check_system.py.tmpl` 與 `bootstrap.py`（新雜湊 `f09f3a932292`）；macOS 完整驗證 85／85 與兩項變異測試通過並入檔 `docs/deploy-verified.json`，待 Windows 補驗新雜湊。

## 未完成／下一步

1. 在 Windows 接棒跑 `2026-12-18.1` 新雜湊 `f09f3a932292` 的 `--deployed` 驗證並入檔 `docs/deploy-verified.json`。
2. 雙平台通過後回 macOS 將 `q115-q117` 併 `main`、發布 `v2026-12-18.1`、同步 7 個已部署專案（Codex 每個專案要重新審核 hook，並依 Q136 (a) 逐案刪除舊檔 `.claude/skills/handoff/reasons.md` 與 `鍵鼠同部署_mac` 的 `GEMINI.md`、`docs/ai-notes/handover-protocol.md`），並更新本機全域 handoff skill 副本。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12241 位元組，距 12 KiB 剩 47。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Mac 暫存 `agy-q132-ykCgxQ`（Q132 後 device 2／2 現場）、`agy-q129b-9se4lv`、`agy-d4a2-XPw13u`、`agy-d4a-Vc7d6L`、`agy-midway-q129-ClYc3T`、`agy-d4cli-a3Pe1q`、`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf`、`agy-mac.uyIEbre9` 均留原位，勿推勿清。
- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：Mac mini 與 Windows 三工具（agy／Claude Code／Codex）皆已同步至 `v2026-12-18`（六檔與範本逐字相同）；MacBook Pro 舊版暫緩。
- 7 個已部署專案：都在 `v2026-12-18`，成果已推上各自 origin 並交棒（NAA_TR、grist-workflow 在各自工作分支）；grist 的 `HISTORY_EDIT_OK` 加了 `163c9aa`（使用者決定）。Q136 (a) 已核准於同步 `v2026-12-18.1` 時逐案刪除舊檔。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-18 22:48（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2026-12-18 22:45 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-18 本棒（Antigravity／Mac）：`2026-12-18.1`（`b93e7da`，`f09f3a932292`）macOS 完整驗證 85／85 通過（22:45，2 提醒：`1fbd8cb` 純文字校正；全域 skill 仍 `2026-12-18`）入檔（`e267a3d`）；單項變異測試（`改名寫進回報模板`、`續聊狀態與計數`）各 `killed: 1` 通過。
- 12-18 上一棒（Antigravity／Windows）：舊雜湊 `e9b82488d634`（`a5eb26d`）Windows `--deployed` 18／18 通過入檔；`hooks.py` 修正已於本棒 macOS 通過。
- 未驗證：
  - `2026-12-18.1` 新雜湊 `f09f3a932292` 的 Windows `--deployed` 驗證。
  - Q115 交接程式：三工具的模型照新版 skill 真的去跑它；macOS 只在暫存專案試跑過一輪接棒／提交／交棒，Windows 已隨部署驗證跑過 `test_handoff_program_repo`。
  - Q117 搬家：三工具在 `.bootstrap/` 新路徑下的實際開場與 push 前提醒、已部署專案真實升級（含 Codex 重新審核 hook）。
  - 需外部套件的 3 支 pytest（`test_mdlinks`、`test_mdlinks_repo`、`test_schema_check`）；部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑。
  - 已部署專案：新版 hook（含 Antigravity 接線）在新 session 的實際執行；NAS_MAINT windhall2（Tailscale 連不到）、grist `--nas` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- Q137：F24、F35、F40 的平台範圍算不算 Q90 的兩個平台。
