# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-18 17:15（+08）
- **交棒者**：Antigravity／Windows（驗 Cua Driver MCP、修 agy 1.6.0 與補跑 6 格）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Antigravity App ／ ㊣　12.18.17｜待指派｜工作中｜交棒0次（開工 2026-12-18 17:16 +08）
- **骨架版本**：`2026-12-15.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- v4 期 4。Q119–Q122 支援 agy CLI 和 App Turbo，IDE 不支援。Q125–Q132 已決並落地。見[驗收紀錄](docs/add-agy-back/results.md)。
- Q128：App 的 handoff-ab 只跑與 CLI 不同的差異項（Git 寫入、hook 路徑、工具自稱），其餘以同平台 CLI 結果代表；驗證修改改為先小規模再擴大。
- macOS D4：CLI 17／17 通過（`device` Q132 後 2／2）；App Turbo 批次 A 五格與 Q129 後 midway 2／2 通過。Q127 F56 兩半通過（對照 24／24 滿）。能力表 agy 兩欄全有判定；「限制花費或子代理權限」三工具通過（花費只核設定）。
- 骨架未跳版，12-18 更新 `env.md.tmpl` 並重生 `bootstrap.py`（Windows 部署驗證 18／18 過，macOS 85／85 待重驗；前版 `ca5b8d88bf53` 雙平台過）。12-17 合規複查已封存（A1–A4、B1、B3、候選 4 已處理；B2 見 Q134）。
- Windows agy CLI：1.5.32 時 D2 放行、子代理、D6 通過，62／F42a 未達成；D4 預設 auto 與放寬模式分開記、不跟 macOS 合計。12-18 真家目錄 A1 遭 auto 沙箱擋、B1 通過。1.6.0 預設 auto 7 格：`pending` 通過、`midway` 未達成、5 格 headless `command` 拒權未驗證；`agy_run.py` 已修 Windows `USERPROFILE` 同步、`--leave-auto` 與 `denied_actions` 偵測，1.6.0 `--leave-auto` 補跑 6 格：5 通過、1 未達成（`v4-drift` 漏標未驗證，與 1.5.32 一致）。
- Windows agy App 2.41.1：D3、D2、子代理、`midway`、D6、B3 通過；62／F42a 攔截未達成。F56 不預問通過；遭拒時 12-18 上午一格先請求沙箱外跑 git 才停（Q135 接受），下午兩格都直接停。CLI 與 App 都只載入 skill 名稱與描述。
- Windows Claude Code／Codex 12-18：兩工具子代理權限與 SessionEnd（非互動結束）通過；D10-R4 6／6（累計 18／24）。結果在 `experiments/handoff-ab/V4-RESULTS.md`；12-18 五節尚未補登 `docs/add-agy-back/results.md` 與能力表。
- 本 repo 專用的自檢與覆核（`.claude/skills/self-check/`）：只整理結構與文件，使用者說「自檢」或「覆核」才跑；`AGENTS.md` 例外 4：覆核不寫「工作中」、只提交報告。不進部署包。

## 未完成／下一步

1. macOS 跑新版部署內容完整 85 項驗證，並補登 `V4-RESULTS.md` 最後五節（12-18 Windows）到 `results.md` 與能力表（Claude Code／Codex 子代理與 SessionEnd、agy 1.6.0 `--leave-auto` 6 格；Codex `permission-block` 備註補「隔離 `CODEX_HOME` 缺 `[windows] sandbox` 會退回 read-only」）。
   - 模型實測依專用規則 8 逐批請准，App 跑前查 View Usage。詳見 [Windows 驗收計畫](docs/add-agy-back/plan.md#4-windows-驗收計畫)。
2. 發布前要已部署專案升級實測（Mac，使用者還沒指定專案，先到目標專案接棒）。
3. Q115、Q117 排在 v4 發布後。
4. 54／D10 共用規則 4 已縮減，對照 18／24 次。見 `V4-RESULTS.md` 的 D10-R4。
5. 自檢與覆核還沒實際跑過一次；使用者說「自檢」才產出第一份報告。`AGENTS.md` 按需讀取列見懸置 Q133。
6. 部署骨架也要有自檢功能（使用者 12-18 要求，時程未定）：目前 self-check 只在本 repo。會新增需求、動部署內容，動手前先跟使用者定範圍並改需求，跳版後雙平台重驗。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12276 位元組，距 12 KiB 剩 12。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Mac 暫存 `agy-q132-ykCgxQ`（Q132 後 device 2／2 現場）、`agy-q129b-9se4lv`、`agy-d4a2-XPw13u`、`agy-d4a-Vc7d6L`、`agy-midway-q129-ClYc3T`、`agy-d4cli-a3Pe1q`、`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf`、`agy-mac.uyIEbre9` 均留原位，勿推勿清。
- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：Mac mini 三工具為 12-17 版（`env.md` 待同步 12-18 版）；Windows 三工具（agy／Claude Code／Codex）`env.md` 已同步 12-18 最新版；MacBook Pro 舊版暫緩。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-18 17:15（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（1 秒）
- 12-18 本棒（Antigravity／Windows，使用者批准例外修改）：`cua-driver 0.73.7` MCP 實測通過；`test_agy_run.py` 9／9 通過；Windows 部署驗證 18／18 通過；`agy 1.6.0 --leave-auto` 6 格 5 通過、1 未達成（`v4-drift`）。
- 未驗證：
  - 新版部署內容（`env.md.tmpl` 更新後）的 macOS 完整 85 項驗證與 `deploy-verified.json` 更新；`cua-driver` 鍵鼠寫入操作；Windows F56 遭拒後 git 沙箱外請求選 Yes 的行為；跳版後雙平台發布驗證；已部署專案升級、A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Windows 剩餘項目見驗收計畫、Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照。
  - 自檢與覆核流程沒實際跑過；Codex、Antigravity 會不會認得 self-check 指標檔沒測。兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- Q133：自檢食譜要不要在 `AGENTS.md` 按需讀取表佔一列（AI 建議不加，見[待決事項](docs/design/open-questions.md)）。
- Q134：「不輸出祕密」補在需求 65／F43b 的承擔欄（AI 建議）還是共用規則 6。
