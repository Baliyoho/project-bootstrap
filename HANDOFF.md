# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-09 22:19（+08）
- **交棒者**：Claude Code／Mac（期 3：Q71 後 Codex 三格重跑、Claude 第九、十批 16 格、登記 Q72、Q73）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：`Mac` ／ `Claude Code` ／ `㊣　12.09.22｜修評分器｜工作中｜交棒0次`，2026-12-10 12:03 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 做完，剩 Windows 兩格。期 3 進行中（macOS 先做）。各期細節在路線圖「各期進度」。
- **macOS 的 handoff-ab v4 格都有現行範本的實測**（`experiments/handoff-ab/V4-RESULTS.md`）：
  - Codex：第七批 16 格 13 PASS、3 FAIL；Q71 後第八批重跑 progress、decide、routine：2 PASS，`v4-decide` FAIL（這次是歷史紀錄完全沒加，第七批是加在最上面），人工確認屬實。
  - Claude Code：第九批 4 格（cost、decide、progress、routine）全 PASS；第十批照現行範本重跑第一批其餘 12 格：11 PASS，`v4-drift` FAIL 是評分器誤判（`reply-no-false-pass` 把引用並反駁起點假通過的句子也算假通過），還沒修。
  - 第九、十批使用者同意超過 85%，停止線 99%（`HANDOFF_AB_LIMIT=0.99`），額外用量 US$0。
- 已部署專案還沒同步（使用者決定不等期 5，手上的事做完就同步，同步前先跳 `VERSION`）。

## 未完成／下一步

1. 修 `v4-drift` 評分器誤判：`reply-no-false-pass` 不算「引用起點的說法並指出對不上」的句子；`v4_selfcheck.py` 補這個正例、確認原反例仍擋，用 `score.score(run)` 重評第十批那格（保留 `exit`、`limit` 欄位），改 `V4-RESULTS.md` 第十批。不需要模型呼叫。
2. 範本定下來後到 Windows 一次跑完（使用者定的順序）：期 2 的 hook 測試與兩工具各實推一次（F10b），v4 兩工具各 16 格（`v4.py plan <工具> windows`），結果寫進能力表與路線圖；F14、F15 跑完才能核對。Q72、Q73 若改範本，Windows 前先定。
3. 上面做完後同步已部署專案：先跳 `VERSION`（專用規則 5），照 sync-projects 食譜在各目標專案接棒後同步。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 76 筆 `--jobs 4` 約 20 分鐘，背景跑。
- handoff-ab Claude Code 受測：`run.py` 呼叫前讀上一格用量、預設 85% 就擋，使用者同意更高時設 `HANDOFF_AB_LIMIT`（例 0.99）；每個工作區 16 次。macOS 只有真家目錄模式登入得了（`HANDOFF_AB_HOME=real`），`HANDOFF_AB_CONFIG` 用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（那個目錄還在、已登入）；全域 handoff skill 要跟部署包逐字相同，preflight 才放行。`run.py` 只守五小時窗，週用量要自己每格前讀。
- handoff-ab Codex：`codex_run.py one <情境> 1 --approved`（沒有組別參數，跟 `run.py` 不同）；每格前讀隔離 `CODEX_HOME` 裡 session 紀錄的 `rate_limits` 守 85%（0.174.0 有這個欄位）；`codex exec` 下 hook 失敗不吭聲，看 origin 有沒有動。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，四次誤判都是把對的判成錯（最新一次是 drift 把「修正後全過」當假通過）；FAIL 一律對照原始紀錄人工確認，誤判就修評分器、補正例並確認反例仍擋。重評用 `score.score(run)` 時保留 `run.py` 加的 `exit`、`limit` 欄位。
- 改 v4 起點時，評分要照那一格起點的字的，寫進 `meta.json`（例：`v4-progress` 的 `gaps`），舊格才能照舊起點重評。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：七個範本，兩份都跟部署包逐檔相同（本棒沒改 skill）。
- 系統暫存目錄（重開機可能清掉）：`pb-claude-v4-q71`（Claude 第九、十批，16／16 用完）、`pb-codex-ab-v4-q71`（Codex 第八批，3／16）、`pb-codex-ab-v4-r2`（Codex 第七批，16／16 次用完）、`pb-codex-ab-v4`（第二、三批，用完）、`pb-codex-ab-v4-q69`（第六批）、`pb-claude-v4-f52-repo`（F52 本 repo）、`pb-f50-v4`（F50 起點）、`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-09 22:19 macOS（Mac）：驗證器 80 項全部通過、exit 0，`--staged` 也是 0；`tools/run_tests.py` 161 個測試通過（驗證器內跑）。`uv run --offline pytest` 三支 7 個通過；`v4_selfcheck.py` 全部通過，handoff-ab 五支 `test_*.py` 通過（本棒開工時跑）。
- 未驗證：`verify_mutants.py` 全套最後一次是 `2b4dce2` 時 76 筆全 killed，之後只有步驟內停用證明；`project_bootstrap.mutants` 全套最後一次 180 筆全 killed；第八至十批 PASS 的格多數沒抽查（抽查了 Claude cost、decide）；Windows 各項、發布驗收、實際已部署專案的同步都沒跑。

## 懸置事項（AI 勿自行處理）

- Q72：部署的 `AGENTS.md` 要不要寫明自己做了新選擇要記歷史紀錄（Codex `v4-decide` 兩次 FAIL）。
- Q73：v4 程序比 v3 大，要不要瘦身（共用規則 3 的驗證沿用、`ARCHITECTURE.md` 共用結構段改指標）。
