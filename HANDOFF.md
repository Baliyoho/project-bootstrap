# HANDOFF — 工作交接狀態

- **交接時間**：2027-01-01 22:54（+08）
- **交棒者**：Claude Code／Windows（離線自測與鎖的驗證做完，等 Mac 發布 `2027-01-01.1`）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已生效，期 0–5 全部退出。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：無。
- **工作中**：Mac ／ Claude Code ／ ㊣　01.01.22｜待指派｜工作中｜交棒0次（開工 2027-01-01 22:58 +08）
- **骨架版本**：`2027-01-01.1`
- 驗證器的 `--step` 只給停用證明用：沒有 FAIL 也判未驗證，不能代替完整驗證。
- 本機能力：Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0、agy CLI 1.5.25；Claude Code CLI 2.1.358 只在 App 內（`CLAUDE_CODE_EXECPATH`），handoff-ab 的 `claude-config` 登入到 2027-01-08。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 1.6.0。

## 目前進度

- `v2027-01-01.1` 已發布（2027-01-02，標籤指 `9472ac9` 並已推送，內容見 `CHANGELOG.md`，驗證紀錄在 `docs/releases.json`）：Mac 全域 skill 已更新，9 個部署專案已同步並登記確認。還差 `grist-workflow` 與 Windows 全域 skill。
- 2026-12-22 Mac Codex Desktop 0.179.0 空目錄單說「建制」未達成（1 次）：沒讀技能就詢問範圍。

## 未完成／下一步

- **發布收尾**：`grist-workflow` 同步到 `2027-01-01.1`（2027-01-01 22:58 起有另一個 session 在做，標記文字跟本 repo 那一棒相同，不是同一個人；等它交棒再照 sync-projects 做，再跑 `tools/release.py projects … --confirm`）；Windows 全域 skill 見下一條。部署專案各台第一次接到新版時可能多回一次話，不用修，未實跑；手機上的名稱在等使用者看。
- 「備刪清單」（`docs/history.md` 2027-01-01）：快滿時由 hook 交的棒已滿 5 次，都沒被退回，照約定不必做；Mac 確認後刪這條。

