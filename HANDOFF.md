# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-07 18:05（+08）
- **交棒者**：Claude Code／Mac（v4 期 1：切換約束文件、文件組搬到 `docs/`、v3 封存、程式改讀 v4）

## 任務目標

依[目標](docs/goal-v4.md)、[設計原則](docs/principles-v4.md)與[需求](docs/requirements-v4.md)，照[實施計畫](docs/implementation-v4.md)的分期把 repo 遷移到 v4；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構](docs/structure-v4.md)。`v4_draft` 分支從期 1 起以 v4 為約束（`AGENTS.md` 專用規則 3）；v4 分支合進 `main` 並發布時才對外生效，`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ 12.07.18 接棒（2026-12-07 18:17 +08 開工）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，Python 3.15.2，有 `uv` 與 `.venv`（要外部套件的三支測試可用 `uv run --offline pytest` 跑）。MacBook Pro：git push 可用，Python 3.13.7，沒有 `.venv`。

## 目前進度

- 期 0 已退出（2026-12-06）：實施計畫「各期進度」下的「期 0 盤點結果」列出 I1–I14 的判定、證據與缺什麼。
- 期 1 進行中（2026-12-06 開工）。已做：`AGENTS.md` 專用規則 3 改指 v4 約束文件並寫明效力；九份文件搬到正式位置（`docs/` 下帶 `-v4` 的八份與歷史紀錄，使用者選方案 A；歷史紀錄 12-07 改成 `docs/history.md`）；v3 決策書、計畫與兩份歷史封存到 `archive/docs/`；程式改讀 v4（現況索引遷成 55 個 F ID、`registry`、矛盾檢查、決策軌跡、F46 例外宣告改到 `docs/rationale.md#what`）；驗證器的 v3 殘留清零。
- 清理（2026-12-06～07，使用者指示）：`v4_draft/` 資料夾已移除；草稿零件 15 份刪除；`correct_for_v4.md`、`target-shape.md`、`governance.md`、`design-principles.md` 與根目錄的原則草稿封存到 `archive/docs/`。
- 期 2–5 未開始。

## 未完成／下一步

1. 期 1 的其餘工作照「期 0 盤點結果」裡 I1–I8、I11 的「缺什麼」排；期 1 退出條件見實施計畫「分期與退出條件」。
2. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](docs/open-questions-v4.md)）；同檔「還沒編號」的名詞、I2 標題格式與 I7 沿用規格不擋工作。
3. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草；九份文件沒有把它們列為期 1 前提。
4. 使用者 2026-11-21 排定「之後再辦」的兩項整理：handoff skill 七個範本裡混在現況中的搬遷經過；`src/kit/kit.md` 照設計原則把現況與經過分開。沒要求就不動。
5. 五份 v4 文件（實施計畫、需求、共用協作文件結構、名詞表、理由與依據）的檔頭仍寫「不是現行約束文件」或「v4 整套取代 v3 時一起生效」，在本分支已過時；改檔頭措辭前先問使用者。

## 地雷與注意事項

- 驗證器靠實施計畫「各期進度」表裡以「1」開頭的那列判斷期 1 是否退出；改寫那張表時保留這一列。
- 現況索引的判定一律未驗證或不適用：v3 判定不沿用，證據保留為重跑入口，照 D2 另判；`registry` 不接受「通過」。
- 突變檢查（`cd src && python3 -X utf8 -m project_bootstrap.mutants --only <測試模組>`）不在驗證器裡；改 `registry`、`trail_sources`、`contradictions` 後要自己跑，`mutants.json` 的 old 片段要在原檔恰好出現一次。
- v4 九份文件只互相引用；repo 裡的程式、實驗與紀錄只寫純文字路徑、不當依據。例外：`docs/history.md` 指向封存檔的連結、理由與依據證據表的外部網址。
- `docs/history.md` 只往後加，舊筆只能補狀態標記；較早各筆寫的 `v4_draft`、`new_draft`、`_v4` 檔名是當時位置，只改連結目標、不改文字。規範變動須有使用者裁定，與 `docs/history.md` 同一個 commit。
- 封存區 `target-shape.md` 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是 `docs/history.md` 的連結錨點，不改名、不刪。封存區平常不讀。
- 實施計畫只能連到目標、設計原則、需求三份；改完用程式核對對照表與細表雙向一致（目前 140 對）、項次連續。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布；v4 範本在 `v4_draft` 分支上做。
- 「期 0 盤點結果」是進度紀錄，沒記歷史；已向使用者說明，使用者還沒表示意見。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-07 macOS（Mac）：`python3 -X utf8 tools/verify_bootstrap.py` 65 項通過，exit 0；提交前 `--staged` 也通過。`tools/run_tests.py` 157 個測試通過；`uv run --offline pytest` 跑三支外部套件測試 7 項通過。
- 突變檢查重跑 `tests.test_registry`、`tests.test_trail_sources`、`tests.test_contradictions` 三組，全數擋下；其他組這輪沒動，沒重跑。
- 沒跑 handoff-ab、Windows 或發布驗收；本輪部署、骨架跳版及 hook 接線驗收不適用。

## 懸置事項（AI 勿自行處理）

- 無。
