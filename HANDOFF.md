# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-02 17:35（+08）
- **交棒者**：Claude Code／Mac（v4 需求依設計原則的合規審查）

## 任務目標

依定稿的[目標](v4_draft/new_draft/goal_v4.md)與[設計原則](v4_draft/new_draft/principles_v4.md)審閱[需求 v4 草稿](v4_draft/new_draft/requirements_v4.md)，由使用者逐項裁定。v4 整套取代 v3 時才生效；現行約束仍是需求決策書 v3 與實施計畫 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，權威分支 `main`。
- **待續分支**：`v4_draft`（已驗證的最新草稿提交 `1ce31ef`）。
- **工作中**：`MacBook Pro` ／ `Claude Code` ／ `㊣　12.02.18｜全域skill紀錄｜工作中｜交棒0次`，2026-12-02 18:12 (+08) 開工
- **骨架版本**：`2026-11-21.3`
- 本機能力：Mac，git push 可用，驗證使用 Python 3.15.2。MacBook Pro：git push 可用，驗證使用 Python 3.13.7，沒有 `.venv`。

## 目前進度

- 需求表共 67 項；F42 依強度拆成 F42a、F42b，項次 62 起順延。討論用最新全文項次，跨文件引用用穩定 ID。
- 依設計原則的合規審查已落實：D14 只管對照實測的採信，准入由 D10 規定；F54 用於制度維護時受 D15 限制；D13 的機械手段含 D9 委託的工具權限；F48、F51 有驗法；F46 備註只留連結；F6 只管 `AGENTS.md` 的規則。[名詞表](v4_draft/new_draft/glossary.md)補齊需求用到的名詞與英文。逐項裁定見[草稿歷史](v4_draft/new_draft/history.md)。
- 需求表的「強度」是要求值，各工具實績與證據另記。

## 未完成／下一步

1. F53 的必備文件、條件式文件與專案自訂範圍待裁定，可對照[部署目標形狀](v4_draft/target-shape.md)和[範本說明](src/kit/kit.md)。這件與 F28 的承擔方式、進度檔與設計原則是否部署，都登記在[待決事項](v4_draft/new_draft/open-questions.md)「還沒編號」。
2. F45 的承擔待討論。F44 是否要求暫停相依工作、導言是否補充自主權界線，仍是提案。
3. 理由檔與實施計畫仍有設計原則重排前的舊編號，也仍連到舊的 `requirements.md`，待整理。v4 生效的版本切換安排見[實施計畫](v4_draft/new_draft/roadmap.md)。
4. 使用者排定之後再做、不要主動開始的兩項整理：handoff skill 範本（`src/kit/files/.claude/skills/handoff/`）混有「某天從哪裡搬來」的經過敘述；[範本說明](src/kit/kit.md)尚未依「現況與歷史分開、一個事實一個家」整理。

## 地雷與注意事項

- 編修需求用 `v4_draft/new_draft/requirements_v4.md`。規範變動須有使用者裁定，與草稿歷史同一個 commit。
- 使用者暫緩審查第三節的驗法修訂（F2、F5、F16a、F19、F23、F44、F3、F42a、F42b、F43a、F43b）；待規則定案再統一跑 handoff-ab。上面那台 Mac 的全域 handoff skill（`2026-11-20.2`）重裝亦暫緩；MacBook Pro 已裝 `2026-11-21.3`。

## 服務查證與期望快照

- 2026-12-02 macOS（Mac）：`verify_bootstrap.py` 與 `--staged` 均通過 65 項，唯一提醒為全域 handoff skill 版本 2026-11-20.2 落後；腳本核對需求表 67 個項次連續。
- 2026-12-02 macOS（MacBook Pro）：`~/.claude/skills/handoff/` 與 `~/.codex/skills/handoff/` 原本都沒裝，已用部署包七個範本去掉 `.tmpl` 裝成 `2026-11-21.3`；驗證器「全域 handoff skill 跟部署包同版」為 ok，`verify_bootstrap.py` 與 `--staged` 均通過 65 項。pytest 沒跑。
- 本輪只調整文件，部署、骨架跳版與 hook 接線驗收不適用。新列的驗法（F48、F51）待實跑；未另跑 handoff-ab、Windows 或已部署專案驗收。

## 懸置事項（AI 勿自行處理）

- Q60：已部署專案的結構文件改名方式；裁定前暫停同步到 2026-11-20 以後的版本。
- Q61：第 2 期與 Windows、Codex 的後續實跑時機。
