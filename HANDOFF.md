# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-18 20:26（+08）
- **交棒者**：Antigravity／Mac（`v4_draft` 合進 `main` 並正式發布 `v2026-12-18`、補登 `releases.json`、結案 `checking-261218` 並封存 `add-agy-back` 計畫書／移出驗收紀錄）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)完成 v4 期 5 收尾，做法在[實施計畫](docs/design/implementation.md)。v4 已於 2026-12-18 合進 `main` 並正式發布 `v2026-12-18`，現正完成已部署專案同步與確認。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：無
- **工作中**：Mac ／ Claude Code ／ ㊣　12.18.20｜待指派｜工作中｜交棒0次（開工 2026-12-18 20:27 +08）
- **骨架版本**：`2026-12-18`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- **v4 正式發布（`v2026-12-18`）與發布後收尾完成**：`v4_draft`（`3cac425`）經 `release.py verify` 完整驗證 85／85 通過後已快轉合進 `main` 並推送；`release.py tag` 核對雙平台紀錄（`ef02d9b93240`，macOS 85／85＋Windows 18／18）建立註解標籤 `v2026-12-18` 並單標籤推送發布；`3e3be89` 補登 `docs/releases.json` 並建索引、結案 [checking-261218.md](docs/check/checking-261218.md)（`ARCHITECTURE.md` 改回無進行中檢查）、將 `docs/add-agy-back/plan.md` 封存至 `archive/docs/add-agy-back-plan.md`、依使用者決定將 `results.md` 移至 `experiments/handoff-ab/AGY-RESULTS.md` 作為現役證據並記進 `docs/history.md`。
- **期 5 前置與部署內容**：7 個已部署專案暫存複本升級實測與 4 個缺口修正、期 5「v4 生效時要一起做的事」（`CHANGELOG.md` 淨化、舊名詞替換、理由檔與歷史紀錄對齊、`REPO_HEADINGS_OK` 清空）、跳版 `2026-12-18`（雜湊 `ef02d9b93240`，33 檔）、Mac mini／Windows 三工具全域 handoff skill 同步、全套 F29 變異測試 94／94 killed 與期 4 退出均已完成。

## 未完成／下一步

1. **期 5 退出提案（F24、F30、F40）**：7 個已部署專案已於 2026-12-18 用 `sync_project.py --write` 升級到 `v2026-12-18` 並各自交棒，`release.py projects .git/deployed-projects.json` 列 7 個已確認、待確認 0。新版檢查在各專案抓到的格式問題已就地修（文件指南補「專案文件」、academic 路線圖 `R8.5`→`R8a` 等、NAS 與 grist 對照表改條列、grist #9 `9-x`→`Nx`，經過記在各專案 `docs/history.md`；grist 另豁免誤改舊筆的 `163c9aa`）。退出期 5 要使用者在聊天中決定。
2. **後續排程**：Q115（通用交接程式）與 Q117（工具中立目錄）排在期 5 退出後同一輪做；範本 `README.md.tmpl` 協作方式區段補建制／接棒／交棒／自檢／覆核常用說法表（本 repo README 已有手寫版，`594bdc1` 之後那筆），等這輪同步做完跟下一版一起改（改了雜湊會變、要雙平台重驗）；[checking-261218.md](docs/check/checking-261218.md) 待使用者指示再封存至 `archive/docs/`。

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
- 全域 handoff 六檔：Mac mini 與 Windows 三工具（agy／Claude Code／Codex）皆已同步至 `v2026-12-18`（六檔與範本逐字相同）；MacBook Pro 舊版暫緩。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 交棒提交的驗證（`handoff` 自動填，不手寫）：macOS 2026-12-18 20:26（+08），`--staged` 判定：通過——快速驗證 58 項全部通過；範本測試沿用本機 2026-12-18 20:21 +0800 的完整驗證（輸入與環境相同）（1 秒）
- 12-18 本棒（Antigravity／Mac）：`release.py verify` 於 `3cac425` 完整驗證 85／85 通過（22 秒）；`release.py tag` 建立並推送 `v2026-12-18`；`3e3be89` 提交前 `--staged` 完整驗證 85／85 通過（22 秒，1 項預期提醒：`1fbd8cb` 純文字校正）；部署內容 `ef02d9b93240` 雙平台紀錄通過（macOS 85／85、Windows 18／18）與全套 `verify_mutants.py --jobs 3` 94／94 killed 均維持有效。
- 未驗證：
  - 需外部套件的 3 支 pytest（`test_mdlinks`、`test_mdlinks_repo`、`test_schema_check`）；真實已部署專案 `--write` 升級（僅測過暫存複本）；部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的 hook。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
