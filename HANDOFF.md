# HANDOFF — 工作交接狀態

- **交接時間**：2026-12-19 11:52（+08）
- **交棒者**：Codex／Windows（更新三工具全域 handoff skill 並逐檔驗收）

## 任務目標

依[目標](docs/design/goal.md)、[設計原則](docs/design/principles.md)與[需求](docs/design/requirements.md)，照[路線圖](docs/roadmap.md)與[實施計畫](docs/design/implementation.md)推進。v4 已於 2026-12-18 正式發布（`v2026-12-18`）並生效，期 0–5 全部退出；Q115 與 Q117 已發布，修補版 `v2026-12-18.3` 已同步到 7 個專案。

## Git 狀態

- Repo：public `Baliyoho/project-bootstrap`，預設分支 `main`。
- **工作分支**：`fix/push-chain`（推送前提醒漏擋「提交與推送串成一條」，修補中；還沒發布）。
- **工作中**：Mac ／ Claude Code ／ ㊣　12.19.13｜待指派｜工作中｜交棒0次（開工 2026-12-19 13:05 +08）
- **骨架版本**：`2026-12-18.4`
- Mac mini：Python 3.15.2、uv、.venv、Codex CLI 0.174.0。Claude Code 預設登入已過期（受測改用 handoff-ab 的 `claude-config`）。MacBook Pro：Python 3.13.7、Codex CLI 0.177.4 上次未登入。Windows 11：python 3.13.15，`python3` 由轉接檔提供（見 repo 外成果），Codex CLI 0.174.0，agy CLI 已自動更新到 1.6.0。

## 目前進度

- `fix/handoff-stage` 已併入 `main`，發布 `v2026-12-18.3`（`0871d6a`）。未單獨發布的 `.2` 修補也在這一版，含交棒多檔暫存、驗證訊息、Windows 換行測試與開場 fetch 撞鎖重試。
- 部署內容 `8a05878026a3` 的 macOS 完整驗證 85／85、Windows 部署驗證 18／18 通過，紀錄見 `docs/deploy-verified.json`。7 個專案已同步並交棒，待確認 0 個。

## 未完成／下一步

- `fix/push-chain`（`2026-12-18.4`，Q140）：macOS 完整驗證 85／85 已通過並記進 `docs/deploy-verified.json`。下一步：在 Windows 接棒跑部署驗證；雙平台都通過後併 `main`、打標籤、同步 7 個專案、更新 Mac 全域 handoff skill。doc-translation-workflow（`v2026-12-18.2`，不在部署清單）要不要一起同步等使用者決定。

## 地雷與注意事項

