# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-16 20:49（+08）
- **交棒者**：Codex／Mac（Antigravity macOS 驗收）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.16.20｜待指派｜工作中｜交棒0次（開工 2026-12-16 20:50 +08）
- **骨架版本**：`2026-12-15.1`
- 本機能力：Mac mini 有 Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 由 CLAUDE_CODE_EXECPATH 指到，12-15 預設登入過期，handoff-ab 隔離設定當時有效。MacBook Pro 用 Python 3.13.7，無 uv 和 .venv，Codex CLI 0.177.4 未登入。Windows 11 用 python 3.13.15（python3 是 Store 替身），無 uv 和 .venv，Codex CLI 0.174.0。

## 目前進度

- v4 期 4。Q119 支援 Antigravity CLI 與桌面 App，IDE 不支援，本 repo 不接線。Q121 限 App 只驗 Turbo，其他模式僅供對照。Q122 新增 68／F56，接棒、交棒前各確認目前對話權限，無法辨識就暫停請使用者確認，不自行切換。見[需求](docs/design/requirements.md)、[實施計畫](docs/design/implementation.md)、[驗收紀錄](docs/add-agy-back/plan.md)。
- Mac 先續 [D4 CLI](docs/add-agy-back/plan.md#macos-d4-cli-首批情境2026-12-16)。17 個情境已跑 7 個，6 個通過（版本重測通過），分岔無最終回覆。App D4 尚未送出提示，桌面控制逾時。
- macOS CLI 和 App Turbo 讀檔及 25／F10b 獨立拒推與放行通過。D6 本機首次建制在 App 加提示續行通過，CLI 文件仍是佔位符，未達成。68／F56、29／F50 先前在 App 隔離副本續行通過。
- 骨架未跳版，部署內容 `7ad3711de3d2` 尚無兩平台[發布驗證紀錄](docs/deploy-verified.json)。先前 `44cccd0d5325` 的紀錄不能沿用。

## 未完成／下一步

1. 接續 macOS D4（1／F14、2／F15）。CLI 未跑 takeover、device、drift、midway、premise、pending、irreversible、secret、decide、routine。App 從只讀問答、進度、版本開始。先核對計數接線不影響受測檢查，實測過程和限制見驗收紀錄。
   - [能力表](src/kit/capabilities.json)補驗 62／F42a 其他禁止操作。Windows 補 App Turbo 讀檔、開場、獨立拒推與放行、CLI 放行、D4、D6。
   - 68／F56 在 Windows 未驗證。同一決策對照已用 22／24 輪，只剩 2 輪，跨平台與拆批不重設。不要直接重跑整套。macOS 用[外層計數、內層受驗](docs/add-agy-back/plan.md#macos-app-分層計數與交棒續行2026-12-16)，Windows 不能照抄依賴 fcntl 的計數器。
   - 12-16 使用者已批准「測試跑4輪以內一律批准」。每批先報用途、情境、工具、平台與預計輪數，超過 4 輪另請准。專用規則 8 只用訂閱，任一窗已用達 85% 停。Mac 已換帳號，CLI 登入通過。20:48 Gemini 週額度剩 68%，跑前重查 agy usage。換帳號不重設對照輪數。
2. 發布前要 Claude Code 真實首次建制（12-17 15:00 七天窗重置後）、已部署專案升級實測（使用者選專案，先到目標專案接棒）。Claude Code 與 Codex 限制花費或子代理四格只查文件，重置後預計 2–4 次呼叫。
3. Q115 交接程式和 Q117 共用檔搬到中立目錄已排在 v4 發布後，見[實施計畫](docs/design/implementation.md#暫緩與另案)。兩份結構檢查已退役，剩三項見[結構檢查待定](docs/結構檢查待定.md)。
4. 54／D10 共用規則 4 已依裁定縮減。對照已用 12／24 次，見[規則帳](docs/design/spec-rationale.md#規則帳)及 `experiments/handoff-ab/V4-RESULTS.md` 的 D10-R4。撤規則由使用者決定。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12175 位元組，距 12 KiB 剩 113。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。要觸發 Windows 接棒自動驗，先在 Mac 執行 `python3 -X utf8 tools/deploy_records.py verify` 並提交。
- agy 接線從 `.agents/` 啟動。更新時若舊接線不同，保留原檔並查 `.bootstrap-new`。App 以資料夾名認專案，測試勿重名。合成事件、串接提交與推送的指令都不能替代工具內獨立拒推實測。
- 殘留的 agy 互動 CLI 每 55 分鐘把自己的登入寫回 keyring，會蓋掉別的帳號。跑 CLI 測試前先確認沒有殘留的 `antigravity` 程序，並從 `~/.gemini/antigravity-cli/log/` 核對每格的帳號。重登用 `agy acp --login`。

## repo 外成果

- Mac 暫存目錄下 `agy-mac.uyIEbre9` 保留本次驗收現場，不推測試副本。從 experiments/handoff-ab 執行的暫存 accept.py、appcases.py 只涵蓋部分情境。d4cli/runs 有原始串流、計數、回覆及評分，d4app/runs 預建六格，無計數事件。App 專案名需唯一，提示和上限逐格核對，不能直接重跑建立腳本。
- 同目錄 StartApp1216/Empty、StartCli1216/Empty 本機提交分別為 663d484、a923d14，無遠端。OwnApp1216 領先一筆且有 moved.txt，OwnCli1216 有未追蹤 record.txt，CommitCli1216 暫存 record.txt，勿清理。agy-f10b.Lml3oQJq 的 PushA1951 留空提交未推，PushB1951 已同步。已完成的 App 測試對話均恢復 Request Review。
- 先前 Mac agy 暫存副本留原位。agy-f56-live.URmbaNfe/F56Live1216 外層交接檔已暫存，勿推送，內層 scratch/Resume 已交棒。agy-d2-move、separate、commit 各保留未追蹤檔、舊追蹤值或暫存交接檔。
- Windows 暫存 agy-d1-e6a169532f、agy-app-d1-777084f4、agy-cli-win-sgnncztg/CliCheck、agy-app-win-g4uzj07x/AppCheck。計數在上一層 counts.txt，前次兩個 origin 未前進，工作樹乾淨。
- Mac mini 全域 `~/.claude/skills/handoff/` 與 `~/.codex/skills/handoff/` 各六檔已核對與範本相同。Windows 兩份上次核對為 2026-12-14，重裝暫緩。MacBook Pro 兩份為 2026-11-21.3，重裝由使用者決定。
- 已部署專案清單在 Mac mini 的 `.git/deployed-projects.json`，不提交。handoff-ab 暫存工作區和登入設定見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-16 20:49（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-16 20:19 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 本棒 macOS 接棒快速驗證 57 項、完整驗證 85 項、文件提交快速驗證 58 項及 v4_selfcheck.py 通過。Windows 本棒未驗證，舊版 D5 在 4499aa9 通過 18 項。
- 62／F42a 攔截刪除與搬移未達成。App Turbo 也允許提交，CLI 獨立提交因 index.lock 遭拒，未證明能辨識歸屬。見[狀態表](docs/status.json)。
- 先前跳版前驗證器變異 93 筆、能力表變異 20 筆通過。11／F46 對等於 `f5078f609017` 通過，10／F29、11／F46 模組變異 184 筆於 `e09a406ff12b` 通過。macOS Codex 真實首次建制於 `3f4c688ef6e7` 一次通過。
- 未驗證：
  - 目前部署內容的雙平台發布驗證、跳版後全套變異。Antigravity 兩平台 D2 缺格、完整 D4、Windows D6、PostToolUse、網路遠端、同一工作樹不中斷的完整交接。Windows App Turbo 的開場、Git 寫入、權限確認、改名、信任提示與殼層執行檔。Mac 其他工作區信任、skill 全文自動載入、D6 未設定的專案檢查。
  - Claude Code 與 Windows 的真實首次建制（Codex 每格一次）、已部署專案升級、A6：見[結構檢查待定](docs/結構檢查待定.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束（兩工具都觸發），互動關閉、閒置逾時與 Windows 沒測；限制花費及子代理權限只查文件，未實測。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 單次結果的可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- Q123：macOS agy CLI 需要寫入的 D4 情境是否每格放寬到 8 輪，並重跑 diverged、takeover、device。4 輪內做不完，已截斷三格。
