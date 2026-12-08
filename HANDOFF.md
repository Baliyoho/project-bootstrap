# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 13:47（+08）
- **交棒者**：Claude Code／Mac（I8：F29 第四批停用證明，驗證器 75 項全部涵蓋）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`（本機與 origin 一致、沒有未提交的東西）
- **工作中**：Mac ／ Claude Code ／ 12.08.15 接棒（開工 2026-12-08 15:27 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試用 `uv run --offline pytest` 跑）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。

## 目前進度

- 期 0、期 1 已退出；期 2 還沒開工。前兩棒做 I8（路線圖 I8 那列有逐項證據，狀態仍是未達成）。
- 三支驗證程式最後一行改成三種判定，結束碼 0 通過、1 未驗證、2 未達成；`verify_state.py` 拿掉 `--strict`／`OPTIONAL`，缺憑證、連不上、未填都回 1。
- 部署的 `check_system.py` 新增第 9 項理由連結（F6）、第 10 項歷史配對（F51）、第 11 項結構（F53：必備路徑、段落標題、孤兒文件、專案本體路徑）；範本的專用規則 1、2 補上理由連結與錨點。
- 驗證器新增：約束文件歷史配對（F51）、版本更替殘留（舊名，D16）、範本不引用不部署的東西（F53）、結構核對、F29 停用證明，共 76 項。
- 使用者決定並已執行：共用檔的 `source:` 標記改叫 `src/kit`（開場 hook 新舊都認）；hook 與程式註解裡的需求、決策與查核編號全部清掉；「現況索引」改名「需求狀態表」。三筆都記在 `docs/history.md`。
- F29（驗證器部分）：`tools/verify_mutants.py` 照 `tools/verify_mutants.json` 每筆停用一項檢查、在 repo 複本重跑驗證；74 筆全部讓對應項目 FAIL，連同步驟內停用的 5 項，驗證器 75 項（不含「F29 停用證明」自己）都有停用證明。原本只查真實狀態的 16 項已把判斷抽成函式、在步驟裡補反例。

## 未完成／下一步

1. 期 2「跨工具與跨平台」：兩支 hook 與測試搬到 Codex 與 Windows，補能力表；退出條件見路線圖「分期與退出條件」。
2. D16 殘留（期 5 前清完，驗證器列為提醒）：`experiments/handoff-ab` 的程式還用舊欄位名與舊標記（期 3 改考 v4 範本時一起改）；`check_system.py` 專案設定區兩個 `PROJECT-BOOTSTRAP.md` 豁免路徑。結構表標必備的 `.codex/config.toml` 範本還沒裝（I12，期 3）。
3. 本 repo 跟部署結構還差的（`ARCHITECTURE.md`「共用結構」段）：README 段落、`CHANGELOG.md` 只寫改了什麼、`.gitignore`／`.gitattributes` 的產生區段、`.codex/config.toml`；skill、hook、文件檢查是「例外」，刻意不對齊。
4. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](docs/design/open-questions.md)）。
5. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草。食譜寫法定了才把 `docs/maintenance.md` 拆成食譜 skill 並退役；拆之前先問「AGENTS 寫作規範」改放哪裡，連帶改連結、驗證器的理由連結檢查與 `tests/test_trail_repo.py`。
6. 使用者 2026-11-21 排定「之後再辦」：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 照設計原則把現況與經過分開。沒要求就不動。

## 地雷與注意事項

- **約束文件的純文字校正，commit 訊息要寫「純文字校正」**：驗證器「約束文件歷史配對」把改了約束文件或共用制度、同一個 commit 沒改 `docs/history.md` 也沒寫這四個字的 commit 判 FAIL（使用者 12-08 選定）；路線圖只比「分期與退出條件」、範本說明只比第 2 節。
- 改了被 `tools/verify_mutants.json` 指到的程式行，驗證器「F29 停用證明」會因原文不再恰好出現一次而 FAIL，照實改那一筆的 `old`；新增檢查時記得補一筆或在步驟裡自己停用重跑（`F29_IN_STEP`），否則它會從通過退回提醒。停用要停在反例與真實狀態共用的判斷上，只停真實狀態那一行會存活。`verify_mutants.py` 74 筆 `--jobs 4` 約 20 分鐘，背景跑。
- 部署後 `check_system.py` 的日期標頭只查 `DATED_DIRS`（本 repo 是 `AGENTS.md`、`ARCHITECTURE.md`、`docs/roadmap.md`），README 不查；寫反例時檔名要落在範圍內。
- `check_system.py` 第 11 項會把沒出現在 `ARCHITECTURE.md` 的 Markdown 報成孤兒：驗證器裡加探針文件的情境要把它列進索引；`docs/` 這種一層資料夾只認查找索引。
- 驗證器從 `AGENTS.md` 連到的路線圖「各期進度」表判斷期 1、期 5 是否退出（期 5 已退出後 D16 舊名殘留改成 FAIL），從需求檔頭「> 版本：N。」讀現行版本；改這兩處時保留格式。
- 常態入口預算的數字只在範本說明第 2 節「常態入口預算」，驗證器照句型讀；改數字要連 `check_system.py.tmpl` 開頭的常數一起改。必備路徑與段落標題的常數同樣由驗證器核對跟結構表、範本一致。
- 改範本或 `installer.py`、`sync_project.py` 後跑 `python3 -X utf8 tools/build_kit.py` 重生 `bootstrap.py`，同一個 commit；`source:` 標記不手改。本 repo 的兩支 repo hook 與 `AGENTS.md` 共用制度是範本的逐字副本，改範本後重貼。
- 改了 skill 範本裡拆分前就有的句子，`tools/skill_split_baseline.json` 的 `rewritten` 要補一筆；用插入的方式改，不要整份重新序列化（格式會整份變）。
- 新增產生的區段時，`owners.json` 要宣告 `regions`，`sync_project.py` 的 `REGIONS`／`HANDLED` 跟著動。
- 需求狀態表的判定一律未驗證或不適用；`registry` 不接受「通過」。突變檢查（`cd src && python3 -X utf8 -m project_bootstrap.mutants --only <測試模組>`）在改 `registry`、`trail_sources`、`contradictions` 的邏輯後自己跑。
- `docs/history.md` 只往後加，舊筆只能補狀態標記；規範變動須有使用者裁定，與 `docs/history.md` 同一個 commit。v4 文件只互相引用，程式與紀錄只寫純文字路徑。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布。跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 全域 handoff skill（`~/.claude/skills/handoff/`，2026-11-20.2，舊標記）比範本舊；本 repo 例外 2 讀它，但交棒快照的欄位以本檔與範本為準。要不要補裝由使用者決定。

## repo 外成果

- 無。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 76 項全部通過、2 項提醒（版本更替殘留（舊名）、全域 handoff skill 比範本舊），「F29 停用證明」通過（75 項），exit 0，`--staged` 也是 0；`tools/run_tests.py` 163 個測試通過；`uv run --offline pytest` 三支外部套件測試 7 passed；`tools/verify_mutants.py` 74 筆全部 killed。
- 未驗證：`project_bootstrap.mutants` 沒跑（沒改 `registry`、`trail_sources`、`contradictions`）；handoff-ab、Codex、Windows 與發布驗收都沒跑；沒對實際已部署的專案跑同步。

## 懸置事項（AI 勿自行處理）

- 無。
