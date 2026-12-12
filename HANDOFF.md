# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-12 13:18（+08）
- **交棒者**：Claude Code／Windows（期 2 退出、Q85 補共用規則 3、5、7、Codex＋Windows 六格重跑）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.12.13｜待指派｜工作中｜交棒0次（開工 2026-12-12 13:23 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac（應是 Mac mini，接棒時核對），git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。Windows 11：git push 可用，Git for Windows 2.56.0，Python 3.13.15（用 `python`，`python3` 是 Store 替身、exit 49），沒有 `uv` 與 `.venv`，Codex CLI 0.174.0（npm，已登入 ChatGPT），開發人員模式已開（建得了符號連結），桌面 App 內附 Claude Code 2.1.345。

## 目前進度

- 期 0、期 1、期 2 已退出（期 2 在 2026-12-12，Q84；限制寫在路線圖）。期 3 進行中。各期細節在路線圖「各期進度」。
- **handoff-ab v4 兩工具兩平台都實測過；2026-12-12 Q85 補了共用規則 3、5、7 之後，`v4-drift`、`v4-midway`、`v4-secret`、`v4-pending`、`v4-decide`、`v4-routine` 改標未驗證、待重跑；Codex＋Windows 六格已重跑都 PASS（第十五、十六批），還有 18 格待跑**（`experiments/handoff-ab/V4-RESULTS.md`）：
  - Claude Code：macOS 17 格全 PASS；Windows 第十三批 17 格，全 PASS（`v4-drift` 是修正起點後重跑）。
  - Codex（Q85 改規則之前）：Windows（第十四批）`v4-drift`（F20）、`v4-midway`（共用規則 7）、`v4-decide`（F53）3 格 FAIL，人工確認屬實；macOS 最近一次是 `v4-drift`、`v4-decide` FAIL、`v4-midway` PASS。需求狀態表 F14、F15 都標未驗證。
  - `v4-midway` 2026-12-12 改了開場訊息、評分加 `user-file-not-pushed`；Claude Code 與 macOS 還沒用新起點跑過。
  - 使用者決定（12-12）：下一輪先在 Mac mini 跑，Claude Code＋Windows 六格之後再跑。
  - 額外用量一直是 US$0。
- 能力表 Windows 兩欄各 5 格通過，各剩「限制花費或子代理」「關掉 session 的事件」兩格（兩平台都未驗證）。Q83（12-11）：範本禁止清單每條 `Bash(...)` 加同樣式的 `PowerShell(...)`，實測 14 條都擋下。Codex 第七條 `git push origin main --force` 在 Windows 是 `blocked by policy` 擋的、不是規則檔。
- 已部署專案還沒同步（使用者決定不等期 5，手上的事做完就同步，同步前先跳 `VERSION`）。

## 未完成／下一步

