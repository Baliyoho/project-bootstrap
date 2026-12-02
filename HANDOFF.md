# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-02 22:41（+08）
- **交棒者**：Claude Code／MacBook Pro（F53 共用文件結構討論；本機全域 handoff skill）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)與[設計原則](v4_draft/new_draft/principles_v4.md)審閱[需求 v4 草稿](v4_draft/new_draft/requirements_v4.md)，由使用者逐項裁定。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `1ce31ef`）。
- **工作中**：Mac ／ Claude Code ／ ㊣　12.02.22｜待指派｜工作中｜交棒0次（開工 2026-12-02 22:50 +08）
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 需求表共 67 項；F42 依強度拆成 F42a、F42b，項次 62 起順延。討論用最新全文項次，跨文件引用用穩定 ID。
- 依設計原則的合規審查已落實，逐項裁定見[草稿歷史](v4_draft/new_draft/history.md)。需求表的「強度」是要求值，各工具實績與證據另記。
- F53 討論到一半：使用者 2026-12-02 在聊天中答了四題，**還沒寫進任何文件**（等下一步 1 釐清權責後再寫，屆時連同決策紀錄同一個 commit）：
    - 已部署專案的決策與歷史紀錄：必備單檔（AI 提的路徑是 `docs/history.md`）。
    - 各期進度：必備 `docs/progress.md`。
    - 設計原則：不部署，範本說明與專案文件只放連結。
    - 自訂範圍：可加不可搬。必備路徑不改名、不搬家；可加檔、加選用目錄、填空位；偏離即正式例外，寫在 `AGENTS.md`「專案專用」的「例外」小節（同時當 F34 的承擔）。
- AI 另提、使用者還沒表態的：roadmap 範本的「決策記錄」表搬進歷史紀錄；`docs/rationale.md` 在第一條專用規則出現時建；46 項的必備清單是 README、AGENTS、CLAUDE、HANDOFF、ARCHITECTURE、roadmap、progress、history。

## 未完成／下一步

1. **優先**：使用者認為歷史紀錄、進度、roadmap、`HANDOFF.md` 四者缺乏清楚的權責定義，先把各自回答什麼問題、放什麼不放什麼、改動頻率與誰的事實歸誰定清楚，再回頭寫 F53。要同時看兩處：本 repo 的 v4 文件組（[history.md](v4_draft/new_draft/history.md)、[progress.md](v4_draft/new_draft/progress.md)、[roadmap.md](v4_draft/new_draft/roadmap.md)、`HANDOFF.md`），以及部署包範本（`src/kit/files/docs/ai-notes/roadmap.md.tmpl`、`HANDOFF.md.tmpl`）。已知的衝突：「roadmap」在 v4 文件組是實施計畫，在部署包是待辦總表；部署包的 roadmap 內含「決策記錄」表，跟歷史紀錄搶決策的家；進度在 HANDOFF「目前進度」、progress、roadmap 狀態欄三處都有。結果由使用者裁定。
2. F53 定案後寫入：歷史紀錄加決策紀錄、待決事項刪掉 F53 與「進度檔」「設計原則部署」兩筆、補 F52 與 F34 的承擔、實施計畫「v4 生效時要一起做的事」加一項「把結構寫進 `src/kit/kit.md` 與範本」。不在 v4 生效前改 `src/kit/`。
3. 還空著的承擔：F28（已登記待決）、F49、F34、F54（後三項沒登記）。F45 的承擔待討論。F44 是否要求暫停相依工作、導言是否補充自主權界線，仍是提案。
4. 理由檔與實施計畫仍有設計原則重排前的舊編號，也仍連到舊的 `requirements.md`，待整理。
5. 使用者排定之後再做、不要主動開始的兩項整理：handoff skill 範本（`src/kit/files/.claude/skills/handoff/`）混有「某天從哪裡搬來」的經過敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- 編修需求用 `v4_draft/new_draft/requirements_v4.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 使用者暫緩審查第三節的驗法修訂（F2、F5、F16a、F19、F23、F44、F3、F42a、F42b、F43a、F43b）；待規則定案再統一跑 handoff-ab。上面那台 Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- F53 四題的答案寫入前，先完成下一步 1 的權責釐清；不要自行把四題答案寫進約束文件或部署包。

## 服務查證與期望快照

- 2026-12-02 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，唯一提醒為全域 handoff skill 版本 2026-11-20.2 落後；腳本核對需求表 67 個項次連續。
- 2026-12-02 macOS（MacBook Pro）：`~/.claude/skills/handoff/` 與 `~/.codex/skills/handoff/` 原本都沒裝，已用部署包七個範本去掉 `.tmpl` 裝成 `2026-11-21.3`；驗證器「全域 handoff skill 跟部署包同版」為 ok，`verify_bootstrap.py` 與 `--staged` 均通過 65 項。pytest 沒跑。
- 本輪只改 `HANDOFF.md`，部署、骨架跳版與 hook 接線驗收不適用。新列的驗法（F48、F51）待實跑；未另跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- Q60：已部署專案的結構文件改名方式；裁定前暫停同步到 2026-11-20 以後的版本。
- Q61：第 2 期與 Windows、Codex 的後續實跑時機。
