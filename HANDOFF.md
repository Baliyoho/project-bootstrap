# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-31 14:18（+08）
- **交棒者**：Claude Code／Mac（hook 接棒交棒在記帳專案試用、修「交棒了」誤認）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已生效，期 0–5 全部退出。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`feat/handoff-turn-kit`（把 hook 接棒交棒搬進範本；兩平台驗過才併 `main`）。
- **工作中**：Mac ／ Claude Code ／ ㊣　12.31.14｜待指派｜工作中｜交棒0次（開工 2026-12-31 14:23 +08）
- **骨架版本**：`2026-12-31`
- 本機能力：Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0、agy CLI 1.5.25；Claude Code CLI 2.1.358 只在 App 內（`CLAUDE_CODE_EXECPATH`），handoff-ab 的 `claude-config` 登入到 2027-01-08。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 1.6.0。

## 目前進度

- `v2026-12-24.1` 已發布（2026-12-26，內容見 `CHANGELOG.md`），10 個已部署專案（其中 3 個 2026-12-28 補同步）、Mac 與 Windows 的全域 skill 都已更新，發布收尾全部做完。
- 2026-12-24 自檢報告 `docs/check/checking-261224.md` 已結案；報告留在原處，封存等使用者說。
- 2026-12-22 Mac Codex Desktop 0.179.0 空目錄單說「建制」未達成（1 次）：沒讀技能就詢問範圍。
- 2026-12-28 接棒程式修兩處（只改本 repo）：跟 `main` 同一個 commit 的分支也會自動換回 `main`；換過分支或快轉過再跑完整驗證，不再誤報測試沒過。Windows 實際接棒的結果見下面「在 Windows 接棒先看這裡」。

## 未完成／下一步

