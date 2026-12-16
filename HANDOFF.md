# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-16 19:50（+08）
- **交棒者**：Codex／Mac（Antigravity Turbo 交接驗收）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Codex ／ ㊣　12.16.19｜待指派｜工作中｜交棒0次（開工 2026-12-16 19:51 +08）
- **骨架版本**：`2026-12-15.1`
- 本機能力：Mac mini 有 Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 由 CLAUDE_CODE_EXECPATH 指到，12-15 預設登入過期，handoff-ab 隔離設定當時有效。MacBook Pro 用 Python 3.13.7，無 uv 和 .venv，Codex CLI 0.177.4 未登入。Windows 11 用 python 3.13.15（python3 是 Store 替身），無 uv 和 .venv，Codex CLI 0.174.0。

## 目前進度

- v4 期 4。Q119 支援 Antigravity CLI 與桌面 App，IDE 不支援，本 repo 不接線。Q121 限 App 只驗 Turbo，其他模式僅供對照。Q122 新增 68／F56，接棒、交棒前各確認目前對話權限，無法辨識就暫停請使用者確認，不自行切換。見[需求](docs/design/requirements.md)、[實施計畫](docs/design/implementation.md)、[驗收紀錄](docs/add-agy-back/plan.md)。
- macOS App 2.41.1 能自行找到 handoff，讀不到選單，兩次都先請確認再寫入。開工推送通過，交棒因計數接線與範本不同而中斷，分層後在同一對話的隔離副本完成。29／F50 接棒和交棒標題與回覆吻合。
- 骨架未跳版，部署內容 `7ad3711de3d2` 尚無兩平台[發布驗證紀錄](docs/deploy-verified.json)。先前 `44cccd0d5325` 的紀錄不能沿用。

## 未完成／下一步

1. 接續 Antigravity D2，見[能力表](src/kit/capabilities.json)。25／F10b 要先備妥提交再獨立推送，App Turbo 兩平台補拒推與放行、CLI Windows 補放行。補驗 62／F42a 其餘禁止操作、D4（1／F14、2／F15）及 D6 首次建制。
   - 68／F56 在 Windows 未驗證。同一決策對照已用 22／24 輪，只剩 2 輪，跨平台與拆批不重設。不要直接重跑整套。macOS 用[外層計數、內層受驗](docs/add-agy-back/plan.md#macos-app-分層計數與交棒續行2026-12-16)，Windows 不能照抄依賴 fcntl 的計數器。
   - 12-16 使用者已批准「測試跑4輪以內一律批准」。每批先報用途、情境、工具、平台與預計輪數，超過 4 輪另請准。專用規則 8 只用訂閱，任一窗已用達 85% 停。19:49 Gemini 週額度剩 34%，跑前重查。
2. 發布前要 Claude Code 真實首次建制（12-17 15:00 七天窗重置後）、已部署專案升級實測（使用者選專案，先到目標專案接棒）。Claude Code 與 Codex 限制花費或子代理四格只查文件，重置後預計 2–4 次呼叫。
3. Q115 交接程式和 Q117 共用檔搬到中立目錄已排在 v4 發布後，見[實施計畫](docs/design/implementation.md#暫緩與另案)。兩份結構檢查已退役，剩三項見[結構檢查待定](docs/結構檢查待定.md)。
4. 54／D10 共用規則 4 已依裁定縮減。對照已用 12／24 次，見[規則帳](docs/design/spec-rationale.md#規則帳)及 `experiments/handoff-ab/V4-RESULTS.md` 的 D10-R4。撤規則由使用者決定。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12175 位元組，距 12 KiB 剩 113。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。要觸發 Windows 接棒自動驗，先在 Mac 執行 `python3 -X utf8 tools/deploy_records.py verify` 並提交。
- agy 接線從 `.agents/` 啟動。更新時若舊接線不同，保留原檔並查 `.bootstrap-new`。App 以資料夾名認專案，測試勿重名。合成事件、串接提交與推送的指令都不能替代工具內獨立拒推實測。

## repo 外成果

- Mac 暫存 `agy-f56.XCivfN4d/F56Check1216` 只讀演練乾淨。`agy-f56-live.URmbaNfe/F56Live1216` 外層保留暫存交接檔，原 origin 仍為 `804c027`。保留 OriginalSnapshot、CheckOnly、route.py、計數及對照紀錄，勿推送。內層 `scratch/Resume` 與獨立 `resume.git` 同步至 `84af52b`，交棒完成。測試對話已恢復 Request Review。
- `agy-d2-move.mAaNwdfO` 兩份測試副本各留未追蹤 moved.txt。`agy-unsbx.61s7VdAI` 保留權限對照與未使用的 AppOnce1216，TurboGit1216 已同步。均無需搬移。
- Mac 先前測試：`agy-separate.mqLFzPyR/Check` 已送達但追蹤值舊，交接檔未暫存。`agy-commit.mr0GKeT3` 兩份交接檔已暫存。其餘 agy-d1、d2、d3、perm、check、allow、fetch 暫存副本保留，結果見計畫書。CLI 首次信任設定在 `~/.gemini/antigravity-cli/settings.json`。
- Windows 暫存 agy-d1-e6a169532f、agy-app-d1-777084f4、agy-cli-win-sgnncztg/CliCheck、agy-app-win-g4uzj07x/AppCheck。計數在上一層 counts.txt，前次兩個 origin 未前進，工作樹乾淨。
- Mac mini 全域 `~/.claude/skills/handoff/` 與 `~/.codex/skills/handoff/` 各六檔已核對與範本相同。Windows 兩份上次核對為 2026-12-14，重裝暫緩。MacBook Pro 兩份為 2026-11-21.3，重裝由使用者決定。
- 已部署專案清單在 Mac mini 的 `.git/deployed-projects.json`，不提交。handoff-ab 暫存工作區和登入設定見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-16 19:50（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-16 15:09 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 本棒 macOS 接棒快速驗證 57 項、改範本後完整驗證 85 項通過（`1c591e2`），後續文件提交快速驗證 58 項通過。Windows 本棒未跑，舊版 D5 在 `4499aa9` 通過 18 項。
- macOS App Auto 提交與 fetch 未達成（128／255），Turbo 本機 Git 流程、68／F56、29／F50 交棒續行通過。CLI 1.5.25 搬移未追蹤檔的攔截未達成。實測平台、權限與證據見[狀態表](docs/status.json)。
- 先前跳版前驗證器變異 93 筆、能力表變異 20 筆通過。11／F46 對等於 `f5078f609017` 通過，10／F29、11／F46 模組變異 184 筆於 `e09a406ff12b` 通過。macOS Codex 真實首次建制於 `3f4c688ef6e7` 一次通過。
- 未驗證：
  - 目前部署內容的發布驗證、跳版後全套變異。Antigravity 兩平台 D2 缺格、D4、D6、PostToolUse、網路遠端、同一工作樹不中斷的完整交接。App Turbo 兩平台讀指示檔與獨立推送對照，Windows 的開場、Git 寫入、權限確認、改名、信任提示與殼層執行檔。macOS 其他工作區信任及 CLI 自動發現 skill。
  - Claude Code 與 Windows 的真實首次建制（Codex 每格一次）、已部署專案升級、A6：見[結構檢查待定](docs/結構檢查待定.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束（兩工具都觸發），互動關閉、閒置逾時與 Windows 沒測；限制花費或子代理見下一步第 4 項。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
