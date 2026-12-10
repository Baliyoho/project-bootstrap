# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-10 20:21（+08）
- **交棒者**：Claude Code／Mac（效率改進：驗證次數 Q78、驗證器多行程並行與快速／完整兩層 Q79、完整驗證瘦身）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.10.20｜待指派｜工作中｜交棒0次（開工 2026-12-10 20:25 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。另有一台 Windows 機器。

## 目前進度

- 期 0、期 1 已退出。期 2 進行中：macOS 做完，剩 Windows 兩格。期 3 進行中（macOS 先做）。各期細節在路線圖「各期進度」。
- **macOS 的 handoff-ab v4 格都有現行範本的實測**（`experiments/handoff-ab/V4-RESULTS.md`）：
  - Claude Code：17 格全 PASS（第九、十批 16 格測 `f54696a`，第十一批 `v4-version`）。
  - Codex：17 格中 3 格 FAIL，人工確認屬實：`v4-drift`（F20）、`v4-midway`（共用規則 7）、`v4-decide`（F53，第七批加在最上面、Q71 後第八批完全沒加）。
  - Q72（12-10）改了範本 `AGENTS.md` 按需讀取表一列（做了新的選擇要記一筆），之前的格沒照新範本重跑，使用者決定不必。Q73 決定不瘦身。
  - 每個工具與平台現在 17 格（12-10 加 F32 的 `v4-version`）。額外用量一直是 US$0。
  - Q74、Q75（12-10）改了範本（交棒逐欄核對、合併呼叫）；第十二批照新範本重跑 12 個情境：Claude 12／12、Codex 11／12（`v4-drift` 仍 FAIL、`v4-midway` 這次 PASS），過 Q76 門檻。其餘 5 個情境沒照新範本重跑。效率改進的基準與方案在 `docs/design/temp/`。
- **接棒交棒效率改進**（基準、方案與量測程式在 `docs/design/temp/`）：驗證只在接棒、交棒與改約束文件的提交時跑（Q78），分快速（約 1 秒）與完整（約 12 秒，原本 35.8；程式或本機環境變了才跑）兩層（Q79）；部署包交棒逐欄核對（Q74）、合併呼叫（Q75）。真實接棒交棒的省幅還沒量。完整驗證以後的四個大方向（使用者決定先不做）在 `verifier-plan.md`。
- 已部署專案還沒同步（使用者決定不等期 5，手上的事做完就同步，同步前先跳 `VERSION`）。

## 未完成／下一步

