# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-05 21:40（+08）
- **交棒者**：Claude Code／MacBook Pro（實施計畫補齊已定結構；結構表搬到 structure_v4，開始逐份定部署文件的十欄規定）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：`Mac` ／ `Claude Code` ／ `㊣　12.05.21｜HANDOFF十欄｜工作中｜交棒0次`，2026-12-05 21:46 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 結構表全部裁定，含 push 前 hook 只用工具的指令前 hook；歷史紀錄範本加「前提變更」一節（F28）。
- 結構表從 `v4_draft/target-shape.md` 搬到 structure_v4；target-shape 原標題下只留指向，安裝程式與各需求由誰承擔留在原檔當參考。
- structure_v4 的「怎麼讀」定了文件規定的十欄框架；已寫入全部文件共用的「不能寫」與 `AGENTS.md` 的十欄（已定）、`HANDOFF.md` 的十欄（提案，待 Q62）。其餘文件尚未定。
- implementation_v4 已跟定案結構一致（I4、I7、I8、I11、I12），67 項都還在；分期維持依相依關係排序；「待使用者決定」剩「本檔與 `roadmap.md` 的關係」，使用者說先不動。
- 需求 46／F53 補了寫入面的條文、承擔與 handoff-ab 驗法。
- 每項決定都記在[草稿歷史](v4_draft/new_draft/history_v4.md)。

## 未完成／下一步

1. 問使用者：`HANDOFF.md` 的十欄規定照草稿定嗎？草稿在 structure_v4 的 `HANDOFF.md` 一節，選項登記在 v4 [待決事項](v4_draft/new_draft/open-questions_v4.md)。裁定後把那一節改成已定、記草稿歷史、從待決事項刪掉。
2. 接著照十欄逐份起草、交使用者裁定：`README.md`、`ARCHITECTURE.md`、`docs/glossary.md`、`CHANGELOG.md`、`CLAUDE.md`；roadmap、rationale、history 已有規定，補成十欄後拿掉「四份協作文件」那張表。
3. 定 roadmap、rationale、history、名詞表時一併請使用者決定：檔頭產生的區段要放整套寫法（跟結構表同源的副本），還是只放一句連結。
4. 文件規定都定案後走分期 0：現有程式逐一對照 I1–I14，照 D2 標通過／未達成／未驗證。
5. 使用者排定之後再做、不要主動開始：handoff skill 範本混有搬家經過的敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- v4 草稿裡檔名有 `_v4` 的才是定稿；沒加的不是還沒定稿，就是只拿來參考（`roadmap.md`、`target-shape.md` 屬後者）。
- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；structure_v4 的內容要用自己的話寫，不能連過去。改完用程式核對 67 項都還在對照表與實作小表裡。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只增加、不改寫；使用者後來確認的事另補一筆。規範變動須有使用者裁定，與草稿歷史同一個 commit；照既有決定執行的只寫 commit 訊息。
- 結構表的決定都在 v4 生效時才做；生效前不改 `src/kit/`。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61），含 F53 新加的寫入面情境。Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-05 macOS（MacBook Pro）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，exit 0；全域 handoff skill 與部署包同版。
- 本輪只改 v4 草稿（requirements_v4、implementation_v4、structure_v4、target-shape、草稿歷史、待決事項、理由檔、草稿區 README）與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
