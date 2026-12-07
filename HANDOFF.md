# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-08 00:37（+08）
- **交棒者**：Claude Code／Mac（v4 期 1 A-1 到 B-4：設計文件歸入 `docs/design/`、版本標記、結構表併進範本說明、交接欄位、共用規則）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)的分期把 repo 遷移到 v4，各實作怎麼做在[實施計畫](docs/design/implementation.md)；部署專案的共用結構與每份文件的寫法定在[範本說明](src/kit/kit.md)第 2 節。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 1）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.08.00｜待指派｜工作中｜交棒0次（開工 2026-12-08 00:41 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試可用 `uv run --offline pytest` 跑）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。

## 目前進度

- 期 0 已退出（2026-12-06）；期 1 進行中，順序與各項狀態見[路線圖](docs/roadmap.md)「各期進度」期 1 那列與項目表。
- 期 1 的 A 段與 B 段做完：設計文件（目標、設計原則、需求、實施計畫、理由與依據、待決事項、結構提案）在 `docs/design/`，名詞表、路線圖、歷史紀錄留在 `docs/`；共用檔的 `source:` 標記一律等於 `VERSION`（I1）；結構表已定部分與安裝程式規格在範本說明第 1、2 節（I11 前半）；`HANDOFF.md` 範本用 v4 欄位，同步與 `update` 會替已部署專案改名、補欄位（I4）；共用規則 15 條（I2、I3），D15 是本 repo 專用規則 8。
- C 段（I7、I8）與 D 段（F25、F10b 測試，用 v4 範本重跑 F4、F9a、F18a）還沒開始。

## 未完成／下一步

1. C-5：I7 安裝與更新程式：`owners.json` 從整份檔細分到區段與設定鍵；部署文件的共用內容改成產生的區段（`AGENTS.md` 按需讀取共用列、`README.md` 協作方式、`ARCHITECTURE.md` 共用結構段等，見實施計畫「v4 生效時要一起做的事」的表）；F36 分區改動測試；`sync_project.py` 三個改名搬檔（`ARCHITECT.md`→`ARCHITECTURE.md`、`docs/ai-notes/roadmap.md`→`docs/roadmap.md`、`check_docs.py`→`check_system.py`）。之後 C-6 I8、D 段，退出條件見路線圖「分期與退出條件」。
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
- 範本檔頭的 `source:` 標記由 `tools/build_kit.py` 照 `VERSION` 寫入，不手改；改範本後跑它重生 `bootstrap.py`，`--check` 會報標記不一致。v4 分支上不跳 `VERSION`（專用規則 5）。
- 範本說明 `src/kit/kit.md` 第 2 節是約束（專用規則 1），改它要使用者決定並記 `docs/history.md`；`docs/design/structure.md` 只剩待 Q65 的提案，裁定一節就搬一節進第 2 節。
- 全域 handoff skill（`~/.claude/skills/handoff/`，2026-11-20.2）比範本舊，B6 模板還用「待續分支」「服務查證與期望快照」；本 repo 例外 2 讀它，但交棒快照的欄位以本檔現在的格式與範本為準，驗證器會擋舊欄位。要不要補裝由使用者決定。

## repo 外成果

- 無。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/verify_bootstrap.py`（提交前加 `--staged`）
- 2026-12-08 macOS（Mac）：驗證器 66 項（65 通過、1 提醒：全域 handoff skill 是 2026-11-20.2，比範本舊），exit 0；提交前 `--staged` 也通過。`tools/run_tests.py` 157 個測試通過；`uv run --offline pytest` 跑三支外部套件測試 7 項通過。
- 突變檢查：12-07 改 `contradictions` 後重跑 `tests.test_contradictions`，33 個全數擋下；之後 `src/project_bootstrap/` 沒再改。`registry`、`trail_sources` 這輪沒動，沒重跑。
- B-3 在暫存資料夾用改動前的 `bootstrap.py` 安裝、再用新版 `update --write` 升級，`HANDOFF.md` 欄位改名與補欄位正確，`check_docs.py` 通過；沒對實際已部署的專案跑同步。
- 沒跑 handoff-ab、Windows 或發布驗收；本輪部署與骨架跳版不適用。

## 懸置事項（AI 勿自行處理）

- 無。
