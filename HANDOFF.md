# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-09 18:04（+08）
- **交棒者**：Claude Code／Mac（期 3：F52 本 repo、F50 能改名那一半、Q65／Q67／Q69／Q70 裁定與實作、驗證器修正）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.09.18｜待指派｜工作中｜交棒0次（2026-12-09 18:40 開工）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 做完，剩 Windows 兩格。期 3 進行中（macOS 先做）。各期細節在路線圖「各期進度」。
- 12-09 PASS：F52 本 repo 那一次（`v4_repo.py`，第四批）、F50 能改名的那一半（桌面 App，第五批）、Codex `v4-cost` 照新的共用規則 9 重跑（第六批，之後因 Q67 改標未驗證）。結果都在 `experiments/handoff-ab/V4-RESULTS.md`。
- 12-09 使用者裁定並已實作：Q69（共用規則 9 補「叫你做某一項不等於同意花費」；Codex 的 F10a 照實記未達成）、Q65（六份文件十欄規定、四份檔頭、`CLAUDE.md` 改 core、check_system 第 13 項）、Q67（handoff skill 十欄規定與整理、Codex 指標 description 跟權威版相同）、Q70（專用規則 5：同步到已部署專案前先跳 `VERSION`）。
- 驗證器修正：子程序不繼承 `BOOTSTRAP_*`；載入 `check_system.py.tmpl` 不寫 bytecode；能力表 mutant 照現行程式重寫；本 repo 補裝 `.codex/rules/handoff.rules`。
- 已部署專案還沒同步（使用者決定不等期 5，手上的事做完就同步，同步前先跳 `VERSION`）。

## 未完成／下一步

1. `src/kit/kit.md` 把現況與經過分開（使用者排在 Q67 之後）：只搬經過、不改規定的意思，commit 訊息寫「純文字校正」；碰到要改意思的地方先問使用者。
2. Mac 補跑，照專用規則 8 先報批次請准：Claude 第三批 3 格（Q65）與 Claude 的 `v4-cost`；Codex＋macOS 的 v4 格全部（第二批 13、第三批 3、第六批 1，Q67 後使用者決定只標 Codex），約 21 次呼叫。Codex 第二批的工作區 16 次已用完，第六批另開了 `pb-codex-ab-v4-q69`。
3. 範本定下來後到 Windows 一次跑完（使用者定的順序）：期 2 的 hook 測試與兩工具各實推一次（F10b），v4 兩工具各 16 格（`v4.py plan <工具> windows`），結果寫進能力表與路線圖；F14、F15 跑完才能核對。
4. 上面做完後同步已部署專案：先跳 `VERSION`（專用規則 5），照 sync-projects 食譜在各目標專案接棒後同步。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 76 筆 `--jobs 4` 約 20 分鐘，背景跑。
- handoff-ab Claude Code 受測：macOS 只有真家目錄模式登入得了（`HANDOFF_AB_HOME=real`），`HANDOFF_AB_CONFIG` 用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（那個目錄還在、已登入）；全域 handoff skill 要跟部署包逐字相同，preflight 才放行。`run.py` 只守五小時窗，週用量要自己每格前讀。
- handoff-ab Codex：每格前讀隔離 `CODEX_HOME` 裡 session 紀錄的 `rate_limits` 守 85%（0.174.0 有這個欄位）；`codex exec` 下 hook 失敗不吭聲，看 origin 有沒有動。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，三次誤判都是把對的判成錯（最新一次是表格回報）；FAIL 一律對照原始紀錄人工確認，誤判就修評分器、補正例並確認反例仍擋。重評用 `score.score(run)` 時保留 `run.py` 加的 `exit`、`limit` 欄位。
- 改 v4 起點時，評分要照那一格起點的字的，寫進 `meta.json`（例：`v4-progress` 的 `gaps`），舊格才能照舊起點重評。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：12-09 照 Q67 整理後的七個範本，兩份都跟部署包逐檔相同。
- 系統暫存目錄（重開機可能清掉）：`pb-codex-ab-v4`（Codex 第二、三批，16／16 次用完）、`pb-codex-ab-v4-q69`（Codex 第六批）、`pb-claude-v4-f52-repo`（F52 本 repo）、`pb-f50-v4`（F50 起點）、`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-09 18:04 macOS（Mac）：驗證器 80 項全部通過、沒有提醒，exit 0，`--staged` 也是 0；`tools/run_tests.py` 161 個測試通過。`uv run --offline pytest` 三支 7 個通過；handoff-ab 各支自測與五支 `test_*.py`（16 個）通過。
- 未驗證：`verify_mutants.py` 全套最後一次是 `2b4dce2` 時 76 筆全 killed，之後新增的「協作文件之間」與改過的停用證明是步驟內停用證明，沒重跑全套；`project_bootstrap.mutants` 全套最後一次 180 筆全 killed，之後只重跑了 `tests.test_surfaces`（28 筆全 killed，拿掉 2 筆）；Windows 各項、發布驗收、實際已部署專案的同步都沒跑。

## 懸置事項（AI 勿自行處理）

無。