- 約束文件提交前見[驗證器食譜](.claude/skills/verifier-change/SKILL.md#新增或改規則)。回報需求同列項次與 ID。跑 handoff-ab 前讀 `experiments/handoff-ab/README.md`「v4 批次的操作注意」。
- `AGENTS.md` 11758 位元組，距 12 KiB 剩 530。Q116 維持 Q101。其他 clone 還有舊分支與標籤，勿用 `git push --all` 或 `--tags`。
- 開場版本提示會快取 12 小時。發布後曾顯示上游仍是 `.1`，已核對 `origin/main:VERSION` 為 `2026-12-18.3`。後續發布依專用規則 5 核對雙平台驗證。
- agy hook 從 `.agents/` 啟動，先從該處驗計數器，找不到檔案仍會呼叫模型。用新專案名與新起點。合成事件或串接提交、推送不能替代獨立拒推。
- 舊互動 CLI 會覆寫 keyring。跑前查 antigravity 程序，每格對照 CLI 日誌帳號和 agy usage。重登用 agy acp --login。
- App 用資料夾名認專案：起點的 `work` 先改成不重複名字。App 全域權限現為 Turbo，每格結束改回 Request Review。App 格沒有 `reply.txt` 判 INVALID，回覆要人工存成 `reply.txt`；子代理輪次也算進計數器。Windows 資料夾選擇窗 Computer use 不能打字，只能單擊左側樹狀目錄。App 預設模型已變 Neon Medium，逐格改回 Hydrogen High。

## repo 外成果

- Windows 暫存都保留：`%TEMP%` 下五個 `agy-*` 目錄與 `agy-out.txt`、`agy-err.txt`；`C:\tmp\` 下 `pb-agy-win-*`（`-check`、`runs/` 空；`-d4b`、`-f56b`、`-d4c` 為 12-18 現場）、`pb-cap-win-1218`、`pb-codex-d10-r4-win`、`pb-claude-d10-r4-win`、`pb-selftmp-1218`。App 側欄 `WinApp*1217` 10 個與 `WinApp*1218` 5 個專案是現場，對話都已改回 Request Review。
- Windows `python3` 轉接：`~/bin/python3.exe` 是 `py.exe` 副本，`~/bin` 在使用者 PATH 最前面，已實測。撤銷：刪檔並從使用者 PATH 拿掉。
- Windows Cua Driver 0.73.7：裝於 `%LOCALAPPDATA%\Programs\Cua\cua-driver\bin`（排程 running），已在 Antigravity App 實測 MCP 通過（`health_report`、UIA、截圖正常）。
- 全域 handoff 六檔：Mac mini 與 Windows 的 Antigravity、Claude Code、Codex 均已更新至 `v2026-12-18.3`。Windows 從磁碟重讀，與發布標籤範本逐檔比對內容及 SHA-256，三工具各 6／6 通過。舊版 `v2026-12-18` 備份在 `~/handoff-backups/20261219-679932a/`。三工具實際載入新版未驗證。MacBook Pro 舊版暫緩。
- 7 個已部署專案：`v2026-12-18.3`（`0871d6a`）全部已確認、推送並交棒，Q136 (a) 舊檔清理完成。各專案同步前備份在各自的 `.git/pre-sync-20261218.3.tar`。
- 部署清單 .git/deployed-projects.json 不提交。隔離環境見 experiments/handoff-ab/README.md。

## 專案驗證與期望快照

- **驗證指令**：`python3 -X utf8 tools/repo_handoff.py takeover --claim "<機器> ／ <工具> ／ <session 名>"`（寫法見 `AGENTS.md` 專用規則 7，只讀的 session 不加 `--claim`）
- 2026-12-19 Codex／Windows：全域 skill 18／18 通過，詳見「repo 外成果」。部署內容未變，接棒程式沿用雙平台通過紀錄，未重跑。未改 hook 接線或發布內容，跳版與重新部署不適用。
- Mac 的 7 案更新預演 0 項、制度檢查通過。Codex CLI 0.174.0 兩種 hook 均已逐案審核，7 案新 session 都收到 `[facts]`。使用者核准 7 次與補跑 1 次，首案預設模型遭拒，改用 gpt-6-sol，總計 8 次，僅用訂閱，結束時用量 18%／68%。
- 交棒提交的驗證（`handoff` 自動填，不手寫）：Windows 2026-12-19 11:52（+08），`--staged` 判定：通過——交接文件檢查，其他項目沒查（0 秒）
- 未驗證：
  - Q115：三工具新 session 是否自主載入新版 skill 並完成交接。Mac Codex 已用交接程式完成 7 案多檔交棒。Windows Codex 在原 session 手動重讀新版交棒程序。
  - Q117：Claude Code、Antigravity 實際開場，三工具推送前提醒，Windows 實際升級與 hook 執行。
  - 部署專案由真實模型實跑自檢與覆核；`cua-driver` 鍵鼠寫入；Windows F56 遭拒後 git 沙箱外請求選 Yes；A6。
  - 非本機清單的已部署專案 `AGENTS.md` 是否超出 12 KiB。Antigravity：Q129／Q132 效果的大規模重複性、花費限制的實際攔截、計數上限後被拒嘗試的費用、PostToolUse、網路遠端、同一工作樹不中斷的完整交接、Mac 其他工作區信任、macOS 的 skill 全文自動載入、D6 未設定的專案檢查。
  - 沒在真實情況用過：用量守門真的擋下一次呼叫、`handoff` 推送失敗後重跑；開場 hook 撞 `.lock` 重試只在測試裡造過（Windows 真實 autofetch 未重現）。
  - 已部署專案：NAS 次要主機連線、Grist `--nas` 與要 `.env` 的 5 個測試、4 個專案 `verify_state.py` 未設定檢查項、鍵鼠專案 Windows 三項。
  - Codex：Windows 可執行的 `workspace-write`（elevated 要 UAC 安裝；unelevated 推本機 bare repo 被 `sh.exe` 擋）下擋不擋 `git push origin main --force`；互動模式實推；已部署專案同步後的推送前攔截。
  - 能力表：SessionEnd 互動關閉與閒置逾時；Claude Code、Codex 限制花費的實際攔截。`v4-drift` 在 agy 1.6.0 下的重複性。
  - D10-R4 每格一次、Windows 沒測無 `[facts]` 變體；共用規則 4 縮減後的條文沒再跑對照（已列為期 4 退出限制）。
  - Codex 認得 self-check 指標檔；兩個專案改過的食譜沒實際用過；handoff-ab 單次結果的可靠性；MacBook Pro 與 Codex 真實接棒交棒的效率。

## 懸置事項（AI 勿自行處理）

- 無。
