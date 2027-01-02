# HANDOFF — 工作交接狀態

- **交接時間**：2027-01-02 19:07（+08）
- **交棒者**：Claude Code／Mac（Windows 補驗完；交棒程式多查「交棒者」，已併 `main`、還沒發布；剩使用者審核 Codex 新 hook）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已生效，期 0–5 全部退出。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：無。
- **工作中**：Mac ／ Claude Code ／ ㊣　01.02.19｜待指派｜工作中｜交棒0次（開工 2027-01-02 19:09 +08）
- **骨架版本**：`2027-01-02`
- 本機能力：Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0、agy CLI 1.5.25；Claude Code CLI 2.1.358 只在 App 內（`CLAUDE_CODE_EXECPATH`），handoff-ab 的 `claude-config` 登入到 2027-01-08。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 1.6.7。

## 目前進度

- `v2027-01-02` 已發布（2027-01-02，標籤指 `f44b1df` 並已推送，內容見 `CHANGELOG.md`，驗證紀錄在 `docs/releases.json`）：Mac 與 Windows 全域 skill 都已更新，10 個部署專案都已同步並登記確認。Codex 新 hook：Mac mini 與 Windows 已審核（見「未完成」）。
- Windows 測試從 Mac 遠端派，重用 PC 上的 session「01.02.16｜遠端測試機」（在 PC 側欄叫「PC 遠端測試（Mac 派工）」），不必新開。2027-01-02 在 Windows 跑 10 個部署專案的 hook、接棒、交棒、升級與空目錄安裝都通過，Codex CLI、agy CLI 新對話也載入新版 skill（`experiments/handoff-ab/V4-RESULTS.md` 最後兩節）。
- 2026-12-22 Mac Codex Desktop 0.179.0 空目錄單說「建制」未達成（1 次）：沒讀技能就詢問範圍。

## 未完成／下一步

- **還沒發布的範本改動**：交棒時「交棒者」沒寫這一棒的工具就停（`CHANGELOG.md`「未發布」），已在 `main`，部署內容 `7ed1698ed623` 兩個平台都驗過，Mac 的停用證明 101 筆也通過（2027-01-02）。使用者同意跟下一批一起發布：先跳版、兩個平台重驗，再同步。發布前 agy 在部署專案交棒仍可能留下過時內容。
- **發布收尾（Codex hook 審核）**：兩台都審完（2027-01-02，使用者看過清單後授權 AI 代審，Windows 那次另在遠端 session 親自確認）。做法：先確認 hook 檔跟 `v2027-01-02` 相同，再用 `codex app-server` 的 `config/batchWrite` 寫入，`hooks/list` 重查都是 trusted。Mac mini：10 個部署專案與本 repo，寫入 16 筆。Windows：那裡有的 7 個部署專案先快轉到新版（3 個換了分支），再信任專案 6 個、審 21 支；本 repo 在 Windows 的資料夾沒審。原設定備份在兩台各自的 `~/.codex/config.toml.before-hook-trust-20270102*`。**未驗證**：審核後在真實 Codex 對話裡有沒有跑、開著的桌面 App 要不要重開。MacBook Pro 沒查。接線再改就要重審；沒審的 hook 不會跑，接棒由模型自己跑程式。

