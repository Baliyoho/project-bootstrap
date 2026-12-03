# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-03 10:15（+08）
- **交棒者**：Claude Code／Mac（F53 共用協作文件定為四檔）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)與[設計原則](v4_draft/new_draft/principles_v4.md)審閱[需求 v4 草稿](v4_draft/new_draft/requirements_v4.md)，由使用者逐項裁定。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `4c2802a`）。
- **工作中**：Mac ／ Claude Code ／ 12.03.10｜待指派（開工 2026-12-03 10:16 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 需求表共 67 項。討論用最新全文項次，跨文件引用用穩定 ID。
- 46／F53 已定案（2026-12-03，見[草稿歷史](v4_draft/new_draft/history.md)最後一筆）：已部署專案必備 `HANDOFF.md`、`docs/roadmap.md`（方向＋項目狀態，併掉進度檔）、`docs/rationale.md`（現行理由）、`docs/history.md`（決定紀錄），拿掉 `docs/ai-notes/`；CHANGELOG 與設計原則不部署。功能定義表在 [target-shape.md](v4_draft/target-shape.md#共用協作文件f53)，v4 生效時併進 `src/kit/kit.md`。F52、F34 的承擔已補；待決事項刪掉 F53、進度檔、設計原則部署三筆。
- 定案前 AI 查過的外部做法：Cline Memory Bank、Anthropic 長時間代理、ADR、Spec Kit、Kiro、Keep a Changelog。

## 未完成／下一步

1. 本 repo 自己的 v4 文件組（[history](v4_draft/new_draft/history.md)、[progress](v4_draft/new_draft/progress.md)、[roadmap](v4_draft/new_draft/roadmap.md)、[rationale](v4_draft/new_draft/rationale.md)）要不要照 F53 的四檔思路整理，使用者還沒表態；本 repo 的 CHANGELOG 混有「為什麼」，跟歷史紀錄重疊，也在這題裡。
2. 還空著的承擔：F28（已登記待決）、F49、F54。F45 的承擔待討論。F44 是否要求暫停相依工作、導言是否補充自主權界線，仍是提案。
3. 理由檔與實施計畫仍有設計原則重排前的舊編號，也仍連到舊的 `requirements.md`，待整理。
4. 使用者排定之後再做、不要主動開始的兩項整理：handoff skill 範本（`src/kit/files/.claude/skills/handoff/`）混有「某天從哪裡搬來」的經過敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- 編修需求用 `v4_draft/new_draft/requirements_v4.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 不在 v4 生效前改 `src/kit/`；F53 的範本改動已列進[實施計畫](v4_draft/new_draft/roadmap.md)「v4 生效時要一起做的事」，已部署專案的搬法跟 Q60 一起考慮。
- 使用者暫緩審查第三節的驗法修訂（F2、F5、F16a、F19、F23、F44、F3、F42a、F42b、F43a、F43b）；待規則定案再統一跑 handoff-ab。Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。

## 服務查證與期望快照

- 2026-12-03 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，唯一提醒為全域 handoff skill 版本 2026-11-20.2 落後。pytest 沒跑。
- 本輪只改 v4 草稿文件與 `HANDOFF.md`，部署、骨架跳版與 hook 接線驗收不適用。新列的驗法（F48、F51）待實跑；未另跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- Q60：已部署專案的結構文件改名方式；裁定前暫停同步到 2026-11-20 以後的版本。F53 的路徑搬家也要一起考慮。
- Q61：第 2 期與 Windows、Codex 的後續實跑時機。