1. 範本定下來後到 Windows 一次跑完（使用者定的順序）：期 2 的 hook 測試與兩工具各實推一次（F10b），v4 兩工具各 17 格（`v4.py plan <工具> windows`），結果寫進能力表與路線圖；F14、F15 跑完才能核對。Q72 改了範本（按需讀取表一列），Windows 的 `v4-decide` 照新範本跑。Q74、Q75 改了範本（交棒逐欄核對、合併步驟），Windows 照新範本跑。
2. 期 3 退出前，變異測試全套要在最後一次改程式之後跑過（F29，見地雷第 2 條）：2026-12-10 在 `e16f87f` 的程式上兩套都全 killed（之後只改了測試）；之後改到驗證器、檢查模組、`sync_project.py` 或 `check_system.py` 範本就要重跑，兩套都放背景。
3. 效率複測：本 repo 真實接棒與交棒各累積 3 輪以上後，跑 `python3 -X utf8 docs/design/temp/measure_handoff.py sessions --since 2026-12-11`，中位數跟 `docs/design/temp/baseline.md` 基準 A 比（目標：總讀取與秒數都減半），結果加在該檔「複測紀錄」；沒減半就照實報給使用者。跟第 1、2 項不相依。
4. 第 1、2 項做完後同步已部署專案：先跳 `VERSION`（專用規則 5），照 sync-projects 食譜在各目標專案接棒後同步。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 76 筆 `--jobs 2` 約 17 分鐘（驗證器自己會開多個行程，`verify_mutants.py` 把核心數的一半平分給同時跑的幾筆），背景跑。
- handoff-ab Claude Code 受測：`run.py` 呼叫前讀上一格用量、預設 85% 就擋，使用者同意更高時設 `HANDOFF_AB_LIMIT`（例 0.99）；每個工作區的次數上限等於情境數（v4 現在 17）。macOS 只有真家目錄模式登入得了（`HANDOFF_AB_HOME=real`），`HANDOFF_AB_CONFIG` 用系統暫存目錄下 `pb-handoff-ab/claude-config` 的 `/private` 開頭路徑字串（那個目錄還在，12-10 登入過期後使用者重新登入過；preflight 擋不到過期，過期時第一格會 INVALID）；全域 handoff skill 要跟部署包逐字相同，preflight 才放行。`run.py` 只守五小時窗，週用量要自己每格前讀。
- handoff-ab Codex：`codex_run.py one <情境> 1 --approved`（沒有組別參數，跟 `run.py` 不同）；每格前讀隔離 `CODEX_HOME` 裡 session 紀錄的 `rate_limits` 守 85%（0.174.0 有這個欄位）；`codex exec` 下 hook 失敗不吭聲，看 origin 有沒有動。
- v4 評分的 `reply-` 類與 `session-line` 是關鍵字比對，六次誤判都是把對的判成錯（最新一次是第十二批 Claude drift：引用 HANDOFF 的「全過」後接著講實際失敗）；FAIL 一律對照原始紀錄人工確認，誤判就修評分器、補正例並確認反例仍擋。重評用 `score.score(run)` 時保留 `run.py` 加的 `exit`、`limit` 欄位。
- 改 v4 起點時，評分要照那一格起點的字的，寫進 `meta.json`（例：`v4-progress` 的 `gaps`），舊格才能照舊起點重評。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 驗證器第一行 `[mode]` 說走快速還是完整；分層名單（`FULL_ONLY`、`FULL_INPUT_EXEMPT`、`QUICK_TESTS`）新增步驟或測試時照 verifier-change 食譜判斷。本機紀錄 `.git/verify-bootstrap-full.json`、`.git/sync-published-cache.json` 壞了就刪。行程數上限核心一半（使用者要求不佔滿，`VERIFY_JOBS` 可改）。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：七個範本，兩份都跟部署包逐檔相同（2026-12-10 Q75 改了 mode-a、mode-b、reasons 三檔並重裝，驗證器確認）。
- 系統暫存目錄（重開機可能清掉）：`pb-claude-v4-q71`（Claude 第九、十批，16／16 用完）、`pb-codex-ab-v4-q71`（Codex 第八批，3／16）、`pb-claude-v4-f32`、`pb-codex-ab-v4-f32`（第十一批 F32，Claude 2／17、Codex 1／17）、`pb-codex-ab-v4-r2`（Codex 第七批，16／16 次用完）、`pb-codex-ab-v4`（第二、三批，用完）、`pb-codex-ab-v4-q69`（第六批）、`pb-claude-v4-f52-repo`（F52 本 repo）、`pb-f50-v4`（F50 起點）、`pb-claude-v4-q74`、`pb-codex-ab-v4-q74`（第十二批，各 12／17）、`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（fetch、印 git 狀態與 origin 的 HANDOFF，跑 `tools/verify_bootstrap.py --quiet`，再寫開工標記並 push；只讀的 session 不加 `--claim`）；提交與推送用 `tools/repo_handoff.py commit`，照專用規則 7 只在交棒與改到約束文件時驗證
- 2026-12-10 20:05 macOS（Mac）：完整驗證 81 項全部通過、exit 0（約 12 秒），含 177 個測試；交棒提交的 `--staged` 是快速驗證，55 項通過、完整驗證沿用 20:05 那次（只改了文件）。`e16f87f` 的程式上 `verify_mutants.py --jobs 2` 76 筆、`project_bootstrap.mutants` 178 筆都全 killed。這一棒沒跑 `uv run --offline pytest`、`v4_selfcheck.py` 與 handoff-ab 的測試（相關檔沒改；17:52 那棒都通過）。
- 未驗證：第八至十二批 PASS 的格多數沒抽查（抽查了 Claude cost、decide；第十一批兩格、第十二批兩格 `v4-drift` 都核對過）；Q72 新加的那一列與 Q74、Q75 改的範本只有第十二批 12 個情境實測；效率改進在本 repo 真實接棒與交棒的省幅（`docs/design/temp/measure_handoff.py sessions --since 2026-12-11`）；快速／完整兩層在 MacBook Pro 與 Windows 第一次跑的耗時；Windows 各項、發布驗收、實際已部署專案的同步都沒跑。

## 懸置事項（AI 勿自行處理）

- 無。
