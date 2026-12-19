# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-19 19:16（+08）
- **交棒者**：Antigravity App／Windows（記錄 Q141 裁定、條件式文件／decisions.md 與部署名詞表待辦）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已於 2026-12-18 發布並生效，期 0–5 全部退出；`v2026-12-18.3` 已同步到 7 個專案。現在發修補版 `2026-12-18.4`（Q140）。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`fix/push-chain`（`2026-12-18.4`，未發布；`main` 仍是 `.3`）。
- **工作中**：Mac ／ Codex ／ ㊣　12.19.19｜待指派｜工作中｜交棒0次（開工 2026-12-19 19:20 +08）
- **骨架版本**：`2026-12-18.4`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0、agy CLI 1.5.25；Claude Code CLI 2.1.353 只在 App 內（`CLAUDE_CODE_EXECPATH`），handoff-ab 的 `claude-config` 登入到 2027-01-08。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 1.6.0。

## 目前進度

- 第 29 項 F50（`50c9380`）共用規則 13、15 增加只讀交棒，核對後只改名，N 不變。已修正兩個舊對話並重讀確認。

- Q140：AI push 提醒原本漏擋「`git commit` 與 `git push` 串成一條」（hook 跑的當下 commit 還不存在），兩工具實測都這樣推。改成指令裡有 `git commit` 時，`HANDOFF.md` 已 staged 或指令寫了它才放行；`hooks.py` 加 5 個情境與負向儀器。在 `fix/push-chain`（`fc3242a`），macOS 完整驗證 85／85、Windows 部署驗證 18／18 均已通過，雙平台紀錄已記進 `docs/deploy-verified.json`。
- 兩批 macOS 實測（批次 A、B，各 4 次）結果在 `experiments/handoff-ab/V4-RESULTS.md` 最後兩節：Claude Code 開場收到 `[facts]`、新 session 自己走 `handoff.py` 接棒與交棒；Antigravity CLI 1.5.25 開場收到 `[facts]`，但兩批都不讀 skill、不用 `handoff.py`，批次 B 還沒推開工標記就改檔、`check_system --staged` 沒過仍推送。

## 未完成／下一步

- 新版部署內容須先在 Windows 接棒重驗，通過後在 macOS 併 `main`、打 `v2026-12-18.4` 標籤、同步 7 個專案、核對並更新其餘機器全域 handoff skill；順便結案 Q141（使用者已裁定 `doc-translation-workflow` 不納入部署清單、不同步，於 `docs/design/open-questions.md` 結案並補記 `docs/history.md`）。
- 條件式文件、`docs/decisions.md` 與部署名詞表補全（`.4` 發布後在 macOS 開新分支，方向已獲使用者同意）：① 新增條件式文件 `docs/decisions.md`（有決策事項才建、只放當前生效決策），與 `docs/history.md`（純歷史、檔頭加分流提醒）分離；② 補齊 `src/kit/kit.md` 第 2 節缺的十欄規定與最小初始骨架（部署至 `docs/doc-guide.md`）；③ 在 `check_system.py.tmpl` 建對稱的 `CONDITIONAL_DOCS` 清單由驗證器防飄移，並明訂收錄門檻；④ 補全部署版 `docs/glossary.md` 漏掉的 26 個共用名詞（其中 `範本`、`操作食譜`、`文件規定`、`結構表`、`push 前 hook`、`正式例外` 6 項先改寫去掉本 repo 引用再加 `<!-- deploy -->`），並在本 repo 驗證器新增檢查，確保部署檔用到的共用名詞都標 `<!-- deploy -->`（在 macOS 登記提案與實作）。
- Antigravity 不走交接程式、跳開工標記（Q115 未達成）：要不要處理、怎麼處理還沒提案。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12065 位元組，距 12 KiB 剩 223。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 開場版本提示會快取 12 小時。發布後曾顯示上游仍是 `.1`，已核對 `origin/main:VERSION` 為 `2026-12-18.3`。後續發布依專用規則 5 核對雙平台驗證。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：本機 Mac 三工具已更新至 `50c9380`，18／18 比對通過，備份在 `~/handoff-backups/20261219-readonly/`。Windows 的 Antigravity、Claude Code、Codex 均已更新至 `v2026-12-18.3`。Windows 從磁碟重讀，與發布標籤範本逐檔比對內容及 SHA-256，三工具各 6／6 通過。舊版 `v2026-12-18` 備份在 `~/handoff-backups/20261219-679932a/`。MacBook Pro 舊版暫緩。
- 7 個已部署專案：`v2026-12-18.3`（`0871d6a`）全部已確認、推送並交棒，Q136 (a) 舊檔清理完成。各專案同步前備份在各自的 `.git/pre-sync-20261218.3.tar`。
- Mac 暫存目錄 `pb-q115-mac-1219`、`pb-q115b-mac-1219`：批次 A、B 的複本與串流紀錄，不必留。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 2026-12-19 Codex／Mac：`348207897920` 完整驗證 85／85、續聊狀態與計數變異測試通過。以下是舊內容紀錄。Antigravity App／Windows：`fix/push-chain`（`2026-12-18.4`，部署內容 `4729c49f5cfa`）Windows 部署驗證 18／18 通過，結果已寫進 `docs/deploy-verified.json`。上一棒（Claude Code／Mac）：`fix/push-chain` 完整驗證 85／85 通過；批次 A、B 各 4 次呼叫，僅用訂閱；結束時 Claude 五小時窗 9%、週窗 42%，Gemini 週剩 50%、五小時剩 72%。
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-19 19:16（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（1 秒）
- 未驗證：
  - `348207897920` Windows 部署驗證、真實新 session 套用只讀交棒。
  - `2026-12-18.4` 新 hook 在真實工具裡擋下串接推送（只在驗證器的情境裡測過）。
  - Q115：Windows 三工具新 session 是否自己走 `handoff.py`（Mac Codex 已用它完成 7 案交棒）；Antigravity 在 Mac 已知未達成（2／2）。
  - Q117：Antigravity App 與 Windows 的實際開場、Windows 實際升級與 hook 執行。
  - 部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑；開場 hook 撞 `.lock` 重試只在測試裡造過（Windows 真實 autofetch 未重現）。
  - 已部署專案：NAS 次要主機連線、Grist `--nas` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項、鍵鼠專案 Windows 三項。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的推送前攔截。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
