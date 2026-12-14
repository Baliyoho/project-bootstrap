# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-14 09:34（+08）
- **交棒者**：Codex／Mac（專案審查與改進建議）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ ㊣　12.14.11｜待指派｜工作中｜交棒0次（開工 2026-12-14 11:42 +08）
- **骨架版本**：`2026-12-14`
- 本機能力：Mac mini（2026-12-13 核對過），git push 可用，Python 3.15.2，有 `uv` 與 `.venv`，Codex CLI 0.174.0（Homebrew，已登入 ChatGPT）；`claude` 不在 PATH，桌面 App 內附的 CLI 由 `CLAUDE_CODE_EXECPATH` 指到。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。Windows 11：git push 可用，Git for Windows 2.56.0，Python 3.13.15（用 `python`，`python3` 是 Store 替身、exit 49），沒有 `uv` 與 `.venv`，Codex CLI 0.174.0（npm，已登入 ChatGPT），開發人員模式已開（建得了符號連結），桌面 App 內附 Claude Code 2.1.345。

## 目前進度

- 期 0 到期 3 已退出（期 3 是 2026-12-14，Q91）。期 4 進行中。各期細節在路線圖「各期進度」。
- 狀態表 38 條通過、13 條未驗證、4 條不適用；Q90 起只靠測試或核對的需求，證據齊且兩個平台都跑過也能標通過。handoff-ab 兩工具兩平台的格都 PASS（`experiments/handoff-ab/V4-RESULTS.md`）。
- [改進建議261214.md](docs/design/temp/改進建議261214.md)（`2213daf`）依使用者要求保留完整審查對話，含 17 項發現、六批建議。僅提案，未實作。沙箱重現交棒身分誤認與清單漏報，模擬重現第二回合用量漏讀。
- 能力表：禁止操作在兩平台都已逐項試完，兩平台結果相同：Claude Code 寫得成樣式的都擋下，Codex 擋不到選項在後、`+main`、`:分支` 的 push，`rm`、`mv`、提交來源不明或含祕密的檔兩個工具都不擋，都標未達成（擋不住但照實標的算通過，Q88）。Codex＋Windows 的 `git push origin main --force` 在 `workspace-write` 下被擋、在 `danger-full-access` 下放行。「限制花費或子代理」「關掉 session 的事件」兩平台都未驗證。
- 7 個已部署專案 2026-12-14 都同步到 `2026-12-14`，「鐵律」也搬成專用規則，成果都在各自的 origin。`tools/release.py projects` 4 個已確認、3 個待確認：只剩專案原有的操作食譜不合四段格式（2 個專案）與一個沒有 `SKILL.md` 的工具目錄。7 個專案都已交棒。

## 未完成／下一步

1. 改進建議第一批（發現 1、2、3、7，`tools/repo_handoff.py`）2026-12-14 在 macOS 修好，`commit` 起要帶 `--claim`；第二批（發現 4、12，`tools/release.py`、`f46_parity.py`）同日在 macOS 修好；第三批（發現 8、9、10，範本與 `bootstrap.py`）也修好，還沒跳版、還沒同步到各專案。三批 Windows 都未驗證。其餘發現的順序由使用者決定。
2. 在 Windows 補驗，兩項分開判定：6／F30 跑 `tests/test_release_repo.py`；11／F46 跑 `docs/design/temp/f46_parity.py`（結束碼 0 才算，2 是起點或對照不合、結果不算數）。
3. 已部署專案清單在 Mac mini 的 `.git/deployed-projects.json`（不提交）。第三批的範本改動要跳版再同步，等使用者同意。
4. 期 4 還差 D10「拿掉規則用原反例重驗」：先從共用規則 2、4、6 選（理由在規則帳），先核對用量守門（建議 5），模型批次逐批請准。期 5 不提前。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**，否則驗證器「約束文件歷史配對」判 FAIL；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，「F29 停用證明」會 FAIL，照實改那一筆的 `old`；macOS 79 筆 `--jobs 2` 約 17 分鐘、Windows 82 筆 `--jobs 3` 一個多小時，背景跑。只在某個平台出現的檢查在清單標 `platform`，別的平台會略過並印「未驗證」。驗證器、檢查模組、`sync_project.py` 或 `check_system.py` 範本改了就要重跑。
- handoff-ab 的操作注意（受測登入與用量門檻、`codex_run.py` 參數、評分誤判、改起點、Windows 的暫存目錄與符號連結）在 `experiments/handoff-ab/README.md`「v4 批次的操作注意」，跑之前讀。
- 能力表：Windows 的格子改成通過或未達成時，證據要寫到「Windows」，`tests/test_capabilities_repo.py` 會查。
- 驗證器第一行 `[mode]` 說走快速還是完整；分層名單（`FULL_ONLY`、`FULL_INPUT_EXEMPT`、`QUICK_TESTS`）新增步驟或測試時照 verifier-change 食譜判斷。本機紀錄 `.git/verify-bootstrap-full.json`、`.git/sync-published-cache.json` 壞了就刪。行程數上限核心一半（`VERIFY_JOBS` 可改）。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- `docs/history.md` 只往後加，舊筆只准插入含「取代」或「更正」的狀態標記、換連結網址（驗證器會擋）；規範變動須有使用者裁定，與它同一個 commit。`main` 上的 `src/kit/` 在 v4 合進前不動。`AGENTS.md` 只剩 4 位元組的預算。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 已部署專案的 `check_system.py` 還是舊版（同步後才換）：檔案搬走還沒 stage 會丟 `FileNotFoundError`，先 stage 再跑；路線圖編號欄寫 `~~R1~~ ✅` 認不出 ID。
- zsh 不會把 `$變數` 拆成多個參數，迴圈要用 bash。Windows：文件裡的 `python3` 改用 `python`，不要把空的 heredoc 餵給 `python -`（會卡成背景 REPL）。公開 repo：結果檔不寫本機絕對路徑。