- **要在 Windows 做的事**（都寫在這一條；從 Mac 遠端派，不請使用者去接棒，做法見[食譜](.claude/skills/verifier-change/SKILL.md#在-windows-上測)）：
  - 使用者說要才做：[路線圖](docs/roadmap.md#長期未驗證)裡 Windows 還沒驗的，主要是新的推送前 hook 真的擋一次（Q144，實推要先批准）。
- 新交接（Q149、Q150）已留用；出現「說交棒了其實沒有」或弄丟內容才退回舊做法（Q151）。模型對照已用 23／24 次，不再開批次。每次接棒看上一棒有沒有漏，記進 `experiments/handoff-efficiency/reliability.md`「第三層」；已記到 Mac 01.02.19（`c9917c0`）。驗證器對 `42c80e4`、`1fbd8cb` 的提醒已決定留用，再印不用理。

## 地雷與注意事項

- 剛開的分支要先把名字寫進「工作分支」並推上，否則接棒會自動換回 `main`。看到 `HANDOFF.md` 說別台還沒做，先 `git branch -r --no-merged origin/main` 查有沒有沒併的成果（`origin/feat/decisions-doc` 不用併）。
- origin 的 `codex/bootstrap-download` 已併入 `main`，但「工作中」還留著 Mac 12.23.09，是殘留。
- 重跑 `takeover` 時改了主題，交棒 hook 會說標記不是自己的；確認是自己推的才照做。
- 在 `main` 接棒後才開分支，或工作分支併進 `main` 後，開工標記兩條分支都有，交棒要兩邊都收（交棒 hook 會擋）。分支還沒併：在 `main` 交棒，再把 `main` 併進分支推上；已併：在原分支快轉到 `main` 交棒，再把 `main` 快轉過去。
- 沒人「工作中」時，覆核報告的推送會被 push hook 擋（例外 4）：停下問使用者，可先接棒再推。
- 交接程式推送後報「不一致」、結束碼 3，可能是讀到 GitHub 的舊值（遇過一次）：先重新 `git fetch` 看 origin 的「工作中」，已是自己就算推上，不要重推。
- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12275 位元組，距 12 KiB 剩 13，加字先刪；版本號帶 `.N` 會多 2。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- `experiments/handoff-ab` 的離線測試不在驗證器裡：搬 hook 或新增執行器後要自己跑，否則壞了沒人提醒。

## repo 外成果

- Windows 暫存都保留，清單在 `experiments/handoff-ab/README.md`「repo 外的工作區」。原本的 repo 資料夾還停在 `fix/handoff-utf8`、落後 origin，遠端測試用暫存 clone 不受影響；裡面 `dist/` 13 個舊檔由本機 `.git/info/exclude` 擋。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），Antigravity App 的 MCP 實測通過。
- 全域 handoff 六檔（`~/.claude`、`~/.agents` 兩處）：Mac、Windows 都是 `2027-01-02`（逐檔比對通過；Windows 的 Claude Code、Codex CLI、agy CLI 新對話都載入新版，2027-01-02 各通過 1 次；桌面 App 未驗證），舊版備份都在各自的 `~/handoff-backups/`；Windows `~/.claude` 那份還留一個範本已沒有的 `reasons.md`，沒刪。MacBook Pro 舊版暫緩。
- 已部署專案 11 個：都在 `2027-01-02`（清單備份 `.git/deployed-projects.json.bak-*` 六份）；第 11 個是 2027-01-02 從 Windows 補進來的，它的 Codex hook 兩台都還沒審。另有 4 個只在 Windows、用舊版，使用者決定先不納入（`docs/history.md` 同日）。其中 3 個的新版只在各自的工作分支，`main` 要等它們合併；記帳專案 `main` 的「工作分支」還指向舊分支，從 `main` 接棒要換兩次分支，使用者說要才去改。`.3` 同步前的備份在原本 7 個專案的 `.git/pre-sync-20261218.3.tar`。
- 雲端有 5 個叫「接棒」的舊 session 沒確認有沒有收完，建議使用者在 App 裡封存。
- 部署清單 .git/deployed-projects.json 不提交，Windows 這台沒有。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2027-01-02 19:07（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2027-01-02 18:59 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 已發布版 `v2027-01-02` 部署內容 `237fe88dc2b4`：macOS 完整驗證 85 項、停用證明 101 筆通過，Windows 部署驗證 18 項通過（`docs/deploy-verified.json`、`docs/releases.json`）；之後範本又改了（見「未完成」），下次發布前要重跑。Codex、agy 由 hook 接棒在 Mac、Windows 各 1 次通過（較早的內容 `82db1149fc3a`）。
- 未驗證（長期的在[路線圖](docs/roadmap.md#長期未驗證)，碰到那件事、發布或自檢時才讀）：
  - Codex、agy 由 hook 接棒：兩個桌面 App、由 hook 推到 GitHub、使用者自己審核信任後的 Codex、實際省多少時間。接棒後交棒在 Windows 各 1 次：Codex 通過，agy 沒更新內容；程式改成會停下後再測，它用 `--unchanged` 跳過；再加「交棒者」檢查後（還沒發布）沒用真實模型重跑。
  - 部署專案上：記帳與資料表專案交棒還會不會因太大被退回、真實交接棒的效率、中間真的改過程式的一輪、Windows 上由真實模型走接棒交棒 hook；Codex、agy 照印的步驟交棒只在範本副本成功過，Mac、Windows 各 1 次。
  - 對話壓縮後交棒，hook 自動附原始紀錄給模型核對，還沒在真實交棒跑過（2026-12-27 那次由模型手動取出，核對沒漏）。
  - `2027-01-01.1` 的三項改動：手機上的名稱（等使用者看）；部署專案在 Windows 上（本 repo 在 Windows 由 hook 接棒、只寫回報、延後改名，到 2027-01-02 真實走過 7 次）；檢查沒過時 agy 會不會停下。

## 懸置事項（AI 勿自行處理）

- 無。
