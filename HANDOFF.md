# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-07 22:36（+08）
- **交棒者**：Claude Code／Mac（v4 期 1：本 repo 對齊部署結構：歷史紀錄、檔名、路線圖、AGENTS 例外）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.07.22｜設計文件歸入資料夾｜工作中｜交棒0次（2026-12-07 22:41 +08 開工）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試可用 `uv run --offline pytest` 跑）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。

## 目前進度

- 期 0 已退出（2026-12-06）；期 1 進行中，各期與 I1–I14 的狀態見[路線圖](docs/roadmap.md)。
- 這一輪（使用者要求本 repo 照部署出去的檔案結構）：`ARCHITECTURE.md` 改成部署結構的五段，「共用結構」段列出本 repo 跟部署結構的差距；理由檔歷史紀錄封存到 `archive/docs/`；歷史紀錄改成 `docs/history.md`（記本 repo 所有決定與被取代的理由，換版不封存，加「前提變更」一節）；八份 v4 文件拿掉檔名的 `-v4`，驗證器改從需求檔頭「> 版本：4。」讀現行版本；路線圖獨立成 `docs/roadmap.md`（分期、各期進度、項目表）；`AGENTS.md` 專案專用段分成「專用規則」（1–7）、「例外」（1–2）、「按需讀取」。每項決定都記在 `docs/history.md`。

## 未完成／下一步

1. 期 1 照[路線圖](docs/roadmap.md)「各期進度」期 1 那列的順序做（12-07 定）：A-1（版本標記）、A-2（結構表已定部分與安裝程式規格併進範本說明第 1、2 節）做完；B-3（交接文件範本：加「repo 外成果」一節與「驗證指令」欄，改名「工作分支」「預設分支」「專案驗證與期望快照」）做完；B-4（共用規則 9 條改 15 條，D15 改成本 repo 專用規則 8）做完；下一步是 C-5：I7 安裝與更新（`owners.json` 細分到區段與設定鍵、產生的區段、F36 分區改動測試、`sync_project.py` 三個改名搬檔）；各項缺什麼見路線圖「項目」；退出條件見「分期與退出條件」。
2. 本 repo 跟部署結構還差的（`ARCHITECTURE.md`「共用結構」段）：README 段落、`CHANGELOG.md` 只寫改了什麼、理由檔「共用規則的理由」段、`.gitignore`／`.gitattributes` 的產生區段、`.codex/config.toml`，都等 v4 範本寫好再對齊；skill、hook、文件檢查是「例外」，刻意不對齊。
3. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](docs/design/open-questions.md)）；同檔「還沒編號」的名詞、I2 標題格式與 I7 沿用規格不擋工作。
4. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草；不是期 1 前提。食譜寫法定了之後把 `docs/maintenance.md` 拆成本 repo 的食譜 skill（使用者 12-07 決定），拆之前先問「AGENTS 寫作規範」改放哪裡。
5. 使用者 2026-11-21 排定「之後再辦」的兩項整理：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 照設計原則把現況與經過分開。沒要求就不動。

## 地雷與注意事項

- 驗證器從 `AGENTS.md` 連到的路線圖「各期進度」表以「1」開頭的那列判斷期 1 是否退出，從需求檔頭「> 版本：N。」讀現行版本；改這兩處時保留格式。
- 範本的 `AGENTS.md` 還叫「碰到才讀」、還沒有「例外」；驗證器兩個名字都認。本 repo 引用例外寫「例外 N」。
- 現況索引的判定一律未驗證或不適用：v3 判定不沿用，證據保留為重跑入口，照 D2 另判；`registry` 不接受「通過」。
- 突變檢查（`cd src && python3 -X utf8 -m project_bootstrap.mutants --only <測試模組>`）不在驗證器裡；改 `registry`、`trail_sources`、`contradictions` 後要自己跑，`mutants.json` 的 old 片段要在原檔恰好出現一次。
- v4 文件只互相引用；實施計畫只能連到目標、設計原則、需求三份（提到路線圖只寫純文字路徑），改完用程式核對對照表與細表雙向一致（目前 140 對）、項次連續。repo 裡的程式、實驗與紀錄只寫純文字路徑、不當依據。
- `docs/history.md` 只往後加，舊筆只能補狀態標記；較早各筆的檔名是當時的寫法，只改連結目標、不改文字。規範變動須有使用者裁定，與 `docs/history.md` 同一個 commit。
- 封存區 `target-shape.md` 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是 `docs/history.md` 的連結錨點，不改名、不刪。封存區平常不讀；搬進去的檔只改連結、不改內文。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布；v4 範本在 `v4_draft` 分支上做。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## repo 外成果

- 無。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-07 macOS（Mac）：`python3 -X utf8 tools/verify_bootstrap.py` 65 項（64 通過、1 提醒：全域 handoff skill 是 2026-11-20.2，比範本舊），exit 0；提交前 `--staged` 也通過。`tools/run_tests.py` 157 個測試通過；`uv run --offline pytest` 跑三支外部套件測試 7 項通過。
- 突變檢查這一輪重跑 `tests.test_contradictions`，33 個全數擋下；`registry`、`trail_sources` 的程式這輪沒動，沒重跑。
- 沒跑 handoff-ab、Windows 或發布驗收；本輪部署、骨架跳版及 hook 接線驗收不適用。

## 懸置事項（AI 勿自行處理）

- 無。
