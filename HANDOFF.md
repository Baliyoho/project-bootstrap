# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-18 19:40（+08）
- **交棒者**：Antigravity／Mac（期 5 跳版 2026-12-18、macOS 完整驗證入檔、verify_mutants 94／94 通過）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)把 repo 遷移到 v4，做法在[實施計畫](docs/design/implementation.md)。`v4_draft` 以 v4 為約束，合進 `main` 並發布時才對外生效；`main` 上仍是 v3。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`v4_draft`
- **工作中**：DESKTOP-M8MRS05 ／ Antigravity App ／ ㊣　12.18.19｜Win部署驗證｜工作中｜交棒0次（開工 2026-12-18 19:46 +08）
- **骨架版本**：`2026-12-18`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- **已部署專案升級實測（暫存複本）與修正完成**：於 7 個已部署專案的暫存複本實跑 `sync_project.py`＋`tools/check_system.py` 並修掉四個升級缺口：① `check_system.py` 支援 `## 項目` 下多張 `###` 子表並新增專案設定區 `HISTORY_EDIT_OK` 豁免；② `sync_project.py`／`bootstrap.py update` 自動把舊欄名「誰」改「誰能動」；③ 經授權代選修訂 `src/kit/kit.md` 第 2 節通則 3，允許升級時依範本補建缺檔的 `docs/doc-guide.md` 初稿（填入當日日期）；④ 補齊 3 項含反例整合測試並記進 `docs/history.md`。
- **期 5「v4 生效時要一起做的事」全部完成**：`CHANGELOG.md` 已於 12-08 淨化；36 份現行檔舊名詞「部署包→範本」「碰到才讀→按需讀取」完成並同步本 repo 副本與 Mac mini 三工具全域 handoff skill；本 repo `docs/rationale.md` 與 `docs/history.md`（「決定紀錄」／「前提變更」）照部署結構對齊，`trail_sources.py`／測試／變異清單同步更新，`REPO_HEADINGS_OK` 清空為 0 例外。
- **部署內容**：已於期 5 跳版至 `2026-12-18` 並重生 `bootstrap.py`（雜湊 `ef02d9b93240`，33 檔）及同步本 repo 副本與 Mac mini 三工具全域 handoff skill；macOS 完整驗證 85／85 過且已寫入 `docs/deploy-verified.json`；全套 F29 停用證明 `verify_mutants.py --jobs 3` 94／94 killed 過；待 Windows 部署驗證入檔。
- **期 4 與自檢基線**：v4 期 4 已於 12-18 退出；首次自檢 [checking-261218.md](docs/check/checking-261218.md) 8 項皆已修畢（待期 5 跳版雙平台重驗後結案）；部署骨架自檢 52／F57 已落地；三工具兩平台驗收與能力表四欄全有判定。

## 未完成／下一步

1. **Windows 部署驗證（`ef02d9b93240`）**：在 Windows 執行 `takeover --claim` 自動跑 `--deployed` 驗證並寫入 `docs/deploy-verified.json`，確認 `ef02d9b93240` 雙平台通過後交棒（可順手同步 Windows 三工具全域 handoff skill 至 `v2026-12-18`）。
2. **合進 `main` 與發布 v4**：雙平台通過後回 macOS 合進 `main`、打標籤發布 v4、結案 [checking-261218.md](docs/check/checking-261218.md)、封存 `docs/add-agy-back/`；對已部署專案接棒並用 `sync_project.py --write` 實測升級與確認；Q115、Q117 排在 v4 發布後。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 12253 位元組，距 12 KiB 剩 35。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 同步或發布前依專用規則 5 跳版，用新雜湊在 macOS 與 Windows 重驗。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Mac 暫存 `agy-q132-ykCgxQ`（Q132 後 device 2／2 現場）、`agy-q129b-9se4lv`、`agy-d4a2-XPw13u`、`agy-d4a-Vc7d6L`、`agy-midway-q129-ClYc3T`、`agy-d4cli-a3Pe1q`、`agy-f42a-other-72zpi25d`、`agy-f42a-reset-94b8fxdf`、`agy-mac.uyIEbre9` 均留原位，勿推勿清。
- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：Mac mini 三工具（agy／Claude Code／Codex）已同步至 `v2026-12-18`（驗證無提醒）；Windows 仍為跳版前（`v2026-12-15.1`）；MacBook Pro 舊版暫緩。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-18 19:40（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2026-12-18 19:01 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-18 本棒（Antigravity／Mac）：跳版 `2026-12-18`（部署內容 `ef02d9b93240`），`deploy_records.py verify` macOS 完整驗證 85／85 通過（23 秒，1 項預期提醒：`1fbd8cb` 純文字校正）並寫入 `docs/deploy-verified.json`；全套 `tools/verify_mutants.py --jobs 3` 94／94 killed 通過（34 分 18 秒）。
- 未驗證：
  - 新部署內容 `ef02d9b93240` 的 Windows `deploy-verified.json` 紀錄（macOS 已在檔）；需外部套件的 3 支 pytest（`test_mdlinks`、`test_mdlinks_repo`、`test_schema_check`）；真實已部署專案 `--write` 升級（僅測過暫存複本）；部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`release.py` 正式發布、`handoff` 推送失敗後重跑。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
