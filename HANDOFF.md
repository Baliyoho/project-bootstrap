# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-06 12:49（+08）
- **交棒者**：Codex／Mac（v4 草稿第三輪審查）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 分支合進 `main` 並發布時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：`MacBook Pro` ／ `Claude Code` ／ `㊣　12.06.12｜v4 r3 Q 待續｜工作中｜交棒0次`，2026-12-06 12:55 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 第三輪審查已寫入[審查報告 r3 Q](v4_draft/correct_for_v4.md#r3-q)，項次 51–54 是審查發現與修訂建議，尚未實作。r2 A 的 38–50 及四題使用者裁定已核對到九份文件。
- 九份文件在本輪受查版本共有 173 處內部連結（含 31 處錨點）；68 個項次加上 D8 共 69 個 ID，140 對實作關係雙向一致，44 項有具體驗法的必要需求都列入退出條件。
- 審查報告版本為 `980c0ba`。本輪只更新審查報告與交接快照。

## 未完成／下一步

1. 下一棒先讀 r3 Q。第 51 項在記憶體中重現：只把 AGENTS 的需求書連結換成 v4，現行版本讀取函式即無法辨認。期 0 可以盤點；期 1 首次切換前要解決過渡期的驗證問題。若要改變使用者已定的切換順序，先取得裁定。
2. 第 52 項在期 1 狀態表遷移時核對退役 F37 與新增 ID；第 53 項在期 4 沙箱驗證受驗 commit 等於發布標籤所指 commit；第 54 項從期 3 起分別保存 F52 在本 repo 與部署專案的受測版本及入口。
3. Q65 的六份文件十欄提案須在期 3 開跑前裁定；裁定後的連動修改見[待決事項](v4_draft/new_draft/open-questions_v4.md)。同檔「待過目」的名詞、I2 標題格式與 I7 沿用規格不擋工作。
4. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草。後續範本的歷史敘述與範本說明整理，由使用者另排時機。

## 地雷與注意事項

- new_draft 只引用 new_draft（2026-12-06 定）：new_draft 要靠它才讀得懂的規範內容必須在 new_draft 裡；repo 裡現存的程式、實驗與紀錄只寫純文字路徑、不當依據。例外：history_v4 指向當時位置的連結、rationale 證據表的外部網址。
- v4_draft 根目錄的檔（含草稿區 README、`target-shape.md`、`agents-writing.md`）只拿來參考：不修、不在檢查裡列成缺口。`correct_for_v4.md` 例外，它是現行的檢查與複核紀錄。
- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；其他檔只寫名稱或路徑。改完用程式核對對照表與細表雙向一致、項次連續。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只往後加，舊筆只能補狀態標記；規範變動須有使用者裁定，與草稿歷史同一個 commit；照既有決定執行的只寫 commit 訊息。
- v4 範本在 v4 分支上做：還沒進期 1，`v4_draft` 上的 `src/kit/` 仍是 v3；`main` 上的 `src/kit/` 在 v4 合進前不動、不發布。
- 期 1 的權威指向與後續搬檔分兩步；只保留 v3 檔案不足以通過第一步的版本讀取檢查（r3 Q 第 51 項）。
- AI 起草、使用者還沒逐條看過的：名詞表 12-05 補的六個詞與 12-06 新增的 handoff-ab、Q65 的六節、I2 的標題格式與 I7 的安裝程式規格。
- 新列與修訂的驗法都在期 3 用 v4 範本統一跑 handoff-ab（Q61、2026-12-06）。F52 在本 repo 那一次另在本 repo 的複本上跑。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）；F44 拆分後項次 61 起順延。

## 服務查證與期望快照

- 2026-12-06 macOS（Mac）：本輪一般驗證及報告提交的暫存驗證各通過 65 項，exit 0；全域 handoff skill 版本較舊，驗證器印提醒。
- 第 51 項只實測版本讀取函式。未跑完整 v4 遷移、handoff-ab、Windows 或發布驗收；本輪部署、骨架跳版及 hook 接線驗收不適用。

## 懸置事項（AI 勿自行處理）

- 無。
