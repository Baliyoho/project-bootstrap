# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 23:05（+08）
- **交棒者**：Claude Code／Mac（期 3：F42a 工具內實測、handoff-ab v4 情境與 Claude Code macOS 第一批）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ 12.09.10｜handoff-ab v4 第二批（2026-12-09 10:58 開工）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試用 `uv run --offline pytest` 跑），Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 部分做完，剩 Windows 兩格。期 3 進行中（使用者 12-08 決定期 2 沒退出就在 macOS 先做）。
- 期 3 已做：F28 開場 hook、`permissions.deny` 範本、Codex 規則檔（Q68 (a)）、handoff-ab fixture 改 v4 欄位、部署 `check_system.py` 第 12 項。
- F42a 在工具內實測（使用者批准，2 個 session）：能力表 macOS 兩格改判。Claude Code 七條禁止操作都被 deny 擋下 → 通過；Codex 擋下六條，`git push origin main --force` 執行成功 → 未達成（使用者決定照實記著，不補規則）。
- handoff-ab v4：`HANDOFF_AB_ROUND=v4` 有 13 個情境（`experiments/handoff-ab/v4.py`），涵蓋 F1、F2、F3、F5、F9b、F10a、F11、F13、F16a、F19、F20、F23、F28、F42b、F43a、F43b、F44a、F44b、F48、F50（不能改名那一半）、F55；關鍵檢查標需求，`v4_selfcheck.py` 每項一份反例與停用證明（F29），F19 三種跡象各有反例；評分說明 `V4-SCENARIOS.md`。
- 第一批 Claude Code（Opus 5.5）、macOS 13 格全 PASS（使用者分兩次批准，共 13 次呼叫）；評分器兩次誤判（白話回報、粗體 session 行）已修並重評，fixture 兩處雜訊（drift 交棒者行、owner commit 作者）已修；結果在 `experiments/handoff-ab/V4-RESULTS.md`。

## 未完成／下一步

1. handoff-ab v4 第二批：Codex CLI、macOS 13 格。開跑前照專用規則 8 用 `HANDOFF_AB_ROUND=v4 python3 -X utf8 experiments/handoff-ab/v4.py plan codex macos` 報批次請准；`codex_run.py` 的 `preflight` 先過（隔離 `CODEX_HOME`，`auth.json` symlink 到登入檔，見 README）。
2. 期 3 還缺：F52、F53 的情境；能改名工具（桌面 App）的 F50；F14、F15 要等 Codex 與 Windows 各跑完才能核對。
3. 期 2 的 Windows 兩格與 v4 情境的 Windows 批次，到 Windows 機器做：跑 `tests/test_bootstrap_repo.py` 的 hook 測試、兩工具各實推一次（F10b）、v4 兩工具各 13 格；結果寫進能力表與路線圖。
4. 本 repo 還沒裝 `.codex/rules/handoff.rules`（`ARCHITECTURE.md`「共用結構」段列為差距）。
5. 使用者 2026-11-21 排定「之後再辦」：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 把現況與經過分開。沒要求就不動。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 75 筆 `--jobs 4` 約 20 分鐘，背景跑。
- handoff-ab Claude Code 受測：macOS 只有真家目錄模式登入得了，設定目錄用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（`HANDOFF_AB_HOME=real`、`HANDOFF_AB_CONFIG`）；全域 handoff skill 要跟部署包逐字相同，preflight 才放行。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，兩次誤判都是把對的判成錯；FAIL 一律對照原始紀錄人工確認，誤判就修評分器並確認反例仍擋。
- Codex 實測：`codex exec` 下 hook 失敗完全不吭聲，看 origin 有沒有動；`--trust` 會把路徑永久寫進 `~/.codex/config.toml`，用完要刪（handoff-ab 用隔離 `CODEX_HOME`，不碰真設定）。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- push 前 hook 只看指令裡有沒有 `git push` 字樣；權限規則都是字面比對，擋不到的照實寫在能力表，改它們要使用者決定。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`：使用者 12-08 同意後換成部署包 `2026-11-21.3` 的七個範本（逐檔比對相同）；舊版備份在那台 Mac 的 session 暫存目錄，可能已被清掉。`~/.codex/skills/handoff/` 仍是 `2026-11-20.2`，要不要換由使用者決定（驗證器會提醒）。
- handoff-ab 第一批原始紀錄在那台 Mac 系統暫存目錄下的 v4 工作區（重開機可能清掉），整理後的結果已在 `V4-RESULTS.md`。
- F42a 沙箱與 `~/.codex/config.toml`：沙箱是暫存目錄；`--trust` 加的那一行已刪，跟實測前的備份逐字相同。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 78 項全部通過、1 項提醒（`~/.codex/skills/handoff` 比部署包舊），exit 0，`--staged` 也是 0；`tools/run_tests.py` 158 個測試通過；`experiments/handoff-ab/` 的 `selfcheck.py`（第一輪、第二輪）、`codex_selfcheck.py`、`v4_selfcheck.py`（140 項）全部通過，五支 `test_*.py` 共 16 個測試 OK。
- 未驗證：這一棒沒跑 `uv run --offline pytest` 三支外部套件測試、`verify_mutants.py` 與 `project_bootstrap.mutants`；Windows、Codex 的 v4 情境、F52、F53、能改名工具的 F50 與發布驗收都沒跑；沒對實際已部署的專案跑同步。

## 懸置事項（AI 勿自行處理）

- Q65：其餘六份部署文件的十欄規定。路線圖寫期 3 開跑前要裁定、期 3 考的範本含裁定後的規定；第一批是在 Q65 未裁定時跑的，裁定若改到受測範本，受影響的格照 D2 改標未驗證、重跑另外請准。
- Q67：handoff skill 的十欄規定。
