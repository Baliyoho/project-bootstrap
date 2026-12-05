# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-05 23:27（+08）
- **交棒者**：Claude Code／Mac（部署文件逐份定十欄規定；new_draft 全部定名 `_v4`，舊稿捨棄）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ 12.05.23 接棒（開工 2026-12-05 23:38 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- structure_v4 的十欄規定：`AGENTS.md`、`HANDOFF.md`、`README.md`、`ARCHITECTURE.md` 已定；`CLAUDE.md`、roadmap、rationale、history、glossary、`CHANGELOG.md` 六節是提案，登記為 Q65。其中理由檔加「共用規則的理由」產生區段、名詞表維持必備兩段已先定。
- new_draft 九份都帶 `_v4`：名詞表補六個詞後定稿；理由檔補「部署形狀的理由」後定稿；歷史紀錄、待決事項加 `_v4`。舊 `roadmap.md` 由 implementation_v4 取代，它獨有的路線原則、暫緩與另案、v3 分期證據、生效時要一起做的事已搬進 implementation_v4；`requirements.md`、`progress.md`、`roadmap.md` 已刪。
- implementation_v4：I8 補「專案本體表列的路徑都要存在」；67 項都還在對照表與實作小表；「待使用者決定」目前沒有。
- 每項決定都記在[草稿歷史](v4_draft/new_draft/history_v4.md)。

## 未完成／下一步

1. 起草 handoff skill（七個檔與 Codex 指標）及專案操作食譜 skill 的十欄提案，交使用者裁定：部署文件裡只剩它們沒有十欄。
2. 其餘六份部署文件的十欄規定登記在 v4 [待決事項](v4_draft/new_draft/open-questions_v4.md)，使用者說有空再看；裁定後：六節改成已定；拿掉「四份協作文件」那張表，表下四條與「可自訂的範圍」留成「協作文件之間」一節；Q65 第 1 點若採用，「部署文件裡的共用內容」表的 rationale、history 列一起改。
3. implementation_v4「v4 生效時要一起做的事」使用者還沒逐條確認，找時機請使用者看。
4. 文件規定都定案後走分期 0：現有程式逐一對照 I1–I14，照 D2 標判定；起點是期 0 列的 v3 證據。
5. 使用者排定之後再做、不要主動開始：handoff skill 範本混有搬家經過的敘述（v4 生效時 `reasons.md` 的理由也要搬到理由檔的共用段）；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- v4_draft 根目錄的檔（含草稿區 README、`target-shape.md`）只拿來參考：不修、不在檢查裡列成缺口；只有改名造成的斷連結可以換。new_draft 現在全是 `_v4`。
- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；其他檔只寫路徑或用自己的話寫。改完用程式核對 67 項都還在。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只增加、不改寫；使用者後來確認的事另補一筆。規範變動須有使用者裁定，與草稿歷史同一個 commit；照既有決定執行的只寫 commit 訊息。
- AI 起草、使用者還沒逐條看過的：名詞表新補的六個詞、Q65 的六節、implementation_v4 的「v4 生效時要一起做的事」。
- 結構表的決定都在 v4 生效時才做；生效前不改 `src/kit/`。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝暫緩，驗證器每次印提醒；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-05 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，exit 0；另印一則提醒：全域 handoff skill 跟部署包不同版。
- 本輪只改 v4 草稿與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
