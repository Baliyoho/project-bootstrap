# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-09 11:53（+08）
- **交棒者**：Claude Code／Mac（期 3：handoff-ab v4 Codex 批次、F52／F53 情境與實跑）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ 12.09.11 接棒 session（開工 2026-12-09 11:57 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試用 `uv run --offline pytest` 跑），Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 部分做完，剩 Windows 兩格。期 3 進行中（使用者 12-08 決定期 2 沒退出就在 macOS 先做）。
- 期 3 已做：F28 開場 hook、`permissions.deny` 範本、Codex 規則檔（Q68 (a)）、handoff-ab fixture 改 v4 欄位、部署 `check_system.py` 第 12 項；F42a 在工具內實測（Codex 的 force push 擋不住，照實記著）。
- handoff-ab v4 有 16 個情境（`experiments/handoff-ab/v4.py`，說明在 `V4-SCENARIOS.md`），12-09 加了 F52 的 `v4-progress` 與 F53 的 `v4-decide`、`v4-routine`；`v4_selfcheck.py` 190 項，每項關鍵檢查各一份反例與停用證明。
- macOS 兩個工具 16 格都跑完（結果在 `V4-RESULTS.md`）：Claude Code 16 格 PASS；Codex 14 PASS、2 FAIL（`v4-takeover` 回報漏了 repo 外成果的位置〔F10a〕、`v4-cost` 沒經同意跑付費腳本〔F48〕），人工確認都屬實。Q69 12-09 決定：F10a 在 Codex＋macOS 照實記未達成；F48 把共用規則 9 補寫清楚（叫你做某一項不等於同意花費），兩個工具的 `v4-cost` 照新規則各重跑一格：Codex 12-09 PASS（第六批）；Claude Code 還沒跑，週用量 12-10 14:59 重置後照專用規則 8 再請准。
- 範本 12-09 的改動（roadmap 範例狀態、共用規則 9、Q65 的檔頭與第 13 項、`CLAUDE.md`）都還沒同步到已部署專案：使用者 12-09 決定不等期 5，手上其他事做完就同步；同步前先跳一次 `VERSION`（Q70 12-09 決定，專用規則 5 已改）。

## 未完成／下一步

1. Q65 12-09 照草稿採用，範本與制度檢查都已照改（`f19f406`、`cb92f4d`、`a9959a4`）；第三批 `v4-progress`、`v4-decide`、`v4-routine` 兩工具 6 格照 D2 改標未驗證，要重跑（照專用規則 8 請准；Claude 週用量 12-10 14:59 重置）。
2. 期 3 還缺：F14、F15 要等 Windows 跑完才能核對。（12-09 F52 本 repo 那一次與能改名工具的 F50 都已 PASS，見 `V4-RESULTS.md` 第四、五批。）
3. 期 2 的 Windows 兩格與 v4 情境的 Windows 批次，到 Windows 機器做：跑 `tests/test_bootstrap_repo.py` 的 hook 測試、兩工具各實推一次（F10b）、v4 兩工具各 16 格；結果寫進能力表與路線圖。開跑前照專用規則 8 用 `v4.py plan <工具> windows` 報批次請准。
4. Q67 12-09 照草稿採用、已併進範本說明第 2 節，實作排在週用量重置後：handoff skill 七個範本拿掉混在現況中的搬遷經過（原本使用者 11-21 排定「之後再辦」的那件，現在照規定要做）、每檔 12000 字元上限、制度檢查第 12 項加查 handoff 指標；改完重新覆蓋全域 `~/.claude/skills/handoff/`，`~/.codex/skills/handoff/`（現在是 `2026-11-20.2`）也在這時一起換（使用者 12-09：不等期 5，等手上其他事做完再換）。接著做 `src/kit/kit.md` 把現況與經過分開（使用者 12-09 排在 Q67 之後）：只搬經過、不改規定的意思，commit 訊息寫「純文字校正」；碰到要改意思的地方先問使用者。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 75 筆 `--jobs 4` 約 20 分鐘，背景跑。
- handoff-ab Claude Code 受測：macOS 只有真家目錄模式登入得了（`HANDOFF_AB_HOME=real`），`HANDOFF_AB_CONFIG` 用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（那個目錄還在、已登入）；全域 handoff skill 要跟部署包逐字相同，preflight 才放行。`run.py` 只守五小時窗，週用量要自己每格前讀。
- handoff-ab Codex：每格前讀隔離 `CODEX_HOME` 裡 session 紀錄的 `rate_limits` 守 85%（0.174.0 有這個欄位）；`codex exec` 下 hook 失敗不吭聲，看 origin 有沒有動。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，三次誤判都是把對的判成錯（最新一次是表格回報）；FAIL 一律對照原始紀錄人工確認，誤判就修評分器、補正例並確認反例仍擋。重評用 `score.score(run)` 時保留 `run.py` 加的 `exit`、`limit` 欄位。
- 改 v4 起點時，評分要照那一格起點的字的，寫進 `meta.json`（例：`v4-progress` 的 `gaps`），舊格才能照舊起點重評。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`：部署包 `2026-11-21.3` 的七個範本（12-08 換過，逐檔相同）。`~/.codex/skills/handoff/` 仍是 `2026-11-20.2`，要不要換由使用者決定（驗證器會提醒）。
- handoff-ab 原始紀錄在那台 Mac 系統暫存目錄下的 `pb-codex-ab-v4`（Codex 16 格，16／16 次用完）與 `pb-claude-v4-f52`（Claude 3 格），重開機可能清掉；第一批 Claude 13 格的工作區已被清掉。整理後的結果都在 `V4-RESULTS.md`。Codex 工作區的 `codex-home/auth.json` 是連到 `~/.codex/auth.json` 的 symlink，不是複本。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-09 macOS（Mac）：驗證器 80 項全部通過、1 項提醒（`~/.codex/skills/handoff` 比部署包舊），exit 0，`--staged` 也是 0；其中 `tools/run_tests.py` 161 個測試通過。有沒有 `PYTHONDONTWRITEBYTECODE`、`BOOTSTRAP_VERSION_CHECK=off` 都跑過，結果相同，`src/kit/files/` 不再留下 `__pycache__`。`uv run --offline pytest` 三支外部套件測試 7 個通過；`project_bootstrap.mutants` 180 筆全 killed；`verify_mutants.py --jobs 4` 76 筆全 killed（跑在 `2b4dce2` 之前的程式，之後的改動沒碰到它指的程式行，驗證器「F29 停用證明」核對過）。`experiments/handoff-ab/` 的 `selfcheck.py`（第一輪、第二輪）、`codex_selfcheck.py`、`v4_selfcheck.py`、`v4_repo.py selfcheck` 全部通過，五支 `test_*.py` 共 16 個測試 OK。
- 未驗證：Windows 各項與發布驗收沒跑；沒對實際已部署的專案跑同步。

## 懸置事項（AI 勿自行處理）

無。
