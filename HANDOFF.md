# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-24 17:24（+08）
- **交棒者**：Claude Code／Mac（跳版完成，轉 Windows 部署驗證）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已生效，期 0–5 全部退出。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`feat/decisions-doc`（決策文件、部署名詞表、自檢修正與交接棒精簡）。
- **工作中**：Windows ／ Claude Code ／ ㊣　12.24.19｜待指派｜工作中｜交棒0次（開工 2026-12-24 19:59 +08）
- **骨架版本**：`2026-12-24`
- 本機能力：Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0、agy CLI 1.5.25；Claude Code CLI 2.1.354 只在 App 內（`CLAUDE_CODE_EXECPATH`），handoff-ab 的 `claude-config` 登入到 2027-01-08。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 1.6.0。

## 目前進度

- `v2026-12-23` 已發布，7 個已部署專案與 Mac、Windows 的全域 skill 都已更新。
- 分支 `feat/decisions-doc`：新增條件式文件 `docs/decisions.md` 的規定與骨架、補 `docs/check/` 規定、部署名詞表補 26 個名詞、制度檢查加條件式文件、交接程式同資料夾一次只跑一支（`CHANGELOG.md` 的 2026-12-24、Q146）；已跳版 `2026-12-24`，還沒發布；[自檢](docs/check/checking-261223.md) 已結案；報告留在原處，封存等使用者說。
- 2026-12-22 Mac Codex Desktop 0.179.0 空目錄單說「建制」未達成（1 次）：沒讀技能就詢問範圍。

## 未完成／下一步

- `experiments/handoff-ab` 有舊測試沒過（不影響部署）：`test_version_cache.py` 3 個還在找已搬走的 `src/kit/files/.claude/hooks/`；`selfcheck.py` 4 項開場 hook 沒輸出，看來同因、未查。
- F57 改判通過前，要先在 `experiments/handoff-ab/cells.json` 登記它靠哪些測試證明。
- **發布 `2026-12-24`**（分支等發布時一起併 `main`，Q147）：停用證明、跳版、macOS 完整驗證都做完。下一步在 Windows 跑部署驗證：接棒的 `takeover --claim` 會自動跑並寫進 `docs/deploy-verified.json`，沒通過也不在 Windows 修，交棒回 Mac。Mac 接著併 `main`、打標籤；推標籤與公開發布前先問使用者。再更新兩台的全域 skill、同步 7 個專案（食譜 `sync-projects`）。
- Antigravity 不走交接程式（Q115 未達成，`experiments/handoff-ab/V4-RESULTS.md` 最後兩節）：跳開工標記改由 Q144 的 hook 在推送時擋；不讀 skill、不跑程式、檢查沒過仍推送還是限制。
- 新交接（Q149、Q150，`AGENTS.md` 例外 5，只改本 repo）省量：各滿 3 輪再量（已記接棒 2、交棒 2），見 `experiments/handoff-efficiency/baseline.md` 最後三節；沒省到或出事就撤掉。可靠性（同目錄 `reliability.md`）：模型對照跑完，新版沒有比舊版差（已用 23／24 次，不再開批次）；真實使用要連續 5 輪沒出事，現在 4／5，每次接棒看上一棒有沒有漏，記進該檔「第三層」。

## 地雷與注意事項

- origin 的 `codex/bootstrap-download` 已併入 `main`，但「工作中」還留著 Mac 12.23.09，是殘留；停在那條分支開場會看到，切到 `main` 即可。
- 交接程式推送後立刻回讀，可能拿到 GitHub 的舊值而報「不一致」、結束碼 3（遇過一次，原因未查）。先重新 `git fetch` 看 origin 的「工作中」，已是自己就算推上，不要重推。
- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `main` 與 `feat/decisions-doc` 的 `HANDOFF.md` 內容不同，合併衝突時以工作分支為準。
- `AGENTS.md` 12287 位元組，距 12 KiB 剩 1，加字先刪。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。

