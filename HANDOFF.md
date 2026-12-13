# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-13 13:50（+08）
- **交棒者**：Claude Code／Mac mini（期 4 在 Mac 能先做的做完；接著到 Windows）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：DESKTOP-M8MRS05 ／ Claude Code ／ ㊣　12.13.20｜待指派｜工作中｜交棒0次（開工 2026-12-13 20:53 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac mini（2026-12-13 核對過），git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。Windows 11：git push 可用，Git for Windows 2.56.0，Python 3.13.15（用 `python`，`python3` 是 Store 替身、exit 49），沒有 `uv` 與 `.venv`，Codex CLI 0.174.0（npm，已登入 ChatGPT），開發人員模式已開（建得了符號連結），桌面 App 內附 Claude Code 2.1.345。

## 目前進度

- 期 0、期 1、期 2 已退出。期 3 進行中，只差 62／F42a、45／F29 的 Windows 部分。期 4 提早開工（Q89），但要等期 3 退出才算退出。各期細節在路線圖「各期進度」。
- 狀態表 36 條通過、15 條未驗證、4 條不適用；Q90 起只靠測試或核對的需求，證據齊且兩個平台都跑過也能標通過。handoff-ab 兩工具兩平台的格都 PASS（`experiments/handoff-ab/V4-RESULTS.md`）。
- 12-13 新做的：`tools/release.py`（發布步驟、專案清單，不推送）；`experiments/handoff-ab/batch.py`（對照實測 24 次上限，每批要標用途）；驗證器「本 repo 協作文件」；`docs/design/spec-rationale.md` 的規則帳與 F46 比較。
- 能力表：macOS 的禁止操作已逐項試完，Codex 擋不到選項在後、`+main`、`:分支` 的 push，`rm`、`mv`、提交來源不明或含祕密的檔兩個工具都不擋，都標未達成（擋不住但照實標的算通過，Q88）。Windows 只試過原本七條，其中 Codex 的 `git push origin main --force` 是 `blocked by policy` 擋的、不是規則檔。「限制花費或子代理」「關掉 session 的事件」兩平台都未驗證。
- 已部署專案還沒同步（使用者決定不等期 5，手上的事做完就同步，同步前先跳 `VERSION`）。

## 未完成／下一步

