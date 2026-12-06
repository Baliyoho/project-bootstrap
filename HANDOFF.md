# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-06 00:25（+08）
- **交棒者**：Claude Code／Mac（new_draft 自我完備性檢查：只引用 new_draft、文件之間不矛盾）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：`Mac` ／ `Claude Code` ／ `㊣　12.06.08｜v4草稿修正｜工作中｜交棒0次`，2026-12-06 09:07 (+08) 開工（使用者確認 Codex 已停，授權接手）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- new_draft 自我完備性檢查做完一輪，找到的問題都已修：
  - new_draft 之間的連結與錨點都打得開；指到 new_draft 外的連結只剩 history_v4 的（照使用者決定的例外）。
  - 常態入口預算成為 structure_v4「常態入口預算」一節；AGENTS 寫作規範四點進 implementation_v4「v4 生效時要一起做的事」；安裝程式規格進 implementation_v4 的 I7。
  - 需求對照表與各實作細表雙向一致，有「怎麼驗」的必要需求都在某一期退出條件裡，67 項都在。
  - rationale 的已知弱點對齊現有紀錄；F50 不列為 handoff-ab 情境，改照它的怎麼驗做互動實測。
  - 觸發索引的節名定為「按需讀取」。
- structure_v4 的十欄規定：`AGENTS.md`、`HANDOFF.md`、`README.md`、`ARCHITECTURE.md` 已定；`CLAUDE.md`、roadmap、rationale、history、glossary、`CHANGELOG.md` 六節是提案，登記為 Q65。
- 每項決定都記在[草稿歷史](v4_draft/new_draft/history_v4.md)，本輪的在 2026-12-06 各筆。

## 未完成／下一步

1. 使用者會在 Codex 另做一次 new_draft 自我完備性檢查（prompt 由使用者給）；照回報逐筆處理，要使用者決定的先問。
2. 起草 handoff skill（七個檔與 Codex 指標）及專案操作食譜 skill 的十欄提案，交使用者裁定：部署文件裡只剩它們沒有十欄。
3. 其餘六份部署文件的十欄規定登記在 v4 [待決事項](v4_draft/new_draft/open-questions_v4.md)，使用者說有空再看；裁定後：六節改成已定；拿掉「四份協作文件」那張表，表下四條與「可自訂的範圍」留成「協作文件之間」一節；Q65 第 1 點若採用，「部署文件裡的共用內容」表的 rationale、history 列一起改。
4. implementation_v4「v4 生效時要一起做的事」（含新搬進的 AGENTS 寫作規範四點）與 I7 下的安裝程式規格，使用者還沒逐條確認，找時機請使用者看。
5. 文件規定都定案後走分期 0：現有程式逐一對照 I1–I14，照 D2 標判定；起點是期 0 列的 v3 證據。
6. 使用者排定之後再做、不要主動開始：handoff skill 範本混有搬家經過的敘述（v4 生效時 `reasons.md` 的理由也要搬到理由檔的共用段）；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- new_draft 只引用 new_draft（2026-12-06 定）：new_draft 要靠它才讀得懂的規範內容必須在 new_draft 裡；repo 裡現存的程式、實驗與紀錄只寫純文字路徑、不做連結、不當依據；「生效前仍是 v3」只在 goal 檔頭留一句純文字。例外：history_v4 指向當時位置的連結、rationale 證據表的外部網址。
- v4_draft 根目錄的檔（含草稿區 README、`target-shape.md`、`agents-writing.md`）只拿來參考：不修、不在檢查裡列成缺口。
- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；其他檔只寫路徑或用自己的話寫。改完用程式核對對照表與細表雙向一致、67 項都在。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只增加、不改寫；使用者後來確認的事另補一筆。規範變動須有使用者裁定，與草稿歷史同一個 commit；照既有決定執行的只寫 commit 訊息。
- AI 起草、使用者還沒逐條看過的：名詞表新補的六個詞、Q65 的六節、implementation_v4 的「v4 生效時要一起做的事」與 I7 的安裝程式規格。
- 可能衝突、還沒定論：structure_v4 規定開場 hook 輸出 ≤ 5 行，I5 要印的項目約七種；實作時再看。
- 結構表的決定都在 v4 生效時才做；生效前不改 `src/kit/`。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝暫緩，驗證器每次印提醒；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-06 macOS（Mac）：`verify_bootstrap.py --staged` 通過 65 項，exit 0；另印一則提醒：全域 handoff skill 跟部署包不同版。
- 本輪只改 v4 草稿與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
