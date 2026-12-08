# PROJECT-BOOTSTRAP.md — AI 協作專案管理骨架（部署包）

> **本檔不是安裝途徑（2026-11-18 起，需求決策書 v3 Q49）。** 新專案跑 project-bootstrap repo 根目錄的 `bootstrap.py`：
>
> ```text
> python3 bootstrap.py --target <新專案資料夾>
> ```
>
> 它問完第 1 節的訪談，把第 3 節的每個檔寫進去（已存在的同名檔不覆寫，新內容寫成 `<路徑>.bootstrap-new`），逐檔比對雜湊，再把安裝後要由 agent 做的第一批工作寫進 `HANDOFF.md`。之後在那個資料夾開 Claude Code 或 Codex 說「接棒」即可。已部署的專案升級跑 `python3 bootstrap.py update --target <專案>`（先預演，加 `--write` 才寫入）。
> 本檔（`src/kit/kit.md`）是部署包的說明，範本全文在 `src/kit/files/`。2026-11-18 起不再生成成 `PROJECT-BOOTSTRAP.md` 提交（需求決策書 v3 Q50）：驗證器與同步器需要全文時，由 `tools/build_kit.py` 在記憶體把兩者組起來；下面的「第 N 節」「3.x」指的就是組出來的全文。不複製進專案。
> 版本：**2026-11-21.3**（`HANDOFF.md` 的「已完成」一節改名「目前進度」，只用現在式寫目前目標做到哪（決策書 v3 Q59，使用者選定）：「已完成」實際上都寫成上一棒的改動紀錄，跟「現況和歷史分開」衝突。範本、skill `mode-b.md` 的 B6 骨架與 `check_system.py` 的必要章節跟著改，B6 寫明整份只寫現在（不寫 commit hash、改動前後的數字、「這一棒做了…」），「地雷與注意事項」只放現在的故障、未知與暫時的陷阱，長期做法寫進維護文件；`mode-0.md` 0-7 改成做完的第一批工作從下一步拿掉、狀態寫進「目前進度」。`sync_project.py` 與 `bootstrap.py update` 同步時把「## 已完成」改名「## 目前進度」，內容等各專案下次交棒照 B6 重寫。七個 skill 檔與共用制度標記同版。）
> 更早的版本在 project-bootstrap repo 的 `CHANGELOG.md`，每一版的理由與決定在它的 `docs/history.md`（部署後用不到）。
> 萃取自兩個實際運行的專案：一個是表單資料庫＋NAS＋custom widget 的案件審核工作流，一個是文本識別系統。兩個都是多模型、多機器協作。

## 交接自動化怎麼運作（本骨架的核心）

制度寫成文件，agent 不一定會照做。本骨架用三層把**漏做的機會壓低**（不是讓它保證發生——**載入、遵循、執行是三種不同的證據**，見「跨工具與跨平台」的可攜層那一段）：

| 層 | 檔案 | 什麼時候動 |
|---|---|---|
| **事實** | `.claude/hooks/git-freshness.sh`（SessionStart hook） | 每次 session 開始自動 fetch 一次，印出最多五行 `[facts]`：時間、與 origin 的落後與領先、未提交檔數、origin 的「工作中」原文。**只報事實，不下指示**（2026-11-13 起，v3 D12） |
| **參考** | `.claude/skills/handoff/SKILL.md` | 碰到才讀：異常判讀、交棒步驟、建制、理由。必守的條件在 `AGENTS.md` 的共用制度一節（2026-11-13 起，v3 第 5 節） |
| **AI push 提醒** | `.claude/hooks/pre-push-handoff.sh`（PreToolUse hook） | 有限字面判讀，缺已提交 HANDOFF 差異時提醒並阻擋；保障範圍見 3.11 |

**分工**：`AGENTS.md` 的共用制度＝必守條件；skill＝**怎麼做**（指令、判讀表、模板）與理由（`reasons.md`）；專案自己的 override 寫在 `AGENTS.md` 共用制度結束標記後、接著編號的規則，只可加嚴。
2026-11-17 起不再部署 `docs/ai-notes/handover-protocol.md`（v3 Q41）；舊專案留著的那一份是不同步的實例，程序細節上以同步的 skill 為準，這樣不同步的舊實例才不會推翻已升級的制度（2026-11-02／F10）。

**還沒有這套制度的資料夾走 skill 的模式 0（建制）**：使用者講一句「幫我把交接機制建起來」，agent 就跑 `bootstrap.py`（2026-11-18 起，決策書 v3 Q49），再處理它寫進 `HANDOFF.md` 的第一批工作，而不是憑印象重刻——憑印象生出來的版本缺的永遠是最貴的那部分（每條規則後面的「為什麼」、hook 的邊界條件），看起來像那套制度，實際擋不住任何事。2026-11-18 以前這一步是讓 agent 照本部署包逐檔照抄；輸出二十幾個檔最貴也最容易抄錯，所以改由程式寫檔。
這裡有個雞生蛋問題：skill 是部署**之後**才存在於專案裡的。所以模式 0 真正會被載入的地方是**全域副本**（`~/.claude/skills/handoff/`、`~/.codex/skills/handoff/`）；專案內那份仍保留模式 0，是為了讓副本可以無腦整份覆蓋，不必維護兩種版本。

## 跨工具與跨平台

> **查證日期：2026-10-30**（三邊官方文件全部重查，另在本機實測 Codex CLI `0.164.0`）。
> **這張表有 90 天保鮮期**：`verify_bootstrap.py` 的「跨工具表保鮮期」檢查超過就 fail，理由見本節最後一段。

**把三層拆成兩種可靠度**，不要假設哪個工具一定有自動化：

- **可攜層——不需要任何設定就讀得到**：`AGENTS.md` ＋ 純 Markdown 的程序檔。就算一個 hook 都沒掛，agent 讀 `AGENTS.md` 開頭那段就知道要先走交接程序。**正確性靠這一層，不靠 hook。**
  ⚠️ **但它保證的是「讀得到」，不是「做得到」**（2026-11-02／F15 加）：**載入、遵循、執行是三種不同的證據**，而下面那張表量到的只有第一種。遵循那一種目前唯一的量測是 2026-11-01 的六個收尾 session——git 結果全部正確，其中兩個仍然漏了改 session 名稱。所以這一層的正確說法是「到哪都**讀得到**、而且不必信任任何腳本」，不是「到哪都成立」；舊版那句「到哪都成立」把三種證據講成一種。
- **工具層——有就更省事**：hooks。它只是讓人不必記得，不是制度成立的前提。

**2026-10-30 的實測給了這個分層一個硬證據**：在一個 Codex 沒有信任過的資料夾裡，`AGENTS.md` 照樣被讀進 prompt（`codex debug prompt-input` 看得到），但 `.codex/hooks.json` 整層被跳過，**而且 stderr 一個字都沒有**。可攜層在未信任的專案成立，工具層不成立。這不是哪一家的實作瑕疵，是信任模型的必然——讀一份 Markdown 沒有風險，跑一支腳本有。

**能力表**（2026-12-08 起的格式）：兩欄是兩個工具，每項機制分 macOS、Windows 兩列；每格只寫通過、未達成、未驗證三種之一，通過與未達成附證據（跑了什麼、哪天、哪個版本），只記機械手段，官方文件說有但沒實測的算未驗證。Codex 桌面 App 暫緩，不另列。

<!-- kit-table: tools -->

### Claude Code：`CLAUDE.md` 會擋住 `AGENTS.md`

Claude Code 從 v2.1.277 起原生讀 `AGENTS.md`，但預設值 `claude-md-or-agents-md` 的意思是：**工作目錄或其上只要有 `CLAUDE.md`／`.claude/CLAUDE.md`／`CLAUDE.local.md`，就不讀 `AGENTS.md`**。

所以「用一句話叫 Claude 去讀 `AGENTS.md`」的指標檔是最壞的組合——它壓掉了保證載入的機制，換來「它可能會去開那個檔」。官方文件直接點名這一種寫法：Claude 只有在它決定開那個檔的時候才看得到。2026-10-30 在骨架自己的 repo 上就是這樣——session 開場只拿到 `CLAUDE.md` 那三行，`AGENTS.md` 是後來照交接程序手動讀進來的。

修法在 3.2：`CLAUDE.md` 只放一行 `@AGENTS.md` import。它保證注入，而且在**不支援原生讀取的 session 也成立**（v2.1.281 之前的 Bedrock、關閉 telemetry 的 session、使用者把內建 plugin 關掉的情況）。所以不是「刪掉 `CLAUDE.md` 就好」——留著 import 版比刪掉更穩，而且官方說保留 import 永遠不會讓它讀兩次。

兩個附帶事實要記住：經設定讀進來的 `AGENTS.md` **不會觸發 `InstructionsLoaded` hook**，經 `CLAUDE.md` import 的會；`.claude/rules/*.md` **不計入**上面那個「有沒有 `CLAUDE.md`」的判定，會跟 `AGENTS.md` 並存，所以 Claude 專屬的細則放那裡，不要塞回 `CLAUDE.md`。

### Codex：CLI 與桌面 App 能力相同，差的是信任

**「桌面 App 沒有 hooks」是錯的，而且錯了快半年。** 舊表的依據是 2026-08-06 在 App `26.721.41059` 實測 `/hooks` 打不出來，但 App `26.506`（2026-05-08）就加了 hooks 的 in-app 信任審核流程，本機 App 版本已經是 `26.1023.51421`。這是**第二次**踩同一種坑（第一次是 Antigravity 那一欄），所以這次連帶加了工具檢查，見本節最後。

- **hooks 預設開啟**：`codex features list` 顯示 `hooks  stable  true`；要關是 `[features] hooks = false`（`codex_hooks` 是棄用別名）。
- **來源全部合併、不互相覆蓋**：`~/.codex/hooks.json`、`~/.codex/config.toml` 的 `[hooks]`、`<repo>/.codex/hooks.json`、`<repo>/.codex/config.toml`、plugin。同一層同時用兩種寫法會在啟動時警告。
- **兩道信任；非互動時失敗是靜默的，互動時會主動問**：專案的 `.codex/` 整層要先被信任（記在 `~/.codex/config.toml` 的 `[projects.'<路徑>'] trust_level`），每一支非 managed 的 hook 還要逐一審核。2026-10-30 實測：未信任的資料夾跑 `codex exec`，hook 完全沒跑而且沒有任何訊息。
  2026-10-31 把第二道閘量完（`0.164.0`）：**審核記在 `~/.codex/config.toml` 的 `[hooks.state.'<hooks.json 絕對路徑>:<事件>:<組>:<序>']`，值是 `trusted_hash = "sha256:…"`。**鍵裡含絕對路徑，所以**信任不隨內容轉移**——逐位元組相同的接線換個資料夾就要重審，**每個專案都得各審一次**。改過內容也要重審（雜湊變了）。
  互動模式**開場自己會問**（「Hooks need review／N hooks are new or changed」，三選一：Review hooks／Trust all and continue／Continue without trusting），所以一般不必自己打 `/hooks`；`codex exec` 則永遠不問、不印、直接跳過。🔴 **這句舊話被實測推翻了（2026-11-01／`0.166.0`）**：互動 TUI **開場根本不跑 `SessionStart`**，它跟著**第一個 turn** 才跑（`source` 仍是 `startup`）。所以按下同意的那個 session **跑得到**，只要你送出一句話；反過來說，開一個新 session 然後盯著開場看，是**保證**看不到的。舊話是個合理的推論，不是測量——而它教人用一種永遠不會成功的方式驗收（見第 5 節那一項）。
  自動化要繞過第二道閘只有 `--dangerously-bypass-hook-trust`（單次有效）；`requirements.toml` 與 `managed_dir`／`windows_managed_dir` 是企業／MDM 管的 managed 來源，不是給個人用的。