- **在 Windows 接棒先看這裡**（只能在 Windows 做的事都寫在這一條，回報時先講）：
  - 必做：把這台的全域 handoff skill 更新到 `2027-01-01.1`（`~/.claude`、`~/.agents` 兩處；先備份到 `~/handoff-backups/`，再把 `src/kit/files/.bootstrap/handoff/` 六個範本去掉 `.tmpl` 覆蓋，逐檔比對）。部署驗證不用跑；部署內容（`bootstrap.py`）再改過，才要重跑 `python -X utf8 tools/deploy_records.py verify`，不論過不過都提交 `docs/deploy-verified.json` 並交棒，不在 Windows 修。
  - 使用者說要才做：原樣重跑 `oneturn.py selfcheck`（`TMP`、`TEMP` 要設在家目錄以外）、`tests.test_handoff_faults_repo`、`tests.test_handoff_kit_turn_repo`，都不用模型；[路線圖](docs/roadmap.md#長期未驗證)裡 Windows 還沒驗的，主要是各專案同步後在 Windows 上的執行、三個工具的新對話有沒有載入新版全域 skill、新的推送前 hook 真的擋一次（Q144，實推要先批准）。
- Windows 離線自測（`experiments/handoff-ab/V4-RESULTS.md` 最後一節）：`oneturn.py selfcheck` 與測試直接叫 `bash` 的問題已在 Mac 修好，只改測試程式、不動部署內容，不擋發布；Windows 重跑未驗證。
- Antigravity CLI 在 Mac 已會走交接程式（`experiments/handoff-ab/V4-RESULTS.md` 2027-01-01）；中途提交先檢查靠 `takeover` 印的提醒，不是硬擋。App 與 Windows 未驗證。
- 新交接（Q149、Q150，`AGENTS.md` 共用規則 14）已留用；出現「說交棒了其實沒有」或弄丟內容才退回舊做法（Q151）。量測在 `experiments/handoff-efficiency/baseline.md`，可靠性在同目錄 `reliability.md`：模型對照已用 23／24 次，不再開批次；真實使用到 2027-01-01 連續 19 輪沒出事（AI 判的，使用者可改判）。每次接棒仍看上一棒有沒有漏，記進該檔「第三層」；已記到 Mac 01.01.21 的接棒，Windows 01.01.22 的接棒（兩棒同名）待 Mac 補記（都沒發現漏）。驗證器對 `42c80e4`、`1fbd8cb` 的提醒已核對並決定留用（`docs/history.md` 2027-01-01），再印不用理。

## 地雷與注意事項

- 剛開的分支要先把名字寫進「工作分支」並推上，否則接棒會自動換回 `main`（2026-12-28 改；剛開、跟 `main` 同一個 commit 的這種，Windows 上還沒實測）。看到 `HANDOFF.md` 說別台還沒做，先 `git branch -r --no-merged origin/main` 查有沒有沒併的成果（`origin/feat/decisions-doc` 只剩釋出標記的提交，不用併）。
- origin 的 `codex/bootstrap-download` 已併入 `main`，但「工作中」還留著 Mac 12.23.09，是殘留。
- 重跑 `takeover` 時改了主題，交棒 hook 會說標記不是自己的；確認是自己推的才照做。
- 在 `main` 接棒後才開分支，或工作分支併進 `main` 後，開工標記兩條分支都有，交棒要兩邊都收（交棒 hook 會擋）。分支還沒併：在 `main` 交棒，再把 `main` 併進分支推上；已併：在原分支快轉到 `main` 交棒，再把 `main` 快轉過去。
- 沒人「工作中」時，覆核報告的推送會被 push hook 擋（例外 4）：停下問使用者，可先接棒再推。
- 交接程式推送後立刻回讀，可能拿到 GitHub 的舊值而報「不一致」、結束碼 3（遇過一次，原因未查）。先重新 `git fetch` 看 origin 的「工作中」，已是自己就算推上，不要重推。
- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12284 位元組，距 12 KiB 剩 4，加字先刪；版本號帶 `.N` 已含在內。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- `experiments/handoff-ab` 的離線測試不在驗證器裡：搬 hook 或新增執行器後要自己跑，否則壞了沒人提醒。

## repo 外成果

- Windows 暫存都保留（12-18 現場與空目錄）：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`、`pb-selftest-0101`（01-01 自測紀錄）；repo 內 `dist/` 13 個舊檔，`.gitignore` 已不排除，改由本機 `.git/info/exclude` 擋。App 側欄 `WinApp*1217` 10 個、`WinApp*1218` 5 個是現場。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），Antigravity App 的 MCP 實測通過。
- 全域 handoff 六檔（`~/.claude`、`~/.agents` 兩處）：Mac 是 `2027-01-01.1`（逐檔比對通過），Windows 還是 `2027-01-01`，舊版備份都在各自的 `~/handoff-backups/`；Windows `~/.claude` 那份還留一個範本已沒有的 `reasons.md`，沒刪。MacBook Pro 舊版暫緩。
- 已部署專案 10 個：9 個在 `2027-01-01.1`，`grist-workflow` 還在 `2027-01-01`（清單備份 `.git/deployed-projects.json.bak-20261228`、`.bak-20261231`、`.bak-20270101`、`.bak-20270102`）。其中 3 個的新版只在各自的工作分支，`main` 要等它們合併。`.3` 同步前的備份在原本 7 個專案的 `.git/pre-sync-20261218.3.tar`。
- 部署清單 .git/deployed-projects.json 不提交，Windows 這台沒有。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2027-01-01 22:54（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（1 秒）
- 已發布版 `v2027-01-01.1` 部署內容 `131686f09890`：macOS 完整驗證 85／85（打標籤時對合併後的 `main` 又跑一次）、停用證明 101 筆、handoff-ab 離線測試與 `oneturn.py selfcheck` 都通過（2027-01-01；範本或檢查程式再改就要重跑）；Windows 部署驗證 18 項全部通過（2027-01-01 22:12）。
- 未驗證（長期的在[路線圖](docs/roadmap.md#長期未驗證)，碰到那件事、發布或自檢時才讀）：
  - 部署專案上：真實交接棒的效率、中間真的改過程式的一輪、Windows 上的接棒交棒 hook；Codex、agy 照印的步驟交棒只在範本副本各成功 1 次。
  - 對話壓縮後交棒，hook 自動附原始紀錄給模型核對，還沒在真實交棒跑過（2026-12-27 那次由模型手動取出，核對沒漏）。
  - `2027-01-01.1` 的三項改動：手機上的名稱；部署專案在 Windows 上（本 repo 在 Windows 由 hook 接棒、只寫回報、延後改名，2027-01-01 真實走過 2 次）；檢查沒過時 agy 會不會停下。

## 懸置事項（AI 勿自行處理）

- 無。
