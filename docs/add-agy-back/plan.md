# 把 Antigravity 加回支援清單：計畫書

> 最後更新：2026-12-17
> 本計畫供安排 Windows 驗收，不是約束文件。各批實測結果與重現方式見[驗收紀錄](results.md)。

## 1. 驗收範圍

依[需求的支援範圍](../design/requirements.md#範圍)與[期 4 退出條件](../roadmap.md#分期與退出條件)，在 Windows 分別核對 CLI 和桌面 App。第 2、3 節保留導入前的背景與規格來源，執行時看[第 4 節](#4-windows-驗收計畫)。

## 2. 以前發生過什麼

| 時間 | 事情 |
|---|---|
| 2026-10-31 | 實測 CLI `1.4.7`／`1.4.12` 與 2.0 `2.28.2` 會讀專案層 `.agents/hooks.json` 並觸發；IDE `1.107.0` 不觸發，原因沒追。部署包加了 3.18 轉接層 `ag-wrap.sh`、3.19 Windows shim `ag-hook.cmd`、3.20 `.agents/hooks.json`，只接 `SessionStart`。 |
| 2026-11-12 | 使用者說不再用 Antigravity，Q29 選「凍結不移除」。 |
| 2026-11-13 | v3 D8：部署包拿掉 3.18–3.20 與 `GEMINI.md`；能力表 11-14 拿掉 Antigravity 欄。已部署專案的舊接線檔使用者 11-14 決定刪掉。 |
| 2026-12-08 | D16 清掉 `surfaces.py` 裡的 Antigravity 轉接程式。 |

舊實測留下的四個跨平台約束見[理由檔的 Antigravity 接線限制](../rationale.md#copy-3)。

## 3. 導入前查到的規格（2026-12-15）

來源以官方文件為準：[hooks](https://antigravity.google/docs/hooks/)、[customization-discovery](https://antigravity.google/docs/customization-discovery/)、[rules](https://antigravity.google/docs/rules.md)、[skills](https://antigravity.google/docs/skills/)，另參考 CLI 的 [issue #2365](https://github.com/google-antigravity/antigravity-cli/issues/2365)。官方頁面沒有日期，頁上出現的版本是 App 2.38.0／2.39.0、CLI 1.5.21／1.5.22；Homebrew 上 CLI 最新是 1.5.30。**以下全部是文件說的，沒有實測**，照共用規則 12 一律算未驗證。

### 3.1 產品面（surface）

| Surface | 是什麼 | 查證當時的環境 |
|---|---|---|
| Antigravity 2.0（App） | 桌面 App，沒有編輯器，可平行跑多個 agent | Mac mini 裝了 `2.41.1`（比文件上的版本新） |
| Antigravity CLI（`agy`） | 終端 TUI，有 `agy -p` headless 單輪 | Mac mini **沒裝**；安裝：macOS `brew install --cask antigravity-cli` 或官方 `install.sh`，Windows `install.ps1` |
| Antigravity IDE | VS Code 分支 | 以前就不觸發 hook，使用者 10-31 決定不追 |

三個 surface 的 hook、規則、skill 位置大致相同，但細節（全域 skill 路徑、能不能 headless）不同，能力表要分開記，至少分 CLI 與 App。

### 3.2 讀不讀得到 `AGENTS.md`（可攜層）

- 原生讀工作區的 `AGENTS.md`、`GEMINI.md`、`.agents/AGENTS.md`、`.agents/rules/*.md`，從工作區往上找到 repo 根。**不需要 `GEMINI.md`**，也不需要指標檔。
- 每檔上限 24,000 位元組，超過會被截；全域加常駐規則共用 20,000 token 預算，超過時最大的檔會被降成一行指標。我們的 `AGENTS.md` 約 12 KiB，在限內，但**降級成指標**的情形要實測確認不會發生。
- 規則每輪重讀。

### 3.3 Skill

- 工作區：`.agents/skills/<名稱>/SKILL.md`，**就是 Codex 現在用的那份指標**（3.16）。frontmatter 要 `description`，`name` 可省略。
- 全域：App 與 CLI 先找 `~/.gemini/config/skills/`，再找 `~/.agents/skills/`；CLI 另讀 `~/.gemini/antigravity-cli/skills/` 與 `~/.gemini/skills/`（優先於其他）；IDE 是 `~/.gemini/config/skills/`（舊的 `~/.gemini/antigravity/skills/` 也認）。
- 問題：我們的 `.agents/skills/handoff/SKILL.md` 是「權威版在 `.claude/skills/handoff/`」的指標。Antigravity 會不會照指標去讀另外五個檔，要實測。
- 模式 0 的雞生蛋問題：沒部署的資料夾要靠全域副本，所以全域 skill 要多裝一份到 `~/.gemini/config/skills/handoff/`（或 `~/.agents/skills/handoff/`，這個位置 Codex 也可能認，要查）。

### 3.4 Hook

- 位置：工作區 `.agents/hooks.json`；全域 `~/.gemini/config/hooks.json`。放在 `~/.gemini/antigravity-cli/settings.json` 的不會載入。
- 形狀：頂層是 hook 名稱 → `{"enabled": true, "<事件>": [...]}`。`PreToolUse`／`PostToolUse` 每項是 `{"matcher": "<regex>", "hooks": [{"type": "command", "command": "...", "timeout": 30}]}`；`SessionStart` 等其他事件文件的說明與範例不一致（扁平還是包 `hooks`），要實測。
- 事件：`SessionStart`、`PreToolUse`、`PostToolUse`、`PreInvocation`、`PostInvocation`、`Stop`。**沒有 `SessionEnd`**。
- stdin：camelCase JSON，含 `conversationId`、`workspacePaths`、`cwd`（agent 執行指令的預設目錄，不是 hook 程序的 cwd）、`hookEventName` 等。
- **開場注入的格式變了**：現在是 `{"injectSteps":[{"systemMessage":{"systemMessage":"..."}}]}`。舊轉接層用的 `ephemeralMessage` 已標為 deprecated。注入的訊息會留在對話歷史裡。
- **`SessionStart` 只在新對話第一次送出時觸發**，跟著第一個 `PreInvocation`；開在閒置畫面、`/clear` 都不觸發（issue #2365，CLI 1.5.25／1.5.27），payload 沒有區分 startup／resume／clear 的欄位。續接舊對話觸發不觸發，文件沒說。這跟 Codex 互動 TUI「跟著第一個 turn 才跑」類似，制度可以接受。
- **`PreToolUse` 的文件預設值**（實測差異見[驗收紀錄](results.md)的 D3）：依文件回 `{}` 或不回 `decision` 等於放行；要擋寫 `{"decision":"deny","reason":"..."}` 並 exit 0。舊版（1.4.7）不明確放行就會拒絕。基於 D3 的結果，現行接線明確回覆 allow。
- 失敗處理：使用者與工作區的 hook 執行失敗（找不到程式、非 0 結束、逾時、JSON 錯）一律記 log 後放行（fail-open）。所以 hook 壞掉不會卡住使用者，但也不會擋下任何事。
- 信任：hooks 頁沒提專案 hook 要不要審核。CLI 有工作區信任提示，`settings.json` 有 `trustedWorkspaces` 鍵；Auto 模式改 `hooks.json` 時仍會跳確認。要實測。
- `command` 怎麼切字、Windows 用哪個殼層：**官方沒寫**。舊實測（1.4.7）是照空白切、不認引號、Windows 走 `cmd /c`；新版要重量。

### 3.5 權限與沙箱

- 權限是 deny > ask > allow 三張表，規則寫法 `command(git status)`、`write_file(.env)`。
- **CLI 的權限設定在使用者層** `~/.gemini/antigravity-cli/settings.json`，文件沒寫工作區層的 `settings.json`；App 的權限在設定畫面（全域與逐專案覆寫）。也就是說，**我們沒辦法像 `.claude/settings.json`、`.codex/rules/` 那樣把禁止指令清單部署進專案**。替代做法是用 `PreToolUse` hook 擋（matcher `run_command`、看 `CommandLine`），但它是 fail-open。
- Windows 上的殼層指令要整行完全一致才算符合，前綴比對只在 POSIX。
- 沙箱：App 預設開；CLI 預設關（`enableTerminalSandbox`）。Windows 要 Windows 11 24H2（2026 年 8 月更新）以上。

### 3.6 Session 改名與工具身分

- CLI 的 `/title` 只改終端機視窗標題；`settings.json` 的 `title` 指令也只決定視窗標題。**對話本身怎麼改名，文件沒寫**。CLI 與 App 的改名方式分別見[實施計畫 I2 的 F50](../design/implementation.md#i2-共用規則接力與協調)。
- 工具身分的環境變數：官方沒寫。第三方說有 `GEMINI_*` 變數，未經查證。照現行制度，身分以「工作中」標記裡自填的工具名為準，不受影響。
## 4. Windows 驗收計畫

### A. 決策依據

支援範圍、時機、額度與接線取捨見[歷史紀錄的 Q119 與「落實 Q119」](../history.md#決策紀錄)。驗收模式與情境分工見[期 4 的 Antigravity 退出條件](../roadmap.md#分期與退出條件)。

### B. 起點與對照

先核對[部署驗證紀錄](../deploy-verified.json)中的雜湊與受測安裝程式相符。環境差異可用 [Windows D1 探針](results.md#windows-d1-重現方式)定位，對照 [CLI](results.md#windows-cli-d2d32026-12-16) 和 [App](results.md#windows-桌面-app-d2d32026-12-16) 的既有紀錄，按[能力表](../../src/kit/capabilities.json)找缺項。

### C. 批次與用量

模型實測依專用規則 8 逐批報用途、情境、工具、平台與預計呼叫數，經使用者批准才跑。App 開始前查 View Usage。Windows 的計數方式要先在 hook 實際執行目錄驗過，不能直接沿用 macOS 的 `fcntl`。68／F56 的[對照額度](results.md#macos-app-q127-f56-遭拒停下提醒2026-12-17)已用完，兩半另等使用者決定上限。

### D. 驗收情境

| 項目 | Windows 上怎麼驗 | 模型呼叫估算 |
|---|---|---|
| D2 接線與權限 | App Turbo 新對話核對開場事實。分別執行應拒絕與應放行的獨立推送，對照遠端提交。CLI 補驗放行。 | 依缺項排批，原估每平台 4–6 次 |
| D3 讀檔 | App Turbo 不預告權威檔路徑，核對能否從指標找到交接程序及讀到專案規則。 | 1 次 |
| D4 handoff-ab | CLI 跑[全部情境](../../experiments/handoff-ab/V4-SCENARIOS.md#情境與關鍵檢查)，App 只跑 Git 寫入、hook 路徑與工具自稱的差異項。按情境核對關鍵檢查與原始回覆。 | 依情境數逐批估算 |
| D5 部署驗證 | 執行 `python -X utf8 tools/verify_bootstrap.py --deployed`，核對同一部署內容的 macOS 完整驗證與 Windows 部署驗證。 | 0 次 |
| D6 首次建制 | 在未部署的目錄走模式 0，核對首次提交、交接快照、待填欄位與專案驗證結果。 | 原估 1 次，按產品面另報 |