- **在 Windows 接棒先看這裡**（只能在 Windows 做的事都寫在這一條，回報時先講）：
  - 必做：在 `feat/handoff-turn-kit` 接棒（從 `main` 接會自動換過去），跑 `python -X utf8 tools/deploy_records.py verify` 驗 `2026-12-31` 的部署內容；不是由 hook 接棒的話會自動跑。過不過都照實寫並交棒，不就地修。
  - 自動換分支：通過（2026-12-28 11:04，Windows 第一次真實跑）。本機停在已併入、落後的 `fix/selfcheck-template`，接棒印出 `[branch] 已從 fix/selfcheck-template 換到 main` 並快轉 56 個 commit，標記推在 `main`。「分支跟 `main` 同一個 commit」這次沒遇到，在 Windows 仍未驗證。
  - 使用者說要才做：[路線圖](docs/roadmap.md#長期未驗證)裡 Windows 還沒驗的，主要是各專案同步後在 Windows 上的執行、三個工具的新對話有沒有載入新版全域 skill、新的推送前 hook 真的擋一次（Q144，實推要先批准）。
- **發布 `2026-12-31`：hook 接棒交棒搬進範本**（2026-12-31 使用者決定，經過見 `docs/history.md`）。範本、測試、macOS 部署驗證都做完；10 個專案的複本演練過升級，9 個跑完接棒到交棒。照順序還剩：Windows 部署驗證 → 併 `main`、打標籤 → 更新兩台的全域 skill → 同步 10 個專案。
- Antigravity 不走交接程式（Q115 未達成，`experiments/handoff-ab/V4-RESULTS.md` 2026-12-19 兩節）：跳開工標記改由 Q144 的 hook 在推送時擋；不讀 skill、不跑程式、檢查沒過仍推送還是限制。
- 新交接（Q149、Q150，`AGENTS.md` 共用規則 14）省量：2026-12-24 正式複測，總讀取接棒 −75%、交棒 −78%，留用（`experiments/handoff-efficiency/baseline.md` 最後一節）；出現「說交棒了其實沒有」或弄丟內容才退回舊做法（Q151）。可靠性（同目錄 `reliability.md`）：模型對照跑完，新版沒有比舊版差（已用 23／24 次，不再開批次）；真實使用要連續 5 輪沒出事，2026-12-27 到過 8 輪，2026-12-28 因 Windows 的成果停在分支、`main` 的待辦過期，重算為 0，之後連續 3 輪沒出事（AI 判的，使用者可改判）。每次接棒仍看上一棒有沒有漏，記進該檔「第三層」；已記到 Mac 12.29.20 的接棒。
- 同步記帳專案前先拿掉試用版，否則同步器會停：`tools/handoff-turn.sh`、`tools/handoff_turn.py`、`.claude/settings.json` 指向它的三組接線、`AGENTS.md` 例外 1 與它的理由、`ARCHITECTURE.md` 那一列；`tools/verify_state.py` 的沿用留著，新的交接程式會帶同一個記號。它的 `HANDOFF.md` 已經 80 行，不能再加行。

## 地雷與注意事項

- 剛開的分支要先把名字寫進「工作分支」並推上，否則接棒會自動換回 `main`（2026-12-28 改；剛開、跟 `main` 同一個 commit 的這種，Windows 上還沒實測）。看到 `HANDOFF.md` 說別台還沒做，先 `git branch -r --no-merged origin/main` 查有沒有沒併的成果（`origin/feat/decisions-doc` 只剩釋出標記的提交，不用併）。
- origin 的 `codex/bootstrap-download` 已併入 `main`，但「工作中」還留著 Mac 12.23.09，是殘留。
- 重跑 `takeover` 時改了主題，交棒 hook 會說標記不是自己的；確認是自己推的才照做。
- 沒人「工作中」時，覆核報告的推送會被 push hook 擋（例外 4）：停下問使用者，可先接棒再推。
- 交接程式推送後立刻回讀，可能拿到 GitHub 的舊值而報「不一致」、結束碼 3（遇過一次，原因未查）。先重新 `git fetch` 看 origin 的「工作中」，已是自己就算推上，不要重推。
- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12265 位元組，距 12 KiB 剩 23，加字先刪；版本號帶 `.N` 會多 2。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- `experiments/handoff-ab` 的離線測試不在驗證器裡：搬 hook 或新增執行器後要自己跑，否則壞了沒人提醒。

## repo 外成果

- Windows 暫存都保留（12-18 現場與空目錄）：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`；repo 內 `dist/` 13 個舊檔，`.gitignore` 已不排除，改由本機 `.git/info/exclude` 擋。App 側欄 `WinApp*1217` 10 個、`WinApp*1218` 5 個是現場。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），Antigravity App 的 MCP 實測通過。
- 全域 handoff 六檔（`~/.claude`、`~/.agents` 兩處）：Mac 是 `2026-12-24.1`（逐檔比對通過，舊版備份在 `~/handoff-backups/20261226-release-1224.1/`）；Windows 也是 `2026-12-24.1`（同樣比對通過，備份在 `~/handoff-backups/20261227-release-1224.1/`）。兩台更早的備份也在各自的 `~/handoff-backups/`；Windows `~/.claude` 那份還留一個範本已沒有的 `reasons.md`，沒刪。MacBook Pro 舊版暫緩。
- 已部署專案 10 個：2026-12-19 之後新裝的 3 個原本沒登記進清單，所以 12-26 發布時漏同步，2026-12-28 已補登記並同步（清單舊版備份 `.git/deployed-projects.json.bak-20261228`）。其中 3 個專案的新版只在各自的工作分支，`main` 要等它們合併。鍵鼠專案 2026-12-22 曾印 `NotConnected`，原因未查，2026-12-23、12-24、12-26 都印 `Connected`。`.3` 同步前的備份在原本 7 個專案的 `.git/pre-sync-20261218.3.tar`。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 已發布版 `v2026-12-24.1`（標籤指 `ff2940c`）部署內容 `6cf1c7199626`：macOS 完整驗證 85／85（2026-12-29 改 hook 後重跑，部署內容沒變，沒寫進 `docs/deploy-verified.json`），提醒 1 項（歷史配對）；全套停用證明 101 筆全部有效（2026-12-25；2026-12-26 改了「本 repo 協作文件」的放行清單，該項 3 筆重跑有效；範本或檢查程式再改就要重跑，約 70 分鐘，先看背景有沒有另一份在跑）；Windows 部署驗證 18／18（2026-12-25）。
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-31 14:18（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2026-12-29 21:11 +0800 的完整驗證（輸入與環境相同）（1 秒）
- `2026-12-31` 部署內容 `d9ee8a4f8039`：macOS 完整驗證 85／85（2026-12-31），Windows 未驗證；全套停用證明 2026-12-31 在背景重跑中，還沒有結果。
- 未驗證（長期的在[路線圖](docs/roadmap.md#長期未驗證)，碰到那件事、發布或自檢時才讀）：
  - 部署專案上：Codex 交棒照 `takeover` 印的步驟做、中間真的改過程式的一輪、Windows 上的接棒交棒 hook。
  - 對話壓縮後交棒，hook 附原始紀錄給模型核對（2026-12-25 加）：hook 自動附上這一步還沒在真實交棒跑過。2026-12-27 那次交棒壓縮過，但 hook 因標記掛在另一條分支先擋下、沒附；改由模型手動呼叫同一支函式取出，核對沒漏。

## 懸置事項（AI 勿自行處理）

- 無。
