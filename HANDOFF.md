# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-06 10:40（+08）
- **交棒者**：Claude Code／Mac（複核 Codex 的 new_draft 第一輪檢查，修好同意的項次，七題使用者裁定照改）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 分支合進 `main` 並發布時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：`Mac` ／ `Claude Code` ／ `㊣　12.06.11｜v4 r2修訂｜工作中｜交棒0次`，2026-12-06 11:50 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- [v4_draft/correct_for_v4.md](v4_draft/correct_for_v4.md) 是 new_draft 第一輪自我完備性檢查：r1 Q 是 Codex 的檢查（項次 1–32），r1 A 是 Opus 的逐項複核（含新發現 33–37），每列標了判定與實際改了什麼。
- 依 r1 A 修好的：兩邊都同意的項次、Opus 部分同意但不需裁定的項次，以及使用者裁定的七題。七題的決定（各記在[草稿歷史](v4_draft/new_draft/history_v4.md) 2026-12-06）：
  - v4 範本在 v4 分支上做，合進 `main` 並發布才生效；期 1 開工時先在分支上把 `AGENTS.md` 改指 v4。
  - handoff-ab 全部集中到期 3，在兩工具兩平台一次跑完。
  - 常態入口位元組上限：共用制度 6 KiB、`AGENTS.md` 12 KiB、`HANDOFF.md` 10 KiB。
  - F29 涵蓋驗證器與評分器，退出移到期 3。
  - F44 拆成 F44a（登記，留痕）、F44b（不代為決定、暫停相依工作，只靠遵守），需求項次 61 起順延，現在 1–68。
  - structure 標「已定」的條目是約束（需求承擔的細則，衝突時停下來問）；名詞表約束用語。
  - 草稿歷史的舊筆只能補狀態標記（被取代、部分被取代、更正），內容不改；成對文件補上名詞表與 structure。
- 需求與對照表 69 個 ID 雙向一致；有怎麼驗的必要需求都在某期退出條件裡。

## 未完成／下一步

1. 使用者會請 Astra 複查 r1 A 與這輪修改；照回報逐筆處理，要使用者決定的先問。
2. 請使用者過目 [待決事項](v4_draft/new_draft/open-questions_v4.md)「還沒編號」的兩項：「v4 生效時要一起做的事」整份清單（確認前不動工；v4 草稿的待決事項不登記在現行 v3 決策書，所以不列進懸置事項），以及待過目的名詞定義、handoff-ab 一條、I2 的標題格式與 I7 沿用的安裝程式規格。
3. 起草 handoff skill（七個檔與 Codex 指標）及專案操作食譜 skill 的十欄提案，交使用者裁定：部署文件裡只剩它們沒有十欄。
4. 其餘六份部署文件的十欄規定登記為 Q65，使用者說有空再看；裁定後：六節改成已定；拿掉「四份協作文件」那張表，表下四條與「可自訂的範圍」留成「協作文件之間」一節；Q65 第 1 點若採用，實施計畫期 5 清單裡「部署文件裡的共用內容」表的 rationale、history 列一起改。
5. 文件規定都定案後走分期 0：現有程式逐一對照 I1–I14，照 D2 標判定；起點是期 0 列的 v3 證據。之後期 1–4 在 v4 分支上做。
6. 使用者排定之後再做、不要主動開始：handoff skill 範本混有搬家經過的敘述（v4 生效時 `reasons.md` 的理由也要搬到理由檔的共用段）；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- new_draft 只引用 new_draft（2026-12-06 定）：new_draft 要靠它才讀得懂的規範內容必須在 new_draft 裡；repo 裡現存的程式、實驗與紀錄只寫純文字路徑、不當依據。例外：history_v4 指向當時位置的連結、rationale 證據表的外部網址。
- v4_draft 根目錄的檔（含草稿區 README、`target-shape.md`、`agents-writing.md`）只拿來參考：不修、不在檢查裡列成缺口。`correct_for_v4.md` 例外，它是現行的檢查與複核紀錄。
- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；其他檔只寫名稱或路徑。改完用程式核對對照表與細表雙向一致、項次連續。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只往後加，舊筆只能補狀態標記；規範變動須有使用者裁定，與草稿歷史同一個 commit；照既有決定執行的只寫 commit 訊息。
- v4 範本在 v4 分支上做：還沒進期 1，`v4_draft` 上的 `src/kit/` 仍是 v3；`main` 上的 `src/kit/` 在 v4 合進前不動、不發布。
- 本 session 開工時，origin 上是 Codex 的工作中標記（12-06 00:27 開工）；使用者確認 Codex 已停後由本 session 接手覆蓋。Codex 那邊若還有未推的東西，只在那台的工作樹裡。
- AI 起草、使用者還沒逐條看過的：名詞表 12-05 補的六個詞與 12-06 新增的 handoff-ab、Q65 的六節、implementation_v4 的「v4 生效時要一起做的事」、I2 的標題格式與 I7 的安裝程式規格。
- 新列與修訂的驗法都在期 3 用 v4 範本統一跑 handoff-ab（Q61、2026-12-06）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝暫緩，驗證器每次印提醒；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）；F44 拆分後項次 61 起順延。

## 服務查證與期望快照

- 2026-12-06 macOS（Mac）：`verify_bootstrap.py --staged` 通過 65 項，exit 0；另印一則提醒：全域 handoff skill 跟部署包不同版。
- 本輪只改 v4 草稿、`v4_draft/correct_for_v4.md` 與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