## repo 外成果

- Windows 暫存都保留（12-18 現場與空目錄）：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`；repo 內 `dist/` 13 個舊檔，`.gitignore` 已不排除，改由本機 `.git/info/exclude` 擋。App 側欄 `WinApp*1217` 10 個、`WinApp*1218` 5 個是現場。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），Antigravity App 的 MCP 實測通過。
- 全域 handoff 六檔：Mac 與 Windows 的 `~/.claude`、`~/.agents` 兩處都是 `2026-12-23`（2026-12-23 逐檔比對通過）；兩台的備份都在各自的 `~/handoff-backups/20261223-release-1223/`。Windows 另有 `.3` 備份在 `~/handoff-backups/20261223-4214992/`；`~/.claude` 那份還留一個範本已沒有的 `reasons.md`，沒刪。MacBook Pro 舊版暫緩。
- 7 個已部署專案：鍵鼠專案 2026-12-22 曾印 `NotConnected`，原因未查，2026-12-23 印 `Connected`。`.3` 同步前的備份在各專案 `.git/pre-sync-20261218.3.tar`。
- Mac 暫存：`pb-oneturn-q150*`、`pb-q115*-mac-1219` 不必留。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 已發布版 `v2026-12-23`（標籤指 `aa7c586`）部署內容 `abb33b3ac4e6`：macOS 完整驗證 85／85（2026-12-23）；Windows 部署驗證 18／18（2026-12-23）。
- 待發布版 `2026-12-24`（分支 `feat/decisions-doc`，部署內容 `bd9928940587`）：macOS 完整驗證 85／85（2026-12-24），提醒 2 項（約束文件歷史配對；全域 handoff skill 還是 `2026-12-23`，發布時更新）；全套停用證明 101 筆全部有效（2026-12-24，跳版前跑）；Windows 部署驗證未驗證。
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-24 17:24（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2026-12-24 16:40 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 未驗證：
  - `feat/decisions-doc`：hook 接棒交棒的真實省量（各只 2 輪）、新交接每版只對照 3 條、推送被拒只試 1 次、Windows 與 Codex；`2026-12-24` 的 Windows 部署驗證、`tools/f46_parity.py` 修好後整套重跑、真實專案照骨架建 `docs/decisions.md`、交接程式的鎖在 Windows。
  - 全面檢查與自檢都沒看：`experiments/` 程式、封存區；自檢沒讀完的見報告「未驗證範圍」。
  - Q144 的新條件：Windows 與三個工具內實推（25／F10b 因此改判未驗證），實推要先取得使用者批准。
  - 新的全域位置 `~/.agents/skills/handoff/`：macOS 與 Windows 的 Codex CLI 已用 `codex debug prompt-input` 核對會列出；Codex App、Antigravity 未驗證。
  - `v2026-12-23` 用模式 0 自動下載並安裝到空目錄；7 個專案同步後在 Windows 上的執行。
  - Windows 三工具新對話載入新版全域 skill；三工具真實新對話完成建制及明示「讀 handoff skill，走模式 0 建制」。
  - 驗證器提醒：`42c80e4`、`1fbd8cb` 自稱純文字校正，未逐筆核對。
  - 真實新 session 套用只讀交棒。
  - `2026-12-18.4` 起的新 hook 在真實工具裡擋下串接推送、放行只提到 push 的提交（只在驗證器的情境裡測過）。
  - Q115：Windows 三工具新 session 是否自己走 `handoff.py`（Mac Codex 已用它完成 7 案交棒）；Antigravity 在 Mac 已知未達成（2／2）。
  - Q117：Antigravity App 與 Windows 的實際開場、Windows 實際升級與 hook 執行。
  - 部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑；開場 hook 撞 `.lock` 重試只在測試裡造過（Windows 真實 autofetch 未重現）。
  - 已部署專案：維運專案的次要主機連線、資料表專案的 `--nas` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項、另一個專案的 Windows 三項。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的推送前攔截。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無
