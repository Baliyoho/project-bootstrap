# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-06 14:34（+08）
- **交棒者**：Claude Code／MacBook Pro（v4 第三輪複核與修正；下一輪準備遷移）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，照[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)的分期把 repo 遷移到 v4；部署專案的共用結構與每份文件的寫法定在[共用協作文件結構 structure_v4](v4_draft/new_draft/structure_v4.md)。v4 分支合進 `main` 並發布時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3，v4 分支從期 1 開工起改以 v4 為約束。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`
- **工作中**：MacBook Pro ／ Claude Code ／ 12.06.14｜待指派（開工 2026-12-06 14:36 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- new_draft 九份文件齊全，三輪自我完備性檢查都已處理：[r3 A](v4_draft/correct_for_v4.md#r3-aopus-對第三輪檢查的回覆)判定 r3 Q 第 51–54 項都存在，已照建議修進 implementation_v4，草稿歷史有記一筆。九份文件裡沒有擋期 0、期 1 的待決項。
- `tools/verify_bootstrap.py`「版本更替」已能撐過期 1 的切換過渡：版本從 `AGENTS.md` 連到的需求檔名讀；實施計畫「各期進度」期 1 未退出時，v3 殘留列為過渡中、不算未達成；略過草稿區。複本實測：指 v3 通過；只改指 v4 草稿通過並列出 18 處過渡中殘留；期 1 標已退出而 v3 沒清則 FAIL。
- 實施計畫各期狀態都是「未開始」。

## 未完成／下一步

1. 期 0 盤點：把現有成果逐一對照 implementation_v4 的 I1–I14，照 D2 標「通過」「未達成」「未驗證」並附證據；起點與既有證據見 implementation_v4「各期進度」期 0 那列。
2. 期 1 開工：在 `v4_draft` 上把 `AGENTS.md` 專用規則 3 改指 v4 約束文件並寫明各自效力（內容見 implementation_v4「切換約束文件」），同一步把「各期進度」的期 1 拆成自己一列、標「進行中」。搬到正式位置、v3 封存與「改讀 v3 結構的程式」同一批，期 1 退出前做完。
3. Q65 的六份文件十欄提案須在期 3 開跑前由使用者裁定（[待決事項](v4_draft/new_draft/open-questions_v4.md)）；同檔「待過目」的名詞、I2 標題格式與 I7 沿用規格不擋工作。
4. handoff skill（七檔與 Codex 指標）及專案操作食譜 skill 的十欄提案尚待起草；九份文件沒有把它們列為期 1 前提。

## 地雷與注意事項

- 期 1 的切指向是改 `AGENTS.md` 專用規則 3：引用使用者 2026-12-06 的裁定（草稿歷史「第二輪檢查的四題裁定」第 3 題），並照專用規則 3 在同一個 commit 記歷史；記在 v3 熱歷史還是 history_v4，開工前跟使用者確認。
- 驗證器靠 implementation_v4「各期進度」表裡以「1」開頭的那列判斷期 1 是否退出；改寫那張表時保留這一列。期 1 標「已退出」之前，要先清掉 18 處 v3 殘留（v3 兩份約束文件與歷史、`contradictions.py`、`run_tests.py`、三支測試、`verify_bootstrap.py` 寫死的 v3 路徑）。
- v3 決策書 Q47 寫 AGENTS 改連新版就要清舊名；驗證器的過渡放寬只在連到的實施計畫有「各期進度」表時生效（只有 v4 有），已向使用者說明，使用者還沒表示意見。
- new_draft 只引用 new_draft（2026-12-06 定）；repo 裡現存的程式、實驗與紀錄只寫純文字路徑、不當依據。例外：history_v4 指向當時位置的連結、rationale 證據表的外部網址。
- v4_draft 根目錄的檔只拿來參考，不修、不列成缺口；`correct_for_v4.md` 例外，是現行的檢查與複核紀錄。
- implementation_v4 只能連到 goal、principles、requirements 三份；改完用程式核對對照表與細表雙向一致（目前 140 對）、項次連續。
- target-shape 的「共用協作文件（F53）」「完整結構表（草稿，待裁定）」「部署文件裡的共用內容」三個標題是歷史紀錄的錨點，不改名、不刪。
- 草稿歷史只往後加，舊筆只能補狀態標記；規範變動須有使用者裁定，與草稿歷史同一個 commit。
- `main` 上的 `src/kit/` 在 v4 合進前不動、不發布；v4 範本在 `v4_draft` 上做。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-06 macOS（MacBook Pro）：`python3 -X utf8 tools/verify_bootstrap.py` 65 項通過，exit 0；提交前 `--staged` 也通過。
- 沒跑 v4 遷移、handoff-ab、Windows 或發布驗收；本輪部署、骨架跳版及 hook 接線驗收不適用。

## 懸置事項（AI 勿自行處理）

- 無。
