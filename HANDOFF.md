# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-05 09:53（+08）
- **交棒者**：Claude Code／Mac（新開實施計畫 implementation_v4）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，完成[實施計畫 implementation_v4](v4_draft/new_draft/implementation_v4.md)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `f663428`）。
- **工作中**：`MacBook Pro` ／ `Claude Code` ／ `㊣　12.05.10｜待指派｜工作中｜交棒0次`，2026-12-05 10:02 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 使用者 2026-12-03 指定新開 `implementation_v4.md`：只以目標、設計原則、需求 v4 三份為需求標準，也只引用這三份；首要寫清楚每項需求怎麼做到，其次是分期；實作與需求可多對多。決策已記在[草稿歷史](v4_draft/new_draft/history.md)。
- 檔案已有：整體做法、實作總覽（項次｜ID｜實作｜交付什麼｜落實手段｜驗收，比照需求表格式）、I1–I14 各一張「需求｜怎麼做到」小表、需求對照表（67 項全數對到，程式核對過）、分期 0–5 與退出條件、各期進度（全部未開始）、待使用者決定。
- 舊的 `roadmap.md` 沒動。

## 未完成／下一步

1. 請使用者裁定 implementation_v4「待使用者決定」三項（登記在該檔，不是 v3 的 Q，故不列懸置事項；相依的工作在裁定前不動）：分期順序（行為權限是否提前）、push 前 hook 放工具層還是再加 git 原生 pre-push、本檔是否取代 `roadmap.md`（取代的話需求檔頭的分期連結要改）。
2. 使用者還沒回答：各實作的小表要不要也加需求項次（AI 建議不加：一列可能有多個 ID，且需求項次會隨排序變動）。
3. 定案後走分期 0：把現有程式逐一對照 I1–I14，照 D2 標通過／未達成／未驗證。
4. 使用者排定之後再做、不要主動開始的兩項整理：handoff skill 範本（`src/kit/files/.claude/skills/handoff/`）混有「某天從哪裡搬來」的經過敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- implementation_v4 只能連到 goal_v4、principles_v4、requirements_v4 三份；提到的其他檔名只當交付成果寫，不加連結。改完用程式核對 67 項都還在對照表與實作小表裡。
- 編修需求用 `v4_draft/new_draft/requirements_v4.md`，不是舊稿 `requirements.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 不在 v4 生效前改 `src/kit/`；已部署專案照 Q60 在 v4 生效時由 `sync_project.py` 改名與搬檔，在那之前不同步到 2026-11-20 以後的版本。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 歷史中有一組先推後撤的提交（`6d49f84`、`1c72460` 被 `dcf278d` revert），是使用者倒回對話後重寫；現行版本以 `f663428` 為準。

## 服務查證與期望快照

- 2026-12-05 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，唯一提醒為全域 handoff skill 版本 2026-11-20.2 落後。
- 本輪只改 v4 草稿（implementation_v4、草稿歷史）與 `HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未另跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
