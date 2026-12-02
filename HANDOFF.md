# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-02 11:55（+08）
- **交棒者**：Codex／Mac（v4 需求草稿：標準二與標準三）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)與[設計原則](v4_draft/new_draft/principles_v4.md)審閱[需求 v4 草稿](v4_draft/new_draft/requirements_v4.md)，由使用者逐項裁定。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的需求草稿提交 `1d972bf`）。
- **工作中**：Mac ／ Codex ／ ㊣　12.02.11｜標準三審閱｜工作中｜交棒0次，2026-12-02 11:58 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2。

## 目前進度

- 草稿共 66 項。討論用全文項次；跨文件與驗收用 F／D ID。[草稿歷史](v4_draft/new_draft/history.md)記錄各項決定。
- 標準二審閱已定案。F53 規定共用文件結構與查找入口；F20、F32 歸標準一；F37 由 D6 承接。F22 引用[範本說明的入口預算](src/kit/kit.md#常態入口預算)，D11 在 v4 退役。
- 標準三的 F42（禁止與授權）、F48（費用與額度）、F54（委派沿用原任務範圍、權限與用量限制）已定案。使用者明確決定不新增 F56。

## 未完成／下一步

1. 從標準三其餘四項續談，沿用「全文項次、現行條文、建議調整、建議的新條文」四欄。以下是待裁定提案：60（F3）依 D2 區分部分通過、失敗、未執行；61（F44）裁定前暫停相依工作，其他已授權工作可繼續；63（F43a）用合成檔分測已追蹤與未追蹤的忽略情境；64（F43b）以無效合成字串核對提交、指令輸出與回覆。標準三導言補一句自主權界線也只是提議。
2. F53 的具體路徑與檔案清單待裁定。先分必備、按需建立及專案自訂，再比對[部署目標形狀](v4_draft/target-shape.md)與[範本說明](src/kit/kit.md)。進度檔與設計原則是否部署仍在[待決事項](v4_draft/new_draft/open-questions.md)。
3. F28 的跨分支通知方式、F45 的承擔方式仍待討論。v4 生效時的文件切換與索引調整見[實施計畫](v4_draft/new_draft/roadmap.md)；handoff skill 與範本說明的其餘整理由使用者排程。

## 地雷與注意事項

- 編修需求用 `v4_draft/new_draft/requirements_v4.md`。改定稿目標或設計原則須有使用者在聊天中的決定，並與草稿歷史同一個 commit。移動條文後重讀最新項次。
- 使用者要等規則定案再統一跑 handoff-ab；全域 handoff skill 重裝亦暫緩。

## 服務查證與期望快照

- 2026-12-02 macOS：需求草稿已用 `PYTHONDONTWRITEBYTECODE=1 python3 -X utf8 tools/verify_bootstrap.py --quiet` 及其 `--staged` 模式驗證，均為 65 項通過、exit 0。唯一提醒是全域 handoff skill 版本 2026-11-20.2 落後。
- 新列的行為驗法仍待實跑。未另跑 handoff-ab、Windows 或已部署專案驗收。範本說明的入口預算屬文件修訂；重建確認 bootstrap.py 已是最新。

## 懸置事項（AI 勿自行處理）

- Q60：已部署專案的結構文件改名方式；裁定前暫停同步到 2026-11-20 以後的版本。
- Q61：第 2 期與 Windows、Codex 的後續實跑時機。
