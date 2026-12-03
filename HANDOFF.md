# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-03 11:48（+08）
- **交棒者**：Claude Code／Mac（需求 v4 未決事項收尾）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)、[設計原則](v4_draft/new_draft/principles_v4.md)與[需求 v4](v4_draft/new_draft/requirements_v4.md)，重寫[實施計畫 v4](v4_draft/new_draft/roadmap.md)。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `39c7925`）。
- **工作中**：Mac ／ Claude Code ／ 12.03.11 接棒（開工 2026-12-03 11:52 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2，沒有 pytest（測試由 `verify_bootstrap.py` 以 unittest 跑）。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 需求表共 67 項，未決事項已全部裁定（2026-12-03，見[草稿歷史](v4_draft/new_draft/history.md)最後幾筆）：F28、F49、F54 補承擔；F44 補相依工作暫停；第三節 11 條驗法修訂；位元組上限列進實施計畫；文件性質不另分類。
- v3 的 Q60、Q61 已決，v3 決策書第 8 節清空，紀錄在 [v3 歷史紀錄](docs/history/project-bootstrap-requirements-v3-history.md)：Q60 選 (a)，v4 生效時由 `sync_project.py` 改名與搬檔；Q61 選 (b)，v4 規則定案後用當時的範本一次實跑。
- 本 repo 的 v4 文件組照 F53 整理：期別進度併進[實施計畫](v4_draft/new_draft/roadmap.md#各期進度)；舊稿 `new_draft/requirements.md`、`new_draft/progress.md` 已無連結，使用者決定先留著，v4 定稿前對照查漏。
- [待決事項](v4_draft/new_draft/open-questions.md)只剩「索引」「驗證程式管什麼」，使用者說之後再談，可寫成實施計畫的一項工作。

## 未完成／下一步

1. 依需求 v4 重寫 [roadmap.md](v4_draft/new_draft/roadmap.md)：路線、分期與退出條件、各期進度、暫緩與另案、v4 生效時要一起做的事；逐條對照需求的承擔與驗法，看每項由哪一期、哪個工作交付。規範性的取捨要使用者在聊天中決定，與草稿歷史同一個 commit。
2. 使用者排定之後再做、不要主動開始的兩項整理：handoff skill 範本（`src/kit/files/.claude/skills/handoff/`）混有「某天從哪裡搬來」的經過敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- 編修需求用 `v4_draft/new_draft/requirements_v4.md`，不是舊稿 `requirements.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 動 v3 決策書第 8 節或決策紀錄時，`tests/test_trail_repo.py` 要求已決的 Q 在狀態欄寫「選 (x)」，未選的選項各有「未選」子項。`HANDOFF.md` 懸置事項為空時要寫 `- 無。`。
- 不在 v4 生效前改 `src/kit/`；已部署專案照 Q60 在 v4 生效時由 `sync_project.py` 改名與搬檔，在那之前不同步到 2026-11-20 以後的版本。
- 新列與修訂的驗法待規則定案後統一跑 handoff-ab（Q61）。Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-03 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，唯一提醒為全域 handoff skill 版本 2026-11-20.2 落後。
- 本輪只改 v4 草稿、v3 決策書第 8 節與其歷史紀錄、`HANDOFF.md`；部署、骨架跳版與 hook 接線驗收不適用。未另跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- 無。
