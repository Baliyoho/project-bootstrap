# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-16 11:05（+08）
- **交棒者**：Codex／Mac（Antigravity 本機 Git 寫入診斷）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Claude Code ／ ㊣　12.16.11｜待指派｜工作中｜交棒0次（開工 2026-12-16 11:07 +08）
- **骨架版本**：`2026-12-15.1`
- 本機能力：Mac mini 有 Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 由 CLAUDE_CODE_EXECPATH 指到，12-15 預設登入過期，handoff-ab 隔離設定當時有效。MacBook Pro 用 Python 3.13.7，無 uv 和 .venv，Codex CLI 0.177.4 未登入。Windows 11 用 python 3.13.15（python3 是 Store 替身），無 uv 和 .venv，Codex CLI 0.174.0。

## 目前進度

- 期 4 進行中，見[路線圖](docs/roadmap.md#各期進度)。Q119 的 Antigravity CLI 與桌面 App 驗收列入期 4，IDE 不支援，本 repo 自己不接線。
- Q120 改 env.md 後部署內容變成 `fb4419c843b9`，未跳版、兩平台尚無紀錄；先前 `44cccd0d5325` 兩平台通過，見[驗證紀錄](docs/deploy-verified.json)與[實測紀錄](docs/add-agy-back/plan.md)。
- Antigravity 兩平台 CLI 與 App 的開場、指定指標讀檔、拒推均通過。25／F10b 放行在 macOS 通過。macOS 兩介面可推既有提交，但預設設定下建立本機提交未達成，影響 D4；原因是 auto 沙箱，Q120 決定 env.md 寫明離開 auto 並核准。
- 兩份結構檢查已退役、封存到 `archive/docs/`，還沒定論的整合在 [結構檢查待定](docs/結構檢查待定.md)。

## 未完成／下一步

1. 本機提交的 CLI 與 App 權限對照已完成（[計畫書](docs/add-agy-back/plan.md#macos-app-本機提交的權限對照2026-12-16)），接續 D2 其餘格、D4（1／F14、2／F15）與 D6。Windows 補驗 25／F10b 放行。
   - 12-16 使用者已批准「測試跑4輪以內一律批准」。每批先報用途、情境、工具、平台與預計輪數，超過 4 輪另請准。依專用規則 8 只用訂閱，任一窗已用達 85% 停，同一決策對照累計上限 24。上一棒 agy 用 18 輪，本棒提交權限對照 CLI 三批約 12 輪、App 4 輪（互動首次兩次輪數未驗證）。
   - 發布前還要 Claude Code 真實首次建制（七天窗 12-17 15:00 重置後）、已部署專案升級實測（使用者選專案，先在目標專案接棒）。
2. Q115 交接程式與 Q117 共用檔搬到中立目錄已定做，同一輪排在 v4 發布之後（[實施計畫](docs/design/implementation.md#暫緩與另案)）；[結構檢查待定](docs/結構檢查待定.md)剩未驗證三項。
3. 54／D10 的範圍見[規則帳](docs/design/spec-rationale.md#規則帳)。12-15 補跑無開場事實的對照（`D10-R4/3`、`/4`，結果在 `experiments/handoff-ab/V4-RESULTS.md`），使用者決定共用規則 4 只撤「工作中」是別人與歷史分岔兩項（已改）；Windows 全域 skill 重裝仍暫緩。對照已用 12／24 次，執行設定見[實測說明](experiments/handoff-ab/README.md)。撤規則由使用者決定。
4. Claude Code 與 Codex 的能力表「限制花費或子代理」四格只查了文件（`src/kit/capabilities.json` 備註），Claude 週用量 12-17 重置後再實測，預計 2–4 次呼叫。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜的規則變更注意事項](.claude/skills/verifier-change/SKILL.md#新增或改規則)。
- 其他機器的 clone 還留著已刪的舊分支與標籤：`git fetch --prune` 只清遠端追蹤分支，不要用 `git push --all`、`--tags` 把它們推回來。
- `AGENTS.md` 現為 12175 位元組，距 12 KiB 上限剩 113 位元組（12-15 共用規則 4 縮短後）；本 repo 的按需讀取還沒有文件指南那一列，Q116 定案維持 Q101。
- 讀檔修正後未再跳版。同步或發布前依專用規則 5 跳版，兩平台用新雜湊重驗，不能沿用這次的紀錄。
- Antigravity 的開場與 push 轉接從 `.agents/` 啟動。更新時既有 `.agents/hooks.json` 若不同，保留原檔，檢查 `.bootstrap-new`。不要將探針結果當成實際部署驗收。
- 跟使用者報需求時，ID 與全文項次一起報（例如 46／F53）。
- 做某件事才用得到的注意事項在操作食譜（`AGENTS.md` 按需讀取）；跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。

## repo 外成果

- Windows 暫存目錄：D1 agy-d1-e6a169532f、agy-app-d1-777084f4；D2／D3 agy-cli-win-sgnncztg/CliCheck、agy-app-win-g4uzj07x/AppCheck，計數在各自上一層 counts.txt。兩個本機 bare origin 均未前進，工作樹乾淨，無需搬移。
- Mac 暫存專案：拒推 `agy-app-check.EMTURBIg`、`agy-cli-check.FzQrVDH5`；放行與新對話 `agy-allow.LJGm3ESR`、`agy-app-allow.OE5HnQre`、`agy-fetch.B9UYrcbg` 的受測工作樹乾淨且已同步。
- Mac 暫存 `agy-separate.mqLFzPyR/Check` 的推送已送達，追蹤分支仍舊，交接檔未暫存；`agy-commit.mr0GKeT3` 下 CliCommit、AppCommit 各有已暫存的測試交接檔。保留失敗現場，對照組提交只在暫存副本，均無需推送或搬移。權限對照 `agy-unsbx.61s7VdAI` 同樣不推送。agy 首次互動啟動建了 `~/.gemini/antigravity-cli/settings.json`（只信任 AskAuto、AskHook 兩個暫存工作區）。
- Mac mini 的 agy 1.5.25 已登入。暫存目錄：D1 `agy-d1.SPlDfrVH`、D2 `agy-d2.lHmzPHgT`、D3 `agy-d3.GqjpIFLL`、`agy-d3b.AMBNhGLx`、`agy-d3c.sQaFcaMY`、權限對照 `agy-perm.SbGbIlsw`。結果已記入計畫書，不需搬檔或憑證。
- 全域 handoff skill（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）：Mac mini 兩份 12-15 照範本覆蓋，跳版時只換版本標記為 `2026-12-15.1`，Mac 上次同步 env、mode-0、mode-a-stop，六個檔跟範本相同；舊的 `reasons.md` 12-15 照使用者同意移到垃圾桶；Windows 兩份上次核對是 2026-12-14，合併觸發詞未同步，重裝暫緩；MacBook Pro 兩份是 2026-11-21.3，比範本舊，重裝由使用者決定。
- 已部署專案清單：Mac mini 的 `.git/deployed-projects.json`（含本機路徑，不提交）。
- handoff-ab 的受測工作區與登入設定，在 Mac 與 Windows 的暫存目錄：位置與哪些要留著，見 `experiments/handoff-ab/README.md`「repo 外的工作區」。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`；Windows 把 `python3` 換成 `python`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-16 11:05（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-16 10:46 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 本棒 macOS CLI 1.5.25 與 App 2.41.1（Request Review）推送與新對話恢復同步通過。同一指令內 fetch、CLI 獨立 fetch 回傳 255；CLI 暫存及兩介面提交因 index.lock 回傳 128，均未達成；CLI 離開 auto 加 allow、App 對話切 Turbo 提交通過，互動 auto 與 App Request Review 擋。最後一次週額度剩 61%，重跑前重查。
- Windows D5 先前在 `4499aa9` 改用 find_bash 後 18 項通過。本棒未重跑 Windows。
- 本棒 macOS 接棒在 `93a5da8` 完整驗證 85 項通過，最後成果 `6628873` 快速驗證 58 項通過。
- Windows CLI 1.5.31、App 2.41.1 先前各用 4 輪，App 送出時的模型與 Request Review 未驗證。
- 12-15 跳版前驗證器變異 93 筆通過（含 Antigravity 接線）。先前能力表變異 20 筆通過。跳版後變異全套未重跑。
- 11／F46 對等在 `f5078f609017` 通過，10／F29、11／F46 檢查模組變異 184 筆在 `e09a406ff12b` 通過。跳版後未重跑全套。
- 真實 AI 首次建制：Codex（macOS，`3f4c688ef6e7`）一次通過，細節在[結構檢查待定](docs/結構檢查待定.md)。
- 未驗證：
  - Antigravity：Windows D1 信任提示、PostToolUse、殼層執行檔、合規推送放行與 Git 寫入；macOS PostToolUse、其他工作區信任、續接舊對話、網路遠端、App 獨立 fetch 與暫存、fetch 失敗是否同為沙箱、CLI 互動單次核准、App Auto。兩平台 D2 其餘格、skill 自動發現、Windows 原生權限對照、D4、D6。
  - Claude Code 與 Windows 的真實首次建制（Codex 每格一次）、已部署專案升級、A6：見[結構檢查待定](docs/結構檢查待定.md)。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫（`batch.py` 的登記與核對 12-14 用過兩批）、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 在真正的 `workspace-write` 下擋不擋 `git push origin main --force`（12-12 那次實際生效的是 `read-only`，要先在隔離的 `CODEX_HOME` 設好 Windows 沙箱，需模型實測）；互動模式實推；已部署專案同步後的 hook（含新 session）。
  - 能力表：SessionEnd 只在 macOS 驗了非互動模式結束（兩工具都觸發），互動關閉、閒置逾時與 Windows 沒測；限制花費或子代理見下一步第 4 項。
  - D10-R4 每格一次、Windows 沒測；共用規則 4 縮減後的條文沒再跑對照。
  - 兩個專案改過的食譜沒實際用過：拆檔後沒跑過一份摘要、補入口檔的 mod 沒在有資料的 Windows 開過面板（mod 自己的測試通過）。
  - handoff-ab 每格只跑一次，可靠性未驗證；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