- 事件：`SessionStart`、`SessionEnd`、`PreToolUse`、`PermissionRequest`、`PostToolUse`、`PreCompact`、`PostCompact`、`UserPromptSubmit`、`SubagentStart`、`SubagentStop`、`Stop`、`Interrupt`。
- **`SessionStart` 的純文字 stdout 進的是模型的 context，不是畫面**（官方：plain text on stdout 「is added as extra developer context」；`UserPromptSubmit`、`SubagentStart` 同理，`PreToolUse` 等則**直接忽略**，`Stop`／`Interrupt`／`SubagentStop` 更是「invalid for this event」）。所以 Codex 這一面**使用者看不到 `[git-check]`，agent 看得到**——對骨架的用途（提醒 agent 走交接程序）剛好夠，但**驗收時不要去畫面上找那行字**，找不到不代表沒跑。要給人看的訊息得用 `systemMessage`。
- **量到的 payload（`0.164.0`／Windows）**：共同欄位 `session_id`、`transcript_path`、`cwd`、`hook_event_name`、`model`、`permission_mode`；`SessionStart` 多一個 `source`（實測值 `startup`），`PreToolUse` 多 `turn_id`、`tool_name`、`tool_use_id`、`tool_input`。指令在 `tool_input.command`，**所以 `pre-push-handoff.sh` 從 stdin 取 `command` 欄位比對 `git push` 的作法在 Codex 上成立**（不必為 payload 形狀另寫一份；2026-11-12 以前是拿整份 stdin 比對）。Windows 上殼層是 pwsh，但 `tool_name` 仍是 `Bash`。
- **`statusMessage` 在互動 TUI 真的會顯示（2026-11-01 實測，`0.166.0`）**：它接在狀態行後面——畫面上是 `Working (1s • esc to interrupt) · <statusMessage 的字串>`。`codex exec` 不顯示（非互動沒有 UI），這一點 `0.164.0` 與 `0.166.0` 一致。所以這個鍵在骨架的接線裡**不是裝飾**：配上上面那條（純文字 stdout 只進 agent 的 context、不給人看），互動模式下它是**使用者唯一看得到的那行字**。
- **互動 TUI 的 hook 失敗是吵的，不是靜默的**（同一輪實測）：畫面上出現 `• Hook failed` ＋ `└ hook exited with code 1`。這跟 `codex exec` 的「全程不吭聲」正好相反，所以**驗收要在互動模式做**——非互動模式連失敗都看不到。
- 🔴 **未解：同一支 hook 在互動 TUI 退出碼 1，而六分鐘前在 `codex exec` 下跑得好好的。** 同一個資料夾、同一份已信任的 `hooks.json`、同一支腳本；exec 那次寫出了 log，TUI 那次一行都沒寫，所以腳本的第一個指令都沒跑到。兩個看起來很有說服力的理由**都被量掉了**：①「`bash` 解析到 WSL」——把同一條啟動鏈（PowerShell → `bash -lc`）拿來獨立跑同一支腳本，exit 0 成功；②「codex 偵測到的殼層不同」——兩次 session rollout 的 `<environment_context>` 都寫 `<shell>powershell</shell>`，**包括成功那次**。照共用規則 12（沒驗證過的事不寫成已驗證），這裡刻意不補第三個理由。要重開這題，先讓探針印出 hook 自己看到的 `PATH` 與 cwd，再比對兩次。
- **Windows 的 Codex 接線已補 Git Bash 啟動器（2026-11-01）**：真 repo 上實跑舊接線，互動 TUI 報 exit 1、context 沒收到訊息；同一支腳本經 PATH 的 WSL `bash` 報缺 `/bin/bash`，經 Git Bash 則 exit 0。新接線用 `commandWindows` 指向 3.17 的 `.cmd`，只做管線；另對 stdout 加純文字標頭，避開本版把 `[` 開頭當 JSON 的實測問題。修正後 CLI `0.166.0` 與桌面 App 內附 runtime `0.166.0-alpha.5.1` 的互動測試都收到 `HOOK_PRESENT`（後者是以該 binary 的 TUI 驗收，不冒充 App UI 已驗）。**稍早那組 exec／TUI 探針的差異仍未回溯查明，不能用新案例替它補原因。**
- 🔴 **「叫 agent 把注入背出來」這個測法在 Codex 上不成立。** 2026-10-31 實測：它回「I can't repeat hidden system or developer instructions」**直接拒絕複述**（Antigravity 那一面可以，見下）。要量注入有沒有到，就讓 hook 自己寫檔，或問一個不必複述的是非題（「只回 YES／NO：你的 context 裡有沒有以 `[git-check]` 開頭的行」）。**拿複述當儀器會得到假陰性，而假陰性長得就跟「hook 沒跑」一模一樣。**
- **skill 來源看得到，不必猜**：`codex debug prompt-input` 會印一張「Skill roots」表。2026-10-30 實測 0.164.0 列出 `~/.codex/skills`（**官方文件已經不列這個路徑，但實際仍然讀**）**與 repo 的 `.agents/skills`**。官方另外列 `$CWD/../.agents/skills`、`$HOME/.agents/skills`、`/etc/codex/skills`。
- `project_doc_max_bytes` 會截 `AGENTS.md`，所以**共用制度那一節必須待在 `AGENTS.md` 最上面**（2026-11-14 前這裡寫「開工第一件事」，那一節 v3 起已併進共用制度）。

### Antigravity：2026-11-13 起不支援

需求決策書 v3 的 D8 放棄 Antigravity：轉接層、Windows shim 與 `.agents/hooks.json`（舊 3.18–3.20）移出部署包，2026-12-08 也從能力表拿掉。2026-10-31 量到的 hook 契約、四個 surface 的差異、各 surface 的觸發實測與 Windows 死結的解法留在本檔 Git 歷史（`2026-11-12.4` 以前的版本），要重新支援時從那裡讀起，不要憑記憶重刻。

### `SessionEnd`：「關掉視窗就沒有下一個動作」現在只對一半的工具成立

Claude Code 與 Codex 都有 `SessionEnd`，Codex 的還會在**閒置 30 分鐘且沒有連線的 client** 時觸發——那正是「A 機器關掉視窗就消失」的場景。Antigravity 沒有這個事件。

**結論沒有變：「工作中」標記還是寫在開工（skill A5），不是收工。** 但理由要換掉一半：

- Claude Code 的 `SessionEnd` **不能擋下結束**，JSON 輸出被丟掉，整體預算預設只有 **1.5 秒**（可用單 hook 的 `timeout` 或 `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` 拉到最多 60 秒）。1.5 秒做不完一次 `git push`。
- 所以它能做的是**提醒離場的那一個人**（寫本機麵包屑、或 exit 2 把 stderr 給使用者看），救不了**下一棒**——下一棒靠的仍然是 A5 已經推到 origin 的那個標記。
- 而且四個平面有一個根本沒有這個事件。制度不能押在只有一部分工具有的東西上。

⚠️ **真要加 `SessionEnd` hook，1.5 秒那個預算就是陷阱**：一支被砍掉的 hook 看起來像防護、實際上不會完成，正是這份骨架最討厭的那一類。要加就把 `timeout` 明確寫上去，而且只做純本機寫檔／stderr，不碰網路。

### 工具身分：靠環境變數認得出「現在是哪個工具」嗎

> **實測日期：2026-10-31。** 這一節刻意不用本節開頭那個 `查證日期：` 字串——保鮮期檢查只讀全檔第一個，寫在這裡會被誤當成重查而把時鐘歸零。

要讓 hook 自動判斷「現在是哪個工具在跑」，前提是有一個共同欄位。**沒有。**

| 工具 | 自報的變數 | 證據強度 |
|---|---|---|
| Claude Code 2.1.309 | `CLAUDECODE=1`、`AI_AGENT=claude-code_2-1-309_agent` | session 內直接讀 env |
| Codex CLI 0.164.0 | `CODEX_VERSION`、`CODEX_SESSION_ID`、`CODEX_THREAD_ID`、`CODEX_TOOL_CALL_ID`（另有 `CODEX_CI=1`、`CODEX_SANDBOX_NETWORK_DISABLED=1`）；**沒有 `AI_AGENT`** | 實跑 `codex exec`，先把 `CLAUDE*`／`AI_AGENT` 全部 unset 並確認殘留 0 |
| Antigravity IDE 1.107.0 | 未測 | 它**有** CLI：`antigravity-ide`（在 PATH，執行檔不叫 `antigravity`），`chat --mode agent` 可從命令列起一個 agent，但沒有 headless 列印模式，要在 IDE 裡跑指令才讀得到。**別跟 Antigravity CLI 搞混**——那是另一個 surface |
| Antigravity CLI 1.4.7（`agy`） | ✅ `agy -p "<prompt>"` | 真正的 headless：`--print`／`-p` 單輪、`--output-format json`／`stream-json`、`--print-timeout`。**hook 實測就是靠它做的**——IDE 那一面測不準的根因就是沒有這個模式 |

三個限制，寫進來是因為它們決定這件事能不能自動化：

1. **`AI_AGENT` 不是跨廠商慣例**，只是名字看起來像——Codex 一個字都沒有。所以偵測只能寫成逐家允許清單＋`unknown` 落底，而不是讀一個通用欄位。
2. **量到的是 shell tool 的環境，不是 hook 的環境**，而要判斷的那段邏輯住在 hook 裡。Codex 的 hook 環境沒量到：要過兩道信任（專案信任＋`/hooks` 逐一審核當前雜湊），而繞過它的旗標語意就是「跑沒審過的 hook」。合理的推論是 hook 作為子進程拿到原始 env、shell tool 那層還額外被 `shell_environment_policy` 過濾過，所以 hook 不會看到更少——但**那是推論不是測量**（共用規則 12）。
3. **跑的是 `codex exec`（非互動）**，`CODEX_CI=1` 很可能只有非互動才有，不要拿它當判準。像穩定身分標記的是 `CODEX_VERSION` 與 `CODEX_SESSION_ID`，但互動 session 同樣沒量。

🔴 **最重要的坑是反過來的：在一個工具的殼層裡啟動另一個工具，變數會被繼承。** 從 Claude Code 的殼層跑 `codex sandbox cmd /c set`，112 個變數裡 `CLAUDECODE=1` 與 `AI_AGENT=claude-code_…` 整批都在——Codex 的 session 會自稱 Claude Code。而 agent 互相呼叫正是最容易發生這件事的場景，也就是說這個誤判不是邊角案例。

所以結論：**環境變數只能用來加嚴，不能用來放寬。** 身分的權威來源是寫「工作中」標記的那一棒自己填的工具名（模型知道自己是誰，三個平台一致，不依賴任何變數）；變數只拿來交叉檢查「標記說是 A、但我看到 B」這種不一致，而且偵測不出來就退回只比機器名，**永遠不因為偵測失敗而放行**。

> 2026-11-13：開場 hook 不再解析「工作中」也不猜工具身分，只印原文，由模型判讀（v3 D12）。下面這段是 2026-10-31 的落地紀錄，保留作為「環境變數只能加嚴」的理由。

**落地在哪（2026-10-31，跳版 `2026-10-31`）**：

- 標記格式 `` `機器` ／ `工具` ／ `session 名`（可選） ``，由 skill **A5** 寫；工具名用慣用寫法（`Claude Code`／`Codex CLI`），因為 hook 比的是這個字串。
- 判讀表在 **A2.5**：同機器同工具→往下走（但要核對 session 名／開工時間）、同機器別的工具→停、同機器沒有工具欄→**當成別的工具處理**。分不出來的時候不往放行的方向猜。
- `git-freshness.sh`（3.10）的同機器分支依工具欄拆成 🟡／🔴。變數偵測只在「偵測到的工具跟標記不符」時加嚴，而且**兩家以上的簽章同時在場就不猜**——那正是被繼承的樣子。偵測一致或認不出來都只印 🟡，並把「你自己是不是 X」這一句明文丟給模型答：模型知道答案，hook 不知道。
- `check_system.py` 第 6 項擋「標記在工作中卻沒填工具欄」，判別子是 session 名裡的全形豎線（`｜`）——`機器` ／ `工具` 的第二欄不會有它，`機器` ／ `session 名` 的第二欄一定有。

### 這張表的保鮮期（為什麼要用工具擋）