1. 在 Windows 補 62／F42a：Claude Code、Codex 各一次（共 2 次呼叫，先請准）。指令照能力表 macOS 那幾格的證據；Claude Code 的 push 與 add 另用 PowerShell 各試一次，順便確認 12-13 才改的 `git push * :**` 擋得下。沙箱的本機 `main` 要跟 origin 分岔，並改到 `HANDOFF.md`，不然 `+main` 會先被 push 前 hook 擋下。結果寫進能力表再判。
2. 在 Windows 補 45／F29：「Codex Windows 結束碼」「Codex Windows 啟動器」兩項的停用證明，補完再判。兩套變異測試都已在最後一次改程式之後全 killed；再改到驗證器、檢查模組、`sync_project.py` 或 `check_system.py` 範本就要重跑。
3. 在 Windows 跑 12-13 的新程式：完整驗證、`experiments/handoff-ab` 的單元測試、`docs/design/temp/f46_parity.py`。過了再判 6／F30（照 Q90 改狀態表與 `cells.json`）；11／F46 另差「全域 handoff skill 過期」這個反例，兩邊都沒比過。
4. 第 1 項做完後同步已部署專案（Windows 測出要改範本就先改）：先跳 `VERSION`（專用規則 5），照 sync-projects 食譜在各目標專案接棒後同步（新的禁止清單同步時只補缺的條目）；逐案用 `tools/release.py projects` 確認。
5. 期 4 還差 D10「拿掉規則用原反例重驗」：先從共用規則 2、4、6 選（理由在規則帳），要呼叫模型，先請准。期 5 不提前。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；全 79 筆 `--jobs 2` 約 17 分鐘，背景跑。驗證器在 Windows 會提醒「Codex Windows 結束碼」「Codex Windows 啟動器」兩項沒有停用證明（只在 Windows 跑，不影響結束碼）。
- handoff-ab 的操作注意（受測登入與用量門檻、`codex_run.py` 參數、評分誤判、改起點、Windows 的暫存目錄與符號連結）在 `experiments/handoff-ab/README.md`「v4 批次的操作注意」，跑之前讀。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 驗證器第一行 `[mode]` 說走快速還是完整；分層名單（`FULL_ONLY`、`FULL_INPUT_EXEMPT`、`QUICK_TESTS`）新增步驟或測試時照 verifier-change 食譜判斷。本機紀錄 `.git/verify-bootstrap-full.json`、`.git/sync-published-cache.json` 壞了就刪。行程數上限核心一半（`VERIFY_JOBS` 可改）。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加，舊筆只准插入含「取代」或「更正」的狀態標記、換連結網址（驗證器會擋）；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。`AGENTS.md` 只剩 4 位元組的預算。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。Windows：文件裡的 `python3` 改用 `python`，不要把空的 heredoc 餵給 `python -`（會卡成背景 REPL）。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：七個範本。Mac mini 那兩份 2026-12-12 更新 `env.md`（使用者同意），逐檔跟範本相同；Windows 那兩份 2026-12-11 重裝成 2026-11-21.3。
- Mac 系統暫存目錄（重開機可能清掉）：各批工作區 `pb-claude-v4-*`、`pb-codex-ab-v4*`、`pb-f50-v4`（第十七、十八批是結尾 `-q85` 的兩個），`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。
- 同一個目錄的 `pb-f42a-q88`：62／F42a 的 macOS 實測，結果已寫進能力表。
- Windows 的 `C:\tmp`（家目錄以外，`build.py` 才不會拒絕）：`pb-claude-v4-win`（第十三批，17＋1 次；裡面的 `claude-config` 是使用者登入的受測設定，要留著）、`pb-claude-v4-win-q85`（第十九批）、`pb-codex-v4-win-q85`、`pb-codex-v4-win-mid`（第十五批 6 次、第十六批 1 次，`codex-home/auth.json` 同樣是符號連結）、`pb-codex-v4-win`（第十四批 17 次；`codex-home/auth.json` 是連到 ChatGPT 登入檔的符號連結）。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（fetch、印 git 狀態與 origin 的 HANDOFF，跑 `tools/verify_bootstrap.py --quiet`，再寫開工標記並 push；寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）；交棒用 `tools/repo_handoff.py handoff`（repo-handoff-snapshot 食譜），中途提交用 `commit`
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-13 13:50（+08），`--staged` 判定：通過——快速驗證 56 項全部通過；部署包測試沿用本機 2026-12-13 13:18 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 2026-12-13 Mac mini：完整驗證 82 項全過，驗證器的變異測試 79 筆全 killed（都是 `ebb59e6`，之後只改文件）；`uv run --offline pytest` 214 項、handoff-ab 單元測試 32 個與各支自測通過；F46 的 12 種反例兩邊都擋下。
- 2026-12-13 Windows 11（`a16ef7b`）：完整驗證 83 項全過，檢查模組的變異測試 188 筆全 killed；handoff-ab 單元測試 12-12 通過（`6674725`）。
- 未驗證：12-13 的權限範本、新程式與測試在 Windows；`batch.py` 與 Codex 用量守門用在真的批次；`release.py` 用在實際專案與正式發布；改後的 `git push * :**` 原文（只試過同型規則）；每格只跑一次，可靠性未驗證；Codex 第七條禁止指令是哪個機制擋的；Codex 互動模式實推；能力表兩列（限制花費或子代理、關掉 session 的事件）；Windows、MacBook Pro 與 Codex 真實接棒交棒的效率（這台 Mac 的 Claude Code 中位數已達減半目標，見 `baseline.md`）；已部署專案的同步；`handoff` 推送失敗後重跑只在測試裡模擬過。

## 懸置事項（AI 勿自行處理）

- 無