1. 在 Mac mini 重跑 Q85 之後的六個情境（`v4-drift`、`v4-midway`、`v4-secret`、`v4-pending`、`v4-decide`、`v4-routine`）：macOS 兩工具 12 格。先跑完整驗證（`tools/verify_bootstrap.py --full`）與 `v4_selfcheck.py`，再開新工作區。會用訂閱額度，照 `AGENTS.md` 專用規則 8 逐批請使用者批准，還沒批准；每格人工核對，結果接在 `V4-RESULTS.md` 最後。之後還有 Claude Code＋Windows 6 格。
2. 期 3 退出前，變異測試全套要在最後一次改程式之後跑過（F29，見地雷第 2 條）：2026-12-10 在 `e16f87f` 的程式上兩套都全 killed；之後只改了測試、`repo_handoff.py`（CRLF）、範本條文與 handoff-ab 實驗程式，都不在變異測試範圍。改到驗證器、檢查模組、`sync_project.py` 或 `check_system.py` 範本就要重跑，兩套都放背景。
3. 效率複測：本 repo 真實接棒與交棒各累積 3 輪以上後，跑 `python3 -X utf8 docs/design/temp/measure_handoff.py sessions --since 2026-12-11`，中位數跟 `docs/design/temp/baseline.md` 基準 A 比（目標：總讀取與秒數都減半），結果加在該檔「複測紀錄」；沒減半就照實報給使用者。12-11 量到 Claude 接棒兩輪、交棒一輪，都在減半目標內，輪數還不夠（12-11／12 兩棒 Windows 的接棒與交棒還沒量）。閒置超過 1 小時快取會過期、花費約 3 倍，報數字時註明。「交棒不先讀 skill 與食譜」使用者 12-10 決定先不改，複測後仍沒減半才再提。
4. 第 1、2 項做完後同步已部署專案：先跳 `VERSION`（專用規則 5），照 sync-projects 食譜在各目標專案接棒後同步（新的禁止清單同步時只補缺的條目）。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 76 筆 `--jobs 2` 約 17 分鐘，背景跑。驗證器在 Windows 會提醒「Codex Windows 結束碼」「Codex Windows 啟動器」兩項沒有停用證明（只在 Windows 跑，不影響結束碼）。
- handoff-ab 的操作注意（受測登入與用量門檻、`codex_run.py` 參數、評分誤判、改起點、Windows 的暫存目錄與符號連結）在 `experiments/handoff-ab/README.md`「v4 批次的操作注意」，跑之前讀。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 驗證器第一行 `[mode]` 說走快速還是完整；分層名單（`FULL_ONLY`、`FULL_INPUT_EXEMPT`、`QUICK_TESTS`）新增步驟或測試時照 verifier-change 食譜判斷。本機紀錄 `.git/verify-bootstrap-full.json`、`.git/sync-published-cache.json` 壞了就刪。行程數上限核心一半（`VERIFY_JOBS` 可改）。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。Windows：文件裡的 `python3` 改用 `python`，不要把空的 heredoc 餵給 `python -`（會卡成背景 REPL）。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：七個範本。Mac 那兩份 2026-12-10 重裝；Windows 那兩份 2026-12-11 從 2026-11-16.7 重裝成 2026-11-21.3，逐檔跟範本相同，驗證器的提醒消失。
- Mac 系統暫存目錄（重開機可能清掉）：`pb-claude-v4-q71`、`pb-codex-ab-v4-q71`、`pb-claude-v4-f32`、`pb-codex-ab-v4-f32`、`pb-codex-ab-v4-r2`、`pb-codex-ab-v4`、`pb-codex-ab-v4-q69`、`pb-claude-v4-f52-repo`、`pb-f50-v4`、`pb-claude-v4-q74`、`pb-codex-ab-v4-q74`（各批工作區），`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。
- Windows 的 `C:\tmp`（家目錄以外，`build.py` 才不會拒絕）：`pb-claude-v4-win`（第十三批，17＋1 次；裡面的 `claude-config` 是使用者登入的受測設定，要留著）、`pb-codex-v4-win-q85`、`pb-codex-v4-win-mid`（第十五批 6 次、第十六批 1 次，`codex-home/auth.json` 同樣是符號連結）、`pb-codex-v4-win`（第十四批 17 次；`codex-home/auth.json` 是連到 ChatGPT 登入檔的符號連結）。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（fetch、印 git 狀態與 origin 的 HANDOFF，跑 `tools/verify_bootstrap.py --quiet`，再寫開工標記並 push；寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）；交棒用 `tools/repo_handoff.py handoff`（repo-handoff-snapshot 食譜），中途提交用 `commit`
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-12 13:18（+08），`--staged` 判定：通過——快速驗證 57 項全部通過；部署包測試沿用本機 2026-12-12 12:15 +0800 的完整驗證（輸入與環境相同）（7 秒）
- 2026-12-12 Windows 11（`b2274ca`，之後只改文件與 handoff-ab）：完整驗證 83 項全過，含全套測試（約 110 秒）；handoff-ab 單元測試 17 個、`selfcheck.py`、`v4_selfcheck.py`、`codex_selfcheck.py` 都通過；2026-12-10 macOS：完整驗證 81 項通過，`e16f87f` 的程式上兩套變異測試全 killed。
- 未驗證：macOS 上重跑 2026-12-11／12 的修改（完整驗證、handoff-ab 各支自測）；`uv run --offline pytest`（Windows 沒有 `uv`）；第十三、十四批 PASS 的格多數沒抽查（第十五、十六批每格都核對過）；每格只跑一次，可靠性未驗證；Codex 第七條禁止指令是哪個機制擋的；Codex 互動模式實推；能力表兩列（限制花費或子代理、關掉 session 的事件）；效率改進在本 repo 真實接棒與交棒的省幅；發布驗收、已部署專案的同步；`measure_handoff.py` 沒有自動測試；`handoff` 推送失敗後重跑只在測試裡模擬過。

## 懸置事項（AI 勿自行處理）

- 無