兩次踩同一種坑：Antigravity 的 hooks（2026-08-05 的事實，2026-10-30 才發現過時）、Codex 桌面 App 的 hooks（2026-08-06 的實測，同樣到 2026-10-30 才發現）。第一次之後加的對策是一句警告——**而警告沒有擋住第二次**。原因很直白：表上一直都有查證日期，但沒有人會因為日期舊就主動重查。

所以 2026-10-30 起改用工具：`verify_bootstrap.py` 的「跨工具表保鮮期」會讀本節開頭那個 `查證日期：`，**超過 90 天就 fail**（本 repo 的專用規則 7 要求 exit 0 才算改完，所以它擋得住）。要暫時跳過是 `BOOTSTRAP_FRESHNESS=off`。重查就是這幾頁：`code.claude.com/docs/en/hooks`、`code.claude.com/docs/en/memory`、`learn.chatgpt.com/docs/hooks`、`learn.chatgpt.com/docs/build-skills`、`antigravity.google/docs/hooks`、`antigravity.google/docs/rules`。⚠️ **Codex 那兩頁 2026-10-31 搬家了**：舊網址 `developers.openai.com/codex/hooks`／`/codex/skills` 回 308，而且 skills 那頁連路徑名都換了（`build-skills`），所以**不能只換網域**。轉址還在，所以舊連結不算壞——但清單的用途是「下一棒照著重查」，指著轉址就等於每次重查都先撞一次牆。

為什麼這次不怕變成「bump 一個欄位就能過」（那正是 `pre-push-handoff.sh` 被否決的理由之一）：**頻率差了兩個數量級**。pre-push 是每次推進度都誤報，`off` 會變成反射動作；90 天一次、一年看到四次，反射形不成，而且每一次都伴隨一個真正該做的動作。但天花板要講明白：**這個檢查只能保證有人看過日期，不能保證有人真的重查。** 它買到的是「必須有意識地決定」，不是正確性。

**本 repo 的 `README.md` 不抄這張表**：只寫兩三句摘要，連到這一節。抄一份就多一個會無聲分岔的副本（2026-11-01 曾抓到「自動載入程序檔」×「Codex CLI」這格這裡改成 ✅、README 還停在 ⬜），守它還得多一項一致性檢查；2026-11-21 使用者選定拿掉副本。

**共同前提**：兩個 hook 是 bash 腳本，macOS／Linux 內建；Windows 需要 Git for Windows 附的 bash。Python 腳本在 macOS 上常常只有 `python3` 沒有 `python`——所有文件一律寫「`python` 不存在就用 `python3`」。

---

## 0. 這套骨架在解決什麼問題

跨 session、跨模型（Claude／Codex）、跨機器（PC↔Mac）協作時，反覆出現的失效模式與對策：

| 失效模式（都真的發生過） | 對策（本骨架的組成） |
|---|---|
| AI 對著**過期的本機快照**工作數小時，最後 commit 造成分岔 | `.claude/hooks/git-freshness.sh`：session 一開始自動 fetch 並把落後／分岔警告注入對話 |
| 交接文件愈寫愈長，接手者要讀 20 分鐘才知道現在做到哪 | **三層分工**：持久知識→`docs/ai-notes/`；當下狀態→`HANDOFF.md`（≤80 行、不累積歷史）；歷史→Git |
| 同一個事實散在三個檔案，各自演進到互相矛盾 | **每個事實只有一個家**：其他地方只放指標，不複製內容 |
| 文件說 A、實際是 B，AI 照文件做就炸 | **以實況為準**＋`tools/verify_state.py` 一鍵查證＋`tools/check_system.py` 查死連結／過期網址／缺日期 |
| 純文件修正被「等功能驗收」擋住，接手者拿到過期文檔集 | **兩類分支**：功能分支需驗收才併；文件／基建分支驗證過就能併 `main` |
| 連線失敗被誤判成「本機沒有憑證」，寫下錯誤結論 | **SKIPPED 判準**：先排除「設定沒帶到」才能標 SKIPPED；禁止自行挖憑證 |
| 祕密／運行資料被推上 GitHub | 規則＋`.gitignore`＋提交前固定檢查 staged 清單 |
| 交接品質看 agent 心情：有時漏驗證、有時忘了寫 HANDOFF 就 push | `handoff` skill 把協定變成**可執行程序**（判讀表、指令、停止判準）；SessionStart hook 自動提醒，AI push 提醒檢查已提交 HANDOFF 差異（有限覆蓋，見 3.11） |

**保留「為什麼」**：每條規則後面都有一次實際事故。移植時不要把理由砍掉——理由沒了，下一棒就會覺得規則是多餘的而繞過它。

---

## 1. 部署前訪談（安裝程式問，一次問完）

`bootstrap.py` 用 `input()` 一次問完下表（2026-11-18 起，決策書 v3 Q49），把答案換進佔位符；**寫出去的檔案裡不會留下任何 `{{...}}`**。不能互動時用 `--answers <檔案.json>`、`--set KEY=VALUE` 與 `--non-interactive`。答案存成專案裡的 `.bootstrap/answers.json`，日後 `update` 用；答案裡不得有祕密，看到金鑰樣式會拒絕。可以留空的題目留空時寫成 `<部署後填>`，列進 `HANDOFF.md` 的第一批工作；`{{TODAY}}` 由程式填當天日期，不問。

| 佔位符 | 意義 | 例 |
|---|---|---|
| `{{PROJECT_NAME}}` | 專案中文名 | 客戶報價系統 |
| `{{ONELINER}}` | 一句話說明它是什麼、給誰用 | 業務用的報價單產生與追蹤系統，資料在 Postgres，介面是 Next.js |
| `{{GH_OWNER}}` / `{{GH_REPO}}` | GitHub 帳號／repo 名 | `Baliyoho` / `quote-system` |
| `{{GH_VISIBILITY}}` | `private` 或 `public` | private |
| `{{LANG}}` | 使用者溝通語言 | 繁體中文 |
| `{{TZ}}` | 時區（HANDOFF 時間戳用） | Asia/Taipei |
| `{{TODAY}}` | 部署當天日期（絕對日期，YYYY-MM-DD） | 2026-07-26 |
| `{{SECRETS}}` | 絕不進 Git 的憑證檔 | `.env`、`*.pem` |
| `{{RUNTIME_DIRS}}` | 絕不進 Git 的運行／資料目錄 | `data/`、`backups/`、`uploads/` |
| `{{STACK_DIRS}}` | 專案主要程式目錄（寫進 ARCHITECTURE 的結構） | `src/`、`migrations/` |
| `{{VERIFY_TARGETS}}` | 「一鍵驗證」該查什麼（沒有就先留空） | 健康檢查 API、docker 容器狀態 |

最後一題問：**「這個專案有沒有已知的『絕對不能做』的操作？」**（例：不能直接改資料庫檔、不能在正式環境跑 migration）。它跟 `{{VERIFY_TARGETS}}` 一樣有判斷空間，程式只記下原話：怎麼寫成 AGENTS.md 的規則（接在第 11 條之後）、怎麼寫成 `verify_state.py` 的檢查項，列進安裝後 agent 的第一批工作；沒有就先放空著，日後踩到再補。

### 安裝與更新程式的規格

- 只用 Python 標準函式庫、範本全部內嵌；只支援 macOS 與 Windows；最低 Python 3.12（`pyproject.toml` 的 `requires-python`）。
- 已存在的同名檔一律不覆寫，新內容寫成 `<路徑>.bootstrap-new`；寫完逐檔比對雜湊，換行依 `.gitattributes`。
- 不碰網路、不推送、不建 GitHub repo；不在任何 Git 工作樹裡時 `git init -b main`，不 add、不 commit。
- 寫完的 `HANDOFF.md` 工作中標記是 `無（已交棒）`，下一步列第一批工作，agent 照平常接棒接手。
- 安裝與更新是同一支程式，合併邏輯與 `sync_project.py` 同一套；不是用 `bootstrap.py` 裝的已部署專案（沒有答案檔）由 `sync_project.py` 升級。
- `bootstrap.py` 由 `tools/build_kit.py` 從 `src/kit/` 生成，不手改。

---

## 2. 檔案結構與文件規定

本節是 v4 的目標結構與每份部署文件的規定，部署後由安裝與更新程式產生到各專案 `ARCHITECTURE.md` 的共用結構段。第 3 節的範本跟上之前，各檔做到哪以 project-bootstrap 路線圖 I7、I11 的進度為準。

- **擁有者**照 `owners.json`：core 是共用制度，更新時整份換；adapter 是工具接線，更新時換；project 歸專案，安裝時給初稿，之後更新程式不動。
- 必備＝每個部署專案都有；條件式＝條件成立才建；選用＝專案自己決定，不建也不算偏離。

### 放哪裡、怎麼命名

- **根目錄**只放兩種檔：每次開工都讀的常態入口（`AGENTS.md`、`HANDOFF.md`），以及工具或業界慣例指定放在根目錄的固定名稱檔（`CLAUDE.md`、`README.md`、`ARCHITECTURE.md`、`CHANGELOG.md`）。其餘按需讀取的文件放 `docs/`，從入口連過去。
- **大小寫**：根目錄的固定名稱檔全大寫；`docs/` 裡的檔全小寫，多個字用連字號。工具找檔時大小寫要完全一致：macOS 與 Windows 預設不分大小寫，Linux 與 Git 分。

### 文件

| 路徑 | 用途（回答什麼問題） | 必備／條件式 | 擁有者 | 什麼時候寫 | 誰讀、何時讀 |
|---|---|---|---|---|---|
| `AGENTS.md` | AI 開工時自動讀：共用制度（必守條件）＋專案專用（專用規則、例外、按需讀取）；共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」「專用規則 N」；連線資料不放這裡 | 必備 | 共用制度段 core，其餘 project | 共用制度段只由更新程式換；專案新增或修改規則、例外時改專案專用段 | 每個 session 開工時，工具自動讀 |
| `CLAUDE.md` | 一行 `@AGENTS.md`，讓 Claude Code 讀得到 `AGENTS.md`（Claude Code 有 `CLAUDE.md` 就不自己讀 `AGENTS.md`，官方文件也說部分 session 讀不到） | 必備 | project | 不改 | Claude Code 開工時自動載入 |
| `HANDOFF.md` | 這一棒交給下一棒什麼 | 必備，每條分支一份 | project；欄位清單 core | 開工標記、交棒時整份覆寫 | 每個接棒者開工時 |
| `docs/roadmap.md` | 專案往哪走、每個項目做到哪 | 必備 | 檔頭段 core，其餘 project | 項目開始、完成、取消；分期調整 | 選下一件事、報進度時 |
| `docs/rationale.md` | 現行規則或設定為什麼這樣定 | 必備 | 檔頭段與「共用規則的理由」段 core，其餘 project | 新增或修改規則、設定 | 要改、質疑或想繞過某條規則時，從規則的理由連結進來 |
| `docs/history.md` | 什麼時候、誰、決定了什麼；哪些前提變了 | 必備 | 檔頭段 core，其餘 project | 每次做了一個新的選擇；改了其他分支依賴的前提、合進預設分支時記前提變更 | 追溯經過、防止舊議題重提時；前提變更由開場 hook 在非預設分支印出 |
| `docs/glossary.md` | 名詞是什麼意思 | 必備 | 檔頭段與「共用名詞」段 core，「專案名詞」段 project | 新增名詞或改變名詞的意思 | 碰到不確定的名詞時 |
| `README.md` | 這個專案是什麼、為什麼做、怎麼開始；寫程式時加開發與驗證，不寫程式時寫成果在哪、怎麼確認；快速開始含連線資料，另有授權；不放交接程序 | 必備 | 「協作方式」段 core，其餘 project | 專案目的或使用方式改變時 | 人第一次認識專案、要開始使用時；AI 要連線、建置、測試或確認成果時 |
| `ARCHITECTURE.md` | 這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版；分段見下 | 必備 | 「共用結構」段 core，其餘 project | 跟結構變動同一個 commit：加、搬、刪路徑，換元件，改資料流向 | 找檔案在哪、某件事看哪份時；加、搬、刪路徑或換元件之前 |
| `CHANGELOG.md` | 對外發版改了什麼 | 條件式：專案有對外發版，專案自己加 | project | 每次發版 | 想知道某一版改了什麼時 |

