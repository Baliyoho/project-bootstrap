# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-06 15:45（+08）
- **交棒者**：Claude Code／MacBook Pro（v4 期 0 盤點完成；下一步期 1 開工）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，照[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)的分期把 repo 遷移到 v4；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 分支合進 `main` 並發布時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3，v4 分支從期 1 開工起改以 v4 為約束。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：`Mac` ／ `Claude Code` ／ `㊣　12.06.17｜v4 期 1｜工作中｜交棒0次`，2026-12-06 17:05 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- new_draft 九份文件齊全，三輪自我完備性檢查都已處理，沒有擋期 1 的待決項。
- 期 0 已退出：implementation_v4「各期進度」下的「期 0 盤點結果」逐項列出 I1–I14 的判定、證據與缺什麼。I6 未驗證（push 前 hook 只在腳本層實跑），其餘 13 項未達成；已通過的部分（F4、F9a、F18a、F17／F18b 的 v3 範圍、F10b 腳本層）不重做。各期剩下的事照該表「缺什麼」欄重新列。
- `tools/verify_bootstrap.py`「版本更替」已能撐過期 1 的切換過渡（版本從 `AGENTS.md` 連到的需求檔名讀；期 1 未退出時 v3 殘留列為過渡中；略過草稿區）。
- 期 1–5 都是「未開始」。

## 未完成／下一步

1. 期 1 開工：在 `v4_draft` 上把 `AGENTS.md` 專用規則 3 改指 v4 約束文件並寫明各自效力（內容見 implementation_v4「切換約束文件」），同一步把「各期進度」的期 1 拆成自己一列、標「進行中」。搬到正式位置、v3 封存與「改讀 v3 結構的程式」同一批，期 1 退出前做完。
2. 期 1 的其餘工作照「期 0 盤點結果」裡 I1–I8、I11 的「缺什麼」排。
3. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](v4_draft/new_draft/open-questions_v4.md)）；同檔「待過目」的名詞、I2 標題格式與 I7 沿用規格不擋工作。
4. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草；九份文件沒有把它們列為期 1 前提。

## 地雷與注意事項

- 期 1 的切指向是改 `AGENTS.md` 專用規則 3：引用使用者 2026-12-06 的裁定（草稿歷史「第二輪檢查的四題裁定」第 3 題），並照專用規則 3 在同一個 commit 記歷史；記在 v3 熱歷史還是 history_v4，開工前跟使用者確認（2026-12-06 已問，使用者先要交棒，還沒回答）。
- 「期 0 盤點結果」是進度紀錄，沒記草稿歷史；已向使用者說明，使用者還沒表示意見。
- 驗證器靠 implementation_v4「各期進度」表裡以「1」開頭的那列判斷期 1 是否退出；改寫那張表時保留這一列。期 1 標「已退出」之前，要先清掉 18 處 v3 殘留（v3 兩份約束文件與歷史、`contradictions.py`、`run_tests.py`、三支測試、`verify_bootstrap.py` 寫死的 v3 路徑）。
- v3 決策書 Q47 寫 AGENTS 改連新版就要清舊名；驗證器的過渡放寬只在連到的實施計畫有「各期進度」表時生效（只有 v4 有），已向使用者說明，使用者還沒表示意見。
- new_draft 只引用 new_draft（2026-12-06 定）；repo 裡現存的程式、實驗與紀錄只寫純文字路徑、不當依據。例外：history_v4 指向當時位置的連結、rationale 證據表的外部網址。
- v4_draft 根目錄已清空，只剩 `new_draft/`：三輪檢查紀錄 `correct_for_v4.md` 與 history_v4 舊紀錄連到的 `target-shape.md`、`governance.md`、`design-principles.md` 2026-12-06 封存到 `archive/docs/`（history_v4 的連結已改指封存區，標題錨點保留），其餘草稿零件同日刪除（使用者指示）。封存區平常不讀。
- implementation_v4 只能連到 goal、principles、requirements 三份；改完用程式核對對照表與細表雙向一致（目前 140 對）、項次連續。
- 封存區 `target-shape.md` 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只往後加，舊筆只能補狀態標記；規範變動須有使用者裁定，與草稿歷史同一個 commit。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布；v4 範本在 `v4_draft` 上做。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-06 macOS（MacBook Pro）：`python3 -X utf8 tools/verify_bootstrap.py` 65 項通過，exit 0；提交前 `--staged` 也通過。
- 沒跑 v4 遷移、handoff-ab、`mutants.py`、Windows 或發布驗收；本輪部署、骨架跳版及 hook 接線驗收不適用。

## 懸置事項（AI 勿自行處理）

- 無。