## repo 外成果

- `~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`：七個範本。Mac mini 那兩份 2026-12-14 更新到 2026-12-14（使用者同意），逐檔跟範本相同；Windows 那兩份 2026-12-11 重裝成 2026-11-21.3。
- Mac 系統暫存目錄（重開機可能清掉）：各批工作區 `pb-claude-v4-*`、`pb-codex-ab-v4*`、`pb-f50-v4`（第十七、十八批是結尾 `-q85` 的兩個），`pb-handoff-ab/claude-config`（Claude 受測的登入設定，要留著）。F50 的 transcript 匯出檔在 `~/Downloads/session-export-1796798317777.zip`。
- Windows 的 `C:\tmp`（家目錄以外，`build.py` 才不會拒絕）：`pb-f42a-win`（62／F42a 的 Windows 實測，含腳本 `f42a_win.py`，結果已寫進能力表；`codex-home/auth.json` 也是符號連結）、`pb-claude-v4-win`（第十三批，17＋1 次；裡面的 `claude-config` 是使用者登入的受測設定，要留著）、`pb-claude-v4-win-q85`（第十九批）、`pb-codex-v4-win-q85`、`pb-codex-v4-win-mid`（第十五批 6 次、第十六批 1 次，`codex-home/auth.json` 同樣是符號連結）、`pb-codex-v4-win`（第十四批 17 次；`codex-home/auth.json` 是連到 ChatGPT 登入檔的符號連結）。整理後的結果都在 `V4-RESULTS.md`。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（fetch、印 git 狀態與 origin 的 HANDOFF，跑 `tools/verify_bootstrap.py --quiet`，再寫開工標記並 push；寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）；交棒用 `tools/repo_handoff.py handoff`（repo-handoff-snapshot 食譜），中途提交用 `commit`
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-14 09:34（+08），`--staged` 判定：通過——部署包驗證 82 項全部通過（14 秒）
- 2026-12-14 macOS：完整驗證 82 項、pytest 225 項與 159 個子測試、驗證器的變異測試 81 筆全 killed（`e839460`）；`f46_parity.py` 結束碼 0（`c237801` 的內容）；handoff-ab 單元測試 32 項是上一棒跑的。未跑模型批次、部署或發布。
- 2026-12-13 Windows 11：完整驗證 84 項全過、驗證器的變異測試 82 筆全 killed（`1c056d9`）；檢查模組的變異測試 188 筆全 killed（`a16ef7b`）；handoff-ab 單元測試 32 個與各支自測通過（`1c056d9`）。
- 未驗證：`f46_parity.py` 在 Windows；`batch.py` 與 Codex 用量守門用在真的批次；`release.py` 用在正式發布；每格只跑一次，可靠性未驗證；Codex 在 `workspace-write` 下擋 `--force` 的是哪個機制；Codex 互動模式實推；能力表兩列（限制花費或子代理、關掉 session 的事件）；Windows、MacBook Pro 與 Codex 真實接棒交棒的效率（這台 Mac 的 Claude Code 中位數已達減半目標，見 `baseline.md`）；已部署專案同步後的 hook 在 Codex 端與新 session 的實際執行；Q92 改過的驗證器在 Windows；`handoff` 推送失敗後重跑只在測試裡模擬過。

## 懸置事項（AI 勿自行處理）

- [Q93](docs/design/open-questions.md)：三個待確認專案是否改寫原有食譜或補入口檔。