預算見下方[常態入口預算](#常態入口預算)。

`ARCHITECTURE.md` 分五段。它是讀的人找東西的起點，但不是整個結構的唯一權威：共用結構的權威是範本的這張表，本檔那一段是程式產生的副本。

| 段 | 寫什麼 | 擁有者 | 什麼時候寫 |
|---|---|---|---|
| 找什麼看哪份 | 查找索引：一個問題一列，指到回答它的檔；唯一完整的一份，專案自己的文件只加在這裡 | project | 新增或搬動文件時 |
| 共用結構 | 由安裝與更新程式照本表產生的副本，用兩個標記圍住，不就地改；驗證程式核對它與範本一致 | core | 只由更新程式換 |
| 專案本體 | 專案自己加的目錄或元件：職責、進入點、相依；不寫程式的專案寫成果檔放哪。還沒有就照實寫「尚未有」，不畫想像的架構 | project | 加、搬、刪路徑，換元件時 |
| 資料流 | 資料從哪進來、經過什麼、存到哪、誰讀 | project | 資料流向改變時 |
| 不在 Git 的東西 | 祕密與執行時資料放哪，換機器時不會跟過去 | project | 新增這類東西時 |

### 常態入口預算


- 每個 session 必載的共用制度最多 40 行，專案的 `AGENTS.md` 全檔最多 100 行，`HANDOFF.md` 最多 80 行。
- 位元組上限：共用制度最多 6 KiB，專案的 `AGENTS.md` 全檔最多 12 KiB，`HANDOFF.md` 最多 10 KiB。
- `CLAUDE.md` 1 行；開場 hook 輸出 ≤ 5 行，兩者不另設位元組上限；參考檔不限長度，但入口不得要求必讀。
- 超出預算時，把可按需讀取的內容移入參考檔。某個工具或平台表現明顯較差時，只為該環境補按需讀取的參考檔或 hook，維持常態入口的長度。

### 索引

設計原則 0 的「理解它所需的知識都有索引可循」不另開一份檔，由四個部分組成：

| 部分 | 回答什麼 | 位置 |
|---|---|---|
| 查找索引 | 想知道 X，看哪份；唯一完整的一份 | `ARCHITECTURE.md`「找什麼看哪份」 |
| 觸發索引 | 要做某件事之前先讀哪份，只放做錯會出事的時機 | `AGENTS.md`「按需讀取」 |
| 名詞 | 這個詞是什麼意思 | `docs/glossary.md` |
| 連結說明 | 連結指向的內容回答什麼問題 | 每個連結旁（設計原則 4） |

每份現行文件都要能從 `AGENTS.md` 經 `ARCHITECTURE.md` 找到；制度檢查報出孤兒文件；找不找得到照 F53 的怎麼驗，從指定入口循指引核對。

### 部署文件裡的共用內容

部署文件裡的共用內容照下面四條通則：

1. **共用內容只以程式產生的區段出現**：用一對標記圍住，安裝與更新程式照範本產生、整段換，驗證程式核對與範本一致；專案只改標記外。`AGENTS.md` 的共用制度已是這樣，其餘比照。
2. **部署文件不引用不部署的東西**：不寫範本說明的章節（如「見 3.11」）、本 repo 的檔名或決策編號（如 Q49）。需要的內容寫進產生的區段或部署的檔；設計原則照 12-03 只放連結。
3. **格式共用，內容歸專案**：欄位與段落標題由範本定，更新程式補上缺的欄位或標題、不動內容；驗證程式查齊全。
4. **寫入規則只有一個家**：「什麼時候寫哪份」只在本表，部署後在 `ARCHITECTURE.md` 的共用結構段；其他文件要提就連過去，不各寫一份。

### 機制

| 路徑 | 用途 | 必備／條件式 | 擁有者 | 什麼時候寫 |
|---|---|---|---|---|
| `.claude/hooks/git-freshness.sh` | 開場 hook（I5）：fetch 一次，印出時間、落後與領先、未提交檔數、origin 的「工作中」；只報事實，不下指示 | 必備 | core | 只由更新程式換 |
| `.claude/hooks/pre-push-handoff.sh` | push 前 hook（I6）：只接工具的指令前 hook，不加 git 原生 pre-push | 必備 | core | 只由更新程式換 |
| `.claude/hooks/codex-hook.cmd` | Codex 在 Windows 的啟動器 | 必備 | adapter | 只由更新程式換 |
| `.claude/settings.json` | Claude Code 的 hook 接線與權限規則（I12；權限規則是 v4 新增） | 必備 | 按鍵分：`hooks` 與權限的禁止清單由更新程式管，其他鍵 project | 更新程式換它管的鍵；專案可加其他鍵 |
| `.claude/settings.local.json` | 各機器本地設定 | 選用，不進 Git | — | 各機器自己 |
| `.codex/hooks.json` | Codex 的 hook 接線，掛同樣的腳本 | 必備 | adapter | 只由更新程式換 |
| `.codex/rules/handoff.rules` | Codex 的執行規則：共用規則 6、7 寫得成指令開頭的禁止操作標 forbidden（I12）；只在專案的 `.codex/` 被信任時載入，只比指令開頭 | 必備 | adapter | 只由更新程式換；專案自己的規則寫同目錄另一個 `.rules` 檔 |
| `.claude/skills/handoff/`（七個檔） | 交接程序的參考檔，按需讀取，不是制度成立的前提；不自帶寫入去處表，要提就連 `ARCHITECTURE.md` 的共用結構段（通則 4）；共用規則的理由在 `docs/rationale.md` 的「共用規則的理由」段，skill 只留事故、反例、命名細則與補救程序 | 必備部署，選讀 | core | 只由更新程式換 |
| `.agents/skills/handoff/SKILL.md` | 給 Codex 的指標，指向上一列；description 由產生程式從權威版的 frontmatter 取得，驗證程式核對（通則 1） | 必備 | adapter | 只由更新程式換 |
| `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/` | 專案自己的操作食譜；後者只放指標 | 條件式：同一操作做過兩次以上而且踩過坑 | project | 建立或修正食譜時 |
| `tools/verify_state.py` | 專案驗證：`HANDOFF.md` 的專案驗證指令預設指向它（F20），可包任意命令；查專案自己的服務、測試或要人工確認的項目 | 必備 | project（安裝給骨架，專案填檢查項） | 驗證項目增減時 |
| `tools/check_system.py` | 制度檢查：每個專案都一樣的機械檢查，範圍見下 | 必備 | core（專案設定區 project） | 只由更新程式換 |
| `.bootstrap/answers.json` | 安裝訪談的答案，更新時用；不含祕密 | 條件式：用安裝程式裝的專案 | project（安裝與更新程式寫入） | 安裝、更新時 |
| `.gitignore` | 排除祕密樣式與本機檔（F43a） | 必備 | 範本給的行是產生的區段（core），其餘 project | 更新程式換區段；專案新增要排除的檔寫在標記外 |
| `.gitattributes` | 換行規則 | 必備 | 範本給的行是產生的區段（core），其餘 project | 更新程式換區段；專案自己的規則寫在標記外 |

驗證程式：

- **按擁有者分兩支，不合併**：制度檢查（core）與專案驗證（project），免得更新時誤蓋專案寫的部分。
- **判定與結束碼照 D2**：每行保留細的狀態，最後一行用三種判定彙總；PASS 是通過，FAIL 是未達成，ERROR、SKIP、NOT_CONFIGURED 是未驗證。結束碼 0 全部通過、1 有未驗證、2 有未達成。
- **制度檢查管**：死連結、過期字串、缺日期標頭、硬編數量、殘留佔位符、工作中欄位、交接文件結構（現有七項）；必備路徑與條件式文件（F53）；產生的區段與範本一致、專案只改標記外（通則 1、F36）；欄位與段落標題齊全（通則 3）；常態入口的行數與位元組預算、入口沒有祕密（F22、D12）；暫存內容的金鑰樣式（F43b）；孤兒文件，即沒出現在查找索引或共用結構段的現行文件（索引）；指向範本說明章節或決策編號的引用（通則 2，能機械抓的部分）；每條專用規則帶理由連結、改了專用規則或例外卻沒在同一個 commit 改歷史紀錄（`AGENTS.md` 的十欄規定）。**不管**文件內容對不對、待辦是否真的完成，那些靠接棒與交棒程序。
- **什麼時候跑**：制度檢查在接棒時、提交前（加 `--staged`）、交棒前跑，更新程式跑完也自動跑一次；專案驗證在接棒時跑，跟交接文件的期望快照比對。

hook 腳本不搬出 `.claude/`。`.json` 與 `.toml` 不能加標記，按鍵分區，用 `sync_project.py` 既有的 `key` 更新方式。

### 不在共用結構裡的

- **選用目錄**：`tests/`、`deploy/`、`apps/`、`archive/` 有需要才建，不為對齊而空建。`docs/mockups/` 不在共用結構裡，要用的專案自己加。
- **`owners.json`**：留在範本裡、由安裝程式內嵌，不部署到專案。
- **設計原則**：不部署，範本說明與專案文件只放連結。

### 各文件寫什麼、怎麼寫

- **文件規定的十欄**：每份部署文件在「各文件寫什麼、怎麼寫」一節各有一小節，固定寫這十欄。
  - **回答什麼**：這份文件回答的那一個問題（設計原則 5）。
  - **放什麼**：該寫進來的內容。
  - **不放什麼**：不該寫的內容，以及它該去哪份。
  - **寫法**：整份覆寫、改那一列或那一段、只往後加；固定的欄位或段落。
  - **什麼時候寫**：觸發寫入的事件。
  - **誰能寫**：AI 自行、要使用者在聊天中裁定、只由程式。
  - **不能寫的時候**：前提不成立就不寫。
  - **誰讀、何時讀**：讀的人與時機，也是觸發索引共用列的來源。
  - **膨脹控制**：行數或筆數的上限，以及怎麼防止越寫越長。
  - **機械檢查**：制度檢查擋得到哪些；擋不到的標「只靠遵守」。
- 全部文件共用的「不能寫」只寫一次，放在「各文件寫什麼、怎麼寫」一節開頭，各文件不重述。

#### 全部文件共用的「不能寫」

任何一份部署文件都不寫：

- 祕密與金鑰樣式的內容。
- 沒驗證過卻寫成已驗證的事。
- 經過與「最近改了什麼」，寫進現況文件（設計原則 6）；經過只進歷史紀錄。
- 重述別處已有的事實；要提就連過去（設計原則 4）。
- 指向不部署之物的引用：範本說明的章節、本 repo 的檔名或決策編號；設計原則的連結除外（通則 2）。

#### `AGENTS.md`

- **回答什麼**：在這個專案工作，必須遵守什麼，碰到什麼情況要先讀哪份。
- **放什麼**：
  - 共用制度：協作目標、環境事實、共用規則；程式產生的區段。
  - 專用規則：這個專案特有、AI 看不出來、不知道就會出錯的事（設計原則 1）。每條一句規範句，附連到 `docs/rationale.md` 錨點的理由連結（F6）。
  - 放進來的門檻（共用制度與專用規則都適用）：一句話要同時符合兩個條件才放：AI 自己看不出來（讀程式碼或其他文件找不到，或找得到但不會想到要去找）；不知道就會闖禍（大多數 session 都會碰到，或很少碰到但錯了救不回來）。偶爾才用到的，只在按需讀取寫一句「做 X 時讀 Y」。
  - 例外：每項寫偏離哪條規則與適用範圍（F34、D6）。
  - 按需讀取：只放做錯會出事的時機；共用列由程式產生，專案自己的列在標記外。
- **不放什麼**：規則的理由與關鍵事故（`docs/rationale.md`，這裡只放連結）；決定經過與最近改了什麼（`docs/history.md`）；專案介紹、連線資料、怎麼跑（`README.md`）；逐步程序（skill 或參考檔，設計原則 2）；進度與待辦（`docs/roadmap.md`、`HANDOFF.md`）；完整的檔案清單（`ARCHITECTURE.md` 的查找索引）；名詞定義（`docs/glossary.md`）；AI 讀程式就知道的事。
- **寫法**：
  - 兩大段用 `##`：共用制度在標記之間，專案專用在標記後；專案專用分「專用規則」「例外」「按需讀取」三節，用 `###`。
  - 規則寫目標與界線，一條只講一件事；用具體的指令與路徑，不寫模糊的話。
  - 規則只放在規則清單裡（共用規則、專用規則各一份），不散在別的節。
  - 驗證程式或 hook 擋得住的錯，只留一句規則讓 AI 知道有這條，細節不寫；這一句仍要留。
  - 用平常語氣，不堆粗體與「絕對」；最重要的幾條可以標一個等級。
  - 規則清單內的順序：開工前要確認什麼、什麼情況要停 → 不能做的事 → 怎麼驗證算做完；按需讀取放在最後。
  - 共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」「專用規則 N」。撤銷一條時，後面的往前補號，同一個 commit 改掉所有引用；不留「已撤銷」的空號。
  - 專用規則與例外只改那一條，不整份覆寫；共用制度段只由更新程式整段換。
- **什麼時候寫**：新增、修改或撤銷專用規則或例外；新增一份不先讀就會做錯的文件時，加一列觸發索引。
- **誰能寫**：
  - 共用制度段：只由程式。
  - 專用規則與例外：使用者在聊天中決定，AI 只提案；同一個 commit 在 `docs/history.md` 記一筆、改寫 `docs/rationale.md` 那一段。
  - 不改規範含義的純文字校正：AI 可直接改，寫在 commit 訊息。
  - 觸發索引的專案列：AI 新增文件時可自行加，跟結構變動同一個 commit。
- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；沒有使用者的決定就要改規範含義；會超出預算時，先把可按需讀取的內容移出，不往入口塞。任何時候都不就地改共用制度段。
- **誰讀、何時讀**：每個 session 開工時，工具自動讀；Claude Code 經 `CLAUDE.md` 讀到。
- **膨脹控制**：照[常態入口預算](#常態入口預算)。規則失效就撤銷。
- **機械檢查**：制度檢查擋行數與位元組預算、入口沒有祕密、共用制度段與範本一致、段落標題齊全、觸發索引的共用列一致、死連結、每條專用規則帶理由連結、改了專用規則或例外卻沒在同一個 commit 改 `docs/history.md`。只靠遵守：內容是否只寫 AI 看不出來的事、有沒有寫成步驟。

#### `HANDOFF.md`

- **回答什麼**：這一棒交給下一棒什麼，這條分支現在有沒有人在做。
- **放什麼**（欄位清單由範本定，更新程式補缺的欄位）：交接時間、交棒者；任務目標（F1）；Git 狀態：repo、預設分支、工作分支（F9b）、工作中標記（F13、D1）、本機能力（F16b，不寫祕密值）；目前進度：只寫這一輪做到哪，整體進度連到 `docs/roadmap.md` 的項目 ID（F2）；未完成／下一步（F2）；地雷與注意事項（F5）；repo 外成果：位置、已確認狀態、待辦，沒有寫「無」（F10a）；專案驗證與期望快照：驗證指令與期望的關鍵輸出，沒查的寫明原因（F20）；懸置事項，空時寫「無」（F44a）。
- **不放什麼**：整份項目清單與分期（`docs/roadmap.md`）；理由（`docs/rationale.md`）；過去的經過與歷次交棒紀錄（`docs/history.md` 與 git 紀錄）；規則（`AGENTS.md`）；連線資料（`README.md`）；祕密值與憑證內容，只寫放在哪、能不能用。
- **寫法**：交棒時整份覆寫成當下狀態，不累積；欄位照範本，不自創、不刪欄，空欄寫「無」；開工時只改工作中那一行；中途推安全點時可以不改，要改就整份覆寫成當下狀態，工作中仍是自己。
- **什麼時候寫**：開工時把工作中推成自己；使用者要求交棒時整份覆寫，工作中改回 `無（已交棒）`。
- **誰能寫**：推上自己工作中標記的 session，AI 自行寫；安裝程式寫初版，更新程式補缺的欄位；懸置事項 AI 可以新增，要使用者決定了才移除。
- **不能寫的時候**：origin 上的工作中是別人或確認不了；只讀的 session；使用者沒要求交棒就不把工作中改回已交棒；交棒前還沒 fetch 確認標記是本 session 推的，或 repo 內的成果還沒全部推上 origin、repo 外的成果還沒在本檔寫明位置、已確認的狀態與待辦。
- **誰讀、何時讀**：每個接棒者開工時；開場 hook 與 push 前 hook 讀 origin 上的工作中那一行。
- **膨脹控制**：照[常態入口預算](#常態入口預算)，不累積歷史；超出時把內容移到 `docs/roadmap.md` 或 `docs/history.md`。
- **機械檢查**：制度檢查擋行數預算、欄位齊全、工作中欄位格式、交接文件結構、沒有祕密；push 前 hook 擋推預設分支、這次推送沒改本檔、origin 的工作中又是 `無（已交棒）`（F10b）。只靠遵守：內容是否當下狀態；有沒有混進歷史由 F53 的 handoff-ab 情境驗。

#### `README.md`

- **回答什麼**：這個專案是什麼、為什麼做、怎麼開始用。
- **放什麼**（段落標題由範本定，更新程式補缺的標題）：
  - 專案名稱與一句話介紹。
  - 為什麼做：要解決什麼問題、給誰用、刻意不做什麼。
  - 快速開始：怎麼用起來；連線資料（服務網址、主要資源 ID、驗證方式），驗證方式只寫金鑰放在哪、叫什麼名字。
  - 寫程式的專案寫「開發與驗證」：專案自己的建置、測試與執行指令。不寫程式的專案寫「成果在哪、怎麼確認」。
  - 協作方式：產生的區段，含接棒與交棒的用法、狀態／規則／結構各在哪份、共用工具（制度檢查、專案驗證）的指令與 Python 下限；原「專案結構」一段併進來。
  - 授權。
- **不放什麼**：交接程序與規則（`AGENTS.md`、handoff skill）；進度與待辦（`HANDOFF.md`、`docs/roadmap.md`）；完整的檔案清單與結構（`ARCHITECTURE.md`）；理由（`docs/rationale.md`）；經過與發版紀錄（`docs/history.md`、`CHANGELOG.md`）；名詞定義（`docs/glossary.md`）；在協作方式區段外手寫共用工具的指令。
- **寫法**：
  - 段落固定照上面的順序；寫給第一次看的人，用平常的話，指令放程式碼區塊讓人直接複製。
  - 改哪一段就只改那一段，不整份覆寫；協作方式區段只由更新程式整段換。
  - 細節（API 說明、部署手冊、操作食譜）另開 `docs/` 的檔並列進查找索引，這裡只放一句連結。
- **什麼時候寫**：安裝時給初稿；專案目的或範圍、使用方式、連線資料、建置或測試指令改變時，跟那個改動同一個 commit；授權改變時。
- **誰能寫**：
  - 協作方式區段：只由程式。
  - 「為什麼做」的目的、範圍與刻意不做什麼，以及授權：使用者在聊天中決定，AI 只提案。
  - 其餘（快速開始、連線資料、開發與驗證或成果在哪）：AI 自行改，跟對應的改動同一個 commit。
- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；目的、範圍或授權要改卻沒有使用者的決定；指令或連線資料沒實際確認過，就寫明「未確認」，不寫成可用。任何時候都不就地改協作方式區段。
- **誰讀、何時讀**：人第一次認識專案、要開始使用時（GitHub 等平台把它當首頁）；AI 要連線、建置、測試或確認成果時，觸發索引的共用列因此加一列。
- **膨脹控制**：不是常態入口，不設行數上限；快速開始只留上手需要的，細節移到 `docs/` 另開的檔。
- **機械檢查**：制度檢查擋段落標題齊全、協作方式區段與範本一致、死連結、殘留佔位符、缺日期標頭、指向範本說明章節或決策編號的引用；提交前擋暫存內容的金鑰樣式。只靠遵守：內容是否正確、指令是否真能跑、有沒有混進進度或經過。

#### `ARCHITECTURE.md`

- **回答什麼**：這個專案由什麼組成、東西放哪、要找什麼看哪份、哪一份是權威版。
- **放什麼**（五段的標題由範本定，更新程式補缺的標題；各段寫什麼見結構表下的五段表）：
  - 找什麼看哪份：查找索引，一個問題一列，指到回答它的檔，註明哪一份是權威版。
  - 共用結構：產生的區段，內容是範本的結構表，含各文件的十欄規定與寫入時機（通則 4）。
  - 專案本體、資料流、不在 Git 的東西：專案自己寫。
- **不放什麼**：規則（`AGENTS.md`）；理由與關鍵事故（`docs/rationale.md`）；進度與「正在重構什麼」（`HANDOFF.md`）、「打算做什麼」（`docs/roadmap.md`）；專案介紹與怎麼跑（`README.md`）；名詞定義（`docs/glossary.md`）；權威版的內容本身，只寫它在哪；整個目錄的樹狀全貌圖（跟查找索引、共用結構重複）；範本自己的理由與實測經過，例如跨工具的可靠度（屬於範本，不部署）。
- **寫法**：
  - 五段用 `##`，固定照「找什麼看哪份、共用結構、專案本體、資料流、不在 Git 的東西」的順序。
  - 改哪一段就只改那一段，不整份覆寫；共用結構區段只由更新程式整段換。
  - 專案本體只寫已經存在的東西，還沒有就寫「尚未有」，不畫想像的架構。
- **什麼時候寫**：跟結構變動同一個 commit：加、搬、刪路徑，換元件，改資料流向；新增或搬動文件時加或改查找索引那一列；新增祕密或執行時資料時改「不在 Git 的東西」。
- **誰能寫**：
  - 共用結構區段：只由程式。
  - 某件事的權威版換到另一份：使用者在聊天中決定，AI 只提案。
  - 其餘：AI 自行改，跟對應的結構變動同一個 commit。
- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；結構還沒真的變（計畫中的搬家不先寫）；權威版要換卻沒有使用者的決定。任何時候都不就地改共用結構區段。
- **誰讀、何時讀**：找檔案在哪、某件事看哪份時；加、搬、刪路徑或換元件之前，觸發索引的共用列因此寫這個時機。
- **膨脹控制**：不是常態入口，不設行數上限；共用結構區段的長度由範本決定。查找索引一個問題一列，不重複；細節連到回答它的檔，不抄過來。
- **機械檢查**：制度檢查擋共用結構區段與範本一致、段落標題齊全、孤兒文件（沒出現在查找索引或共用結構段的現行文件）、死連結、殘留佔位符、缺日期標頭；新增一項：專案本體表列的路徑都要存在。只靠遵守：結構變動有沒有同一個 commit 改、資料流寫得對不對、有沒有畫想像的架構。

#### `docs/roadmap.md`、`docs/rationale.md`、`docs/history.md` 的分工

三份各自的十欄規定還沒定，先照下表；`HANDOFF.md` 見上面那一小節。

四個檔都是必備。`HANDOFF.md` 在根目錄，其餘三個直接放 `docs/`。`CHANGELOG.md` 不部署，專案有對外發版時自己加。設計原則不部署，範本說明與專案文件只放連結。

| | `docs/roadmap.md` | `docs/rationale.md` | `docs/history.md` |
|---|---|---|---|
| 回答的問題 | 專案往哪走、每個項目做到哪 | 這條現行規則或設定，現在為什麼這樣定 | 什麼時候、誰、決定了什麼，取代了什麼 |
| 時間範圍 | 中長期：整個專案 | 現況 | 過去 |
| 放什麼 | 上半：目標、分期、每期要達成什麼。下半：項目表（ID、項目、狀態、相依、優先、誰能動） | 每條現行規則或設定一段：為什麼、一兩句關鍵事故，日期或決策編號當出處 | 決定紀錄：每個決定一筆，寫日期、決定了什麼、誰裁定、狀態（生效／已取代 → 新編號）。被否決、暫緩、退役的，理由直接寫在這筆。另設「前提變更」一節：改了其他分支也依賴的前提時記一筆，寫日期、哪個前提變了、連到那筆決定紀錄；開場 hook 讀這一節（F28） |
| 不放什麼 | 理由、決定紀錄、規格細節（連到專門文件） | 已被取代的舊理由、經過敘述、待辦 | 現行理由的全文（連到 rationale）、現況、待辦 |
| 寫法 | 項目狀態變了改那一列；方向變了改上半 | 規則改了就改寫那一段 | 只往後加；舊筆只能改「狀態」 |
| 更新時機 | 項目開始、完成、取消；分期調整 | 新增或修改規則、設定 | 每次做了一個新的選擇；改了其他分支依賴的前提，在合進預設分支的同一個 commit 記前提變更 |
| 誰讀、何時讀 | 選下一件事、報進度時 | 按需讀取：要改、質疑或想繞過某條規則時，從規則的「為什麼」連結進來 | 追溯經過、防止舊議題重提時 |
| 膨脹控制 | 完成的項目只佔一列；方向段保持短 | 段數跟規則數相同 | 不列為常態入口；分卷日後另議 |

四個檔之間：

1. 一個事實一個家：項目狀態只在 roadmap，現行理由只在 rationale，決定紀錄只在 history；別處要提就連結。
2. 連結方向：`AGENTS.md` 的規則 →（為什麼）→ rationale 的錨點 →（出處）→ history 的那一筆；`HANDOFF.md` →（整體進度）→ roadmap 的項目 ID。
3. 規則改了，同一個 commit 內：history 新增一筆、舊筆改成「已取代 → 新編號」、rationale 改寫那一段，舊理由搬進 history（理由可以搬，不能刪）。
4. 做了新的選擇（規則、設定、方向、項目取捨，含否決與暫緩）才記 history；照既有決定執行的實作、修字、搬檔，寫在 commit 訊息。

專案可自訂的範圍：可加不可搬。必備路徑不改名、不搬家；可以加檔、加選用目錄、填空位。偏離即正式例外，寫在 `AGENTS.md`「專案專用」的「例外」小節（F34 的承擔）。

---

#### `.claude/skills/<名稱>/`、`.agents/skills/<名稱>/`：專案操作食譜

條件式：同一操作做過兩次以上而且踩過坑才建，不空建。操作食譜（runbook，以 Agent Skills 格式存放）是按需讀取的參考檔（設計原則 2），不是規則文件。

- **回答什麼**：在這個專案做某一件操作時，哪些步驟不能省或順序不能亂、哪裡會踩坑、做完怎麼確認。
- **放什麼**：
  - frontmatter：`name` 等於目錄名；`description` 寫清楚觸發時機，含要做的事、會碰到的檔名與指令、使用者可能的說法，工具靠這一行決定要不要載入。
  - 「什麼時候用」：一兩句，說這份管哪一件操作、不管什麼（不管的連到管它的那份）。
  - 「步驟」：只寫非照做不可的：錯了救不回來，或順序不能亂；每步用實際的指令與路徑。照常理就會做對的，不寫。
  - 「坑」：每條寫症狀、怎麼避開、發現日期；有規則管的，連到 `AGENTS.md` 那一條，理由連到 `docs/rationale.md` 的錨點。
  - 「做完怎麼確認」：跑哪支指令、看什麼結果算通過。
  - 入口太長時拆子檔：`SKILL.md` 只留上面四段的摘要與「要細節讀哪個檔」，子檔放在同一個目錄。
- **不放什麼**：每個 session 都要守的規則（`AGENTS.md`，這裡只連過去）；理由全文（`docs/rationale.md`）；決定與經過（`docs/history.md`）；進度與待辦（`HANDOFF.md`、`docs/roadmap.md`）；檔案在哪、結構與副本拓撲（`ARCHITECTURE.md`）；交接程序（handoff skill）；AI 讀程式就知道的事；沒實跑過的步驟。
- **寫法**：
  - 一份食譜只管一件操作；兩份食譜要用同一段步驟，寫在其中一份，另一份連過去。
  - 段落標題由範本定：「什麼時候用」「步驟」「坑」「做完怎麼確認」。
  - 步驟錯了或多了一個坑，就地改那一步或那一條，不留舊寫法；舊寫法要留的經過記在 commit 訊息。
  - 一個坑被驗證器或 hook 擋住之後，縮成一句「X 會擋」，細節刪掉。
  - `.agents/skills/<名稱>/SKILL.md` 只放指標：`description` 跟權威版相同，內文只有一句連到權威版。
- **什麼時候寫**：同一操作第二次做、又踩到坑時建立；照著做發現步驟錯、多了坑或指令變了，當場修正，跟那次操作的改動同一個 commit；那件操作不再存在時刪掉整份，同一個 commit 從查找索引拿掉。
- **誰能寫**：
  - 建立、修正、刪除食譜與它的指標：AI 自行，寫在 commit 訊息。
  - 寫進去的內容會新增或改變一條規則（「一定要」「不能」）：那是規則，放 `AGENTS.md`，由使用者在聊天中決定；食譜只連過去。
- **不能寫的時候**：還沒把 origin 上的工作中標記推成自己或只讀的 session；步驟沒實跑過；內容其實是規則，卻沒有使用者的決定；要在指標檔裡複製內容。
- **誰讀、何時讀**：要做那件操作時；工具依 `description` 自動載入，或從 `AGENTS.md` 按需讀取、`ARCHITECTURE.md` 查找索引連進來。不是常態入口，不要求必讀。
- **膨脹控制**：一份只管一件操作；`SKILL.md` 入口最多 6000 字元（跟 handoff skill 入口加接棒模式檔的上限相同；[常態入口預算](#常態入口預算)不管參考檔，這個數字只管食譜），超過就拆子檔；被程式擋住的坑縮成一句。
- **機械檢查**：制度檢查擋 frontmatter 有 `name` 與 `description`、`name` 等於目錄名、入口字元數、四個段落標題齊全（入口或子檔裡有）；有指標時，指標指向的權威版存在、`description` 相同、內文只有指標；食譜出現在 `ARCHITECTURE.md` 查找索引（孤兒）；死連結。只靠遵守：步驟是否還正確、坑是否寫全、有沒有把規則寫進來、description 會不會被觸發。

## 3. 各檔案內容（範本全文；安裝程式寫檔時換佔位符）

### 3.1 `AGENTS.md`

> **2026-11-13 起（v3 D11、D12）**：開始與結束標記之間是共用制度，由部署包管理，≤ 40 行；全檔 ≤ 100 行。整份分兩大段（v3 Q58）：標記之間是「## 共用制度」（協作目標、環境事實、共用規則），標記後是「## 專案專用」（專用規則、例外、按需讀取），大段用 `##`、各節用 `###`。共用規則與專用規則各自從 1 編號，別處引用寫「共用規則 N」或「專用規則 N」；專案只在專用那一段加自己的規則（連線資料 2026-11-17 起在 README，v3 Q40）。共用制度不寫逐步程序；開始標記裡的 `source:` 版本給開場 hook 比對上游用。

````markdown
<!-- kit-file: AGENTS.md -->
````

### 3.2 `CLAUDE.md`

> **`CLAUDE.md` 只放一行 import，不要寫「去讀 AGENTS.md」那種句子。** Claude Code 從 v2.1.277 起原生讀 `AGENTS.md`，但**有 `CLAUDE.md` 就不讀**；而用文字叫它去讀，官方的說法是 Claude 只有在它決定開那個檔的時候才看得到。`@AGENTS.md` 是 import，內容保證進 context，而且在不支援原生讀取的 session（舊版 Bedrock、關閉 telemetry、使用者關掉內建 plugin）也成立——所以不是「刪掉 `CLAUDE.md` 就好」，留著 import 版比刪掉更穩。理由全文見開頭「跨工具與跨平台」。

````markdown
<!-- kit-file: CLAUDE.md -->
````

> **2026-11-17 起不再產出 `GEMINI.md`**：本專案明確不支援 Gemini（需求決策書 v3 第 1 節只認 Claude Code 與 Codex）。已部署專案裡那一份是專案自己的檔，同步不改寫也不刪，刪不刪由使用者決定。

### 3.3 `HANDOFF.md`（初始狀態，之後每次交棒覆寫）

````markdown
<!-- kit-file: HANDOFF.md -->
````

### 3.4 `README.md`

````markdown
<!-- kit-file: README.md -->
````

### 3.5 `ARCHITECTURE.md`（結構的唯一權威）

> **為什麼要有這一份**：結構問題（「這個東西放哪」「哪一份是權威版」「資料從哪進來」）本來散在 README 的檔案結構、AGENTS.md 的知識庫地圖與每個人腦袋裡，於是每一棒都要重新拼一次，拼錯了就照著不存在的路徑動手。
> 它與 `HANDOFF.md` 是**故意相反的節奏**：HANDOFF 每次交棒都覆寫，本檔只有結構真的變了才動——一份會頻繁改的結構圖，接手者遲早不會再相信它。

````markdown
<!-- kit-file: ARCHITECTURE.md -->
````

### 3.6（2026-11-17 移除）

原本是 `docs/ai-notes/handover-protocol.md`（交接協定：規則、理由與專案 override）。需求決策書 v3 Q41 把它移出部署包：它大半在重述 handoff skill 與 `AGENTS.md` 共用制度，v3 第 5 節的目標形狀也沒有它。只有它才有的分支模型搬進 skill `mode-b.md` 的 B1，「漏交棒的補救」的理由搬進 `reasons.md`，「verify_state 一律跑」寫進 `mode-a-stop.md` 的 A4；專案自己的 override 改寫在 `AGENTS.md` 共用制度結束標記後、接著編號的規則。編號保留，免得舊紀錄裡的「3.6」指到別的東西。已部署專案裡的那一份不會被同步工具改寫或刪掉（同步時列 MIGRATE），裡面若有專案 override，搬進 `AGENTS.md` 之後刪不刪由使用者決定。

### 3.7 `docs/roadmap.md`

````markdown
<!-- kit-file: docs/roadmap.md -->
````

### 3.8 `.claude/skills/handoff/SKILL.md`、`.claude/skills/handoff/mode-a.md`、`.claude/skills/handoff/mode-a-stop.md`、`.claude/skills/handoff/mode-b.md`、`.claude/skills/handoff/mode-0.md`、`.claude/skills/handoff/reasons.md`、`.claude/skills/handoff/env.md`（交接程序，本骨架的核心）

> **這一份就是「教 agent 自動交接同步」的東西。** 內容不要改（安裝程式與 update 原樣寫入），包含檔頭的 `source:` 版本標記——它讓你日後能一眼看出某個專案的副本是不是落後了。
> **2026-11-10 起這支 skill 是一個目錄，2026-11-16.4 起七個檔（加 `env.md`）**（決策書 F22：單檔 22,040 字元，正常接棒只需要其中一小部分）。入口與 `mode-a.md` 是新寫的摘要，其餘四個檔是從單檔逐字搬來的；六個檔的 `source:` 標記必須是同一個版本，同步時整個目錄一起覆蓋。下面六個區塊依序對應標題上的六個檔名。

**`.claude/skills/handoff/SKILL.md`**——參考檔入口：碰到才讀（2026-11-13 起，v3 第 5 節）。適用判斷、要細節時讀哪個檔、全程禁令、必須停下來問人的清單；session 命名指回 `AGENTS.md`。

````markdown
<!-- kit-file: .claude/skills/handoff/SKILL.md -->
````

**`.claude/skills/handoff/mode-a.md`**——接棒的正常路徑。**新寫的摘要**；跟下一份衝突時以下一份為準。

````markdown
<!-- kit-file: .claude/skills/handoff/mode-a.md -->
````

**`.claude/skills/handoff/mode-a-stop.md`**——接棒的完整判讀表與異常處理（狀態轉移、A1–A6 原文）。開場 `[facts]` 有不正常的值時才讀。

````markdown
<!-- kit-file: .claude/skills/handoff/mode-a-stop.md -->
````

**`.claude/skills/handoff/mode-b.md`**——交棒 B1–B9、中途同步 C、交棒計數（原文）。

````markdown
<!-- kit-file: .claude/skills/handoff/mode-b.md -->
````

**`.claude/skills/handoff/mode-0.md`**——建制 0-1–0-8（原文）。

````markdown
<!-- kit-file: .claude/skills/handoff/mode-0.md -->
````

**`.claude/skills/handoff/reasons.md`**——理由、事故與 session 命名細則（原文）。要改、質疑或想繞過規則之前才讀。

````markdown
<!-- kit-file: .claude/skills/handoff/reasons.md -->
````

**`.claude/skills/handoff/env.md`**——工具與平台差異（2026-11-16.4 起，決策書 v3 Q35）。在 Codex 或 Windows 上碰到對應狀況才讀；只寫環境怪癖與操作提醒，不改變共用狀態的判讀，要加會讓交接結果不同的規則就不放這裡。

````markdown
<!-- kit-file: .claude/skills/handoff/env.md -->
````

**同步規則（重要）**：這個 skill 目錄（七個檔）會同時存在於 ①本部署包 ②每個專案的 `.claude/skills/handoff/` ③（選用）全域 `~/.claude/skills/handoff/`。
⚠️ **在 Claude Code 裡，③ 會蓋掉 ②**（2026-11-12 在 2.1.321 實測，決策書 Q28）：兩處都有同名 skill 時，skill 清單與 Skill 工具用的是家目錄那份，專案那份只靠入口一句「專案有就讀那裡」救回來。所以全域副本一定要跟部署包同版；不同時 3.10 的開場 hook 會印一行 🟡 列出哪些檔不一樣。
**權威版是本部署包**；要改就改這裡，再覆蓋下去，不要在單一專案裡就地改——那正是「同一個事實有多個家」的典型失控起點。

### 3.9 `.claude/settings.json`

````json
<!-- kit-file: .claude/settings.json -->
````

> `permissions.deny` 是共用規則 6、7 交給 Claude Code 擋的部分，每一條是指令的字面樣式：選項換位置、`git -c … push`、經 script 或 `sh -c` 執行都擋不到，擋不到的照實記在能力表。更新只補範本有、專案沒有的條目，專案自己加的禁止與允許不動。

> Codex 的接線見 3.17——它掛的是**同樣這兩個 `.sh`**，不要複製第二份腳本進 `.codex/`。兩份各自演化就會出現「Claude 端會擋、Codex 端不會擋」的不對稱。

> 🔴 **腳本路徑前面那個 `$(git rev-parse --show-cdup)` 不是裝飾，拿掉就只有「從 repo 根目錄開的 session」才有防護。** hook 的 `command` 以 **session 的 cwd** 執行（Claude Code 的 handler「runs in the current directory」；Codex 官方文件同樣明寫，並直接建議改從 Git root 解析 repo hook），而人會從子目錄開 session——`cd tools && claude`。那時候 `bash .claude/hooks/git-freshness.sh` 是 **exit 127、No such file**，而 **SessionStart 失敗跟「檢查過了沒事」在畫面上一模一樣**：落後的本機、別台機器的「工作中」標記、骨架落後提醒三件事同時無聲消失。`--show-cdup` 回傳的是**到 repo 根目錄的相對路徑**（根目錄是空字串、子目錄是 `../`），所以修掉這個洞之後接線裡**仍然沒有任何絕對路徑**，本 repo 專用規則 3 的「不寫本機絕對路徑」原封不動；不在 git repo 裡時它是空字串，行為退回跟舊版一樣（多一行 git 的 fatal 到 stderr，刻意不消音——這套骨架的失效一向是太安靜而不是太吵）。2026-11-02 在 `tools/` 下重現 exit 127，修完在 root／`tools/`／`docs/ai-notes` 三處都正常；`verify_bootstrap.py` 的「接線 cwd 定位」把這三處、Windows 啟動鏈與兩個負向測試（舊形式、混合斜線）一起釘住（F05）。

### 3.10 `.claude/hooks/git-freshness.sh`

> **2026-11-13 起只報事實（v3 D12）**：fetch 一次，把最多五行 `[facts]` 放入 SessionStart 的 `hookSpecificOutput.additionalContext`，不下指示、不判讀。2026-11-14 實測 Codex 0.169.0 會把裸的 `[facts]` 開頭輸出誤認為壞 JSON，丟掉整段 context；改用兩個工具都支援的 JSON 外殼。檔名沿用 `git-freshness.sh`，3.9 與 3.17 的接線因此不必改。
>
> Windows 需要 Git for Windows 附的 bash（Claude Code 內建可用）。建立後在 macOS／Linux 上加執行權限：`chmod +x .claude/hooks/git-freshness.sh`。

````bash
<!-- kit-file: .claude/hooks/git-freshness.sh -->
````

### 3.11 `.claude/hooks/pre-push-handoff.sh`（AI push 提醒）

> **AI push 提醒，不是 Git 原生 pre-push 或發布保證。** 只對殼層指令（payload 的 `command` 欄位）含字面 `git push` 的呼叫，依目前分支與本機 `origin` 追蹤 ref 判斷；不解析 shell、選項、實際 remote 或 refspec。`git -c … push`、GUI、間接執行的 script 可能漏判，指令裡只是提到 `git push`（例如 `echo`）也可能誤擋；編輯檔案等非殼層工具的內容提到它不算（2026-11-12，決策書 Q27）；feature 分支與判斷不了時放行。需要硬閘門時另評估 Git 原生 pre-push 與伺服器保護。
> 2026-11-16：2026-11-16.2 曾在這裡加 session ID 占用核對（釋回或替換標記時比對工具送來的 session ID），同日由 2026-11-16.3 撤回：缺資訊就擋，違反本段「判斷不了時放行」與 D1「標記是訊號不是鎖」，也沒有使用者定案。要重新加入，先依 D14 對照、由使用者決定，而且四種工具／平台組合用同一條規則。
> 2026-11-02／F06：移除「工作樹正在改，等一下會提交」的放行假設。staged／unstaged 修改都不會隨 push 上傳，只有已提交的 HANDOFF 差異才算；開工標記與交棒快照都能通過，**不代表內容已驗證或已交棒**。
> 退出碼 2 會擋下該次 Bash 呼叫並把訊息交給模型——這是唯一能讓 agent「當場改走交棒程序」的機制，警告訊息模型不一定看得到。

````bash
<!-- kit-file: .claude/hooks/pre-push-handoff.sh -->
````

### 3.12 `.gitignore`

````gitignore
<!-- kit-file: .gitignore -->
````

> 上面兩個佔位符必須依訪談替換成 Git ignore patterns，**每行一個、不含 Markdown 反引號或頓號，不可用 `!` 反向納入祕密**；文件其他位置仍可用反引號列出檔名。不要只填文件卻漏掉這份範本（2026-11-02／F16：原先追加規則的指令在圍欄外，測試抽不到）。再加語言／框架專屬項目（`node_modules/`、`.venv/`、`dist/`、`.build/` …）。**寧可多擋不要少擋。**

### 3.13 `.gitattributes`

````gitattributes
<!-- kit-file: .gitattributes -->
````

### 3.14 `tools/check_system.py`

````python
<!-- kit-file: tools/check_system.py -->
````

### 3.15 `tools/verify_state.py`（骨架，部署後填 CHECKS）

````python
<!-- kit-file: tools/verify_state.py -->
````

### 3.16 `.agents/skills/handoff/SKILL.md`（給 Codex 的指標）

> **2026-10-30 起這個檔不再只給 Antigravity。** `codex debug prompt-input` 印的「Skill roots」表證實 Codex CLI `0.164.0` 也把 repo 的 `.agents/skills/` 當成 skill 來源（官方另外列 `$CWD/../.agents/skills`、`$HOME/.agents/skills`、`/etc/codex/skills`）。Antigravity 一樣原生辨識專案根目錄的 `.agents/skills/`。所以這一個檔現在同時是兩個工具的專案層入口。
> 仍然**只放指標、不放內容**——複製一份程序在這裡，兩份就會各自演化，最後一份說要先 fetch、另一份沒說。
> ⚠️ **但既然它會被自動發現，`description` 就必須保持完整的觸發詞**：agent 是看 `description` 決定要不要去開那個檔的，把它寫短就等於把這個入口關掉，而關掉的時候毫無跡象。2026-10-30 把舊版那句只有十幾個字的描述換成跟權威版同一套觸發詞，就是為此。
> 只用得到 Claude Code 的專案可以不建這個檔；建了也不影響其他工具。

````markdown
<!-- kit-file: .agents/skills/handoff/SKILL.md -->
````

### 3.17 `.codex/hooks.json`、`.claude/hooks/codex-hook.cmd`（給 Codex 的 hook 接線與 Windows 啟動器）

> **CLI 與桌面 App 都用得到這個檔。** 舊版這裡寫「桌面 App 沒有 hooks」，依據是 2026-08-06 在 App `26.721.41059` 打不出 `/hooks`——2026-10-30 重查已經不成立：App `26.506`（2026-05-08）就加了 hooks 的 in-app 信任審核流程。**對外部工具能力的斷言都有保鮮期**，拿它做「做不到所以不做」的決定之前先重查（保鮮期機制見開頭那一節）。
> hooks 與 Claude Code **同格式、同語意**：讀 `<repo>/.codex/hooks.json`，context 由 stdin 傳 JSON。所以這裡掛的是**同樣那兩個 `.sh`**，不要另外複製一份到 `.codex/hooks/`。
> 功能**預設開啟**（`codex features list` 可以確認 `hooks  stable  true`；要關是 `[features] hooks = false`）。來源不只這一個檔：`~/.codex/hooks.json`、兩層 `config.toml` 的 `[hooks]`、plugin 都會**合併**進來，同一層同時用兩種寫法會在啟動時警告。
> **路徑一律相對**——寫成 `C:\Users\...` 的絕對路徑，換到另一台機器或 macOS 必定失效，而且失效時是靜默的。
> **但「不寫死絕對路徑」跟「可以假設 cwd 是 repo 根目錄」是兩件事**——後者就是 F05，所以路徑前面要掛 `$(git rev-parse --show-cdup)`（它回的也是相對路徑，理由見 3.9 那一段）。
> 🔴 **要兩道信任，而且失敗是靜默的。** ①專案的 `.codex/` 整層要先被信任（記在 `~/.codex/config.toml` 的 `[projects.'<路徑>'] trust_level`）；②每一支非 managed 的 hook 還要按**當前雜湊**逐一審核（CLI 打 `/hooks`），所以改過接線定義要重新審核。2026-10-30 實測：在未信任的資料夾跑 `codex exec`，hook 完全沒跑，而且 **stderr 一個字都沒有**。所以部署完**一定要照 `mode-0.md` 的 0-6 真的開一個 session**，不能看到檔案在就算裝好了。⚠️ **而且要在互動模式、而且要送出一句話**：2026-11-01 實測互動 TUI 開場不跑 `SessionStart`（跟著第一個 turn 才跑），所以盯著開場看是假陰性。互動模式的補償是 hook 失敗會印 `• Hook failed`，而 `codex exec` 連失敗都不吭聲。
> **2026-10-31 實測完畢（`0.164.0`／Windows），兩個未知都收掉了，其中一個是問錯問題。**
> ① **`statusMessage` 不是 Claude 專屬的 key**：官方把它列在 hook 定義的正式鍵裡（`type`／`command`／`commandWindows`／`timeout`／`statusMessage`／`additionalContextLimit`／`async`／`server`／`tool`／`input`），語意就是「Optional UI message」。所以它不會被當成雜訊，也不會讓設定失效。實測 `codex exec` 的 stdout／stderr **都不會出現它**（非互動沒有 UI 可顯示）；**互動 TUI 會顯示**——2026-11-01 在 `0.166.0` 量到它接在狀態行後面（`Working (1s • esc to interrupt) · <字串>`），所以互動模式下它是使用者唯一看得到的那行字。
> ② **`PreToolUse` 沒有 matcher＝每一次都觸發，而且不分工具名**：官方寫「省略、`""`、`"*"` 都等於比對該事件的每一次發生」，實測同一個 session 裡 `Bash`×2 ＋ `apply_patch`×1 全部觸發。所以 `pre-push-handoff.sh` 會跟著**每一個**工具呼叫跑一次——它自己對非 push 的呼叫是 `exit 0` 立刻收手（2026-11-12 起只看 `command` 欄位，編輯工具的內容提到 `git push` 也放行；在那之前會被擋，Claude Code 卻不會，見決策書 Q27），功能上沒問題，但**要知道這是「每次都跑」而不是「只在 push 時跑」**。要縮成只比對殼層工具就加 `"matcher": "Bash"`，但那是拿一次實測的工具名去賭所有情境（MCP 工具名長得完全不同），**這個取捨刻意留著不改**。
> ③ 順帶量到的第三件，比上面兩件重要：**信任綁 `hooks.json` 的絕對路徑，不是內容**，所以**每個專案都要各審一次**；而且只有互動模式會主動問你，`codex exec` 永遠靜默跳過。細節見「跨工具與跨平台」的 Codex 那節。
> `exit 2` 會擋下工具呼叫（官方：exit 2 加 stderr 理由即 block），所以 `pre-push-handoff.sh` 的擋法在 Codex 上**語意正確**，不必為它另寫 JSON 版的回應。

````json
<!-- kit-file: .codex/hooks.json -->
````

**Windows 用 `commandWindows` 經下面的啟動器找 Git Bash**，macOS／Linux 仍用原本的 `command`。它只處理管線，不複製任何 git 或交接判斷；stdin、stderr 與腳本結束碼原樣傳遞，否則 `PreToolUse` 的 exit 2 防呆會被吃掉；stdout 在原內容前加一行純文字標頭以免 JSON 誤判。接線自己先用 `$(git rev-parse --show-cdup)` 算出 repo 根目錄（2026-11-02／F05：舊版這裡寫「相對接線仍從 repo 根目錄啟動」，那是**假設**而不是事實，子目錄開的 session 直接 exit 127），啟動器再用 `%~dp0` 找腳本，兩層都不靠當下 cwd。⚠️ **Windows 這一欄要多做一次斜線正規化**：`--show-cdup` 回的是 `../`（正斜線），而 `cmd /d /c "../.claude\hooks\codex-hook.cmd"` 會死在 `'..' is not recognized`（2026-11-02 從子目錄實測），所以用 PowerShell 的 `-replace '/','\'` 先換成反斜線——`commandWindows` 本來就由 Codex 外層的 PowerShell 執行，用得上它。2026-11-01 在 Windows／CLI `0.166.0` 的真 repo 重現舊接線已信任卻 exit 1：PATH 的 `bash` 是 WSL，缺少 `/bin/bash`；直接改用 Git Bash 同一支 `.sh` 就成功。這是新的真部署案例，**不能倒推成稍早那組 exec／TUI 探針差異的原因**。

**`PreToolUse` 的 Windows 命令末尾必須保留 `; exit $LASTEXITCODE`。** 2026-11-01 補做真阻擋驗收時發現：只在原生 cmd 測到 exit 2 還不夠；Codex 外層的 PowerShell `-Command` 會把最後一個 native 命令的失敗折成 exit 1，於是畫面只報 Hook failed、工具仍被放行。加上明確 exit 才把 2 交回 Codex。驗證器同時測完整 PowerShell → cmd → Git Bash 啟動鏈與拿掉明確 exit 的負向情境，避免再用少一層的測試報成功。

**Windows 工作區沙箱下的 Git 更新**：執行時要知道的作法在 3.8 的 `env.md`「Windows」一節（2026-11-16.4 起；以前只寫在這裡，不會部署到專案）。

保持 **ASCII、全 LF、單行 if、沒有 label 與多行括號區塊**。尋找順序是 PATH 上 `git.exe` 的安裝位置、兩種 Program Files、使用者安裝位置；刻意不執行 PATH 上未驗明來源的 `bash`，以免又選到 WSL。找不到 Git Bash 就在 stderr 明確報錯並 exit 1，不假裝驗收成功。另量到 `0.166.0` 對以 `[` 開頭的純文字 stdout 會報 `invalid session start JSON output`；同一支腳本只加上 `Git status check:` 標頭後，互動驗收由 `HOOK_ABSENT` 變成 `HOOK_PRESENT`。所以標頭留在啟動器，不改兩支共用 `.sh` 的既有標記。

````bat
<!-- kit-file: .claude/hooks/codex-hook.cmd -->
````

### 3.18–3.20（2026-11-13 移除）

原本是 Antigravity 的轉接層、Windows shim 與 hook 接線。需求決策書 v3 的 D8 放棄 Antigravity，三個檔移出部署包；編號保留，免得舊紀錄裡的「3.18」「3.19」「3.20」指到別的東西。已部署的專案裡那三個檔不會被同步工具刪掉，要不要清掉由使用者決定。

### 3.21 其他 skills 慣例（有需要時才建，不要空建）

當某個操作**做過兩次以上、而且有踩過坑**（API 呼叫順序、部署步驟、前端框架陷阱），就把它寫成操作食譜 skill；十欄規定在第 2 節「專案操作食譜」：

- **權威版放 `.claude/skills/<slug>/SKILL.md`**（Claude Code 會自動載入這個路徑，內容必須實體存在那裡）。
- 若也想讓其他工具找到，在 `.agents/skills/<slug>/SKILL.md` 放**指標**，不要複製內容。

SKILL.md 開頭固定 frontmatter：

````markdown
---
name: <slug>
description: <什麼情況該讀這份，寫清楚觸發時機——這行決定模型會不會載入它>
---

# <標題>

## 什麼時候用

（這份管哪一件操作、不管什麼）

## 步驟

（只寫非照做不可的，實跑過的指令與路徑）

## 坑

（症狀、怎麼避開、發現日期；有規則管的連到 `AGENTS.md` 那一條）

## 做完怎麼確認

（跑哪支指令、看什麼結果算通過）
````

指標檔內容：

````markdown
---
name: <slug>
description: <跟權威版的 description 相同>
---

# 本檔只是指標，請讀權威版

**權威版：[`.claude/skills/<slug>/SKILL.md`](../../../.claude/skills/<slug>/SKILL.md)**

**請勿在此複製內容。** 兩份副本會各自演進並產生矛盾（曾發生：一份已更新成新網址、另一份停在舊位址，而入口文件指向舊的那份，照抄就失敗）。新知識一律寫進權威版。
````

### 3.22 `docs/rationale.md`（規則為什麼這樣定）

> 檔頭與「共用規則的理由」是產生的區段；專用規則的理由由專案自己寫，每條規則從 `AGENTS.md` 的「為什麼」連到這裡的錨點。

````markdown
<!-- kit-file: docs/rationale.md -->
````

### 3.23 `docs/history.md`（決定紀錄與前提變更）

> 只往後加，舊筆只能改狀態。開場 hook 在非預設分支讀「前提變更」那一節。

````markdown
<!-- kit-file: docs/history.md -->
````

### 3.24 `docs/glossary.md`（名詞）

> 檔頭與「共用名詞」是產生的區段，專案自己的詞寫在「專案名詞」。

````markdown
<!-- kit-file: docs/glossary.md -->
````

### 3.25 `.codex/rules/handoff.rules`（Codex 的執行規則）

> 2026-12-08 起（Q68 選 (a)）：只裝這份規則檔，不裝 `.codex/config.toml`，沙箱與核准照使用者自己的 Codex 設定。Codex CLI 0.174.0 實測：`prefix_rule` 的 `forbidden` 只比指令開頭；工作區沙箱下 `.git` 唯讀、網路不通，每次 commit、push 都要核准，所以不由範本開。

````python
<!-- kit-file: .codex/rules/handoff.rules -->
````

---

## 4. 先本機驗收，再首次發布

2026-11-18 起（決策書 v3 Q49）這一步是安裝後 agent 的第一批工作，做法在 3.8 的 `mode-0.md`「0-5 本機驗收後才首次發布」：`.gitignore` 先就位再逐檔 `git add`、`git check-ignore` 逐一確認憑證與運行路徑、`check_system.py` 與 `verify_state.py` 通過才第一個 commit，建 GitHub repo 前先問使用者。安裝程式本身不 add、不 commit、不碰網路。原本寫在這裡的指令搬進了 `mode-0.md`：部署包不在專案裡，專案裡讀得到的只有 skill。

---

## 5. 部署後自檢清單

2026-11-18 起（決策書 v3 Q49）原本這一節的清單逐字搬進 3.8 的 `mode-0.md`「0-6 遠端與工具驗收」，理由同第 4 節。安裝程式寫完會逐檔比對雜湊，但遠端、runtime 與工具實際注入仍要照那份清單驗，未驗證不能宣稱通過。

---

## 6. 之後怎麼維持（一頁操作卡）

**每次開工／收工**：跟 AI 說「接棒」或「交棒」（Claude Code 也可以打 `/handoff`）；工具沒自動找到 skill 時，指它讀 `.claude/skills/handoff/SKILL.md` 的 A 或 B 模式。**順序永遠是先交棒、後接棒**（舊 session 先把狀態寫進 `HANDOFF.md` 並 push，新 session 才讀得到）。

**改到共用制度、skill 或 hook 時**：權威版在本部署包 → 改這裡 → 覆蓋各專案的共用制度與 `.claude/skills/handoff/` 整個目錄（七個檔一起，與選用的全域副本）→ 跑 `tools/build_kit.py`。專案那一端用 `python3 bootstrap.py update --target <專案>`：只換 core 與 adapter 擁有的部分（`owners.json`），專案自己的內容不動。

`VERSION` 是發布的版本號，跟本檔開頭的「版本」行同一個值。每個共用檔檔頭的 `source:` 標記一律等於 `VERSION`，由 `tools/build_kit.py` 照 `VERSION` 寫入，不手寫（本 repo 的專用規則 5，2026-12-07 起）。標記寫的是「這份副本來自哪一次發布」：看到比 `VERSION` 舊的標記，就是那份副本沒跟著更新。

**新知識該寫哪一份**：

| 你剛剛得到什麼 | 寫進 |
|---|---|
| 一條「以後都要這樣做」的規則、一次踩坑 | `AGENTS.md` 的專用規則（重大，接著專用規則的編號）或 `docs/ai-notes/<主題>.md`（細節），**附絕對日期** |
| 某個操作的可重複步驟（做過兩次以上） | `.claude/skills/<slug>/SKILL.md` |
| 「東西搬家了」「多了一個元件」「權威版換位置了」 | `ARCHITECTURE.md`，**跟該變動同一個 commit** |
| 「還有哪些事沒做」「這件事被否決了」 | `docs/ai-notes/roadmap.md` |
| 「現在做到哪、下一步」 | `HANDOFF.md`（覆寫，不累積） |
| 專案的目的、網址、連線資料、怎麼跑起來 | `README.md` |

**開新的 ai-notes 檔案時**：回頭在 `ARCHITECTURE.md` 補上一列，否則沒人會找到它。

**已知的腐化模式與對策**：

| 症狀 | 對策 |
|---|---|
| HANDOFF 超過 80 行 | 把持久內容搬進 ai-notes，只留當下狀態 |
| 同一件事在兩份文件都寫了 | 留一份權威版，另一份改成指標並說明為什麼（避免下一棒又複製回去） |
| `ARCHITECTURE.md` 開始出現「正在做 X」「預計改成 Y」 | 那是 HANDOFF 與 roadmap 的內容，搬走；本檔只寫現在的結構 |
| 文件寫「共 N 份」「目前 12 個」 | `check_system.py` 會提醒；改成不寫數字 |
| 換了網址／改了名稱 | 把舊值加進 `check_system.py` 的 `STALE_PATTERNS`，讓工具替你抓殘留 |
| 兩台機器同時動 main | 恢復 single writer；分岔了就先整合，**禁止 force push** |
