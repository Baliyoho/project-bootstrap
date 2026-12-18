# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-18 18:20（+08）
- **交棒者**：Antigravity／Mac（首次自檢與覆核修正、55／D10 結案與期 4 退出、部署骨架自檢 52／F57 落地）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：Mac ／ Antigravity ／ ㊣　12.18.18｜待指派｜工作中｜交棒0次（開工 2026-12-18 18:24 +08）
- **骨架版本**：`2026-12-15.1`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- **v4 期 4 已於 2026-12-18 退出**（使用者決定，見[路線圖](docs/roadmap.md)）：Antigravity 兩平台驗收結束（接受 Windows CLI `v4-drift` 漏標未驗證為限制，`docs/add-agy-back/` 維持於 v4 發布後封存，見[驗收紀錄](docs/add-agy-back/results.md)）；55／D10 共用規則 4 對照於 18／24 格結案、維持縮減後條文（Windows 無 `[facts]` 變體與縮減後條文列為限制）。
- **首次設計自檢與覆核 1 完成**（[checking-261218.md](docs/check/checking-261218.md)）：8 項皆已有使用者決定並修改完畢（`C-01`、`C-04`–`C-08` 獨立落地；`C-02`、`C-03` 併入 F57 修改，待期 5 跳版雙平台重驗後結案）。
- **部署骨架自檢功能落地（新增 52／F57）**：需求原 52–69 順延至 53–70（同步對齊各檔與 `status.json`）。新增部署受管檔 `.claude/skills/self-check/`（`SKILL.md`、`report.tmpl`）與 `.agents/skills/self-check/SKILL.md` 指標；`build_kit.py` 將 `docs/design/principles.md` 內嵌至 `docs/doc-guide.md` 共用區段（部分取代 2026-12-03「設計原則不部署」）；`sync_project.py` 升級時自動補齊三檔；不動 `AGENTS.md` 共用制度；本 repo 專用版維持獨立（例外 4、Q133 不變）。
- **部署內容**：骨架未跳版，已重生 `bootstrap.py`（雜湊 `beb34ef629d9`，33 檔；macOS 完整驗證 85／85 過、尚未寫入 `deploy-verified.json`；前版 `41e1c23219e7` macOS 在檔、`ca5b8d88bf53` 雙平台過）。
- **三工具兩平台驗收基線**：macOS agy CLI 17／17、App Turbo 差異項與 Q127 F56 兩半通過；Windows agy CLI 1.6.0 `--leave-auto` 5／6（`v4-drift` 已接受為限制）、App 2.41.1 Turbo 差異項與 F56 通過（Q135）；能力表四欄全有判定；Claude Code／Codex 兩平台子代理權限、非互動 SessionEnd 與 D10-R4（18／24）均已補登。

## 未完成／下一步

1. 發布前已部署專案升級實測（Mac，使用者還沒指定專案，先到目標專案接棒）。
2. 期 5 v4 生效準備：完成 [實施計畫](docs/design/implementation.md#v4-生效時要一起做的事) 剩餘遷移（`CHANGELOG.md`、舊名詞替換、本 repo 理由檔與歷史紀錄對齊），跳版後對新雜湊做 macOS 完整驗證與 Windows 部署驗證並寫入 `deploy-verified.json`（完成後結案 `checking-261218.md`）。
3. 合進 `main`、打標籤發布 v4、封存 `docs/add-agy-back/`；Q115、Q117 排在 v4 發布後。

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
- 全域 handoff 六檔：Mac mini 與 Windows 三工具（agy／Claude Code／Codex）均已同步 12-18 最新版（Mac mini 12-18 驗證無提醒）；MacBook Pro 舊版暫緩。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-18 18:20（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；部署包測試沿用本機 2026-12-18 18:16 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-18 本棒（Antigravity／Mac）：新版部署內容 `beb34ef629d9` 完整驗證 85／85 通過（21 秒）、`--staged` 快速驗證 58／58 通過（0 項提醒）；暫存實裝 33 檔 `tools/check_system.py` 通過（exit 0，53 個相對連結）；受影響單項變異測試 `範本裡的產生副本` 5／5 killed。
- 未驗證：
  - 新部署內容 `beb34ef629d9` 的雙平台 `deploy-verified.json` 紀錄（待期 5 跳版後跑）；部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；已部署專案升級、A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
